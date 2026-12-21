# Current Product Baseline (B00 Reconciliation)

**Date:** 2026-12-22  
**Audit Branch:** `audit/poket-b00-reconciliation` (isolated worktree `/Users/madhuram/AixionLab/poket-b00-wt`)  
**Base Commit:** `b281edf47f2d911f190bd925919de672ff6e8634` (`feat/poket-android-hardening-v1`)  
**Governance Authority:** `docs/build-scope.json` — `B00` **accepted** (`docs/evidence/B00/integration-001.json`, PR #208 commit `a28844301a0a5499e974b565e0f7685c0e1d1bf2`), active gate **`B01`** (`allowed_roots: ["backend/", "integrations/"]`).

## 1. Branch Lineage Summary

| Branch | Verified SHA | Role / Status |
|---|---|---|
| `feat/poket-command-center-v2` | `602cadd71963a4c31b7bcf8264bab84161797baf` | Android UI V2 + `PG-12/13/14` + `DevSessionBootstrap` (`Workspace` fix) |
| `feat/poket-multi-agent-agile-v1` | `6fdb402855415fea209280fdf85c52be5fa94a84` | `WO-AGILE-001` 10/10 E2E (Codex + Claude + QA + Poket Approve/Deny) |
| `feat/poket-forged-ui-recovery-v1` | `cc4b9a1eaade0e78c016da529c00d958b7e79fd4` | Restored Forged Dark design (`963017e`) + WCAG AA (`204/204` unit tests) |
| `feat/poket-android-hardening-v1` | `b281edf47f2d911f190bd925919de672ff6e8634` | `DEF-001` (`54/54`), `DEF-002` (Claude full-context `APPROVED`), `FI-01..09` (`9/9`), `SEC-01..07` (`7/7`), `LC-01..05` (`5/5`), **4h soak running separately (not copied here as complete)** |
| `design/poket-command-center-v3` | `3cb220ba29f7fe599597a02e04c4fee319456afd` | Isolated V3 Forged Dark 5-screen prototype (`DESIGN_PREVIEW_ONLY`, unmerged) |

## 2. Authoritative Product Spec Drift Noted

- `docs/CONTROL_CORE.md` line 19 still references *"cream, ink and orange style"*. The founder subsequently explicitly authorized restoring the historical **Forged Dark** obsidian design from `963017e` (`feat/poket-forged-ui-recovery-v1` @ `cc4b9a1`).
- `PROBLEM_STATEMENT.md` emphasizes remote intervention over cellular and denial feedback first; secondary features (orchestration boards, worktrees, analytics) remain gated behind `B06–B08`.

## 3. Running Soak Isolation

The 4-hour elapsed Android 15 emulator/backend soak (`scripts/run_emulator_soak.py` on `feat/poket-android-hardening-v1`) continues undisturbed in `/Users/madhuram/AixionLab/poket-ma-ct`. **Incomplete soak results are NOT treated as a completed certification here.**
