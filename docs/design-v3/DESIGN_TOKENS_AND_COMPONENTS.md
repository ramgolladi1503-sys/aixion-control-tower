# Poket V3 — Design Tokens & Component Specifications

Preserves the recovered **Forged Dark** obsidian identity from `963017e` / `cc4b9a1` with **zero visual drift**.

## 1. Color Tokens (WCAG AA Verified)

| Token | Hex | Role | Contrast vs `#111317` |
|---|---|---|---|
| `canvas` | `#050608` | App background | — |
| `surface` | `#111317` | Primary card & nav bar | — |
| `surfaceRaised` | `#16181D` | Hero card top gradient, elevated sheet | — |
| `surfaceSubtle` | `#1F2229` | Code/diff block, inset chip background | — |
| `line` | `#3B3F4A` | Hero & focused borders | — |
| `borderSoft` | `#252932` | Standard panel hairline | — |
| `ink` | `#F5F7FA` | Primary headings & text | `17.5:1` |
| `inkMuted` | `#969DA9` | Secondary labels & metadata | `6.7:1` |
| `inkDisabled` | `#8A92A0` | Disabled/supporting hints *(WCAG AA)* | `5.8:1` |
| `brand` / `onBrand` | `#F5F7FA` / `#050608` | Primary CTA (`Approve request`) & active tab pill | `19.4:1` |
| `positive` (`RiskLow`) | `#84D5B4` | `Synced`, `Verified`, `APPROVED`, `COMPLETED` | `10.9:1` |
| `caution` (`RiskMedium`) | `#E3B258` | `Review required`, `MEDIUM`, `PENDING` | `9.7:1` |
| `high` (`RiskHigh`) | `#E89A68` | `HIGH` risk, `CHANGES_REQUESTED` | `8.5:1` |
| `danger` (`RiskCritical`) | `#E87A7A` | `Reject`, `CRITICAL`, `DENIED`, `FAILED`, `EXPIRED` | `6.8:1` |
| `info` (`RiskBlocked`) | `#C58AF9` | `BLOCKED`, `REVIEW` stage | `7.3:1` |

## 2. Typography & Spacing

- **Headings:** SansSerif SemiBold (`28sp / 34sp` page, `20sp / 26sp` section, `16sp / 24sp` card).
- **Body:** SansSerif Regular (`14sp / 20sp` metadata, `15sp / 22sp` body).
- **Code / Diff / SHA-256:** Monospace (`13sp / 20sp`).
- **Spacing scale:** `4dp` / `8dp` / `12dp` / `16dp` / `20dp` / `24dp`.
- **Corner radii:** `12dp` inner code block, `24dp` `TowerPanel`, `28dp` `TowerHeroPanel`, `999dp` status pills & nav pill.

## 3. Core Reusable Components

1. `TowerHeroPanel` — `#16181D → #111317` vertical gradient, `1dp #3B3F4A` border, `28dp` radius.
2. `TowerPanel` — `#111317` fill, `1dp #252932` border, `24dp` radius.
3. `StatusPill` — `11%` tint fill + `34%` tint border + crisp label text (never color-only).
4. `AgileStageRail` — Compact 8-dot horizontal lifecycle stepper (`CREATED` → `COMPLETED`) with exact current stage label + blocked/failed tint.
5. `AgentPulseCard` — Agent icon/initial, provider (`CODEX` / `CLAUDE` / `ANTIGRAVITY`), auth/capability pill, active work-order link.
6. `GovernanceCheckRow` — 5-tier verification row (`Scope`, `Fingerprint`, `Auth`, `Review`, `QA`) with `VERIFIED` / `PENDING` / `DENIED` pill.
7. `DiffCodeBlock` — Monospace `#1F2229` rounded card with `+` (`#84D5B4`) / `-` (`#E87A7A`) tinted lines.
8. `DecisionGateSheet` — Pinned bottom gate with expiry countdown, mandatory acknowledgement checkbox, `Reject` outline button, `Approve request` primary pill, and explicit `409 Stale` / `Expired` lockout banner.
