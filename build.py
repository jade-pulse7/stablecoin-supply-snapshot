#!/usr/bin/env python3
"""Rebuild the CSVs, the SVG charts and REPORT.md from the raw API snapshots.

    python3 build.py

Inputs (raw, as served):  data/stablecoins_snapshot.json   https://stablecoins.llama.fi/stablecoins?includePrices=true
                          data/chains_snapshot.json       https://stablecoins.llama.fi/stablecoinchains
Outputs: data/*.csv, charts/*.svg, REPORT.md, data/meta.json

Standard library only. Every number is derived from the snapshot; nothing is typed by hand.
"""
from __future__ import annotations

import csv
import json
import os
from datetime import datetime, timezone
from html import escape

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data")
CHARTS = os.path.join(ROOT, "charts")

# A pegged asset can be quoted against USD or another unit; only peggedUSD is treated as USD.
PEG_KEY = "peggedUSD"


def load(name):
    with open(os.path.join(DATA, name), encoding="utf-8") as fh:
        return json.load(fh)


def usd(node, key=PEG_KEY):
    """Read a {peggedUSD: number} block. Missing block -> None, never 0 (missing != zero)."""
    if not isinstance(node, dict):
        return None
    v = node.get(key)
    return float(v) if isinstance(v, (int, float)) else None


def pct(new, old):
    if new is None or old in (None, 0):
        return ""
    return f"{(new - old) / old * 100:.2f}"


def fmt_usd(v):
    if v is None:
        return ""
    return f"{v:,.0f}"


def bar_chart(path, title, subtitle, rows, unit="USD", width=900, bar_h=26, pad=190):
    """rows: [(label, value, value_text)] sorted desc. Horizontal bars, self-contained SVG."""
    n = len(rows)
    h = 86 + n * (bar_h + 10) + 30
    vmax = max((v for _, v, _ in rows), default=1) or 1
    x0, plot_w = pad, width - pad - 120
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{h}" viewBox="0 0 {width} {h}" font-family="ui-sans-serif,system-ui,Segoe UI,Helvetica,Arial">',
           f'<rect width="{width}" height="{h}" fill="#0f1120"/>',
           f'<text x="24" y="34" fill="#e8ecf8" font-size="20" font-weight="600">{escape(title)}</text>',
           f'<text x="24" y="56" fill="#8b93ad" font-size="12">{escape(subtitle)}</text>']
    y = 84
    for label, value, vtext in rows:
        w = max(2.0, plot_w * (value / vmax))
        out.append(f'<text x="{x0 - 10}" y="{y + bar_h * 0.68}" fill="#c3c9dd" font-size="12" text-anchor="end">{escape(str(label))}</text>')
        out.append(f'<rect x="{x0}" y="{y}" width="{w:.1f}" height="{bar_h - 6}" rx="3" fill="#4f7cff"/>')
        out.append(f'<text x="{x0 + w + 8:.1f}" y="{y + bar_h * 0.68}" fill="#e8ecf8" font-size="12">{escape(vtext)}</text>')
        y += bar_h + 10
    out.append(f'<text x="24" y="{h - 12}" fill="#6b7285" font-size="11">{escape(unit)}</text>')
    out.append('</svg>')
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(out))


def main():
    snap = load("stablecoins_snapshot.json")
    chains_snap = load("chains_snapshot.json")
    assets = snap["peggedAssets"]

    total = sum(v for a in assets if (v := usd(a.get("circulating"))) is not None)
    n_with_price = sum(1 for a in assets if isinstance(a.get("price"), (int, float)))

    # ---- per-token table, sorted by circulating USD -------------------------------
    rows = []
    for a in assets:
        cur = usd(a.get("circulating"))
        if cur is None:
            continue
        cc = a.get("chainCirculating") or {}
        chain_vals = sorted(((c, usd(b.get("current"))) for c, b in cc.items() if usd(b.get("current")) is not None),
                            key=lambda x: -x[1])
        rows.append({
            "name": a.get("name") or "",
            "symbol": a.get("symbol") or "",
            "peg_type": a.get("pegType") or "",
            "mechanism": a.get("pegMechanism") or "",
            "circulating_usd": cur,
            "prev_day": usd(a.get("circulatingPrevDay")),
            "prev_month": usd(a.get("circulatingPrevMonth")),
            "price": a.get("price"),
            "price_source": a.get("priceSource") or "",
            "n_chains": len(chain_vals),
            "top_chains": "; ".join(f"{c}:{fmt_usd(v)}" for c, v in chain_vals[:3]),
        })
    rows.sort(key=lambda r: -r["circulating_usd"])

    with open(os.path.join(DATA, "stablecoins_top25.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["rank", "name", "symbol", "peg_type", "mechanism", "circulating_usd",
                    "change_24h_pct", "circulating_prev_month_usd", "change_30d_pct", "price",
                    "price_source", "chains_count", "top_3_chains_usd"])
        for i, r in enumerate(rows[:25], 1):
            w.writerow([i, r["name"], r["symbol"], r["peg_type"], r["mechanism"], fmt_usd(r["circulating_usd"]),
                        pct(r["circulating_usd"], r["prev_day"]), fmt_usd(r["prev_month"]),
                        pct(r["circulating_usd"], r["prev_month"]),
                        "" if r["price"] is None else r["price"], r["price_source"], r["n_chains"], r["top_chains"]])

    # ---- per-chain table: aggregate the per-coin chainCirculating blocks ----------
    per_chain = {}
    for a in assets:
        for c, b in (a.get("chainCirculating") or {}).items():
            v = usd(b.get("current"))
            if v is None:
                continue
            per_chain.setdefault(c, {"usd": 0.0, "tokens": 0})
            per_chain[c]["usd"] += v
            per_chain[c]["tokens"] += 1
    chain_rows = sorted(per_chain.items(), key=lambda kv: -kv[1]["usd"])
    with open(os.path.join(DATA, "chain_share.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["rank", "chain", "stablecoin_usd", "share_pct", "tokens"])
        for i, (c, d) in enumerate(chain_rows, 1):
            w.writerow([i, c, fmt_usd(d["usd"]), f"{d['usd'] / total * 100:.2f}" if total else "", d["tokens"]])

    # ---- mechanism mix -------------------------------------------------------------
    mech = {}
    for a in assets:
        v = usd(a.get("circulating"))
        if v is None:
            continue
        k = a.get("pegMechanism") or "unknown"
        mech[k] = mech.get(k, 0.0) + v
    mech_rows = sorted(mech.items(), key=lambda kv: -kv[1])

    # ---- charts --------------------------------------------------------------------
    bar_chart(os.path.join(CHARTS, "top15_supply.svg"),
              "Largest stablecoins by circulating supply",
              f"Snapshot {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} · source: DefiLlama stablecoins API · USD, peggedUSD block",
              [(f"{r['symbol']} — {r['name']}", r["circulating_usd"], fmt_usd(r["circulating_usd"])) for r in rows[:15]],
              unit="circulating USD (peggedUSD), top 15 of %d assets" % len(rows))
    bar_chart(os.path.join(CHARTS, "chain_share_top12.svg"),
              "Stablecoin supply by chain (top 12)",
              "Sum of each token's chainCirculating.current.peggedUSD, grouped by chain",
              [(c, d["usd"], f"{fmt_usd(d['usd'])}  ({d['usd'] / total * 100:.1f}%)") for c, d in chain_rows[:12]],
              unit=f"USD, {len(chain_rows)} chains in snapshot; shares over total {fmt_usd(total)}")
    bar_chart(os.path.join(CHARTS, "mechanism_mix.svg"),
              "Supply by peg mechanism",
              "defillama pegMechanism field, circulating USD summed per mechanism",
              [(k, v, f"{fmt_usd(v)}  ({v / total * 100:.1f}%)") for k, v in mech_rows],
              unit=f"USD, total {fmt_usd(total)}")

    # ---- meta + report -------------------------------------------------------------
    meta = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sources": ["https://stablecoins.llama.fi/stablecoins?includePrices=true",
                    "https://stablecoins.llama.fi/stablecoinchains"],
        "counts": {"assets": len(assets), "assets_with_supply": len(rows), "assets_with_price": n_with_price,
                   "chains": len(chain_rows)},
        "definitions": {
            "circulating_usd": "sum of the peggedUSD block of circulating; other peg units are ignored",
            "change_24h_pct": "(circulating - circulatingPrevDay) / circulatingPrevDay * 100",
            "change_30d_pct": "(circulating - circulatingPrevMonth) / circulatingPrevMonth * 100",
            "missing": "a token/chain with no peggedUSD block is left out, never written as 0",
        },
        "caveats": [
            "DefiLlama is an aggregator: figures are as reported by it, not audited here",
            "price is the aggregator's price field; it is absent for some assets and is reported blank there",
            "stablecoinchains.json is fetched but the per-chain table is rebuilt from chainCirculating so that "
            "per-chain and per-token sums use the same definition",
        ],
    }
    with open(os.path.join(DATA, "meta.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=1)

    top = rows[:10]
    lines = [
        "# Stablecoin supply snapshot — top tokens, chains, mechanisms",
        "",
        f"Snapshot built {meta['generated_at']} from the DefiLlama stablecoins API (two endpoints, saved raw in `data/`).",
        "",
        "## Numbers",
        "",
        f"- Assets in snapshot: **{len(assets)}**, with a peggedUSD circulating figure: **{len(rows)}**",
        f"- Total circulating (peggedUSD, summed over all assets): **${fmt_usd(total)}**",
        f"- Chains with at least one token: **{len(chain_rows)}**",
        "",
        "### Top 10 tokens",
        "",
        "| # | Token | Mechanism | Circulating USD | 24h % | 30d % | Price |",
        "|---|---|---|---:|---:|---:|---:|",
    ]
    for i, r in enumerate(top, 1):
        lines.append(f"| {i} | {r['symbol']} ({r['name']}) | {r['mechanism']} | {fmt_usd(r['circulating_usd'])} | "
                     f"{pct(r['circulating_usd'], r['prev_day'])} | {pct(r['circulating_usd'], r['prev_month'])} | "
                     f"{'' if r['price'] is None else r['price']} |")
    lines += ["", "### Chains", "", "| # | Chain | USD | Share | Tokens |", "|---|---|---:|---:|---:|"]
    for i, (c, d) in enumerate(chain_rows[:10], 1):
        lines.append(f"| {i} | {c} | {fmt_usd(d['usd'])} | {d['usd'] / total * 100:.2f}% | {d['tokens']} |")
    lines += ["", "### Mechanism", "", "| Mechanism | USD | Share |", "|---|---:|---:|"]
    for k, v in mech_rows:
        lines.append(f"| {k} | {fmt_usd(v)} | {v / total * 100:.2f}% |")
    lines += ["", "## Definitions", ""]
    for k, v in meta["definitions"].items():
        lines.append(f"- **{k}**: {v}")
    lines += ["", "## Missing data and caveats", ""]
    for c in meta["caveats"]:
        lines.append(f"- {c}")
    lines += ["", "## Files", "",
              "- `data/stablecoins_snapshot.json`, `data/chains_snapshot.json` — raw API responses",
              "- `data/stablecoins_top25.csv` — rank, supply, 24h/30d change, price, chains",
              "- `data/chain_share.csv` — per-chain total, share, token count",
              "- `charts/top15_supply.svg`, `charts/chain_share_top12.svg`, `charts/mechanism_mix.svg`",
              "- `build.py` — rebuilds every table and chart from the raw snapshots (stdlib only)",
              "",
              "Contract addresses are **not** in these endpoints and are not asserted here."]
    with open(os.path.join(ROOT, "REPORT.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")

    print(json.dumps({"assets": len(assets), "total_usd": round(total), "chains": len(chain_rows),
                      "top3": [r["symbol"] for r in rows[:3]], "with_price": n_with_price}))


if __name__ == "__main__":
    main()
