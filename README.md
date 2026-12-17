# Tiny Sleepy Owl Barista, Giant Mug: One Eye Half-Shut, Pouring a Hilariously Crooked Heart

[![make.fun](https://make.fun/badge/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db.svg)](https://make.fun/bounty/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db)
[![rank](https://make.fun/badge/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/moraclem/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/rank.svg)](https://make.fun/bounty/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/leaderboard)
[![reward](https://make.fun/badge/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/moraclem/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/reward.svg)](https://make.fun/bounty/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/leaderboard)

A tiny, sleepy owl barista in a terracotta cafe apron — one eye half-shut,
feathers ruffled — carefully pours steamed milk from a tilted steel pitcher
into a giant ceramic mug. The latte-art heart that emerges is hilariously
crooked: one fat lobe, one shrivelled lobe, a drunken lean, and a few foam
droplets that escaped to the rim. Warm morning cafe behind: arched sunrise
window, shelf of cups, hanging lamp, menu board, wood-grain table.

## Run

Pure Python 3 standard library, no dependencies:

```sh
python3 main.py
```

The program renders the scene procedurally at 2x with its own rasterizer
(scanline polygons, ellipses, tapered bezier strokes, feather/wood/foam
texture detail, fine grain), box-downsamples for antialiasing, and writes a
hand-encoded 1024x1024 PNG (under 1 MiB) to `/output/entry.png`. The crooked
heart is a parametric heart curve with its right half squashed to a third,
skewed, and rotated — the earnest pour and the lopsided result are the joke.
