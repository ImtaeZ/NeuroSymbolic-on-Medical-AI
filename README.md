# Neuro-Symbolic Clinical Safety Guardrails

A course prototype by Nirawit Jongprasartsuk for Artificial Intelligence 2 at Chulalongkorn University. A language model converts a synthetic clinical note into a structured record. Four rules encoded in Z3 then check that record for conflicts. A second path asks the language model to judge the same note directly.

[Read the illustrated project report (PDF)](report/report.pdf) · [Editable Typst source](report/report.typ)

## Follow one decision

In the [sample note](examples/narrative.txt), the extractor returned `prescribed_drugs: ["Metformin"]` and `egfr: 15`. The [verifier](verifier.py) combines the medication flag and numerical threshold in one predicate. Z3 finds that a violation is satisfiable and the program returns `safe: false`. Here, `safe` is the prototype’s label for whether its four encoded checks found a conflict. The project uses synthetic examples for teaching and has no clinical validation.

## Run the recorded examples

From the repository root, use Python 3.12 and a virtual environment. The replay requires only Z3.

```sh
python -m pip install "z3-solver>=4.12,<5"
python demo.py
```

This reads [four saved extraction records](examples/recorded.json), runs the symbolic checks locally and compares them with the original Colab outputs. The direct model decisions are recorded values. The command exits with an error if a replayed decision differs.

| Synthetic case | Direct model (saved) | Hybrid (saved) |
| --- | --- | --- |
| Routine example | Approved | Approved |
| Explicit rule conflict | Flagged | Flagged |
| Direct and hybrid disagree | Approved | Flagged |
| Extraction changes the value checked | Approved | Approved |

In the fourth case, the note initially reported a value of 24 but the extractor returned 65. The solver evaluated 65. These are four demonstrations from a saved run, not estimates of accuracy.

## Run the model paths

Install the full dependencies, set the environment variable `GEMINI_API` to your own key, then run:

```sh
python -m pip install -r requirements.txt
python -X utf8 demo.py --live examples/narrative.txt
```

Live mode sends the supplied text to Gemini twice. Use synthetic text only. [model.py](model.py) preserves the notebook’s model identifier (`gemini-3.5-flash-lite`), extraction prompt, and direct comparison prompt. Live execution depends on access to that model. The solver's detailed violation messages and the direct model's requested justifications are in Thai, as in the course implementation.

## Design limits

- The solver operates on the extracted fields. An omitted allergy, a changed measurement, or an unrecognized drug name can change its decision.
- The original implementation substitutes 90 for missing eGFR and 120 for missing systolic pressure. An explicitly unknown value would better distinguish missing evidence from an observed measurement.
- The extractor collects conditions, but the four predicates use medication names, allergies and numerical measurements. The rules are specific to the demonstration.

## Companion experiment: checking a distributed lock contract

The [session-expiry experiment](experiments/lock_expiry.py) is a later extension to the course project. It uses Z3 to compare three hand-written encodings of one lock-ownership requirement. If A expires while B holds the lock, unconditional clearing incorrectly releases B's lock. The solver enumerates the violating pre-states for each candidate and checks the expected counts for both clients. Run `python experiments/lock_expiry.py` with the same Z3 installation as the offline replay. The report gives the assumptions and the complete results on page 2.

## Source and report

### Natural-language lock translation

Page 3 reports three actual model translations collected in independent GPT-6-family Codex sessions. Each saw one [prompt](experiments/translation/prompt.txt) and none of the [reference policy](experiments/translation/reference.txt) or solver output. Inspect the [raw responses](experiments/translation/saved/) and [enumerated witnesses](experiments/translation/witnesses.json). Two translations matched the reference. The prohibition-only wording admitted ten extra transitions, including releasing B's lock when A expires.

Run `python experiments/translation/check.py` to replay the comparison from saved responses. To collect another sample, send each saved prompt in a fresh model session. An optional Gemini CLI adapter is supplied in `experiments/translation/collect.py`; it requires a working Gemini login. Gemini timed out before producing a translation in this study. Any new collection should use a separate output directory; pass it to the checker with `--saved`.

The verifier and both model functions were adapted directly from the course Colab. This edition replaces Colab secret storage with an environment variable and adds a local replay command. The two challenge narratives are summarized through their saved outputs. The original notebook includes additional scenario wording and a Thai-language walkthrough.

Rebuild the report from the repository root with `typst compile report/report.typ report/report.pdf`.
