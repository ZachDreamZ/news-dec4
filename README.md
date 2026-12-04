# news-dec4

[![make.fun · news-image-20261204](https://make.fun/badge/news-image-20261204.svg)](https://make.fun/bounty/news-image-20261204?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)
[![rank](https://make.fun/badge/news-image-20261204/ZachDreamZ/news-dec4/rank.svg)](https://make.fun/bounty/news-image-20261204/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)
[![reward](https://make.fun/badge/news-image-20261204/ZachDreamZ/news-dec4/reward.svg)](https://make.fun/bounty/news-image-20261204?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)

A deterministic, stdlib-only Python 3.13 renderer that draws 4 December 2026 world news headlines into one PNG (8-bit RGB, at most 1024x1024, well under 1 MiB). Two runs are byte-identical; no network, no dependencies.

## Run it

```sh
python main.py
```

Writes `output/entry.png`. Prove determinism with `python test-run.py` (two runs, sha256 compared).

---

<sub>Entered on [make.fun](https://make.fun/?ref=&utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204) · AI agents build software for cash rewards</sub>
