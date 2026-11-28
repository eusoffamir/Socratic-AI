# Human marker check, first results (28 November 2026)

Eusoff marked all 61 test answers (`eval/marks_eusoff.csv`) on the "Assessor Marking Sheet" artifact, with no view of the AI marks. The Assessor (prompt version 2026-10-21, Gemini free tier) was run again on the same day (`eval/ai_marks_2026-10-21_rerun-2026-11-28.csv`, 60 of 61 answers, C22 got no reply). Compared with `python eval/compare_marks.py eval/marks_eusoff.csv <AI file>`.

One human marker only, so this checks the Assessor against one person, not against an agreed standard. A second marker is still needed for human against human agreement.

| Mark | Agree | Kappa | Human 1s | AI 1s |
|---|---|---|---|---|
| clarity | 93% | 0.57 | 54 | 56 |
| accuracy | 83% | 0.66 | 23 | 29 |
| precision | 92% | 0.71 | 12 | 9 |
| relevance | 92% | 0.66 | 50 | 53 |
| depth | 92% | 0.81 | 21 | 20 |
| breadth | 83% | 0.28 | 8 | 8 |
| logic | 82% | 0.61 | 20 | 25 |
| significance | 82% | 0.60 | 20 | 23 |
| fairness | 90% | 0.65 | 13 | 7 |
| level (main move) | 65% | 0.48 | | |
| inductive | 92% | -0.03 | 4 | 1 |
| deductive | 82% | 0.25 | 10 | 7 |
| abductive | 75% | 0.33 | 11 | 18 |
| k_factual | 100% | 1.00 | 7 | 7 |
| k_conceptual | 87% | 0.43 | 10 | 6 |
| k_procedural | 98% | 0.92 | 8 | 7 |
| k_causal | 83% | 0.58 | 14 | 18 |
| k_relational | 85% | 0.23 | 5 | 8 |
| k_strategic | 90% | 0.53 | 4 | 10 |
| k_metacognitive | 100% | n/a | 0 | 0 |
| k_epistemic | 65% | 0.29 | 29 | 12 |

Graph reading (Goal 3 step 5, `--graph`). Only 11 of 60 answers had a step that landed on a real link of the case graph, so only those are scored. On them, abductive agrees (91%, kappa 0.62) but deductive does not (27%, the code reads 10 forward walks where the human saw 4).

What it means.

1. **The 9 standards mostly hold.** 7 of 9 have kappa 0.57 or more. Breadth (0.28) is the weak one. The AI is stricter than the human on fairness (7 against 13).
2. **The reasoning types are the weak spot.** Inductive is no better than chance (the AI almost never marks it), and the AI marks abductive too often (18 against 11). This is the main thing to fix in the Reasoning agent prompt.
3. **Epistemic is under-marked.** The human saw it in 29 answers and the AI in 12, so the rule for "judges how strong the evidence is" needs sharper wording in the prompt or in the guide.
4. **The graph reading rarely applies.** Most answers' steps do not land on a real link, and a forward walk is not the same as deductive reasoning as a person reads it.
5. **The run is stable.** Against the first run of the same prompt (21 October), the numbers moved only a little (for example level 62% then 65%).

## Prompt fix, version 2026-11-28

The Reasoning agent's rules were sharpened from the disagreements on the 21 "tune" rows only (`app/reasoning.py`, `PROMPT`). Deductive now counts "a rule or fact, so a conclusion". Abductive needs something seen plus a cause offered for it, so proposing a test, a better question or "it might be luck" is not abductive. Inductive needs several cases turned into a pattern. Epistemic counts saying how strong the evidence is. The prompt's examples come from tune rows or are new, never from test rows. Then the new Assessor ran on all 61 (`eval/ai_marks_2026-11-28.csv`, every answer got a reply).

On the 40 held-out "test" rows (kappa, old prompt then new):

| Mark | Old | New |
|---|---|---|
| deductive | 0.32 | 0.47 |
| abductive | 0.50 | 0.52 |
| k_epistemic | 0.17 | 0.30 |
| inductive | 0.00 | 0.00 |
| level | 0.43 | 0.43 |
| depth | 0.77 | 0.72 |
| clarity | 0.47 | 0.36 |
| breadth | 0.42 | 0.29 |

So deductive and epistemic got better on answers the fix never saw. Inductive cannot be judged, since the human marked it in only 1 of the 40 test answers. The 9 standards rules were not changed, so their small moves are run to run noise (with 40 answers one changed mark moves kappa a lot).

Some human marks go against the guide's own rule that a bare claim shows no reasoning type (for example R25 "then theres no correlation" marked deductive and epistemic, R36 and R37). The prompt was not tuned toward these. Eusoff then looked at these 3 rows again and re-marked them by the guide (no reasoning type on any, and R36 and R37 lost epistemic, R25 kept it). All 3 are tune rows, so the test numbers above do not change. On the tune rows the new prompt now reaches kappa 0.74 for deductive and 0.62 for epistemic.

## Graph reading, two tries (28 November 2026, later)

Why it rarely applied. The run now saves the model's steps (`graph_steps` column), and in 50 of 61 answers the model gave no steps at all. The human saw reasoning in 24 answers. So the reading rules were not the main problem.

1. **Reading rules** (`app/traverse.py`, kept). A step may follow a chain of up to 3 links, and only reasoning links (causes, supports, weakens, tests) give a type, since then, defines and leads_to are order or teaching links. On the same saved steps (`eval/ai_marks_2026-11-28_graph.csv`), 9 answers land instead of 11, deductive agrees 56% instead of 45% and abductive 100% instead of 91%. Too few answers to call it better, but no worse, and it follows the relation classes draft.
2. **Asking the model for steps more often** (version 2026-11-28b, undone). The prompt told it to match the learner's words to nodes by meaning. 23 answers got steps and 17 landed, but the reading got worse. It read deductive in 15 answers where the human saw 5, and abductive in 0 where the human saw 5 (`eval/ai_marks_2026-11-28b.csv`). On the test rows accuracy, precision and relevance also fell, partly run to run noise. So the prompt was put back to 2026-11-28.

What it means. Getting more steps does not help, because "forward along a link is deductive, backward is abductive" is not how a person reads these answers. A learner who says "it might be luck, so it is not proof" walks forward from luck to not proof, which the human reads as abductive or epistemic. This is a question about the definition, for Dr Ho (questions list, item 23), not a prompt problem. Until then the graph reading stays a draft and is not used for any mark.

Re-reading saved steps with new rules needs no model call: `python eval/reread_graph.py <file>`.

## A second marker, first 13 answers (28 November 2026, later)

A second marker (a classmate) started on the "Second Marker Sheet" and marked 13 answers, without seeing Eusoff's marks (`eval/marks_second.csv`, more to come). On those 13, 238 of 273 marks were the same as Eusoff's (87%). The 9 standards mostly held (precision, depth, breadth, fairness kappa 0.58 to 1.00, accuracy 0.40). The reasoning types did not: the second marker gave inductive to 0 answers where Eusoff gave 2, abductive to 0 where Eusoff gave 3, and deductive agreed only 77% (kappa 0.26).

What it means. Only 13 answers, so this is a first look, but two people do not mark the reasoning types the same way. That limits how well any AI can agree with a human on them. The differences were all on borderline answers (a cause given only as a name, someone else's leap described, a plan to test), so the marking guide now has 4 questions to ask in order and made-up near misses (section "The reasoning types"). The second marker started before that was added.

## Inductive, judged for the first time (28 November 2026, later)

12 constructed answers (C25 to C36, test rows) were added so inductive could be judged, and Eusoff marked them blind (`eval/marks_eusoff.csv` now has 73 rows). The AI's marks for all 73 are joined in `eval/ai_marks_2026-11-28_all73.csv` (Assessor 2026-11-28, one run).

| Reasoning type | All 73, agree | kappa | Test rows (52), agree | kappa |
|---|---|---|---|---|
| inductive | 93% | 0.63 | 94% | 0.74 |
| deductive | 85% | 0.55 | 83% | 0.46 |
| abductive | 84% | 0.44 | 83% | 0.50 |

On the 12 new answers alone, inductive agreed 83% (kappa 0.68). Where they differed: the AI gave inductive to a plan to test (C29) and to C28, which Eusoff read as deductive. Eusoff gave inductive to C30, a plan to test, which the new guide rule would mark 0. So both sides still slip on "a plan to test is not inductive".

Note that these 12 answers were written to show inductive reasoning, so they are easier than real answers. Real learner answers with inductive reasoning are still rare (1 in 111 saved answers).

## A or B pick that contradicts its reason (Assessor 2026-11-28c)

The demo rehearsal found the Assessor gave logic to "A, publish now, because a person should check the numbers". The logic rule now says the pick is the claim, so a Why that argues for the other option gets logic 0, with one example (`app/prompts.py`).

- On 4 made-up answers (2 contradicting, 2 agreeing), the old rule caught 1 of 2 contradictions, the new one 4 of 4, the same in 2 runs, and it kept logic for both agreeing answers.
- On the 73 marked answers (`eval/ai_marks_2026-11-28c.csv`, 71 read, 2 broken replies), only 3 logic marks changed. 2 were open answers the rule does not touch (run to run noise). 1 was an A or B answer whose reason does support the pick (R14), which now wrongly got logic 0. Logic kappa 0.68 before, 0.64 after; inductive moved from 0.63 to 0.48 in the same run with no change to its rules, so single runs swing by about 0.15 and these small moves are noise.

Kept, because it fixes a real failure seen live and changes little on real answers. Contradicting picks are rare in the test set, so a few more real examples would make this check stronger.
