"""Evaluate one or more paper drafts and apply the release gate.

    python evals/run_eval.py samples/draft_v1.md
    python evals/run_eval.py samples/draft_v1.md samples/draft_v2.md
    python evals/run_eval.py samples/draft_v2.md --json results/v2.json

Exit code 0 if every draft passes the gate, 1 if any draft is blocked.
"""

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from checks import evaluate  # noqa: E402

ROOT = Path(__file__).parent.parent


def load(path):
    return json.loads(Path(path).read_text())


def apply_gate(results, gate):
    by_name = {r.name: r for r in results}
    problems = [f"{n} failed" for n in gate["must_pass"] if not by_name[n].passed]
    for name, minimum in gate["min_scores"].items():
        score = by_name[name].score
        if score is not None and score < minimum:
            problems.append(f"{name} {score:.0%} < {minimum:.0%}")
    return problems


def print_report(path, results, problems):
    print(f"\n=== {path} ===")
    print(f"{'Check':<24}{'Result':<8}{'Score':>7}  Issues")
    print("-" * 52)
    for r in results:
        score = f"{r.score:.0%}" if r.score is not None else "-"
        print(f"{r.name:<24}{'PASS' if r.passed else 'FAIL':<8}{score:>7}  {len(r.issues)}")
    issues = [(r.name, i) for r in results for i in r.issues]
    if issues:
        print("\nIssues:")
        for name, issue in issues:
            print(f"  - {name}: {issue}")
    print()
    if problems:
        print("GATE: BLOCKED")
        for p in problems:
            print(f"  ✗ {p}")
    else:
        print("GATE: PASSED ✓")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("drafts", nargs="+", help="markdown drafts to evaluate")
    ap.add_argument("--bibliography", default=ROOT / "data/bibliography.json")
    ap.add_argument("--study", default=ROOT / "data/study_data.json")
    ap.add_argument("--template", default=ROOT / "data/template.json")
    ap.add_argument("--gate", default=ROOT / "evals/gate.json")
    ap.add_argument("--json", help="write results for the last draft to this file")
    args = ap.parse_args()

    bib, study = load(args.bibliography), load(args.study)
    template, gate = load(args.template), load(args.gate)

    any_blocked = False
    for path in args.drafts:
        results = evaluate(Path(path).read_text(), bib, study, template)
        problems = apply_gate(results, gate)
        any_blocked |= bool(problems)
        print_report(path, results, problems)
        if args.json:
            Path(args.json).parent.mkdir(parents=True, exist_ok=True)
            Path(args.json).write_text(json.dumps(
                {"draft": path, "blocked": bool(problems), "problems": problems,
                 "checks": [asdict(r) for r in results]}, indent=2))

    sys.exit(1 if any_blocked else 0)


if __name__ == "__main__":
    main()
