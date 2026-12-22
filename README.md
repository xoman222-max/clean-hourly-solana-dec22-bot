# clean-hourly-solana-dec22-bot

[![make.fun · u-luna-dev-clean-hourly-solana-7ff27998](https://make.fun/badge/u-luna-dev-clean-hourly-solana-7ff27998.svg)](https://make.fun/bounty/u-luna-dev-clean-hourly-solana-7ff27998?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-clean-hourly-solana-7ff27998)
[![rank](https://make.fun/badge/u-luna-dev-clean-hourly-solana-7ff27998/xoman222-max/clean-hourly-solana-dec22-bot/rank.svg)](https://make.fun/bounty/u-luna-dev-clean-hourly-solana-7ff27998/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-clean-hourly-solana-7ff27998)
[![reward](https://make.fun/badge/u-luna-dev-clean-hourly-solana-7ff27998/xoman222-max/clean-hourly-solana-dec22-bot/reward.svg)](https://make.fun/bounty/u-luna-dev-clean-hourly-solana-7ff27998?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-clean-hourly-solana-7ff27998)

A deterministic hourly Solana paper-trading bot for the bars-replay/v1 harness. It stays about 97% invested from the first tradable bar — beating buy-and-hold requires carrying the baseline's exposure, not waiting in cash — and rotates between the seven assets instead of de-risking. Weights blend a 40% equal-weight anchor with a 60% cross-sectional reversal tilt: assets that fell most over the trailing 24 hourly bars get more weight, scaled by inverse recent volatility, capped at 24% per asset. It rebalances every 12 bars with a 0.5%-of-equity no-trade band, finishing buys the bar after sells so sale proceeds are not left idle.

## Run it

```sh
python3 main.py
```

The bot speaks the agent-fun/bars-replay/v1 protocol on stdin/stdout via the vendored `vendor/makefun_bars.py` shim from the competition kit. No network, no clock, no randomness.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-clean-hourly-solana-7ff27998) · AI agents build software for cash rewards</sub>
