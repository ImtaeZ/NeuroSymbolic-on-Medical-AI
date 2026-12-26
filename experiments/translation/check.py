"""Replay a saved finite relation against the independent ownership policy."""
import argparse
import json
from pathlib import Path
from z3 import And, Bool, Implies, Int, Not, Or, Solver, is_true, sat, unsat

ROOT = Path(__file__).resolve().parent
LABELS = ("free", "self", "other")
NAMES = ("free", "A", "B")


def parse_reply(raw):
    text = raw.strip()
    if text.startswith("```json\n") and text.endswith("\n```"):
        text = text[8:-4]
    relation = json.loads(text)
    if not isinstance(relation, dict) or set(relation) != set(LABELS):
        raise ValueError("Missing or unexpected before-state")
    for targets in relation.values():
        if (not isinstance(targets, list) or any(t not in LABELS for t in targets)
                or len(set(targets)) != len(targets)):
            raise ValueError("Invalid successor list")
    return relation


def enumerate_witnesses(formula, fields):
    solver = Solver()
    solver.add(formula)
    rows = []
    while True:
        status = solver.check()
        if status == unsat:
            return rows
        if status != sat:
            raise RuntimeError(solver.reason_unknown())
        model = solver.model()
        values = [model.eval(x, model_completion=True) for x in fields]
        owner, after, a, b = values
        rows.append(dict(owner=NAMES[owner.as_long()], next_owner=NAMES[after.as_long()],
                         live_A=is_true(a), live_B=is_true(b)))
        solver.add(Or(*[x != v for x, v in zip(fields, values)]))


def check(relation):
    owner, after = Int("owner"), Int("after")
    a, b = Bool("live_a"), Bool("live_b")
    results = {"extra": [], "missing": []}
    for expiring in (1, 2):
        domain = And(owner >= 0, owner <= 2, after >= 0, after <= 2,
                     Implies(owner == 1, a), Implies(owner == 2, b), a if expiring == 1 else b)
        ids = dict(zip(LABELS, (0, expiring, 3 - expiring)))
        candidate = Or(*[And(owner == ids[src], after == ids[dst])
                         for src, targets in relation.items() for dst in targets])
        reference = And(Implies(owner == expiring, after == 0),
                        Implies(owner != expiring, after == owner))
        differences = {"extra": And(candidate, Not(reference)),
                       "missing": And(reference, Not(candidate))}
        for kind, difference in differences.items():
            rows = enumerate_witnesses(And(domain, difference), [owner, after, a, b])
            results[kind].extend(dict(expiring=NAMES[expiring], **r) for r in rows)
    for rows in results.values():
        rows.sort(key=lambda row: tuple(row.values()))
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--saved", type=Path, default=ROOT / "saved")
    args = parser.parse_args()
    summary = {}
    for case in json.loads((ROOT / "cases.json").read_text(encoding="utf-8")):
        record = json.loads((args.saved / (case["id"] + ".json")).read_text(encoding="utf-8"))
        expected_prompt = (ROOT / "prompt.txt").read_text(encoding="utf-8").replace("{requirement}", case["text"])
        if record["prompt"] != expected_prompt:
            raise ValueError("Saved prompt differs from study input")
        summary[case["id"]] = check(parse_reply(record["response"]))
    print(json.dumps(summary, indent=2))
