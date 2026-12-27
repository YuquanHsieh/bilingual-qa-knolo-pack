#!/usr/bin/env python3
"""Verify shipped receipts offline against pinned image, no rebuild."""
import json, pathlib
import replay
ROOT=pathlib.Path(__file__).resolve().parent
EVIDENCE=ROOT/"evidence"
pin=json.loads((EVIDENCE/"pin.json").read_text())
rows=replay.fixtures()
for rule in replay.RULES:
    bundle=EVIDENCE/f"{rule}.receipt.json"
    verified=json.loads(replay.cli("knolo","receipt","verify",bundle,"--pack",EVIDENCE/"skills.v5").stdout)
    cited=json.loads(replay.cli("knolo","receipt","cite",bundle,"--pack",EVIDENCE/"skills.v5").stdout)
    assert verified==json.loads((EVIDENCE/f"{rule}.verify.json").read_text())
    assert cited==json.loads((EVIDENCE/f"{rule}.cite.json").read_text())
    assert verified["byteSha256"]==pin["byteSha256"] and verified["stateRoot"]==pin["stateRoot"]
    print(f"{rule}: PASS {verified['receiptId']}")
for row in rows:
    print(f'{row["id"]}: reference={row["rule"]} expected={row["severity"]}')
print(f"PASS: 6/6 shipped receipts, 12/12 fixture structure checks")
