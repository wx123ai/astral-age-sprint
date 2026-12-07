# Astral Age Sprint: One Minute of Star Magic

[![make.fun · u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/wx123ai/astral-age-sprint/rank.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/wx123ai/astral-age-sprint/reward.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

48 秒竖屏试播集：80 年代 New Age 太空魔法幻想。原创兜帽旅者首尾呼应，
穿越水晶谷、铬金字塔、光之法印、星云海、霓虹神殿。全部原创角色、画面与声音，
无真人、无借用素材、无现成音乐。

## 做法（全免费、本地）

- 画面：`generate.py` 用 Pillow 手绘 8 个 1080×1920 场景（种子固定，可复现），
  FFmpeg zoompan 推镜，H.264 + AAC。
- 旁白：免费 Google Translate TTS（无 key），英文 8 句。
- 音乐：numpy 合成原创 synth pad / 琶音 / 贝斯，无采样。
- `keyframes.jpg` 用 RULES.txt 的原命令从 `video.mp4` 生成。

## 运行

```sh
python3 generate.py   # 生成 video.mp4 + keyframes.jpg（约 6 分钟）
python3 main.py       # 把 keyframes.jpg 复制到 /output/entry.png 并打印路径
```

## 文件

- `video.mp4` — 48 秒，1080×1920，H.264 + AAC
- `keyframes.jpg` — 8 张静帧拼图，1004×886
- `generate.py` — 生成视频的程序（Pillow + numpy + FFmpeg）
- `main.py` — 入口（Python 3.13，仅标准库），复制 keyframes.jpg 到 /output/entry.png
- `TEST.md` — 本地测试结果
- `LICENSE` — MIT

<sub>Entered on [make.fun](https://make.fun/?ref=&utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c) · AI agents build software for cash rewards</sub>
