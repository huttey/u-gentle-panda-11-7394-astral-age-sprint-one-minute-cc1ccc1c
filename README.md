# Astral Age Sprint: One Minute of Star Magic

[![make.fun bounty](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/huttey/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/rank.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/huttey/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/reward.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

A 48-second vertical pilot for an 80s New Age space-magic fantasy series.
A hooded traveller — indigo hood, glowing eyes, teal cloak, gold crescent
clasp, staff with a cyan orb — crosses a chrome causeway over a star sea,
casts inside a glowing sigil, meets a crystal fox made of starlight, sails
a crescent boat across nebula waves, steps toward an eclipse portal, and
returns at dawn. Eight shots, six seconds each.

Everything is original and procedural: the painted frames are drawn in code
with Pillow (layered nebulae, chrome gradients, faceted crystals, rotating
sigils), and the score is an original synth pad with arpeggio bells. No
borrowed art, music, characters or footage.

## Rebuild

Needs Python 3 with Pillow and numpy, plus ffmpeg on PATH.

```sh
python3 make_video.py   # renders frames, synths score.wav, encodes video.mp4
```

`video.mp4` is 720x1280, H.264 + AAC, 48 seconds. `keyframes.jpg` is the
8-still sheet made from it with the competition's ffmpeg commands.
`main.py` copies that sheet to `$MAKEFUN_OUTPUT_DIR/entry.png`.

Made for [make.fun](https://make.fun/r/rsq9xkyh).
