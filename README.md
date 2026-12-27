# Bilingual Translation QA — a Knolo knowledge pack

An offline proof-of-reference workflow for agents reviewing English–Chinese operational documents. A fluent translation can still reverse a prohibition, change a quantity, strengthen an obligation, reverse a deadline, swap roles, or break a reference identifier. Each original rule in this pack explains how to review one of those risks with a concrete bilingual example.

The six source notes are deliberately short. Twelve synthetic examples include one defect and one acceptable translation per rule; the accepted examples show why paraphrases should not automatically be treated as errors. Use the fixtures as a small, explicit demonstration, not a representative corpus.

## Quick start

Requires Node.js 20+ and Python 3. Install the exact versions selected in the Knolo challenge; the lock file also pins transitive dependencies.

```sh
npm ci --ignore-scripts --no-audit --no-fund
python3 verify_shipped.py
```

This uses the official CLI for all six shipped receipt pairs, without model calls or a server on the network. Example:

```sh
./node_modules/.bin/knolo receipt verify evidence/polarity.receipt.json --pack evidence/skills.v5
./node_modules/.bin/knolo receipt cite evidence/polarity.receipt.json --pack evidence/skills.v5
```

For a complete fresh build, export, separate local MCP mount, query, retrieval, portable receipt export, verification, citation, and a negative tamper check:

```sh
python3 replay.py --out rebuilt
```

The output path must not already exist. The demo starts a temporary stdio-only MCP process and uses isolated build and receiver directories. It does not use the reader's personal memory or transcripts, request a model, start a hosted service, or publish to Knolo Hub.

## Worked example

Source: **Do not leave bags in the service corridor.**  
Candidate: **可将包裹留在服务走廊。**

The synthetic candidate loses the prohibition. The expected correction is **不得将包裹留在服务走廊。** An agent can retrieve the relevant polarity note through Knolo and attach a portable citation. The shipped fixture shows the expected correction; the script verifies the rule retrieval and receipt, not autonomous translation quality. A different wording may be equally acceptable.

| Rule | Example defect | Receipt |
|---|---|---|
| Polarity | Prohibition becomes permission | polarity |
| Quantity | 250 mL becomes 25 mL | quantity |
| Obligation | May becomes must | obligation |
| Timing | Before becomes after | timing |
| Terminology | Approval and scheduling roles are exchanged | terminology |
| Identifier | TR-619 becomes TR-691 | format |

The record-and-replay verification checks the integrity of the retrieved rule and its authorization against the pinned Knowledge Image. It does not prove the correctness of a translation judgment, establish legal obligations, or replace domain review.

## Pin and results

- Image SHA-256: `882f0a9f1a70bded2481e0dca53232231d65ed036e34a4c991fb28de882d4426`
- State root: `sha256-a8e559f4b7ee5261aebfcd10da2c53829f5eee0cfe11f2d5521365b6af1519b3`
- Image: `evidence/skills.v5` (14,616 bytes, 12 chunks).
- Evidence: `evidence/*.receipt.json`, `*.verify.json`, `*.cite.json`.
- Fresh local run: six retrievals and six successful receipt verifications with `integrity=record-and-replay`, `decision=allow`; a single-byte image change is rejected. All 12 fixture structural checks passed. See `evidence/summary.json`.

## Provenance and license

The six rules, twelve synthetic fixtures, and standalone replay harness were generated and validated with an OpenAI AI coding assistant. The proposed human entrant is responsible for the submission; no human-only authorship is claimed. No third-party translations, source exams, client records, or proprietary material are included. Apache-2.0; see LICENSE and NOTICE.

Official Knolo workflow reference: [pack-share-mount](https://github.com/HiveForensics-AI/knolo-core/blob/386962ea771253944ed2f33ac99b098270770d76/docs/guides/pack-share-mount.md) and [receipt-bundle](https://github.com/HiveForensics-AI/knolo-core/blob/386962ea771253944ed2f33ac99b098270770d76/docs/guides/receipt-bundle.md).
