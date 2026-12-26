"""Compare three candidate encodings of one session-expiry requirement."""
from z3 import And, Bool, If, Implies, Int, Not, Or, Solver, is_true, sat, unsat

FREE, A, B = range(3)
NAMES = ("free", "A", "B")


def compare(expiring, candidate):
    owner, next_owner = Int("owner"), Int("next_owner")
    live_a, live_b = Bool("live_A"), Bool("live_B")
    # Exactly one owner value; every current holder must have a live session.
    pre = And(owner >= FREE, owner <= B,
              Implies(owner == A, live_a), Implies(owner == B, live_b),
              live_a if expiring == A else live_b)

    # Reference clauses state the two obligations separately.
    requirement = And(Implies(owner == expiring, next_owner == FREE),
                      Implies(owner != expiring, next_owner == owner))
    if candidate == "retain":
        update = owner
    elif candidate == "clear":
        update = FREE
    elif candidate == "conditional":
        update = If(owner == expiring, FREE, owner)
    else:
        raise ValueError(candidate)

    solver = Solver()
    solver.add(pre, next_owner == update, Not(requirement))
    witnesses = []
    while True:
        status = solver.check()
        if status == unsat:
            return sorted(witnesses)
        if status != sat:
            raise RuntimeError(solver.reason_unknown())
        model = solver.model()
        before = model[owner].as_long()
        after = model[next_owner].as_long()
        a = is_true(model.eval(live_a, model_completion=True))
        b = is_true(model.eval(live_b, model_completion=True))
        witnesses.append((before, a, b, after))
        solver.add(Or(owner != before, live_a != a, live_b != b))


if __name__ == "__main__":
    for session in (A, B):
        for candidate, expected in (("retain", 2), ("clear", 1), ("conditional", 0)):
            cases = compare(session, candidate)
            print(f"Expire {NAMES[session]} | {candidate}: {len(cases)} counterexamples")
            for owner, live_a, live_b, after in cases:
                print(f"  owner={NAMES[owner]}, A_live={live_a}, B_live={live_b}"
                      f" -> next_owner={NAMES[after]}")
            if len(cases) != expected:
                raise AssertionError((session, candidate, cases))
