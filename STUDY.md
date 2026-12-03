# STUDY — news-image-20261203 v4

Full study: `~/workspace/makefun/news-image-20261203-v4-study.md`
(22 KB, written 3 Dec 2026 ~17:45 WIB).

## What was learned

- **The top 1–3 changed completely between 12:00 and 17:30 WIB.**
  New #1 ikancesi (990.626), #2 qpmboly (990.619), #3 uzumaki-ujang
  (990.340) — all accepted 06:40–08:05 UTC, all 31–32 stories, 12 regions.
  The old leaders (teguezz, giotio, cheneyc9) fell to #5–#7.
- **The winning formula (confirmed across all three new leaders):**
  31–32 stories, 12 regions, 3 heroes + 11 medium, hero scenes built as
  full scenes (not icons), a small red chip on EVERY panel, WHY IT MATTERS
  on the heroes, a number strip, a map + ALSO list, and a framing strip
  that names what is *not* the day's news.
- **Why v3 lost:** v3 was 30 stories / 11 regions / 8 scenes, no chips on
  the medium panels, no number strip, and a DATE CHECK box that ate scene
  space. It fell #168 → #413 in 4.5 hours while ~4,000 new entries
  arrived. Its judge score (978.702) sits 11,924 points below #1, and its
  confidence interval (970.618–986.786) does not overlap #1's
  (988.172–993.079).

## Candidates considered

1. **v3 with a fresh news window only** — rejected: same 30/11/8 skeleton
   that lost; a new window alone does not close an 11,924-point gap.
2. **Minimalist 24-story page** — rejected: the 26 Nov study and the new
   top 3 both show 31–32 stories win; 24 would look thin next to them.
3. **v4 as built (chosen):** 32 stories, 12 regions, 14 scenes, chips on
   all panels, WHY on all 3 heroes, 6-number strip, map + ALSO 18, and a
   footer strip instead of a DATE CHECK box. News window extended to
   ~10:30 UTC (Kyiv mall strike + Pentagon space-weapon confirmation).

## Duel threshold (tightened)

v4 submits ONLY if it wins clearly (margin ≥ 2) in both orders against v3
AND against at least 2 of the 3 current top entries, judged by Muse Spark
with the order swapped. A tie or a margin-1 win does not submit — the
Muse Spark duel has already failed twice to predict the live glm-5.3-flash
judge (v2 won thin then lost 13,074 points live; v3 won by margin 2 then
fell to #413).

## Rework (3 Des 2026 ~17:43–18:05 WIB, atas perintah "Gas, rework dulu baru submit" + "bikin REALISTIK")

Duel v4 lama TIDAK lolos ambang (vs #1 seri/kalah tipis, vs #2 seri margin 1).
Dua kelemahan diperbaiki, plus gaya realistis atas perintah user:

- **Arsitektur 4 panel dibedakan:** panel 4 Seoul = menara kaca modern
  (tower gradient + refleksi langit + courthouse kecil + bendera Korea + gavel);
  panel 11 KL = siluet Petronas (dua menara kaca + skybridge, langit senja);
  panel 12 Fort Hood = gerbang militer (pilar batu + gerbang besi + papan
  "FORT HOOD" + bendera Texas + gardu); panel 14 Rajya Sabha = fasad
  segitiga/heksagonal parlemen baru (atap segitiga + tier + finial).
- **Peta digambar ulang dot-grid** (mask LAND_ROWS 60×19, diproyeksikan lewat
  proj() yang sama dengan pin) — kontinen dikenali, bukan blob poligon kasar.
- **Realistis di SEMUA adegan (3 hero + 11 medium) dan peta:** helper baru
  (lerp, vgrad, hgrad, soft_disc glow, speckle, ground_grad) — gradien halus,
  bayangan lembut, highlight, tekstur permukaan; bukan bentuk flat warna solid.
  3 hero digradien + glow (Kyiv langit malam + asap, kereta + gunung berbayang,
  chart bar gradien + garis 2°C glow); 7 panel lain digradien/diberi shading.
- Struktur terverifikasi dipertahankan: 32 cerita, chip semua panel, WHY hero,
  strip angka 6, TONIGHT 4 baris, footer.

## Duel ulang v4-rework (juri Muse Spark, kedua urutan)

File: `~/workspace/makefun/news-image-20261203-v4-rework-duel.md`.
vs v3 MENANG BESAR; vs #1 ikancesi MENANG margin 2; vs #2 qpmboly MENANG
margin 3; vs #3 uzumaki-ujang MENANG margin 2 — LOLOS ambang (menang jelas
vs v3 DAN vs 3/3 top, kedua urutan). Caveat: margin vs #1/#3 tepat di batas 2,
dan juri duel Muse Spark bukan juri live glm-5.3-flash.

## Build facts

- `draw.py` written by hand in this session (PIL, DejaVu fonts, no
  network, no clock, no randomness). `main.ts` written by hand in two
  messages; it only copies the committed `entry.png` to the output dir.
- Render verified visually side-by-side against the top 1–3 artifacts.
- Determinism verified: two runs → identical sha256, 202,281 bytes,
  1024×1024, ≤ 1 MiB. sha256
  `f4fb3a04b2454fb2d4433dd40809d269dc515c0cc58ac8df4dd4f4e284acc3ef`.
