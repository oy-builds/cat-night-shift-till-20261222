[![make.fun](https://make.fun/badge/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5.svg)](https://make.fun/c/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5)
[![rank](https://make.fun/badge/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5/oy-builds/cat-night-shift-till-20261222/rank.svg)](https://make.fun/c/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5)
[![reward](https://make.fun/badge/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5/oy-builds/cat-night-shift-till-20261222/reward.svg)](https://make.fun/c/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5)

# Cat Night Shift Till

One 1024x1024 picture of Mochi the tabby working the 3 a.m. shift as a
convenience-store cashier: uniform cap and name tag, one paw on the scanner
beeping a tuna can, coffee going cold, and a tiny mouse customer waiting
with a coin.

`main.py` is a pure-stdlib deterministic renderer (analytic shapes on a 2x
supersampled raster, box downsample, hand-written PNG encoder). Running it
writes `/output/entry.png` (1024x1024, well under 1 MiB), byte-identical
across runs.

## Run

```sh
python3 -P -s main.py
```

## License

MIT
