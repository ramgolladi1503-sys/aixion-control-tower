# B01 Independent Review

**Reviewer Status:** **`PENDING_INDEPENDENT_REVIEW`**

> Per governance rules, the implementation agent does **not** self-certify `B01`.

## Items Ready for Independent Reviewer Verification
1. Reproduce Test A/B against isolated repo + SQLite DB using `codex-cli 0.167.0` (`-s workspace-write -a on-request --enable hooks`).
2. Confirm raw proof JSON (`/tmp/poket_b01/b01_live_proof.json`):
   - `approval_562e7c32f8c2` (`APPROVED`, `b01_marker_a.txt` created)
   - `approval_1c7eada8e150` (`DENIED`, `b01_marker_b.txt` absent)
   - `bad_fingerprint_http=409`, `duplicate_decision_http=409`, `test_c_replay_consume_http=409`
   - `approval_2709a789150a` survived `SIGTERM` restart (`1.3s`, `status="BLOCKED"`)
3. Confirm redaction in `TEST_RUN_MANIFEST.json` (`redacted: true`, zero secrets or raw tokens).
4. Record independent reviewer name and sign-off before advancing `docs/build-scope.json` from `B01` to `B02`.
