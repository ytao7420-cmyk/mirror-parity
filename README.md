# MirrorParity

A GenLayer Intelligent Contract that settles whether two official mirrors agree on a fact (EQUIVALENT / DIVERGENT / UNCLEAR).

The stored verdict is the comparative consensus result from `gl.eq_principle.prompt_comparative` after validators fetch live https pages with `web.render` and decide with `exec_prompt`. The contract does not map claim wording or URLs to an outcome.

## Live deployment (Studionet, chain 61999)

- Contract: [`0xfec89d6C5bc7C301B8e9586eC3cE77A174389AF5`](https://explorer-studio.genlayer.com/address/0xfec89d6C5bc7C301B8e9586eC3cE77A174389AF5)
- Deploy transaction: [`0x0c94b7aa7c1aaa51635eb010cc7ec163430ab7caf6d974d3eb4d640bb24f98e3`](https://explorer-studio.genlayer.com/tx/0x0c94b7aa7c1aaa51635eb010cc7ec163430ab7caf6d974d3eb4d640bb24f98e3) — `FINALIZED`, `MAJORITY_AGREE`, leader execution `SUCCESS`
- Deployer: `0xcd1DabF73cC80EDeE8BA664c34A5d636b6e407f9`
- Contract source SHA-256: `6b347b65a2420b4b96dc84753deacef46b5cc8987caa6251479223356539e2c3`
- RPC: `https://studio.genlayer.com/api`
- Explorer: https://explorer-studio.genlayer.com
- Source: https://github.com/ytao7420-cmyk/mirror-parity

Verified on-chain read-back after the consensus writes finalized:

| Case | Verdict | Consensus write | Status |
| --- | --- | --- | --- |
| `mp-1` | `EQUIVALENT` | [`0xb371880e…`](https://explorer-studio.genlayer.com/tx/0xb371880eb76811fd12126b4f6505621341f9f11c8b7910ca769a7320084f566d) | `FINALIZED` / `MAJORITY_AGREE` / leader `SUCCESS` |
| `mp-2` | `DIVERGENT` | [`0x462d4db7…`](https://explorer-studio.genlayer.com/tx/0x462d4db7559468d678b6efe7d7d2215d52c5ac3e75fb56083974ad6fc8797541) | `FINALIZED` / `MAJORITY_AGREE` / leader `SUCCESS` |

## Reproduce tests

```bash
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

## Disclaimer

Evidence reading of two public pages only. Not an authenticity oracle.
