# Stage 9 Report — Accessibility Testing (WCAG 2.2 AA)

**Product:** Tonoplast Cockpit SPA (`v0.3.7`, rebuilt `src/tonoplast/web_dist/`)  
**Audit Date:** 2026-12-20  
**Target Standard:** WCAG 2.2 Level AA  
**Stage Status:** **PASS**  

---

## 1. Stage Objective

Evaluate keyboard navigation, focus visibility (`:focus-visible`), screen-reader semantics, color contrast, error identification, form labeling, modal focus trapping/restoration, zoom/scaling reflow, responsive layout, and data-table accessibility across the Tonoplast Cockpit SPA (`frontend/`).

## 2. Methodology & Tools Executed

1. **Automated Theme Color Contrast Math:** Computed WCAG relative luminance contrast ratios across all CSS palette pairs defined in `frontend/src/index.css`.
2. **Static JSX/CSS Semantic Audit:** Scanned all TSX views/components for missing `<th scope="col">`, unlabelled controls, `focus:outline-none`, clickable `<div>`/`<tr>` elements lacking keyboard handlers, missing `aria-modal`/`role="dialog"`, and overflow clipping.
3. **Live Browser Verification (`browser` subagent `53fe735f-e588-4906-be10-2bf850f8b1ed` on `http://127.0.0.1:8019` & `http://127.0.0.1:8020`):**
   - Inspected DOM accessibility across `Queue`, `3-Way AP`, `BOM/ATP`, and `SQL/Audit` views.
   - Tested keyboard `Tab` focus movement, `:focus-visible` indicator rendering, `Enter` activation on Dispatch Queue rows and BOM Assembly Line group rows, `Ctrl+K` / `Escape` modal open/close focus restoration, `ConfirmModal` focus trap + `Escape`, and `768×900` narrow/zoomed layout reflow.
   - *Tooling Disclosure:* Standalone `@axe-core` npm CLI/runner is not installed in offline `frontend/node_modules`; automated checks therefore combined live Playwright Chromium DOM/ARIA/focus checks with static source & luminance analysis.

---

## 3. WCAG 2.2 AA Audit Results (Before vs. After Fixes)

| Accessibility Check | Pre-Fix Finding | Post-Fix Verification (`http://127.0.0.1:8020`) | Status |
| :--- | :--- | :--- | :---: |
| **Keyboard Navigation (`2.1.1`)** | Clickable `<tr>` rows in Queue & 3-Way AP, BOM group `<tr>` toggles, and Explorer View `<div>` items lacked `tabIndex` / `Enter`+`Space` handlers; Explorer play button stayed `opacity-0` on keyboard focus (`BUG-035`) | `13/13` Queue rows (`tr[tabindex="0"]`), `4/4` BOM group rows (`aria-expanded`), AP rows, and Explorer views activate cleanly via `Enter`/`Space`; group focus reveals quick-run SQL button | **PASS** |
| **Focus Visibility (`2.4.7`, `2.4.13`)** | No global `:focus-visible` ring; `CommandPalette`, search fields, and Detail inputs used `focus:outline-none` (`BUG-034`) | Global `2px solid #245D43` (`#6EE7B7` on dark canopy header/rail/footer) `:focus-visible` rule applied; verified live on header buttons & `Resolved Part Num` input (`input:focus-visible` matched) | **PASS** |
| **Screen-Reader Labels & Landmarks (`1.1.1`, `4.1.2`)** | Icon buttons (`Copy`, `Previous`, `Next`, `Close`, `Create Workspace`, `Refresh`), search inputs (`Queue`, `3-Way AP`, `BOM/ATP`, `Explorer`), and SQL preset `<select>` lacked `aria-label` (`BUG-036`) | Live DOM audit on `:8020`: **0** unnamed buttons (`0/54` Queue, `0/52` AP, `0/48` BOM/ATP, `0/48` SQL/Audit), **0** unlabeled controls (`0/7`, `0/2`, `0/4`, `0/3`), **0** missing `alt` (`0/1`), `aria-current="page"` on active rail nav, `header`/`nav`/`main`/`footer`/`aside` landmarks | **PASS** |
| **Color Contrast (`1.4.3`, `1.4.11`)** | Palette check verified `ink`/`moss`/`forest`/`warning`/`danger` pass >= `4.5:1` (`4.58:1`–`16.46:1`); `--color-sage` on white (`3.74:1`) unused as foreground text, but `ActivityRail` `text-white/65` & `StatusBar` `text-white/55` / `moss/80` needed strengthening | Strengthened `ActivityRail` (`text-white/85`), `StatusBar` (`text-white/75`), and `ExplorerPane` (`text-moss`); remaining text pairs verified >= `4.58:1` | **PASS** |
| **Error Identification (`3.3.1`, `4.1.3`)** | Top error banner in `App.tsx` and SQL error box in `AuditSqlTab.tsx` lacked `role="alert"` (`BUG-036`) | Added `role="alert"` on global error banner, SQL error notice, and Triage override errors (`role={kind==='err'?'alert':'status'}`) | **PASS** |
| **Modal Focus Management (`2.4.3`)** | `CommandPalette` lacked `role="dialog"` / `aria-modal="true"`; both `CommandPalette` & `ConfirmModal` lacked `Tab` focus trapping and close-time focus restoration (`BUG-036`) | Verified `[role="dialog"][aria-modal="true"]` on both dialogs; `ConfirmModal` focuses `Cancel`; both trap `Tab`/`Shift+Tab`, close on `Escape`, and restore focus to caller (`Search / SQL...`) | **PASS** |
| **Zoom & Responsive Reflow (`1.4.10`)** | `TriageTab` and `ApReconciliationTab` locked the right inspector `<aside>` side-by-side (`w-[310px]`) at all widths, crushing table columns under 200% zoom or narrow screens (`BUG-037`) | Switched both to `flex-col lg:flex-row` + `w-full lg:w-[310px] max-h-[48%]`; verified live at `768×900` (`final_step_19.png` stacks Detail drawer cleanly below grid) | **PASS** |
| **Data Table Accessibility (`1.3.1`)** | Tables lacked `scope="col"` on header `<th>` elements and `aria-selected` on active rows (`BUG-035`) | Main tables & detail sub-tables verified (`9/9`, `3/3` Dispatch; `8/8`, `4/4` AP; `7/7` BOM headers; `6/6` Audit headers) + `aria-selected` on active rows | **PASS** |

---

## 4. Accessibility Defects Confirmed & Remediated (`BUG-034` – `BUG-037`)

1. **`BUG-034` (P1) — Missing global `:focus-visible` indicator and `focus:outline-none` focus suppression across interactive controls:**
   - *Fix ([index.css](../frontend/src/index.css), [CommandPalette.tsx](../frontend/src/components/CommandPalette.tsx), [ExplorerPane.tsx](../frontend/src/components/ExplorerPane.tsx), [TopCommandBar.tsx](../frontend/src/components/TopCommandBar.tsx), [TriageTab.tsx](../frontend/src/tabs/TriageTab.tsx), [ApReconciliationTab.tsx](../frontend/src/tabs/ApReconciliationTab.tsx), [AuditSqlTab.tsx](../frontend/src/tabs/AuditSqlTab.tsx)):* Added high-contrast `:focus-visible` rules (`#245D43` light / `#6EE7B7` dark) and removed `focus:outline-none` suppressors.
2. **`BUG-035` (P1) — Clickable data-table rows, BOM group headers, and Explorer items inoperable via keyboard and missing `scope="col"` / `aria-selected`:**
   - *Fix ([TriageTab.tsx](../frontend/src/tabs/TriageTab.tsx), [ApReconciliationTab.tsx](../frontend/src/tabs/ApReconciliationTab.tsx), [InventoryBomTab.tsx](../frontend/src/tabs/InventoryBomTab.tsx), [AuditSqlTab.tsx](../frontend/src/tabs/AuditSqlTab.tsx), [ExplorerPane.tsx](../frontend/src/components/ExplorerPane.tsx)):* Added `tabIndex={0}`, `Enter`/`Space` handlers, `aria-selected`/`aria-expanded`, `scope="col"` on headers, and keyboard focus reveal on nested SQL play buttons.
3. **`BUG-036` (P1) — Modal dialog focus trap/restoration gaps, unlabeled icon/search/select controls, and missing `role="alert"` banners:**
   - *Fix ([ConfirmModal.tsx](../frontend/src/components/ConfirmModal.tsx), [CommandPalette.tsx](../frontend/src/components/CommandPalette.tsx), [ActivityRail.tsx](../frontend/src/components/ActivityRail.tsx), [TopCommandBar.tsx](../frontend/src/components/TopCommandBar.tsx), [App.tsx](../frontend/src/App.tsx), [StatusBar.tsx](../frontend/src/components/StatusBar.tsx)):* Added `role="dialog"`, `aria-modal="true"`, `Tab` trap, close focus restoration, `aria-label` across all icon buttons/inputs/selects, `aria-current="page"`, `role="alert"`, and boosted muted white text contrast.
4. **`BUG-037` (P2) — Master-detail inspector drawer stays side-by-side at narrow viewports / 200% zoom causing table cramping:**
   - *Fix ([TriageTab.tsx](../frontend/src/tabs/TriageTab.tsx), [ApReconciliationTab.tsx](../frontend/src/tabs/ApReconciliationTab.tsx)):* Converted horizontal-only drawers to responsive `flex-col lg:flex-row` stacked drawers below `1024px`.

---

## 5. Verification Results & Remaining Observations

- **Live Browser WCAG Walkthrough (`53fe735f-e588-4906-be10-2bf850f8b1ed`):** Verified `http://127.0.0.1:8019` and `http://127.0.0.1:8020` (`0` console errors, `0` failed requests, `0` unnamed buttons/links, `0` unlabeled controls).
- **Frontend Compile & Production Bundle:** `npx.cmd tsc --noEmit && npm.cmd run build` -> exit `0` (`vite v6.4.6`, `3.27s`, rebuilt `src/tonoplast/web_dist/`).
- **Full Pytest Suite:** `.\.venv\Scripts\python.exe -m pytest -v` (`task-1330`) -> **`124 passed, 0 failed`** (`133.71s`, 1 httpx deprecation warning).
- **Documentation Check:** `.\.venv\Scripts\python.exe -m mkdocs build --strict` -> exit `0` (`0.80s`).
- **Remaining Limitations:** Screen-reader audio verification (NVDA/JAWS/VoiceOver) and standalone `@axe-core` npm execution were not run in this environment; note that desktop workbench shell still keeps fixed viewport `h-screen w-screen` with internal `overflow-auto` scrollable grids.
- **Stage Exit Decision:** **PASS** — Core WCAG 2.2 AA navigation, focus visibility, semantics, contrast, error alerts, modal focus management, table headers, and narrow/zoom reflow all implemented and verified live. Awaiting user approval to begin **Stage 10 — Product and Business Validation**.
