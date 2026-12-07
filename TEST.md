# Test results

Bounty: Astral Age Sprint: One Minute of Star Magic
Slug: u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c
Kit: downloaded from https://make.fun/c/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/kit
to `~/workspace/makefun/kit-astral/`, RULES.txt read in full.
Local only — not submitted, not pushed, no sign-in.

## video.mp4 (ffprobe)

- Duration: 48.000000 s — PASS (30–90 s)
- Video: H.264, 1080×1920 (vertical), 30 fps, 1440 frames — PASS
- Audio: AAC, mean volume −22.0 dB, max −4.8 dB (not silent) — PASS
- Size: 12,559,623 bytes (~12 MB, < 100 MiB) — PASS
- `ffmpeg -i video.mp4 -f null -` — DECODE-OK
- SHA-256: `321ebea691f675633751c3605177edc8844e08ec931f2047f6435a32ea954e7d`

## keyframes.jpg (exact RULES.txt commands)

- Size: 1004×886, 188,219 bytes (< 1 MiB gate) — PASS
- 8 stills, 4×2, sampled at 3 / 9 / 15 / 21 / 27 / 33 / 39 / 45 s
- Visually checked: 8 distinct scenes, titles readable, hooded traveller
  in the first and last stills, no black/empty frames
- SHA-256: `422f36e3eeb5c6ff06424c6686d56272a76d6190d15c0168a56502c1a0a4792f`

## main.py (stdlib only, Python 3.13 target)

- `python3 -m py_compile main.py generate.py` — OK
- `MAKEFUN_OUTPUT_DIR=/tmp/astral-out1 python3 main.py` → `/tmp/astral-out1/entry.png`
- `MAKEFUN_OUTPUT_DIR=/tmp/astral-out2 python3 main.py` → `/tmp/astral-out2/entry.png`
- `cmp` of the two entry.png files — BYTE-IDENTICAL, same SHA-256 as keyframes.jpg
- Only one entrypoint in the repo (`main.py`, no `main.ts`) — PASS

## Determinism note

`generate.py` was run twice, but the second run followed a code fix
(circular planet masking), so the two videos legitimately differ; no
clean two-run comparison of identical code was made. The kit does not
require byte-identical video — RULES.txt says the team re-makes the sheet
and compares it by eye, not byte for byte. Scenes are seeded
(`random.Random(1000 + i*77)`), music is fixed-seed numpy; the only
non-deterministic input is the free Google TTS fetch.

## How it was made (free, no key, no payment)

- Stills: Pillow hand-drawn original art (`generate.py`)
- Voice: free Google Translate TTS, no key (8 lines, 4.2–5.4 s each)
- Music: original numpy synth pad / arpeggio / bass
- Render: FFmpeg zoompan, H.264 + AAC, local only
- `build/` (intermediates) and `still-*.png` are gitignored, not committed.

## Kit check / submit

Not run — no transcript bundle yet; parent bundles and submits.
No local grade for this bounty; the server grades every entry.
