# CHANGELOG

## 2026-12-08 — app 1.2 · tile 1.2
- app: trilingual UI — English by default at first start, RU/中文 switch chip in the header (persist)
- shop 2.0: dark brand paper, Days One typography, progress ring with remaining count; orange inversion removed (readability)
- list completion: finish chip in the footer + CTA in shop mode + confirmation popup → archive to history
- photo import: vision backend configurable via config.json (any multimodal model — what you configure is what runs); dedup now ignores case/ё/punctuation
- repo: trilingual README, architecture canvas (ru/en/zh), CYCLONE ODDFRAME badges + squiggle divider, GSD planning

## 2026-12-07 — app 1.0 · tile 1.1 (first public build)
- owl app: list with categories, quantities, notes, "if available" flag; edit popup; history (cap 30) with restore; share as ☑/☐ text
- photo import: gallery / share-sheet / manual path → vision → tesseract fallback → editable draft with take-checks and merge dedup
- tile 2x2: brand paper, live counter, next items preview, tap opens the app (dual-mode: standalone demo list without the backend)
- store: oddlist-todo slot published, PR #844 merged
