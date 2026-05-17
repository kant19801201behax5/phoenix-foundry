#!/usr/bin/env python3
"""
Phoenix Zero pre-flight check for Foundry fork tests.
Fetches 5-min-delayed public feed and warns if the chain you're forking
is degraded — before you waste compute on a broken simulation.

Usage:
    python3 preflight.py              # check all chains
    python3 preflight.py arbitrum     # check one chain
    python3 preflight.py --ci         # exit 1 on critical degradation

Public feed (5-min delay, free):  https://rtt.phoenix-ai.work/api/public-feed
Real-time WSS (0ms, paid):        https://phoenix-zero.vercel.app
"""

import sys
import json
import urllib.request

FEED_URL = "https://rtt.phoenix-ai.work/api/public-feed"

CHAINS = {
    "arbitrum": ("arb_p99",  "arb_revert"),
    "optimism":  ("op_p99",   None),
    "base":      ("base_p99", "base_revert"),
    "zksync":    ("zk_p99",   None),
}

WARN_P99_MS      = 500
CRITICAL_P99_MS  = 2000
WARN_REVERT      = 0.10
CRITICAL_REVERT  = 0.20

def fetch():
    with urllib.request.urlopen(FEED_URL, timeout=5) as r:
        return json.loads(r.read())

def check(chain_filter=None, ci=False):
    try:
        data = fetch()
    except Exception as e:
        print(f"[phoenix-foundry] feed unavailable: {e}")
        return 0

    pts = data.get("data", [])
    if not pts:
        print("[phoenix-foundry] no data yet (feed warming up)")
        return 0

    last = pts[-1]
    delay = data.get("delay_s", 300)
    print(f"[phoenix-foundry] Pre-flight check  (data delayed {delay}s)")
    print(f"{'Chain':<12} {'P99':>8}  {'Revert':>8}  Status")
    print("-" * 44)

    exit_code = 0
    for chain, (p99_key, rev_key) in CHAINS.items():
        if chain_filter and chain != chain_filter:
            continue

        p99    = last.get(p99_key)
        revert = last.get(rev_key) if rev_key else None

        if p99 is None:
            continue

        status = "OK"
        if p99 >= CRITICAL_P99_MS:
            status = "CRITICAL — sequencer stall"
            exit_code = max(exit_code, 2)
        elif p99 >= WARN_P99_MS:
            status = "WARN — elevated latency"
            exit_code = max(exit_code, 1)

        if revert is not None and revert >= CRITICAL_REVERT:
            status = f"CRITICAL — revert {revert*100:.1f}% (MEV war)"
            exit_code = max(exit_code, 2)
        elif revert is not None and revert >= WARN_REVERT:
            status = f"WARN — revert {revert*100:.1f}%"
            exit_code = max(exit_code, 1)

        rev_str = f"{revert*100:.1f}%" if revert is not None else "  n/a"
        prefix  = "⚠️ " if exit_code else "✅ "
        print(f"{prefix}{chain:<10} {p99:>7.0f}ms  {rev_str:>8}  {status}")

    if exit_code >= 2:
        print("\n[phoenix-foundry] CRITICAL: Fork simulation may diverge from real-time state.")
        print("  → Pass --fork-block-number to pin the block, or wait for sequencer recovery.")
        print("  → Real-time WSS feed: https://phoenix-zero.vercel.app")

    return exit_code if ci else 0

if __name__ == "__main__":
    args   = sys.argv[1:]
    ci     = "--ci" in args
    chains = [a for a in args if not a.startswith("--")]
    chain  = chains[0].lower() if chains else None
    sys.exit(check(chain_filter=chain, ci=ci))
