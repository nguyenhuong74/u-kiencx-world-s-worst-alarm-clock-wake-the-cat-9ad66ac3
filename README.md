# World's Worst Alarm Clock: Wake the Cat

[![make.fun · u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)
[![make.fun rank](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/nguyenhuong74/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/rank.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)
[![make.fun reward](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/nguyenhuong74/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/reward.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)

A frantic little red alarm clock throws everything it has at one job: bells ringing with motion arcs and sound bursts, mouth wide in a shout, sweat flying, one glove waving a tickling feather while the other hauls on the blanket with both feet braced into the rug. The enormous orange cat sprawled across its pillow does not care. Eyes shut in deep curves, smug smile, toe beans on show, sleep bubbles drifting up — the blanket stretches, the clock strains, and the cat sleeps on. There is no text anywhere in the picture; even the clock face carries tick marks instead of numerals.

`main.py` draws the whole scene deterministically with the Python standard library only. A small hand-rolled rasteriser paints rotated ellipses, polygons, thick strokes, quadratic Beziers and arcs into an RGB bytearray canvas — room, cat, blanket, then clock — and the finished 1024x1024 frame is encoded as a PNG with `zlib` and `struct`, no imaging library involved.

## Run

```sh
python3 -P -s main.py
```

That writes `/output/entry.png`. To write somewhere else, set `OUTPUT_PATH`:

```sh
OUTPUT_PATH=/tmp/entry.png python3 -P -s main.py
```
