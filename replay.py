#!/usr/bin/env python3
"""Offline MCP replay and receipt export; uses the official Knolo CLI."""
import argparse, hashlib, json, os, pathlib, subprocess, tempfile, sys, selectors

ROOT = pathlib.Path(__file__).resolve().parent
BINS = ROOT / "node_modules" / ".bin"
RULES = {"polarity": "QA-POLARITY", "quantity": "QA-QUANTITY", "obligation": "QA-OBLIGATION", "timing": "QA-TIMING", "terminology": "QA-TERMINOLOGY", "format": "QA-IDENTIFIER"}

def json_write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def cli(name, *args, home=None, good=True):
    env = dict(os.environ)
    for key in list(env):
        if key.startswith("KNOLO_") or key == "GROK_HOME":
            del env[key]
    if home is not None:
        env["HOME"] = str(home)
    result = subprocess.run([str(BINS / name), *map(str, args)], text=True, capture_output=True, env=env, timeout=60)
    if good and result.returncode:
        raise RuntimeError(f"{name}: {result.stderr}\n{result.stdout}")
    return result

class MCP:
    def __init__(self, config, home):
        env = {k: v for k, v in os.environ.items() if not k.startswith("KNOLO_") and k != "GROK_HOME"}
        env["HOME"] = str(home)
        self.proc = subprocess.Popen([str(BINS / "knolo-mcp"), "--config", str(config)], text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
        self.i = 0
        self.call("initialize", {"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"bilingual-qa-demo","version":"1.0.0"}})
        self.send({"jsonrpc":"2.0","method":"notifications/initialized"})
        tools = self.call("tools/list", {})
        assert {"knolo_search","knolo_get","knolo_verify","knolo_status"} <= {t["name"] for t in tools["tools"]}
    def send(self, message):
        self.proc.stdin.write(json.dumps(message) + "\n")
        self.proc.stdin.flush()
    def call(self, method, params):
        self.i += 1
        self.send({"jsonrpc":"2.0","id":self.i,"method":method,"params":params})
        with selectors.DefaultSelector() as selector:
            selector.register(self.proc.stdout, selectors.EVENT_READ)
            while selector.select(timeout=30):
                line = self.proc.stdout.readline()
                if not line:
                    break
                payload = json.loads(line)
                if payload.get("id") == self.i:
                    if "error" in payload:
                        raise RuntimeError(payload["error"])
                    return payload["result"]
        raise RuntimeError("MCP response timeout")
    def tool(self, name, arguments):
        result = self.call("tools/call", {"name":name,"arguments":arguments})
        assert not result.get("isError"), result
        return result["structuredContent"]
    def close(self):
        self.proc.terminate()
        try:
            self.proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait(timeout=3)

def fixtures():
    rows = json.loads((ROOT/"fixtures/cases.json").read_text())
    assert len(rows) == 12 and len({r["id"] for r in rows}) == 12
    for row in rows:
        assert row["sourceSpan"] in row["source"] and row["targetSpan"] in row["target"]
        assert row["query"] == RULES[row["rule"]]
        assert bool(row["correction"]) == (row["severity"] == "major")
    assert all(sorted(r["severity"] for r in rows if r["rule"] == rule) == ["major", "none"] for rule in RULES)
    return rows

def run(out):
    rows = fixtures()
    out.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory(prefix="knolo-qa-", dir=ROOT) as td:
        work = pathlib.Path(td)
        home = work/"publisher"; home.mkdir()
        managed = work/"managed"; managed.mkdir()
        box = work/"box.json"
        cli("knolo-box","init","--config",box,"--skills",ROOT/"skills","--managed-skills",managed,"--agent","publisher", home=home)
        cli("knolo-box","build","--config",box, home=home)
        build = home/".knolo/box"
        export = work/"export"
        cli("knolo-box","export","--config",box,"--out",export,"--license","Apache-2.0", home=home)
        image=out/"skills.v5"; image.write_bytes((export/"skills.v5").read_bytes())
        policy=out/"policy.json"; policy.write_bytes((build/"policy.json").read_bytes())
        assert image.read_bytes() == (build/"skills.v5").read_bytes()
        pin = json.loads((build/"pins.json").read_text())["scopes"]["skills"]
        assert hashlib.sha256(image.read_bytes()).hexdigest() == pin["sha256"]
        json_write(out/"pin.json",{"byteSha256":pin["sha256"],"stateRoot":pin["stateRoot"]})
        report = json.loads((export/"export-report.json").read_text())
        assert report["ok"] and not report["findings"] and [i["scope"] for i in report["images"]]==["skills"]
        receiver=work/"receiver"; receiver.mkdir(); audit=receiver/"audit"; audit.mkdir()
        config=receiver/"mcp.json"
        cli("knolo","mount","add","sha256:"+pin["sha256"],"--path",image,"--policy",policy,"--config",config,"--id","skills","--agent","receiver","--audit-dir",audit,home=receiver)
        client = MCP(config,receiver)
        receipts={}
        try:
            verified=client.tool("knolo_verify",{"imageId":"skills"})
            assert verified["results"][0]["valid"] and verified["results"][0]["stateRoot"]==pin["stateRoot"]
            for rule, marker in RULES.items():
                keyword = {"polarity":"negation", "quantity":"numeric magnitudes","obligation":"obligation strength","timing":"deadline direction","terminology":"named role","format":"reference identifiers"}[rule]
                result=client.tool("knolo_search",{"query":keyword,"imageIds":["skills"]})
                hit=None
                for candidate in result["hits"]:
                    obj=client.tool("knolo_get",{"imageId":candidate["imageId"],"objectId":candidate["objectId"],"stateRoot":candidate["stateRoot"]})
                    if marker in obj["content"]:
                        hit=candidate; break
                assert hit, (rule,result)
                receipt=result["receipts"][0]["receiptId"]
                bundle=out/f"{rule}.receipt.json"
                cli("knolo","receipt","export",receipt,"--config",config,"--out",bundle,"--redact",home=receiver)
                verify=json.loads(cli("knolo","receipt","verify",bundle,"--pack",image,home=receiver).stdout)
                cite=json.loads(cli("knolo","receipt","cite",bundle,"--pack",image,home=receiver).stdout)
                assert verify["ok"] and verify["integrity"]=="record-and-replay" and verify["decision"]=="allow"
                assert verify["byteSha256"]==pin["sha256"] and verify["stateRoot"]==pin["stateRoot"]
                assert cite["version"]=="knolo-verified-answer-v1" and cite["pack"]["stateRoot"]==pin["stateRoot"]
                json_write(out/f"{rule}.verify.json",verify); json_write(out/f"{rule}.cite.json",cite)
                receipts[rule]={"receiptId":receipt,"ruleMarker":marker,"query":keyword,"bundle":bundle.name}
            tampered=work/"tampered.v5"; raw=bytearray(image.read_bytes()); raw[-1]^=1; tampered.write_bytes(raw)
            failure=cli("knolo","receipt","verify",out/"polarity.receipt.json","--pack",tampered,home=receiver,good=False)
            assert failure.returncode!=0
            summary={"fixtureStructuralChecks":len(rows),"ruleRetrievals":len(receipts),"verifiedReceipts":len(receipts),"tamperRejected":True,"pins":json.loads((out/"pin.json").read_text()),"receipts":receipts}
            json_write(out/"summary.json",summary)
            print(json.dumps(summary,indent=2))
        finally:
            client.close()

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=pathlib.Path,required=True,help="new local directory for fresh evidence")
    args=p.parse_args()
    run(args.out.resolve())
