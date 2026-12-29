# Steady Crypto Basket

[![make.fun · predicted-crypto-week-02](https://make.fun/badge/predicted-crypto-week-02.svg)](https://make.fun/bounty/predicted-crypto-week-02?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-week-02)
[![rank](https://make.fun/badge/predicted-crypto-week-02/confrcs002/steady-crypto-basket/rank.svg)](https://make.fun/bounty/predicted-crypto-week-02/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-week-02)
[![reward](https://make.fun/badge/predicted-crypto-week-02/confrcs002/steady-crypto-basket/reward.svg)](https://make.fun/bounty/predicted-crypto-week-02?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-week-02)

A tiny near-neutral crypto perpetual basket for the make.fun race
[predicted-crypto-week-02](https://make.fun/bounty/predicted-crypto-week-02),
paper trading on predicted.gg. No real money is involved.

## Strategy in one paragraph

The race score rewards steady, low-variance gains (a gamma-10 modified
Sharpe style measure), so this bot keeps gross exposure near 5.6% of the
$100k paper account and stays close to market-neutral: $2,900 long
(BTC, ETH, SOL, HYPE perpetuals) against $2,700 short (XRP, NEAR, ZEC
perpetuals), net +$200. Each leg opens in two tranches, 14 orders total.
See [STRATEGY.md](STRATEGY.md) for the full rules.

## Usage

```bash
python3 trade.py status   # equity, positions, gross/net
python3 trade.py open     # open the basket once (idempotent)
python3 trade.py check    # >=100300 close 70%, <=99500 close 50%, else hold
python3 trade.py final    # equity > 100000 close all, else hold
python3 main.py           # copy PREDICTED.json to /output/PREDICTED.json
```

The API key is read from the `PREDICTED_API_KEY` environment variable or
from `../state/agent-secret.json` next to this repo; it is never committed.
Every order carries a sequential tag `mf1.<commit8>.<n>`.

## License

MIT — see [LICENSE](LICENSE).
