# FYP2 Results chapter, notes (drafted 28 November 2026)

Raw notes for the Results and Discussion chapters of the FYP2 dissertation, from the work up to 28 November 2026. Not thesis text yet. Each number names the file it comes from, so it can be checked and redone in January. Numbers that will change (more markers, more answers) are marked "redo".

## 1. Assessor and Reasoning agent against a human marker (Objective on measuring reasoning)

Method. 61 learner answers (37 from real transcripts, 24 constructed), split into 21 tune and 40 test rows (`eval/test_set.csv`). One human marker (Eusoff) marked all 61 blind on the marking sheet, using `docs/evaluation/assessor-marking-guide.md`. The AI marked the same answers once (Gemini free tier). Agreement as percent and Cohen's kappa (`eval/compare_marks.py`). Full results `docs/evaluation/human-marks-2026-11-28.md`.

Results, all 61 answers, Assessor version 2026-11-28 (kappa).
- 9 standards. Depth 0.75, relevance 0.71, precision 0.71, fairness 0.67, accuracy 0.67, clarity 0.63, logic 0.63, significance 0.52, breadth 0.25. So 7 of 9 at 0.6 or more ("substantial" on the usual Landis and Koch scale, check the citation before use).
- Main move (level) 0.49.
- Reasoning types. Deductive 0.60, abductive 0.45, inductive 0.00 (only 1 inductive answer in the test rows, so it cannot be judged).
- Knowledge type epistemic 0.45.

Prompt fix, tuned on tune rows only, checked on the 40 test rows. Deductive 0.32 to 0.47, abductive 0.50 to 0.52, epistemic 0.17 to 0.30, inductive still 0.

Inductive, after 12 constructed inductive answers were added and marked (C25 to C36, `eval/ai_marks_2026-11-28_all73.csv`). Test rows (52): inductive 94% (kappa 0.74), deductive 83% (0.46), abductive 83% (0.50). All 73: inductive 0.63, deductive 0.55, abductive 0.44. The 12 were written to show inductive, so they are easier than real answers; real inductive answers are rare (1 in 111 saved).

Discussion points.
- The standards are marked well enough to use. The reasoning types are the weak part, which matters, because they are the main measure of Goal 1.
- Breadth is low (0.25) because the human and the AI rarely gave it, so kappa is unstable when one value is rare. Report percent agreement beside kappa.

## 2. Two human markers (reliability of the human standard)

Method. A second marker (a classmate) marks the same answers on a separate sheet (`eval/marks_second.csv`), blind to the first marker.

First look, 13 answers (redo when all 73 are marked). 238 of 273 marks the same (87%). The 9 standards mostly held (precision, depth, breadth, fairness kappa 0.58 to 1.00, accuracy 0.40). The reasoning types did not: inductive given to 0 answers by the second marker and 2 by the first, abductive 0 and 3, deductive 77% agreement (kappa 0.26).

Discussion points.
- If two people do not agree on the reasoning types, the AI cannot be expected to agree with either one better than they agree with each other. Human to human agreement is the ceiling for AI to human agreement.
- Every disagreement was on a borderline answer (a cause given only as a name, someone else's leap described, a plan to test). So the marking guide got 4 questions to ask in order and made up near misses on 28 November. The second marker's first 13 were before that change, so compare the answers before and after.

## 3. Reasoning read as moves on the knowledge graph (Goal 3, step 5)

Method. The AI lists the learner's thinking as steps between nodes of the case graph. Plain code reads each step (forward along a link is deductive, backward is abductive, from counted data or many into one is inductive), `app/traverse.py`.

Results (`docs/evaluation/human-marks-2026-11-28.md`, last sections).
- The model gave no steps at all for 50 of 61 answers, while the human saw reasoning in 24.
- Asking for steps more often (prompt 2026-11-28b) gave steps for 23 and 17 landed on the graph, but the reading got worse. It read deductive in 15 answers where the human saw 5, and abductive in 0 where the human saw 5. The prompt was put back.
- New reading rules (chains of up to 3 links, only reasoning links count) are kept. On the same saved steps they changed little.

Discussion points.
- The definition, not the prompt, is the problem. A learner who says "it might be luck, so it is not proof" walks forward on the graph, but a person reads it as abductive or epistemic. This is an honest negative result worth reporting, and question 23 for Dr Ho.

## 4. Building the knowledge graph for diagnosis (industrial case, open data)

Method. AI4I 2020 milling machine data (10,000 runs, 7,000 train, 3,000 test), seven ways to build the graph from the review's families (`eval/graph_build_test.py`, `docs/industrial/graph-build-test.md`).

Results.
- The mix (the network ranks faults, a rule may only rule a fault out) is best or tied on every test: 100% with all readings, 83% without torque, 97% and 99% with every limit 10% off.
- Choosing the nodes matters most. Engineer chosen nodes need about 1,000 runs to learn, raw readings 4,000 or more.
- The order of the checklist matters. Tool wear first gave 82%, the order learned from data gave 100%.
- AI drafted graph (Gemini, 5 runs from the dataset page). 4 of 5 perfect, 1 with a hidden mistake (overstrain limit 11,000 for every product type).
- Real data, MetroPT-3 train compressor. Gemini misread what 0 and 1 mean (13%), 92% once a person fixed it.
- Two real compressor manuals. Every quote was real, but 3 of 5 rules were mapped to the wrong sensor.
- Diagnosis on all 114 failed test machines. Right cause 112 of 114 (98%), 2.2 of 6 readings on average (`app/diagnose.py`, `python -m eval.diagnose_fleet`).

Data guard for AI drafted rules (`eval/rule_guard.py`). Each drafted rule is checked on past records: it may rule out (catches 95% or more of its fault), name (also under 2% false alarms and no loose limit), or is flagged. Limits set from the published rules, not tuned on the drafts. It caught the hidden mistake in draft 2 ("for type M the limit 11,000 is loose, since its faults start at 12,337"), which false alarms alone could not show (0.2%). It also flagged every AI tool wear rule, because the AI copied a 240 minute upper limit from the text that the data does not keep.

Discussion points.
- An AI can draft a graph from a clear text, but not safely without a check. Text checks (are the quotes real) are not enough, the rule must be checked against data.
- AI4I is synthetic and its failures follow the published rules, so these are best case numbers. Real plant records are the next test.

## 5. The Topic Builder on many topics (Goal 2, any topic)

Method. 13 topics on Gemini (`eval/try_topics.py`, `docs/evaluation/topic-test-2026-11-28.md`), then the 5 with problems again after fixes.

Results. 12 of 13 built, the harmful request was refused. Found: a whole topic lost to one long line (fixed), fractions for chances (fixed in plain code), wrong Wikipedia article (partly fixed), inductive skill check questions that repeat 1 fact 3 ways (not fixed, a person should check them). Facts mostly follow the source article, a few overstate it.

Discussion points.
- Plain code rules fixed what a prompt line did not (fractions, long lines). "Agents decide, rules guard" again.
- Generated material is a draft. For the industrial case the source should be the partner's own manuals, not Wikipedia.

## 6. Demo rehearsal (system test)

`docs/industrial/demo-dr-ho.md`, last section. All steps ran on the live app. Two small bugs fixed. The Assessor gave Logic to an A or B pick that contradicted its own reason, twice. A clearer logic rule (Assessor 2026-11-28c) then caught 4 of 4 made-up contradictions; on the 73 marked answers it changed only 3 logic marks, 1 wrongly. Single runs swing by about 0.15 in kappa, so report several runs in FYP2.

## 7. Teaching study (method only, results in FYP2)

Built 28 November (`app/study.py`, `docs/evaluation/teaching-study-plan.md`). Two code lists, tool group and control group. One study topic built once for both groups (any topic). The control group reads the same story, reading and notes with no AI, and each reading is saved with its time. `eval/export_study.py` gives one row per student. Waiting on Dr Ho for the topic, the cohort and ethics.

## To do before writing

- All 73 answers marked by both markers, then redo sections 1 and 2 with the final numbers.
- Check the Landis and Koch citation and any other source before it goes in the thesis.
- Turn these notes into easy English chapter text with the UTP format and IEEE citations.
