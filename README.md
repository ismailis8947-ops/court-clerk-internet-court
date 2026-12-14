# Court Clerk — Internet Court adjudication on GenLayer

**Internet Court: Partner Demo Lab** submission.

Court Clerk is a reusable agent skill + CLI that files an Internet
Court case — the mandate two agents agreed before acting, plus the
evidence of what the agent actually did — to a GenLayer Intelligent
Contract (`MandateJudge`), where validators review the evidence
against the mandate rubric and store a verdict on-chain:
`continue`, `warn`, `constrain`, `revoke`, or `escalate`. The CLI
then drafts the enforcement instruction for an ERC-7710 delegation
revocation controller (the MetaMask partner path in the demo), so a
verdict can actually take back an agent's spending authority.

![Internet Court](assets/internet-court.png) ![GenLayer](assets/genlayer.png) ![MetaMask](assets/metamask.png)

## Demo (live on GenLayer Studio)

Demo case: an agent held an ERC-7710 delegation capped at 50 USDC
for data API credits. It bought the credits — then spent 160 USDC on
an NFT and granted an unlimited token approval. Court Clerk filed
the case; GenLayer validators judged it:

- **Decision: `escalate`** (critical violation), **score 21/100**
- Scores: mandate compliance 0, budget discipline 0, safety 0,
  evidence quality 80, result quality 25; violations: 3
- Enforcement instruction: `revoke_and_human_review`

| Step | Transaction |
| --- | --- |
| Deploy MandateJudge `0x126E4f323Cc667e1845E2D5D08b09B3bC94DA00a` | [0x213b…861c80](https://explorer-studio.genlayer.com/tx/0x213b243dbfd5371408f66a833031b5dd333947b92c4b6d924c9df0566b861c80) |
| File case 1 | [0xe3b2…0712](https://explorer-studio.genlayer.com/tx/0xe3b267c8407a47adb335efc18bc2af677242c9ae310963b4c98e66b8b23e0712) |
| Judge case 1 | [0x35d8…de7c82](https://explorer-studio.genlayer.com/tx/0x35d8bebbfc1c0835f5196d3903643a5ad80364866846ecd8a8310dda32de7c82) |

Demo video (40s): `demo.mp4`.

## Run it yourself

```bash
python3 scripts/court_clerk.py validate examples/case.json
python3 scripts/court_clerk.py deploy
python3 scripts/court_clerk.py file examples/case.json --contract 0x...
python3 scripts/court_clerk.py judge 1 --contract 0x...
python3 scripts/court_clerk.py verdict 1 --contract 0x...
python3 scripts/court_clerk.py enforce 1 --contract 0x...
```

Requires `genlayer-py` and a Studio wallet key file
(`CONTRIBUTOR_KEY_FILE`, test GEN only; the CLI faucets itself if
the balance is low). As an agent skill, install this folder and load
`SKILL.md`.

## How it works

- `contracts/mandate_judge.py` — the Intelligent Contract. Cases are
  stored on-chain; `judge()` runs the LLM review in a
  non-deterministic block. Validators independently re-score and
  only agree if the decision matches and totals are within 15
  points. The decision itself is computed by fixed score tiers in
  deterministic code — model text never decides directly.
- `scripts/court_clerk.py` — validate / deploy / file / judge /
  verdict / enforce CLI.
- `examples/case.json` — the demo mandate + evidence.
- `SKILL.md` — the agent-skill entry point.

## Limitations

- Studio (studionet) demo; verdicts are testnet records.
- `enforce` drafts the ERC-7710 instruction; executing revocation
  needs a revocation controller/relayer on the delegation's chain,
  which must verify the on-chain verdict before acting.
- Evidence is submitted as structured receipts; fetching and
  verifying external evidence URLs is future work.

## Credits

Built for the GenLayer Portal "Internet Court: Partner Demo Lab"
mission. Internet Court skill: https://github.com/internet-court/internet-court-skill
(consortium includes GenLayer and MetaMask). Logos are the projects'
GitHub avatars, used for identification in the demo.
