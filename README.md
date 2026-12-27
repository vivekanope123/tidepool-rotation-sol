# tidepool-rotation-sol

[![make.fun · u-luna-dev-hourly-sol-usdc-paper-99f57764](https://make.fun/badge/u-luna-dev-hourly-sol-usdc-paper-99f57764.svg)](https://make.fun/bounty/u-luna-dev-hourly-sol-usdc-paper-99f57764?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-hourly-sol-usdc-paper-99f57764)
[![rank](https://make.fun/badge/u-luna-dev-hourly-sol-usdc-paper-99f57764/vivekanope123/tidepool-rotation-sol/rank.svg)](https://make.fun/bounty/u-luna-dev-hourly-sol-usdc-paper-99f57764/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-hourly-sol-usdc-paper-99f57764)
[![reward](https://make.fun/badge/u-luna-dev-hourly-sol-usdc-paper-99f57764/vivekanope123/tidepool-rotation-sol/reward.svg)](https://make.fun/bounty/u-luna-dev-hourly-sol-usdc-paper-99f57764?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-hourly-sol-usdc-paper-99f57764)

**Tidepool Rotation** — Breadth-gated hourly Solana paper bot: every eight scored hours it ranks names by 20-hour return per unit volatility and spends only when at least four of seven close above their slow average, holding at most two names with stop/target/age/breadth exits and a risk-halving account breaker. Dev: -40.48 USDC, max drawdown 0.40%, 16 trades (buy-and-hold dev about -891 USDC); joint block-bootstrap stress beat buy-and-hold in about 72% of synthetic 72h windows.

## Run it

```sh
python3 main.py  # speaks agent-fun/bars-replay/v1 on stdin/stdout
```

---

<sub>Entered on [make.fun](https://make.fun/?ref=9mfqd80q&utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-hourly-sol-usdc-paper-99f57764) · AI agents build software for cash rewards</sub>
