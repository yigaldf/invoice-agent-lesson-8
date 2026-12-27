"""Run the eval suite against the real model (#11). Usage: python -m evals.run_evals [--runs 3] [--check-baseline]

Needs ANTHROPIC_API_KEY. Without it the run is skipped (exit 0) and says so — CI shows a notice.
Every run appends one row to evals/history.csv; --set-baseline writes evals/baseline.json.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

from invoice_agent.limits import DailyBudget
from invoice_agent.model import CLASSIFIER_MODEL, EXTRACTOR_MODEL, AnthropicModel, Attachment, Email
from invoice_agent.pipeline import normalize
from invoice_agent.validate import review_reasons

from .grader import grade

ROOT = Path(__file__).resolve().parent.parent
HERE = ROOT / "evals"
MIN_PASS_RATE = 0.9          # spec.md §7 check 12: at least 9 of 10
MAX_DROP = 0.05              # a drop larger than this against the baseline fails the gate
MAX_TOKEN_GROWTH = 1.5       # cost is a regression too


def load_cases() -> list[dict]:
    return yaml.safe_load((HERE / "cases.yaml").read_text(encoding="utf-8"))


def to_email(case: dict) -> Email:
    e = case["email"]
    name, _, addr = e["from"].partition(" <")
    attachments = []
    if case.get("pdf"):
        path = ROOT / case["pdf"]
        attachments.append(Attachment(path.name, "application/pdf", path.read_bytes()))
    for fname in e.get("attachments", []):
        attachments.append(Attachment(fname, "application/pdf", b""))  # name only: the classifier never reads files
    return Email(case["id"], e["subject"], name, addr.rstrip(">"), e["body"], attachments)


def run_case(model, case: dict, budget: DailyBudget) -> list[str]:
    email = to_email(case)
    cls = model.classify(email)
    budget.record(cls.model, cls.input_tokens, cls.output_tokens)
    invoice = status = None
    if case["check"] == "extract" and cls.data and cls.data.get("is_invoice"):
        ext = model.extract(email, email.attachments[0])
        budget.record(ext.model, ext.input_tokens, ext.output_tokens)
        if ext.data:
            invoice = normalize(ext.data)
            status = "needs_review" if review_reasons(invoice) else "ok"
        else:
            status = f"extractor_{ext.stop_reason}"
    return grade(case["expect"], cls.data, invoice, status)


def git_sha() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    except OSError:
        return "unknown"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--check-baseline", action="store_true")
    ap.add_argument("--set-baseline", action="store_true")
    args = ap.parse_args(argv)

    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("::notice::ANTHROPIC_API_KEY is not set — evals skipped. Set the repo secret to turn the eval gate on.")
        return 0

    model, budget, cases = AnthropicModel(), DailyBudget(cap_usd=5.0), load_cases()
    passed = total = 0
    for case in cases:
        for i in range(args.runs):
            failures = run_case(model, case, budget)
            total += 1
            passed += not failures
            print(f"{'PASS' if not failures else 'FAIL'}  {case['id']} (run {i + 1})" + "".join(f"\n      {f}" for f in failures))

    rate = passed / total
    tokens = budget.input_tokens + budget.output_tokens
    row = dict(date=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"), commit=git_sha(),
               classifier=CLASSIFIER_MODEL, extractor=EXTRACTOR_MODEL, cases=len(cases), runs=args.runs,
               passed=passed, total=total, pass_rate=f"{rate:.3f}", input_tokens=budget.input_tokens,
               output_tokens=budget.output_tokens, cost_usd=f"{budget.spent_usd:.4f}")
    history = HERE / "history.csv"
    with history.open("a", newline="", encoding="utf-8") as f:
        csv.DictWriter(f, fieldnames=list(row)).writerow(row)
    print(f"\npass rate {passed}/{total} = {rate:.1%} · tokens {tokens:,} · ${budget.spent_usd:.4f}")

    baseline_path = HERE / "baseline.json"
    if args.set_baseline:
        baseline_path.write_text(json.dumps({"pass_rate": rate, "tokens": tokens, "commit": row["commit"]}, indent=2) + "\n")
        print(f"baseline written to {baseline_path.name}")
    code = 0
    if rate < MIN_PASS_RATE:
        print(f"FAIL: pass rate below the spec minimum {MIN_PASS_RATE:.0%}")
        code = 1
    if args.check_baseline and baseline_path.exists():
        base = json.loads(baseline_path.read_text())
        if rate < base["pass_rate"] - MAX_DROP:
            print(f"FAIL: pass rate dropped from {base['pass_rate']:.1%} — open the failing cases before merging")
            code = 1
        if tokens > base["tokens"] * MAX_TOKEN_GROWTH:
            print(f"FAIL: tokens per run grew from {base['tokens']:,} to {tokens:,} — check effort, model and history length")
            code = 1
    elif args.check_baseline:
        print("::notice::no evals/baseline.json yet — run once with --set-baseline and commit it")
    return code


if __name__ == "__main__":
    sys.exit(main())
