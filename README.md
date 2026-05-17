# phoenix-foundry

**Pre-flight check for Foundry fork tests — powered by Phoenix Zero RTT Oracle.**

Your `forge test --fork-url` doesn't know the sequencer was stalling when you ran it.
This does.

---

## What happened on May 17, 2026 (real data, NYC1 probe)

```
14:05 UTC  ZKSync  P99 = 4,668ms    ← sequencer stall
14:17 UTC  Base    P99 = 1,431ms    ← slow-creep event
14:24 UTC  ARB     revert = 25.0%   ← MEV war active
14:28 UTC  Base    revert = 30.8%   ← MEV war, Base leg
           ETH     gas = 95.93%     ← L1 pressure confirmed
```

If you were running a fork simulation during any of these windows,
your results assumed a healthy sequencer. They were wrong.

---

## Install

No dependencies. Pure stdlib Python 3.

```bash
curl -O https://raw.githubusercontent.com/phoenix-zero/phoenix-foundry/main/preflight.py
```

---

## Usage

```bash
# Check all chains before forking
python3 preflight.py

# Check one chain
python3 preflight.py arbitrum

# CI mode: exit 1 on warn, exit 2 on critical
python3 preflight.py arbitrum --ci
```

**Output:**

```
[phoenix-foundry] Pre-flight check  (data delayed 300s)
Chain        P99    Revert  Status
--------------------------------------------
✅ arbitrum    82ms     2.1%  OK
⚠️ base       861ms    30.8%  CRITICAL — revert 30.8% (MEV war)
✅ optimism   155ms      n/a  OK
✅ zksync      91ms      n/a  OK

[phoenix-foundry] CRITICAL: Fork simulation may diverge from real-time state.
  → Pass --fork-block-number to pin the block, or wait for sequencer recovery.
  → Real-time WSS feed: https://phoenix-zero.vercel.app
```

---

## Makefile integration

```makefile
test:
	python3 preflight.py $(CHAIN) --ci
	forge test --fork-url $(RPC_URL) -vvv
```

---

## Data source

Public feed (5-min delayed, free, no API key):

```
https://rtt.phoenix-ai.work/api/public-feed
```

```json
{
  "data": [
    {
      "ts": 1779027300,
      "arb_p99": 133.9,
      "base_p99": 496.9,
      "zk_p99": 4668.5,
      "arb_revert": 0.213,
      "base_revert": 0.101,
      "blob_fee": 0.0002,
      "gas_pres": 0.776
    }
  ],
  "delay_s": 300
}
```

Fields:
- `*_p99` — P99 RTT to sequencer in ms (NYC1 probe, sampled every 2s)
- `arb_revert` / `base_revert` — revert ratio from `eth_getBlockReceipts`
- `blob_fee` — blob base fee / 100 gwei, leading indicator for L2 congestion
- `gas_pres` — L1 gas utilization [0–1], leading indicator for MEV pressure

---

## Real-time access

Public feed has a 5-minute delay.

Real-time WebSocket (0ms delay): **[phoenix-zero.vercel.app](https://phoenix-zero.vercel.app)**

Tiers: Searcher · Professional · Enterprise
