# Strategy — Steady Crypto Basket

Race: make.fun `predicted-crypto-week-02` (paper trading on predicted.gg,
crypto spot/perpetuals only, seven-day window).

## Why small and near-neutral

The score is a gamma-10 modified Sharpe style measure (MPPM): it pays for
steady gains and punishes variance hard. A large directional bet can win
big or lose big; both tails hurt the score. So the basket keeps gross
exposure around 5.6% of the $100k paper account and nets to almost zero,
aiming for a slow, steady drift instead of a coin flip.

## The basket (14 orders, two tranches per leg)

| Leg | Side | Per tranche | Total |
| --- | --- | ---: | ---: |
| BTC-PERP.HYPERLIQUID | long | $600 | $1,200 |
| ETH-PERP.HYPERLIQUID | long | $400 | $800 |
| SOL-PERP.HYPERLIQUID | long | $250 | $500 |
| HYPE-PERP.HYPERLIQUID | long | $200 | $400 |
| XRP-PERP.HYPERLIQUID | short | $450 | $900 |
| NEAR-PERP.HYPERLIQUID | short | $450 | $900 |
| ZEC-PERP.HYPERLIQUID | short | $450 | $900 |

Longs $2,900, shorts $2,700, gross $5,600 (5.6%), net +$200.

Longs are sized by notional dollars. Short opens need an explicit
quantity, computed as dollars / Hyperliquid mid price and rounded down to
the symbol's quantity step (verified live from the instruments endpoint:
XRP 1, NEAR 0.1, HYPE/ZEC/SOL 0.01, ETH 0.0001, BTC 0.00001).

## Risk rules

- `open` is idempotent: if any position is already held, it does nothing.
- `check`: equity >= 100300 closes 70% of every position (lock in the
  gain); equity <= 99500 closes 50% (cut risk); otherwise hold.
- `final`: equity > 100000 closes everything; otherwise hold.
- Close quantities are rounded down to the quantity step and never exceed
  what is held.
- Every order is tagged `mf1.<commit8>.<n>` with a sequential counter, so
  fills are attributable to this exact commit.

## What this is not

No leverage stacking, no martingale, no averaging down, no real money.
Paper account only, crypto perpetuals only.
