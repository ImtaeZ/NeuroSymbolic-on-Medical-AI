"""Replay the original solver results or compare both paths on a synthetic note."""
import argparse
import json
from pathlib import Path

from verifier import run_clinical_safety_verifier

EXAMPLES = Path(__file__).resolve().parent / "examples"


def replay():
    for case in json.loads((EXAMPLES / "recorded.json").read_text(encoding="utf-8")):
        result = run_clinical_safety_verifier(case["facts"])
        print(f'{case["name"]}: direct (recorded)={case["direct_approved"]}, '
              f'hybrid (replayed)={result["safe"]}')
        if result["safe"] != case["hybrid_approved"]:
            raise SystemExit("Replay differs from the saved notebook output.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", type=Path, metavar="SYNTHETIC_NOTE",
                        help="Send the supplied synthetic note to the Gemini API.")
    args = parser.parse_args()
    if args.live is None:
        replay()
        return

    from model import extract_patient_facts, simulate_pure_llm_decision
    note = args.live.read_text(encoding="utf-8")
    direct = simulate_pure_llm_decision(note)
    facts = extract_patient_facts(note)
    result = run_clinical_safety_verifier(facts)
    print(json.dumps({"direct": direct, "facts": facts, "hybrid": result},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
