# Known Gaps & Risks (B00 Reconciliation)

| ID | Severity | Gap / Risk | Mitigation / Gate |
|---|---|---|---|
| `GAP-01` | **HIGH** | No physical Android handset attached (`adb devices -l` empty). | Blocks `B02` USB real-device certification and `B04` cellular push/HTTPS gate. |
| `GAP-02` | **HIGH** | No private HTTPS / VPN endpoint configured for off-LAN mobile traffic. | Blocks `B04` / `B09`. Never expose loopback dev backend directly to the public internet. |
| `GAP-03` | **MEDIUM** | Denial-with-comment (`PG-11`) propagation into provider sessions is still open. | Scheduled for `B05`. |
| `GAP-04` | **MEDIUM** | Desktop companion (`B03`) for laptop-vs-phone racing does not exist yet. | Server-side race protection (`FI-03`: `[200, 409]`) is already proven. |
| `GAP-05` | **MEDIUM** | Interactive `codex` TUI keystroke pause/resume and `agy` CLI live pause/resume are not yet proven end-to-end (direct hook subprocesses & `codex exec` ARE proven). | Track explicitly under `B01`/`B02` sign-off. |
| `GAP-06` | **MEDIUM** | `docs/CONTROL_CORE.md` line 19 references the old cream/olive style while founder-approved branch `cc4b9a1` uses **Forged Dark**. | Update `CONTROL_CORE.md` in a governance PR when promoting V3 or locking visual spec. |
| `GAP-07` | **LOW** | 4-hour endurance soak is currently running on `feat/poket-android-hardening-v1` (not yet complete). | Leave running undisturbed; evaluate final `soak_4h_summary.json` only after full 14,400s elapses. |
| `GAP-08` | **LOW** | `aixion-agent-os/orchestration/control_tower_telemetry.jsonl` has pre-existing dirty runtime state. | Left untouched. |
