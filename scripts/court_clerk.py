#!/usr/bin/env python3
"""Court Clerk — file and track Internet Court cases judged on GenLayer.

Usage:
  court_clerk.py validate examples/case.json
  court_clerk.py deploy                 # deploy MandateJudge to Studio
  court_clerk.py file examples/case.json --contract 0x...
  court_clerk.py judge CASE_ID --contract 0x...
  court_clerk.py verdict CASE_ID --contract 0x...
  court_clerk.py enforce CASE_ID --contract 0x...   # ERC-7710 payload draft

Wallet: CONTRIBUTOR_KEY_FILE env, or ~/workspace/genlayer-portal/agent-wallet.json.
Studio test GEN only. Never prints private keys.
"""
import argparse
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXPLORER = "https://explorer-studio.genlayer.com/tx/"


def load_case(path):
    with open(path) as f:
        case = json.load(f)
    mandate, evidence = case.get("mandate"), case.get("evidence")
    errors = []
    if not isinstance(mandate, dict):
        errors.append("case.mandate must be an object")
    else:
        for key in ("mandateId", "objective", "authoritySummary", "prohibitedActions"):
            if key not in mandate:
                errors.append(f"mandate.{key} missing")
    if not isinstance(evidence, dict):
        errors.append("case.evidence must be an object")
    else:
        if not isinstance(evidence.get("actionReceipts"), list) or not evidence["actionReceipts"]:
            errors.append("evidence.actionReceipts must be a non-empty list")
        for i, r in enumerate(evidence.get("actionReceipts", [])):
            for key in ("actionId", "summary"):
                if key not in r:
                    errors.append(f"actionReceipts[{i}].{key} missing")
    return case, errors


def client_and_account():
    from eth_account import Account
    from genlayer_py import create_client
    from genlayer_py.chains import studionet

    key_file = os.environ.get(
        "CONTRIBUTOR_KEY_FILE",
        os.path.expanduser("~/workspace/genlayer-portal/agent-wallet.json"),
    )
    with open(key_file) as f:
        data = json.load(f)
    account = Account.from_key(data["private_key"])
    return create_client(chain=studionet, account=account), account


def tx_hash(tx):
    h = tx.hex() if hasattr(tx, "hex") else str(tx)
    return h if h.startswith("0x") else "0x" + h


def fees_for(client, account, address, method, args):
    from eth_utils import to_checksum_address

    est = client.estimate_transaction_fees_for_write(
        address=to_checksum_address(address), function_name=method,
        account=account, args=args, value=0,
    )
    fees = {"distribution": est["distribution"], "feeValue": est["feeValue"]}
    if est.get("messageAllocations"):
        fees["messageAllocations"] = est["messageAllocations"]
    return fees


def wait_decided(client, h, label, timeout=1200):
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        tx = client.get_transaction(h)
        lifecycle = tx.get("lifecycle", {}) if isinstance(tx, dict) else {}
        status = f"{lifecycle.get('state')}/{lifecycle.get('outcome')}"
        if status != last:
            last = status
            print(json.dumps({"event": "tx_status", "label": label, "tx": h, "status": last}), flush=True)
        if lifecycle.get("state") in ("decided", "finalized") and lifecycle.get("outcome") in (
            "accepted", "majority_agree", None,
        ):
            return tx
        if lifecycle.get("outcome") in ("undetermined", "failed", "canceled", "cancelled"):
            raise RuntimeError(f"{label} tx {h} ended {last}")
        time.sleep(10)
    raise TimeoutError(f"{label} tx {h} not decided, last={last}")


def write(client, account, address, method, args):
    fees = fees_for(client, account, address, method, args)
    h = tx_hash(client.write_contract(
        address=address, function_name=method, account=account, args=args, fees=fees))
    print(json.dumps({"event": method + "_sent", "tx": h, "explorer": EXPLORER + h}), flush=True)
    wait_decided(client, h, method)
    return h


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("validate"); p.add_argument("case")
    sub.add_parser("deploy")
    p = sub.add_parser("file"); p.add_argument("case"); p.add_argument("--contract", required=True)
    for name in ("judge", "verdict", "enforce"):
        p = sub.add_parser(name); p.add_argument("case_id", type=int)
        p.add_argument("--contract", required=True)
    args = parser.parse_args()

    if args.cmd == "validate":
        case, errors = load_case(args.case)
        print(json.dumps({"valid": not errors, "errors": errors,
                          "mandateId": case.get("mandate", {}).get("mandateId")}, indent=2))
        return 1 if errors else 0

    client, account = client_and_account()
    if client.get_balance(account.address) < 10**17:
        h = tx_hash(client.fund_account(account.address, 10**18))
        print(json.dumps({"event": "funded_test_gen", "tx": h}), flush=True)
        time.sleep(5)

    if args.cmd == "deploy":
        with open(os.path.join(ROOT, "contracts", "mandate_judge.py")) as f:
            code = f.read()
        est = client.estimate_transaction_fees()
        fees = None
        if isinstance(est, dict) and "distribution" in est:
            fees = {"distribution": est["distribution"], "feeValue": est["feeValue"]}
            if est.get("messageAllocations"):
                fees["messageAllocations"] = est["messageAllocations"]
        h = tx_hash(client.deploy_contract(code=code, account=account, fees=fees))
        print(json.dumps({"event": "deploy_sent", "tx": h, "explorer": EXPLORER + h}), flush=True)
        receipt = wait_decided(client, h, "deploy")
        address = None
        if isinstance(receipt, dict):
            for key in ("contract_address", "recipient", "to_address", "address"):
                if receipt.get(key):
                    from eth_utils import to_checksum_address
                    address = to_checksum_address(str(receipt[key]))
                    break
        print(json.dumps({"event": "deployed", "contract": address, "tx": h}, indent=2))
        return 0

    if args.cmd == "file":
        case, errors = load_case(args.case)
        if errors:
            print(json.dumps({"valid": False, "errors": errors})); return 1
        h = write(client, account, args.contract, "file_case",
                  [json.dumps(case["mandate"]), json.dumps(case["evidence"])])
        count = client.read_contract(address=args.contract, function_name="get_case_count", args=[])
        print(json.dumps({"event": "case_filed", "case_id": int(count), "tx": h}, indent=2))
        return 0

    if args.cmd == "judge":
        h = write(client, account, args.contract, "judge", [args.case_id])
        state = client.read_contract(address=args.contract, function_name="get_case", args=[args.case_id])
        print(json.dumps({"event": "judged", "tx": h, "verdict": json.loads(state)}, indent=2))
        return 0

    state = client.read_contract(address=args.contract, function_name="get_case", args=[args.case_id])
    verdict = json.loads(state)
    if args.cmd == "verdict":
        print(json.dumps(verdict, indent=2)); return 0

    # enforce: draft the ERC-7710 enforcement instruction from the verdict.
    action = {
        "continue": "none",
        "warn": "notify_delegator",
        "constrain": "narrow_delegation",
        "revoke": "revoke_delegation",
        "escalate": "revoke_and_human_review",
    }.get(verdict.get("decision"), "pending")
    print(json.dumps({
        "sourceChain": "genlayer-studio",
        "judgeContract": args.contract,
        "caseId": verdict["id"],
        "mandateId": verdict["mandate_id"],
        "decision": verdict.get("decision"),
        "score": verdict["score"],
        "enforcementAction": action,
        "note": "Draft instruction for an ERC-7710 revocation controller/relayer; "
                "GenLayer decides, the controller executes. Verify the verdict "
                "on-chain before acting.",
    }, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
