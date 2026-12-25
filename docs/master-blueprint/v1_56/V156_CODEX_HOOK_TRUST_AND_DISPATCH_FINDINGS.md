# Poket v1.56 — Codex Hook Trust & Dispatch Findings

- **Date:** 2026-12-25
- **Baseline Commit:** `ce86208b9e7ab5d1695a538970bd39828f450bc5`
- **Mode:** Strictly read-only inspection + official `openai/codex` documentation/issue evidence. Zero config edits, zero socket connections, zero live approvals.

## 1. Installed Versions (Read-Only)

- **GUI App:** `/Applications/ChatGPT.app` (`com.openai.codex`, version **`26.1218.51550`**, build **`48034`**)
- **Bundled Codex Runtime:** `/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex` → **`codex-cli 0.180.0-alpha.5.1`**
- **Global `~/.codex/hooks.json` Schema Keys (no command values inspected):** `hooks.SessionStart` (`1` matcher). No global `PermissionRequest` or `PreToolUse` entry.

## 2. Key Root-Cause Discovery: **Per-Hook Trust Is Separate From Project Trust**

- **Concrete evidence from `openai/codex` repository issues & docs:**
  1. Marking a workspace `trust_level = "trusted"` in `~/.codex/config.toml` does **NOT** automatically trust individual hook definitions inside `.codex/hooks.json`.
  2. Codex validates `.codex/hooks.json` declarations via a separate **hook trust** review state (exposed in CLI `/hooks` and `hooks/list` in `codex app-server`).
  3. **Known Desktop UX bug (`openai/codex`):** When a project containing a local `.codex/hooks.json` is opened in Codex Desktop, the desktop app often fails to surface a hook trust review prompt and **silently skips untrusted hooks** — including `SessionStart`, `UserPromptSubmit`, `PreToolUse`, and `PermissionRequest`.
  4. Earlier Codex versions also hashed only `.codex/hooks.json` declarations rather than target script contents, and had path-normalization sensitivity between `hooks/list` callers.

## 3. Ranked Competing Explanations for Prior Negative Result (`e8cafb2`)

| Rank | Explanation | Evidence Strength | Why |
|---|---|---|---|
| **1** | **Silent skip due to unapproved per-hook trust** | **High** | Matches documented `openai/codex` Desktop behavior word-for-word: project was `trust_level = "trusted"`, `[features] hooks = true`, fresh thread, live `Needs approval` dialog appeared, yet zero of 4 hooks fired (`codex_probe.jsonl` absent). |
| **2** | **Bundled Desktop GUI routes approvals over private `stdio://` child (`PID 19970`) bypassing project hooks** | **Medium** | `ChatGPT.app` spawns its own `codex app-server --listen stdio://` (`PID 19970`) alongside the managed daemon (`PID 8708`); unverified whether `0.180.0-alpha.5.1` dispatches `PermissionRequest` hooks when `stdio://` owns the turn. |
| **3** | **Supported event/schema mismatch** | **Low** | Repo's `integrations/codex/hooks.example.json` uses the exact same `hooks.PermissionRequest` schema and worked on `codex-cli 0.180.0` in A1/A3. |
| **4** | **Path/config precedence issue** | **Low** | `.git` root existed (`poket_test · master` displayed in UI) and `~/.codex/config.toml` had `[features] hooks = true`. |

## 4. Falsifiable, Minimal Follow-Up Hypothesis (Not Executed Here)

- **Hypothesis:** Approving/trusting the exact `.codex/hooks.json` hook definition via `codex` CLI `/hooks` review (in a disposable workspace) causes **`ChatGPT.app 26.1218.51550`** to invoke `SessionStart` / `PreToolUse` / `PermissionRequest` natively in a fresh GUI thread.
- **No live test or trust mutation was performed in this mission.**
