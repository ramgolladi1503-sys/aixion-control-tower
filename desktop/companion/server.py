#!/usr/bin/env python3
"""Loopback-only local desktop companion UI for Aixion Control Tower (B03).

Proxies authenticated reviewer calls straight to the single backend authority.
Never exposes the bearer token to browser JavaScript and never stores decisions.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

_ROOT = str(Path(__file__).resolve().parents[2])
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from desktop.companion.client import CompanionError, DesktopCompanionClient  # noqa: E402

_APPROVAL_ID_RE = re.compile(r"^approval_[a-f0-9]{12}$")

_HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>Poket Desktop Companion</title>
<style>
  :root {
    --bg: #050608;
    --surface: #111317;
    --card: #16181D;
    --border: #3B3F4A;
    --ink: #F5F7FA;
    --muted: #8A92A0;
    --ok: #34D399;
    --deny: #F87171;
    --accent: #F97316;
  }
  * { box-sizing: border-box; }
  body { margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; background: var(--bg); color: var(--ink); }
  header { display: flex; justify-content: space-between; align-items: center; padding: 14px 20px; background: var(--surface); border-bottom: 1px solid var(--border); }
  h1 { margin: 0; font-size: 16px; letter-spacing: 0.02em; }
  .sub { color: var(--muted); font-size: 12px; }
  main { max-width: 1080px; margin: 0 auto; padding: 18px; display: grid; gap: 14px; }
  .banner { padding: 10px 14px; border-radius: 8px; border: 1px solid var(--border); background: var(--surface); font-size: 13px; display: none; }
  .banner.show { display: block; }
  .banner.err { border-color: var(--deny); color: #FECACA; }
  .banner.ok { border-color: var(--ok); color: #A7F3D0; }
  .card { background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 16px; display: grid; gap: 10px; }
  .row { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 8px; }
  .meta { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 6px 14px; font-size: 12px; color: var(--muted); }
  .meta b { color: var(--ink); font-weight: 600; }
  .badge { font-size: 11px; font-weight: 700; padding: 3px 8px; border-radius: 999px; border: 1px solid var(--border); }
  .PENDING_REVIEW, .REQUESTED { color: var(--accent); border-color: var(--accent); }
  .APPROVED { color: var(--ok); border-color: var(--ok); }
  .DENIED, .EXPIRED, .BLOCKED, .CANCELLED { color: var(--deny); border-color: var(--deny); }
  pre { margin: 0; padding: 10px; background: var(--bg); border: 1px solid var(--border); border-radius: 6px; font-size: 12px; overflow-x: auto; white-space: pre-wrap; word-break: break-word; }
  .actions { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; margin-top: 4px; }
  label.confirm { display: flex; align-items: center; gap: 6px; font-size: 12px; color: var(--muted); cursor: pointer; }
  button { background: var(--surface); color: var(--ink); border: 1px solid var(--border); border-radius: 7px; padding: 8px 14px; font-size: 13px; font-weight: 600; cursor: pointer; }
  button:hover:not(:disabled) { border-color: var(--ink); }
  button:disabled { opacity: 0.45; cursor: not-allowed; }
  button.approve { border-color: var(--ok); color: var(--ok); }
  button.deny { border-color: var(--deny); color: var(--deny); }
</style>
</head>
<body>
<header>
  <div>
    <h1>Poket Desktop Companion</h1>
    <div class="sub">Single Decision Authority: Control Tower Backend (read-through, no local store)</div>
  </div>
  <button id="refreshBtn" onclick="loadApprovals()">Refresh</button>
</header>
<main>
  <div id="banner" class="banner"></div>
  <div id="list"></div>
</main>
<script>
const confirmed = new Set();
function showBanner(msg, isErr) {
  const b = document.getElementById('banner');
  b.textContent = msg;
  b.className = 'banner show ' + (isErr ? 'err' : 'ok');
}
function esc(s) {
  return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}
async function loadApprovals() {
  try {
    const r = await fetch('/api/approvals');
    const data = await r.json();
    if (!r.ok) { showBanner(data.detail || ('HTTP ' + r.status), true); return; }
    render(data);
  } catch (e) {
    showBanner('Backend unreachable: ' + e.message, true);
  }
}
async function decide(id, decision, fingerprint) {
  const isConfirmed = confirmed.has(id + ':' + fingerprint);
  if (decision === 'approve' && !isConfirmed) {
    showBanner('Explicit review confirmation is required before approving.', true);
    return;
  }
  try {
    const r = await fetch('/api/approvals/' + encodeURIComponent(id) + '/decision', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ decision, review_fingerprint: fingerprint, confirmed_review: isConfirmed })
    });
    const data = await r.json();
    if (!r.ok) {
      showBanner('Decision rejected (' + r.status + '): ' + (data.detail || 'conflict') + ' — refreshed to authoritative state.', true);
      await loadApprovals();
      return;
    }
    confirmed.delete(id + ':' + fingerprint);
    showBanner(id + ' → ' + data.status + ' (authoritative server state)', false);
    await loadApprovals();
  } catch (e) {
    showBanner('Network error (refreshing to verify server state): ' + e.message, true);
    await loadApprovals();
  }
}
function toggleConfirm(id, fingerprint, checked) {
  const key = id + ':' + fingerprint;
  if (checked) confirmed.add(key); else confirmed.delete(key);
  const btn = document.getElementById('approve-' + id);
  if (btn) btn.disabled = !checked;
}
function render(items) {
  const list = document.getElementById('list');
  if (!items.length) { list.innerHTML = '<div class="card"><div class="sub">No approvals on backend.</div></div>'; return; }
  list.innerHTML = items.map(a => {
    const pending = a.status === 'PENDING_REVIEW' || a.status === 'REQUESTED';
    const args = (a.files || []).map(f => `[${f.path} | ${f.change_type}]\n${f.diff || ''}`).join('\n\n');
    const isChecked = confirmed.has(a.id + ':' + (a.review_fingerprint || ''));
    return `<div class="card">
      <div class="row">
        <strong>${esc(a.title || a.id)}</strong>
        <span class="badge ${esc(a.status)}">${esc(a.status)}</span>
      </div>
      <div class="meta">
        <div>ID: <b>${esc(a.id)}</b></div>
        <div>Provider: <b>${esc(a.source_provider)}</b></div>
        <div>Project: <b>${esc(a.project_id)}</b></div>
        <div>Session: <b>${esc(a.source_session_id || '—')}</b></div>
        <div>Expires: <b>${esc(a.expires_at || '—')}</b></div>
        <div>Fingerprint: <b>${esc((a.review_fingerprint || '').slice(0, 32))}</b></div>
      </div>
      <pre>${esc(args || '(no tool arguments)')}</pre>
      ${pending ? `<div class="actions">
        <label class="confirm"><input type="checkbox" ${isChecked ? 'checked' : ''} onchange="toggleConfirm('${esc(a.id)}', '${esc(a.review_fingerprint || '')}', this.checked)" /> I reviewed the exact tool arguments and fingerprint</label>
        <button id="approve-${esc(a.id)}" class="approve" ${isChecked ? '' : 'disabled'} onclick="decide('${esc(a.id)}','approve','${esc(a.review_fingerprint || '')}')">Approve</button>
        <button class="deny" onclick="decide('${esc(a.id)}','deny','${esc(a.review_fingerprint || '')}')">Deny</button>
      </div>` : `<div class="sub">Decided — read-only authoritative snapshot.</div>`}
    </div>`;
  }).join('');
}
loadApprovals();
</script>
</body>
</html>
"""


def make_handler(client: DesktopCompanionClient) -> type[BaseHTTPRequestHandler]:
    class CompanionHandler(BaseHTTPRequestHandler):
        def _send_json(self, status: int, payload: Any) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:  # noqa: N802
            if self.path == "/":
                body = _HTML.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if self.path == "/api/approvals":
                try:
                    self._send_json(200, client.list_approvals())
                except CompanionError as exc:
                    self._send_json(exc.status, {"detail": exc.detail})
                return
            if self.path.startswith("/api/approvals/"):
                aid = self.path.removeprefix("/api/approvals/")
                if not _APPROVAL_ID_RE.fullmatch(aid):
                    self._send_json(400, {"detail": "Invalid approval ID"})
                    return
                try:
                    self._send_json(200, client.get_approval(aid))
                except CompanionError as exc:
                    self._send_json(exc.status, {"detail": exc.detail})
                return
            self._send_json(404, {"detail": "Not found"})

        def do_POST(self) -> None:  # noqa: N802
            if not (self.path.startswith("/api/approvals/") and self.path.endswith("/decision")):
                self._send_json(404, {"detail": "Not found"})
                return
            aid = self.path.removeprefix("/api/approvals/").removesuffix("/decision")
            if not _APPROVAL_ID_RE.fullmatch(aid):
                self._send_json(400, {"detail": "Invalid approval ID"})
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > 16384:
                    raise ValueError("Invalid request body length")
                payload = json.loads(self.rfile.read(length).decode("utf-8"))
                if not isinstance(payload, dict):
                    raise ValueError("Request body must be a JSON object")
                result = client.decide_approval(
                    aid,
                    decision=str(payload.get("decision", "")),
                    review_fingerprint=str(payload.get("review_fingerprint", "")),
                    reason=str(payload.get("reason", "")),
                    confirmed_review=payload.get("confirmed_review") is True,
                )
                self._send_json(200, result)
            except ValueError as exc:
                self._send_json(400, {"detail": str(exc)})
            except CompanionError as exc:
                self._send_json(exc.status, {"detail": exc.detail})

        def log_message(self, *_args: object) -> None:
            return None

    return CompanionHandler


def create_server(client: DesktopCompanionClient, *, port: int = 8787) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("127.0.0.1", port), make_handler(client))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Poket B03 Desktop Companion (loopback-only)")
    parser.add_argument("--api-base-url", default=os.environ.get("AIXION_API_BASE_URL", "http://127.0.0.1:8000"))
    parser.add_argument("--port", type=int, default=8787)
    parser.add_argument("--token-file", default=os.environ.get("AIXION_REVIEWER_TOKEN_FILE", ""))
    args = parser.parse_args(argv)
    token = os.environ.get("AIXION_REVIEWER_TOKEN", "").strip()
    if args.token_file:
        token = Path(args.token_file).read_text(encoding="utf-8").strip()
    client = DesktopCompanionClient(args.api_base_url, token)
    server = create_server(client, port=args.port)
    print(f"Poket Desktop Companion listening on http://127.0.0.1:{server.server_port} -> {client.api_base_url}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        return 0
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
