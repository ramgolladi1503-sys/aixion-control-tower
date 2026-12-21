"""Authenticated Agent OS -> Control Tower dispatch receipt verification (stdlib only).

Uses HMAC-SHA256 over deterministic canonical JSON with key-id rotation support.
A valid signature proves receipt integrity and sender possession of a server-managed key;
it does NOT independently prove founder approval — callers must also verify the linked
approval record against Control Tower's authoritative approval store.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import hmac
import json
import os
import re
from typing import Any, Callable

RECEIPT_VERSION = "1"
REQUIRED_APPROVAL_HASH_VERSION = "v2"
MAX_CLOCK_SKEW_SECONDS = 60
_SHA256_HEX_RE = re.compile(r"^[0-9a-f]{64}$")
_REQUIRED_RECEIPT_FIELDS = (
    "receipt_version",
    "dispatch_id",
    "idempotency_key",
    "work_order_id",
    "work_order_payload_sha256",
    "approval_id",
    "approval_hash_version",
    "project_id",
    "repository",
    "external_agent_id",
    "scope_contract_id",
    "scope_contract_sha256",
    "issued_at",
    "expires_at",
)


class DispatchReceiptError(PermissionError):
    """Raised when a dispatch receipt fails authentication, freshness, or provenance checks."""

    def __init__(self, code: str, message: str) -> None:
        self.code = code
        super().__init__(message)


@dataclass(frozen=True)
class VerifiedDispatchReceipt:
    receipt_version: str
    dispatch_id: str
    idempotency_key: str
    work_order_id: str
    work_order_payload_sha256: str
    approval_id: str
    approval_hash_version: str
    project_id: str
    repository: str
    external_agent_id: str
    scope_contract_id: str
    scope_contract_sha256: str
    issued_at: str
    expires_at: str
    key_id: str
    receipt_sha256: str


def canonical_receipt_payload(receipt: dict[str, Any]) -> dict[str, Any]:
    return {field: receipt.get(field) for field in _REQUIRED_RECEIPT_FIELDS}


def canonical_receipt_bytes(receipt: dict[str, Any]) -> bytes:
    payload = canonical_receipt_payload(receipt)
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")


def compute_receipt_sha256(receipt: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_receipt_bytes(receipt)).hexdigest()


def sign_dispatch_receipt(receipt: dict[str, Any], *, key_id: str, secret: str) -> str:
    if not key_id or not secret:
        raise ValueError("key_id and secret are required to sign a dispatch receipt.")
    mac = hmac.new(secret.encode("utf-8"), canonical_receipt_bytes(receipt), hashlib.sha256)
    return mac.hexdigest()


def load_dispatch_keyring(environ: dict[str, str] | None = None) -> dict[str, str]:
    """Load server-managed keyring from AIXION_DISPATCH_RECEIPT_KEYS_JSON (key_id -> secret)."""
    env = os.environ if environ is None else environ
    raw = str(env.get("AIXION_DISPATCH_RECEIPT_KEYS_JSON") or "").strip()
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise DispatchReceiptError("KEYRING_INVALID", "Dispatch receipt keyring JSON is invalid.") from exc
    if not isinstance(parsed, dict):
        raise DispatchReceiptError("KEYRING_INVALID", "Dispatch receipt keyring must be a JSON object.")
    keyring: dict[str, str] = {}
    for k, v in parsed.items():
        if isinstance(k, str) and k.strip() and isinstance(v, str) and len(v) >= 16:
            keyring[k.strip()] = v
    return keyring


def _parse_utc(value: Any, field_name: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise DispatchReceiptError("RECEIPT_MALFORMED", f"Missing or invalid timestamp field: {field_name}.")
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise DispatchReceiptError("RECEIPT_MALFORMED", f"Malformed ISO timestamp field: {field_name}.") from exc
    if dt.tzinfo is None:
        raise DispatchReceiptError("RECEIPT_MALFORMED", f"Timestamp field must be timezone-aware: {field_name}.")
    return dt.astimezone(timezone.utc)


def verify_dispatch_receipt(
    receipt: dict[str, Any],
    *,
    key_id: str,
    signature: str,
    keyring: dict[str, str],
    expected_project_id: str | None = None,
    expected_repository: str | None = None,
    expected_agent_id: str | None = None,
    approval_verifier: Callable[[VerifiedDispatchReceipt], tuple[bool, str]] | None = None,
    now: datetime | None = None,
    max_clock_skew_seconds: int = MAX_CLOCK_SKEW_SECONDS,
) -> VerifiedDispatchReceipt:
    """Verify receipt schema, HMAC signature, freshness, identity match, and authoritative approval."""
    if not isinstance(receipt, dict):
        raise DispatchReceiptError("RECEIPT_MALFORMED", "Dispatch receipt must be a JSON object.")
    if not key_id or not isinstance(key_id, str):
        raise DispatchReceiptError("UNKNOWN_SIGNING_KEY", "Missing dispatch receipt key_id.")
    secret = keyring.get(key_id)
    if not secret:
        raise DispatchReceiptError("UNKNOWN_SIGNING_KEY", f"Unknown or unauthorized signing key_id: {key_id}.")
    if not signature or not isinstance(signature, str):
        raise DispatchReceiptError("INVALID_SIGNATURE", "Missing dispatch receipt signature.")

    for field in _REQUIRED_RECEIPT_FIELDS:
        val = receipt.get(field)
        if not isinstance(val, str) or not val.strip():
            raise DispatchReceiptError("RECEIPT_MALFORMED", f"Missing or empty receipt field: {field}.")

    if receipt["receipt_version"] != RECEIPT_VERSION:
        raise DispatchReceiptError("UNSUPPORTED_RECEIPT_VERSION", "Unsupported dispatch receipt version.")
    if receipt["approval_hash_version"] != REQUIRED_APPROVAL_HASH_VERSION:
        raise DispatchReceiptError(
            "INVALID_APPROVAL_HASH_VERSION",
            f"Governed dispatch receipt requires approval_hash_version='{REQUIRED_APPROVAL_HASH_VERSION}'.",
        )

    for hash_field in ("idempotency_key", "work_order_payload_sha256", "scope_contract_sha256"):
        if not _SHA256_HEX_RE.fullmatch(receipt[hash_field].strip().lower()):
            raise DispatchReceiptError("RECEIPT_MALFORMED", f"Field {hash_field} must be 64-character lowercase hex.")

    expected_sig = sign_dispatch_receipt(receipt, key_id=key_id, secret=secret)
    if not hmac.compare_digest(expected_sig, signature.strip().lower()):
        raise DispatchReceiptError("INVALID_SIGNATURE", "Dispatch receipt HMAC-SHA256 signature verification failed.")

    current_time = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    issued_at = _parse_utc(receipt["issued_at"], "issued_at")
    expires_at = _parse_utc(receipt["expires_at"], "expires_at")
    if (issued_at - current_time).total_seconds() > max_clock_skew_seconds:
        raise DispatchReceiptError("RECEIPT_FUTURE_DATED", "Dispatch receipt issued_at exceeds allowed clock skew.")
    if expires_at <= issued_at:
        raise DispatchReceiptError("RECEIPT_MALFORMED", "Dispatch receipt expires_at must be after issued_at.")
    if current_time >= expires_at:
        raise DispatchReceiptError("RECEIPT_EXPIRED", "Dispatch receipt has expired.")

    if expected_project_id and receipt["project_id"] != expected_project_id:
        raise DispatchReceiptError("PROJECT_MISMATCH", "Dispatch receipt project_id does not match caller context.")
    if expected_repository and receipt["repository"] != expected_repository:
        raise DispatchReceiptError("REPOSITORY_MISMATCH", "Dispatch receipt repository does not match caller context.")
    if expected_agent_id and receipt["external_agent_id"] != expected_agent_id:
        raise DispatchReceiptError("AGENT_MISMATCH", "Dispatch receipt external_agent_id does not match caller context.")

    verified = VerifiedDispatchReceipt(
        receipt_version=receipt["receipt_version"],
        dispatch_id=receipt["dispatch_id"],
        idempotency_key=receipt["idempotency_key"],
        work_order_id=receipt["work_order_id"],
        work_order_payload_sha256=receipt["work_order_payload_sha256"],
        approval_id=receipt["approval_id"],
        approval_hash_version=receipt["approval_hash_version"],
        project_id=receipt["project_id"],
        repository=receipt["repository"],
        external_agent_id=receipt["external_agent_id"],
        scope_contract_id=receipt["scope_contract_id"],
        scope_contract_sha256=receipt["scope_contract_sha256"],
        issued_at=receipt["issued_at"],
        expires_at=receipt["expires_at"],
        key_id=key_id,
        receipt_sha256=compute_receipt_sha256(receipt),
    )

    if approval_verifier is not None:
        ok, reason = approval_verifier(verified)
        if not ok:
            raise DispatchReceiptError("APPROVAL_VERIFICATION_FAILED", reason or "Authoritative approval check failed.")

    return verified
