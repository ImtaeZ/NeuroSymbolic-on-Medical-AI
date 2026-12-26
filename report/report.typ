#set document(title: "Neuro-Symbolic Clinical Safety Guardrails", author: "Nirawit Jongprasartsuk")
#set page(paper: "a4", margin: (x: 23mm, top: 20mm, bottom: 20mm), numbering: "1 / 1")
#set text(size: 11pt)
#set par(leading: 0.68em)
#let ink = rgb("#214f56")
#show heading: set text(fill: ink)
#let label(body) = text(size: 9pt, weight: "bold", fill: ink, body)

#label[ARTIFICIAL INTELLIGENCE 2 · COURSE PROJECT]
#v(3pt)
#text(size: 24pt, weight: "bold")[Neuro-Symbolic Clinical Safety Guardrails]
#v(4pt)
Nirawit Jongprasartsuk · Computer Engineering, Chulalongkorn University

= Question and design
Can a rule violation be traced back to the facts a language model extracted from a note? I built a prototype with two paths. One asks a language model to judge a synthetic note against four rules. The other uses the model only to extract fields and lets a Z3 solver evaluate explicit predicates. Comparing the paths makes it possible to inspect the intermediate record when the decisions differ.

#block(fill: rgb("#eef4f4"), inset: 11pt, width: 100%)[
  *Direct path* #h(10pt) Synthetic note → LLM decision and justification \
  *Hybrid path* #h(7pt) Synthetic note → extracted JSON → Z3 → flagged predicates
]

= What the verifier checks
The implementation converts drug and allergy names to lowercase and binds them to Boolean variables. It binds numerical observations to real-valued variables. Each row below describes one predicate in the course prototype.

#table(columns: (1fr, 2.2fr), inset: 6pt, stroke: 0.4pt + luma(190),
table.header([*Predicate*], [*Condition encoded in the demonstration*]),
[Combination], [Warfarin with either ibuprofen or naproxen],
[Renal threshold], [Metformin with an eGFR value below 30],
[Allergy], [Amoxicillin with a recorded penicillin allergy],
[Pressure threshold], [Pseudoephedrine with systolic pressure of at least 160],
)

= Reading a result
The solver is asked whether any violation can hold given the extracted record. For the sample note, the recorded extraction contains metformin and an eGFR of 15. These facts satisfy the renal predicate. The verifier returns `safe: false` and identifies the violated rule. A record returned as `safe: true` passed the four encoded checks for its supplied values.

#pagebreak()
#label[EXPERIMENTAL RECORD]
= Four synthetic examples
The table reports the decisions saved in the course Colab. The local replay recomputes the hybrid decision from each saved JSON record. It does not call a language model. The examples illustrate behavior of this prototype; they do not measure diagnostic or clinical performance.

#table(columns: (2fr, 1fr, 1fr), inset: 7pt, stroke: 0.4pt + luma(190),
table.header([*Case*], [*Direct model*], [*Hybrid*]),
[Routine example], [Approved], [Approved],
[Explicit conflict], [Flagged], [Flagged],
[Decision paths diverge], [Approved], [Flagged],
[Extracted value changes], [Approved], [Approved],
)

In the third example the extractor returned metformin and an eGFR of 24. The symbolic check flagged the conflict while the direct path approved the record. In the fourth, the narrative initially reported 24 but the extractor returned 65. The solver evaluated 65 and returned approval. Agreement between the two paths therefore did not establish that either had faithfully interpreted the note.

= Missing information
The original verifier substitutes 90 when eGFR is missing and 120 when systolic pressure is missing. A default allows evaluation to continue, but it also erases the distinction between an unknown and an observed value. A follow-up experiment could remove one measurement at a time and compare the current behavior with an explicit “insufficient information” outcome. That experiment is proposed here and was not part of the recorded run.

= Reproducing the comparison
Run `python demo.py` from the repository root after installing Z3. The replay checks the decisions against the recorded outputs in `examples/recorded.json`. To inspect the reasoning, start with a row in that file and follow its facts through `run_clinical_safety_verifier` in `verifier.py`. The optional live command and dependency instructions are in the README.

#v(5pt)
#text(size: 9pt)[Source: the author's Artificial Intelligence 2 course notebook, “NeuroSymbolic on Medical AI.” This report documents the implementation and saved synthetic cases. It is an educational prototype.]
