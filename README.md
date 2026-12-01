# BTC Race Bot 4

[![make.fun · btc-race-24h-20261201-1800](https://make.fun/badge/btc-race-24h-20261201-1800.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![rank](https://make.fun/badge/btc-race-24h-20261201-1800/iKid3108/btc-race-24h-bot-4/rank.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![reward](https://make.fun/badge/btc-race-24h-20261201-1800/iKid3108/btc-race-24h-bot-4/reward.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)

A deterministic cbBTC/USDC trading bot for make.fun's 24-hour BTC race
(`btc-race-24h-20261201-1800`, $100 in USDC). It trades on 1-minute bars of
the Orca cbBTC/USDC pool, long only, with $1,000 of paper money.

The strategy waits for a bounce: it buys when the close climbs back above the
90-bar low plus a 1.8% recovery margin, sizes the first entry at full cash and
later ones at half, rides the move under a 1% trailing stop, and stops entering
after three entries or a $15 realised loss. If nothing has traded by bar 1380
it takes a small $5 position so the trial records a trade. No model calls, no
clock, no randomness — the same bars always produce the same orders.

Dev grade on this competition's window: net PnL +$27.45, 2 trades, max
drawdown 1.22%.
