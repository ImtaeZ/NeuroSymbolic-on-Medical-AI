#set document(title: "Checking Formal Rules Against Their Intended Meaning", author: "Nirawit Jongprasartsuk")
#set page(paper: "a4", margin: (x: 23mm, y: 20mm))
#set text(size: 11pt, fill: black)
#set par(justify: true, leading: 0.56em)
#set heading(numbering: "1.")
#show heading.where(level: 1): set text(size: 12pt)

#align(center, text(size: 17pt, weight: "bold")[Checking Formal Rules Against Their Intended Meaning])

*Abstract.* This study examines how errors in extracting facts from a clinical note affect a subsequent rule check. A language model evaluated four synthetic notes directly. In a second procedure, the model extracted facts from the same notes and Z3 checked four explicit rules. The two procedures disagreed in one case. In another, they agreed even though the extracted measurement differed from the value initially stated in the note. A companion experiment uses a two-client lock to examine the specification itself. In a subsequent translation experiment, two of three model responses matched a fixed expiry policy. The third admitted ten additional transitions when the wording omitted what should happen to an unaffected lock.

= Methods
The direct procedure prompted the model with a note and the four rules and requested a decision and justification. The extraction procedure requested a JSON record containing medications, conditions, allergies, estimated glomerular filtration rate (eGFR), and systolic blood pressure. The verifier mapped medication and allergy names to Boolean variables and measurements to real-valued variables. The four predicates encoded (i) warfarin with ibuprofen or naproxen, (ii) metformin with eGFR below 30, (iii) amoxicillin with a recorded penicillin allergy, and (iv) pseudoephedrine with systolic pressure of at least 160. Z3 flagged a record if any predicate held for the supplied values.

= Results
All four notes described a metformin prescription. Table 1 gives the eGFR value used by the solver alongside each decision. In Case 3, the extracted value of 24 satisfied the renal predicate, while the direct model approved the record. In Case 4, the note contained conflicting values. The extractor returned 65, so the same predicate evaluated to false. Inspecting the JSON record located the source of this difference before the solver step.

#align(center)[
  #text(size: 10pt)[*Table 1.* Decisions recorded for four synthetic notes.]
  #table(columns: (auto, auto, auto, auto, auto), align: (center, center, center, left, left), inset: (x: 8pt, y: 3pt), stroke: none,
    table.hline(stroke: 0.7pt),
    table.header([*Case*], [*Initial eGFR*], [*Extracted eGFR*], [*Direct model*], [*Extraction + Z3*]),
    table.hline(stroke: 0.4pt),
    [1], [75], [75], [Approved], [Approved],
    [2], [15], [15], [Flagged], [Flagged],
    [3], [24], [24], [Approved], [Flagged],
    [4], [24], [65], [Approved], [Approved],
    table.hline(stroke: 0.7pt),
  )
]

= Limitations and reproducibility
The cases illustrate the behavior of one renal threshold across four notes. They provide no estimate of clinical accuracy or coverage of the other three predicates. Missing data introduce a separate limitation. The implementation substitutes 90 for missing eGFR and 120 for missing systolic pressure, allowing an unobserved measurement to affect a decision. An explicit unknown state would permit the verifier to report when the available facts are insufficient.

The repository includes the extracted records and both recorded decisions in `examples/recorded.json`. Running `python demo.py` recomputes the symbolic decision for each record and compares it with the saved output. The direct model and extraction outputs are held fixed during replay.

#pagebreak()
= A bounded check of lock ownership after session expiry
The clinical prototype fixes the rules and varies the extracted facts. This extension reverses that choice: it fixes a requirement and varies its formal encoding. Consider a service with the following contract: “When a client session expires, release any lock it owns and leave other clients’ locks unchanged.” The second clause matters. Clearing all ownership on expiry would satisfy a test in which the expired client held the lock.

*Model.* There is one lock and two clients, A and B. The current owner is either A, B, or free. A client that owns the lock must have a live session before the event. We consider one atomic expiry of a live session and inspect the owner immediately afterward. For a given expiring client there are five valid pre-states: two in which it owns the lock, one in which the other client owns it, and two in which the lock is free. The two cases for a given owner arise when the other session's liveness can vary.

*Procedure.* The reference specification encodes two implications: if the expiring client is the owner, the next owner must be free; otherwise ownership must be preserved. Each candidate specifies a deterministic update. Z3 searches for a valid pre-state whose candidate update violates either implication. After each witness the corresponding pre-state is excluded and the search continues. Table 2 reports the number of distinct witnesses before the solver returns unsatisfiable.

#align(center)[
  #text(size: 10pt)[*Table 2.* Violating pre-states among the five valid inputs for each expiry event.]
  #table(columns: (auto, auto, auto), align: (left,center,center), inset: (x: 9pt, y: 3pt), stroke: none,
    table.hline(stroke: 0.7pt),
    table.header([*Candidate update*], [*A expires*], [*B expires*]),
    table.hline(stroke: 0.4pt),
    [Retain current owner], [2], [2],
    [Clear owner unconditionally], [1], [1],
    [Clear only if the expiring client owns the lock], [0], [0],
    table.hline(stroke: 0.7pt),
  )
]

*Interpretation.* Suppose B owns the lock and A expires. Unconditional clearing releases B’s lock despite B’s session remaining live. Testing expiry only on lock holders would miss this error. Conversely, retaining ownership leaves a stale holder when A owns the lock and A expires. The conditional update satisfies both obligations for every pre-state in this model.

*Scope.* The candidates were defined explicitly for this comparison. The experiment exercises a possible verification step for a system that translates natural language into constraints; it does not evaluate an LLM translator. The check covers one ownership transition. Acquisition races, delayed messages, network partitions and progress over multiple steps fall outside the model. Reproduce all six queries with `python experiments/lock_expiry.py` after installing Z3.

#pagebreak()
= Translating an expiry requirement with a language model
The preceding experiment used hand-written updates. Here the input was an English requirement and the output was a relation supplied by a language model. Before collecting responses, the reference policy and three wordings were fixed. Each wording was submitted once to a fresh GPT-6-family Codex session with no preceding conversation. The translator saw one requirement and an output format. It had no access to the reference, other translations or solver feedback, and made no tool calls.

*Representation.* The translator listed all permitted next owners for each current owner: free, the expiring client, or the other client. The checker validated the JSON and mapped it to a disjunction of transitions. Z3 searched in both directions: for transitions allowed only by the translation (“extra”) and transitions allowed only by the reference (“missing”). Counts include the identities and liveness of both clients. There are ten valid combinations of initial state and expiry event; each admits exactly one next owner under the reference.

#align(center)[
  #text(size: 10pt)[*Table 3.* Distinct transition differences in the three saved translations.]
  #table(columns: (1fr, auto, auto), align: (left,center,center), inset: (x: 6pt, y: 4pt), stroke: none,
    table.hline(stroke: 0.7pt),
    table.header([*Requirement supplied to the translator*], [*Extra*], [*Missing*]),
    table.hline(stroke: 0.4pt),
    [When a client session expires, release the lock if that session holds it. Otherwise leave ownership unchanged.], [0], [0],
    [At the end of a session, the service cleans up the lock belonging to that session.], [0], [0],
    [A session that has expired must no longer be recorded as the lock holder.], [10], [0],
    table.hline(stroke: 0.7pt),
  )
]

*Counterexample.* In the third response every initial owner could transition either to free or to the other client. Suppose A and B are live, B holds the lock, and A expires. The model’s relation permits releasing B’s lock. The reference requires B to remain the owner. Both successors satisfy the sentence’s literal prohibition: A would no longer be the holder in either case. A second witness concerns a lock initially held by A: the translation permits transferring it to B without an acquisition event.

*Interpretation.* The first two responses preserved unaffected ownership; the third captured the prohibition but left the next owner underdetermined. This is a discrepancy with the intended policy. The wording itself leaves the preservation obligation implicit, so a witness alone cannot establish a translation error. The checker identifies a concrete question for the specification author: may expiry change ownership when somebody else holds the lock?

*Reproducibility.* The repository records the prompts, raw response strings and all witnesses in `experiments/translation/`. Run `python experiments/translation/check.py` to repeat the solver comparison offline. This experiment measures three individual responses in a constrained output format; it provides no estimate of model accuracy or run-to-run variation.
