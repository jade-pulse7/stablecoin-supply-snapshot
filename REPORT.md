# Stablecoin supply snapshot — top tokens, chains, mechanisms

Snapshot built 2026-12-25T11:53:22Z from the DefiLlama stablecoins API (two endpoints, saved raw in `data/`).

## Numbers

- Assets in snapshot: **491**, with a peggedUSD circulating figure: **369**
- Total circulating (peggedUSD, summed over all assets): **$280,865,292,916**
- Chains with at least one token: **218**

### Top 10 tokens

| # | Token | Mechanism | Circulating USD | 24h % | 30d % | Price |
|---|---|---|---:|---:|---:|---:|
| 1 | USDT (Tether) | fiat-backed | 169,532,658,156 | -0.01 | -2.73 | 0.9993 |
| 2 | USDC (USD Coin) | fiat-backed | 69,223,983,847 | 0.85 | 0.29 | 0.9997 |
| 3 | USDe (Ethena USDe) | crypto-backed | 5,036,159,816 | 0.55 | 2.92 | 0.999734734 |
| 4 | USDS (Sky Dollar) | crypto-backed | 4,519,430,792 | 0.46 | 43.03 | 0.9996348005 |
| 5 | DAI (Dai) | crypto-backed | 3,636,046,783 | 0.96 | -2.91 | 0.9998376498170324 |
| 6 | RLUSD (Ripple USD) | fiat-backed | 3,153,428,133 | 0.99 | 12.41 | 0.99987733375 |
| 7 | USDG (Global Dollar) | fiat-backed | 2,554,983,344 | -1.87 | -2.26 | 1.00001726725 |
| 8 | PYUSD (PayPal USD) | fiat-backed | 2,460,104,418 | 0.25 | 6.00 | 0.9994849002499999 |
| 9 | USD1 (World Liberty Financial USD) | fiat-backed | 1,972,858,237 | -0.00 | -30.65 | 0.999330003325 |
| 10 | U (United Stables) | crypto-backed | 1,826,576,708 | 1.84 | 14.30 | 0.9999626485299901 |

### Chains

| # | Chain | USD | Share | Tokens |
|---|---|---:|---:|---:|
| 1 | Ethereum | 130,954,083,730 | 46.63% | 173 |
| 2 | Tron | 90,247,214,264 | 32.13% | 15 |
| 3 | BSC | 14,121,942,581 | 5.03% | 71 |
| 4 | Solana | 12,629,555,026 | 4.50% | 68 |
| 5 | Hyperliquid L1 | 5,677,023,753 | 2.02% | 20 |
| 6 | Base | 5,090,347,689 | 1.81% | 73 |
| 7 | Arbitrum | 3,209,112,818 | 1.14% | 73 |
| 8 | Polygon | 2,925,205,871 | 1.04% | 49 |
| 9 | Arc | 1,904,118,349 | 0.68% | 1 |
| 10 | X Layer | 1,304,739,582 | 0.46% | 11 |

### Mechanism

| Mechanism | USD | Share |
|---|---:|---:|
| fiat-backed | 257,481,316,946 | 91.67% |
| crypto-backed | 22,816,587,185 | 8.12% |
| algorithmic | 565,939,169 | 0.20% |
| crytpo-backed | 1,449,615 | 0.00% |

## Definitions

- **circulating_usd**: sum of the peggedUSD block of circulating; other peg units are ignored
- **change_24h_pct**: (circulating - circulatingPrevDay) / circulatingPrevDay * 100
- **change_30d_pct**: (circulating - circulatingPrevMonth) / circulatingPrevMonth * 100
- **missing**: a token/chain with no peggedUSD block is left out, never written as 0

## Missing data and caveats

- DefiLlama is an aggregator: figures are as reported by it, not audited here
- price is the aggregator's price field; it is absent for some assets and is reported blank there
- stablecoinchains.json is fetched but the per-chain table is rebuilt from chainCirculating so that per-chain and per-token sums use the same definition

## Files

- `data/stablecoins_snapshot.json`, `data/chains_snapshot.json` — raw API responses
- `data/stablecoins_top25.csv` — rank, supply, 24h/30d change, price, chains
- `data/chain_share.csv` — per-chain total, share, token count
- `charts/top15_supply.svg`, `charts/chain_share_top12.svg`, `charts/mechanism_mix.svg`
- `build.py` — rebuilds every table and chart from the raw snapshots (stdlib only)

Contract addresses are **not** in these endpoints and are not asserted here.
