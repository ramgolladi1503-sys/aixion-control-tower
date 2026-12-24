# Poket P0-M1 v1.55 — Internal Disk Inventory (Append-Only Addendum)

- **Date (UTC):** `2026-12-24` (local IST `2026-12-25 01:38`)
- **Baseline commit:** `5db840c66362029ba6af9a8449f72e313f1b9b62`
- **Branch:** `feat/poket-p0-m1-remote-control-tower`
- **Disk before / after:** `8.6Gi` available / `228Gi` total (`96%` used on `/System/Volumes/Data`, `18,117,840` 512-blocks free, `2%` inodes used). **Zero files deleted.**
- **APFS local snapshots (`/`):** None.
- **Staging & production isolation:** `BACKEND_PID=98817`, `CLOUDFLARED_PID=58689`, `LOCAL_HEALTH=200`, `PUBLIC_HEALTH=200`, `LOCAL_UNAUTH_APPROVALS=401`, `PUBLIC_UNAUTH_APPROVALS=401`, `~/.cloudflared/config.yml` SHA-256 `da03e5391ef1ab4b324fff7009dafef3a073daf3ff1855af2aa54c4a10b4b621`, `PORT_8000_FREE`.
- **Gradle & repo reachability:**
  - `/Users/madhuram/.gradle/caches`: **`0B`** (empty, mtime `Dec 25 01:12`).
  - Active wrapper: `~/.gradle/wrapper/dists/gradle-8.10.2-bin` (`145M`) — matches `gradle-wrapper.properties`.
  - Endpoints reachable: `repo.maven.apache.org` (`HTTP 200`), `plugins.gradle.org` (`HTTP 200`), `dl.google.com/dl/android/maven2/` (`HTTP 404` on root index, TLS reachable).

## Phase A Cleanup Candidate Table (NO Deletions Performed — Awaiting Operator Approval)

| Exact Absolute Path | Size | Last Modified | Recoverable? | In Use? | Recommended Action |
|---|---|---|---|---|---|
| `/Users/madhuram/AixionLab/poket-v4-wt` | `124M` | `2026-12-23` | Yes (git, `71c2015`, `dirty=0`) | No | Optional remove (`git worktree remove`) after verifying pushed |
| `/Users/madhuram/AixionLab/poket-ui-v2-wt` | `124M` | `2026-12-21` | Yes (git, `da18a258`, `dirty=0`) | No | Optional remove (`git worktree remove`) after verifying pushed |
| `/Users/madhuram/AixionLab/poket-cm-ui-wt` | `124M` | `2026-12-23` | Yes (git, `f4dda59`, `dirty=0`) | No | Optional remove (`git worktree remove`) after verifying pushed |
| `/Users/madhuram/AixionLab/poket-a3-stage2-wt` | `171M` | `2026-12-24` | Yes (git, `e545013`, `dirty=0`) | No | Optional remove (`git worktree remove`) — identical HEAD to `poket-delivery-wt` |
| `/Users/madhuram/Library/Caches/GeoServices` | `71M` | active OS | Yes (OS cache) | Low | Optional clear |
| `/Users/madhuram/Library/Caches/node-gyp` | `64M` | dev cache | Yes (re-download) | No | Optional clear |
| `/Users/madhuram/Library/Caches/Codex` | `46M` | app cache | Yes (app cache) | Low | Optional clear when Codex closed |
| `/Users/madhuram/Library/Caches/Google` | `347M` | browser | Yes (browser cache) | Unknown | Only clear with Chrome closed |
| `/Users/madhuram/Library/Caches/com.google.antigravity` | `461M` | active app | Yes | **YES** | **KEEP** (in use by running Antigravity) |
| `/Users/madhuram/AixionLab/poket-p0-m1-wt/mobile/android/app/build` | `116M` | `2026-12-24` | Yes (rebuild) | Active | **KEEP** (avoids rebuild churn) |
| `/Users/madhuram/.gradle/wrapper/dists/gradle-8.10.2-bin` | `145M` | active | Yes (download) | **YES** | **KEEP** (active wrapper) |
| `/tmp/poket_v152_bridge_dist` | `21M` | `2026-12-24` | Yes (rebuild script) | Evidence | **KEEP** (v1.52/v1.54 verified `.pkg`) |
| `/Users/madhuram/AixionLab/poket-b04-integ-wt` | `129M` | `2026-12-23` | Protected | Protected | **KEEP** (`integ/b04-v4-remote`) |
| `/Users/madhuram/AixionLab/poket-delivery-wt` | `194M` | `2026-12-24` | Protected | Protected | **KEEP** (`feat/poket-delivery-slice-v1`) |

## Free-Space Budget Assessment
- Repopulating `~/.gradle/caches` for `:app:testDebugUnitTest` requires roughly **`1.5–2.0 GiB`**.
- Current free space (**`8.6 GiB`**) is enough for **one bounded dependency restore**, leaving ~`6.6–7.1 GiB` free — or ~`7.1–7.6 GiB` free if the `~543 MiB` clean superseded worktrees are removed first.
- Note: macOS APFS `du` vs `df` can differ due to purgeable space, though `tmutil listlocalsnapshots /` returned zero snapshots.

## Operator Decision Required (STOP at Phase A)
- **Option 1 (No deletion):** Leave disk untouched and authorize a single bounded `:app:testDebugUnitTest` restore directly into `~/.gradle/caches` using current `8.6 GiB` free space (stop if free space drops below `5.0 GiB`).
- **Option 2 (Exact-path cleanup first):** Approve removing the 4 clean superseded worktrees (`poket-v4-wt`, `poket-ui-v2-wt`, `poket-cm-ui-wt`, `poket-a3-stage2-wt` — **`~543 MiB`**) before running the bounded Gradle restore.
