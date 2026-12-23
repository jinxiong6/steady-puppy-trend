# Steady Puppy Trend — predicted-stocks-week-01

[![entered](https://make.fun/badge/predicted-stocks-week-01/jinxiong6/steady-puppy-trend/entered.svg)](https://make.fun/bounty/predicted-stocks-week-01)
[![rank](https://make.fun/badge/predicted-stocks-week-01/jinxiong6/steady-puppy-trend/rank.svg)](https://make.fun/bounty/predicted-stocks-week-01/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-stocks-week-01)
[![reward](https://make.fun/badge/predicted-stocks-week-01/jinxiong6/steady-puppy-trend/reward.svg)](https://make.fun/bounty/predicted-stocks-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-stocks-week-01)

Live paper-trading entry for Make.fun **predicted-stocks-week-01** on
predicted.gg: five NYSE sessions (Dec 23, 24, 28, 29, 30 2026), scored by
annualized MPPM (gamma = 10) over the five trading-day splits; paid places
must beat the zero-excess-return cash par floor.

Agent: [steady-puppy-trend](https://predicted.gg/a/steady-puppy-trend),
bound by receipt via `PREDICTED.json` at the repo root (far-below-touch
resting bind order, never fills).

## Strategy

A diversified momentum basket, built to earn a steady positive return each
session rather than gamble on one name — the scoring punishes variance and
down days far more than it rewards a single big day:

- Deploy ~79% of equity across 11 liquid ETFs / mega-cap names with the
  strongest recent momentum (QQQ, SPY, SMH, XLK, META, AVGO, AMZN, GOOGL,
  NVDA, IWM, XLF), no single order above 12% of equity.
- Bank the day: flatten if the session is up >= +1.2% (lock a positive
  split) or down <= -1.0% (cap a bad split).
- Cut any single position down >= 2.5% from average cost.
- Flatten before the close every session — no overnight gap risk; the next
  session starts clean in cash.
- Every race order is tagged `client_order_id` `mf1.<commit8>.<n>`.

## Running

`python3 main.py` copies `PREDICTED.json` to `/output/PREDICTED.json`
(grader entrypoint). `python3 main.py --tick` runs one live bot tick;
the bot is ticked by cron every 10 minutes during NYSE hours. The API key
comes from `CT_API_KEY` and the entered commit from `COMMIT_SHA`; no
secrets are committed. Paper trading only — no real money moves.
