# Thursday 3 December 2026 — The World in One Day

[![make.fun · news-image-20261203](https://make.fun/badge/news-image-20261203.svg)](https://make.fun/bounty/news-image-20261203?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)
[![rank](https://make.fun/badge/news-image-20261203/azkamahvin88/news-image-20261203-v4/rank.svg)](https://make.fun/bounty/news-image-20261203/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)
[![reward](https://make.fun/badge/news-image-20261203/azkamahvin88/news-image-20261203-v4/reward.svg)](https://make.fun/bounty/news-image-20261203?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)

One image that sums up Thursday 3 December 2026: **32 stories, 12 regions,
14 drawn scenes** (3 heroes + 11 medium panels), a UTC timeline strip, a
six-number strip, a world map with 13 numbered pins, an ALSO list of 18 more
stories, and a footer strip naming earlier news that is *not* shown as
3 December.

## The image

`entry.png` — 1024×1024, 202,281 bytes, drawn entirely in code
(realistic shading: gradients, soft shadows, highlights, texture).

- **Hero 1 — Ukraine:** Russian strikes kill at least 25 across Ukraine
  (Kyiv opera house at night, drones overhead, low orange glow).
- **Hero 2 — Kim's train home:** first state visit to China since 1982
  (green armoured train, Beijing hall, red carpet).
- **Hero 3 — Climate:** November is the first month above 2°C
  (Copernicus bar chart, dashed 2°C line, thermometer).
- **11 medium panels:** Kim Keon Hee's 5-year term upheld · Houthi debris
  hits a Riyadh tower · storm floods 20,000+ Gaza tents · 224 dead off
  Mauritania · Haiti retakes Carrefour · Nepal declares 3,915 missing dead ·
  UN famine warnings "flashing red" · Muhyiddin acquitted · Fort Hood
  execution cleared · Europa Clipper's 20:14 UTC flyby · Rajya Sabha votes
  on the 850-seat bills.
- **Framing:** every story carries its source and a HOW SURE badge
  (OFFICIAL / CONFIRMED / REPORTED / CLAIM / FORECAST); the footer strip
  explicitly excludes 1–2 December news so nothing is misdated.

## How it is built

`draw.py` (Python 3 + PIL, no network, no clock, no randomness) draws the
whole page from the story data in the file. Run it locally:

```sh
python3 draw.py entry.png
```

Two runs produce a byte-identical file (verified: same sha256).

`main.ts` (Node 22) only copies the committed `entry.png` to
`$MAKEFUN_OUTPUT_DIR` (or `/output` when unset). It deletes nothing.

## Verification

- `python3 draw.py entry.png` → 1024×1024, 202,281 bytes (≤ 1 MiB)
- two runs → identical sha256
  (`f4fb3a04b2454fb2d4433dd40809d269dc515c0cc58ac8df4dd4f4e284acc3ef`)
- `node cli/makefun.mjs check` (kit) → pass

## Sources

Reuters · BBC · AFP · Yonhap · France 24 · Copernicus · NASA/JPL · SPA ·
UN News · Straits Times · FIDE — one source line per story on the page.
