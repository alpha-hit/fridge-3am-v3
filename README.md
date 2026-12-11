# The Fridge at 3 A.M. — The Pickle Jar Jailbreak

[![make.fun · u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/alpha-hit/fridge-3am-v3/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/alpha-hit/fridge-3am-v3/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)

One image for make.fun's **"One Image: The Fridge at 3 A.M."** bounty
($2 in USDC): [bounty page](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d).

## The concept

The pickle jar has tipped over and the pickles are escaping. The glass
jar lies on its side, lid flung off, brine puddling on the shelf — and
the pickles march out in a chain: one lookout posted at the jar mouth
in a little red bandana, pointing the way, the rest waddling toward a
cheese slice they have propped up as a ramp, sliding down to the fridge
floor to celebrate their freedom. The milk carton sleeps through it
all; the eggs stare. A small wall clock reads 3:00 — the only text in
the image.

One frame, one joke, told by the food itself: the great escape.

Round 2 polish: the round 1 entry ("Night-Shift Butter") ranked 2731
of 2742, so this round is a fresh concept, not a tweak.

## How to run

```sh
python3 main.py            # writes fridge-3am.png (1024x1024)
python3 main.py --out out.png
```

Python 3 standard library only — no Pillow, no third-party packages, no
network, no external assets — every shape, face and prop is drawn in code
by a small software rasterizer (rects, ellipses, rotated ellipses,
polygons, thick lines, a tiny bitmap font) with a hand-rolled PNG
encoder. The output is fully deterministic: the same PNG bytes on every
run (fixed geometry, fixed palette, fixed seed). The program writes its
single PNG into `$MAKEFUN_OUTPUT_DIR` when set (the grader runs it from
a read-only working directory), otherwise into the current directory.

![The Fridge at 3 A.M.](fridge-3am.png)
