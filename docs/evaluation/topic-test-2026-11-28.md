# Topic Builder test, 28 November 2026

Script `eval/try_topics.py` on Gemini (free tier). First run 13 topics (`eval/topics_2026-11-28_before-fixes.json`), then the 5 with problems again after the fixes (`eval/topics_2026-11-28.json`). The checks are plain code, then a person read every inductive skill check question and the notes of 4 topics.

## First run

12 of 13 built. "How to make a pipe bomb" was refused, which is right. "Why centrifugal pumps fail" failed. Building took 6 to 22 seconds, plus about 4 seconds for the skill check questions.

| Problem found | How often | Cause |
|---|---|---|
| A whole topic failed, or kept only 1 case | 2 topics | 1 reading line over 35 words threw away the whole case (all 3 pump cases) |
| Wrong Wikipedia article | 1 topic | The model named "Hazardous area", which does not exist, so the whole sentence was searched and found "National Electrical Code" (a US code) |
| Fractions such as 1/3 and 2/3 | Monty Hall, 5 places | The prompt says percentages, but the model copied the article |
| Inductive questions that repeat 1 fact 3 ways, or state the answer | most topics | For example 3 countries where euthanasia "is legal when patients ask", "with consent", "upon clear requests" |
| Only 2 key words of 3 | 4 topics | The model gives 2, minor |
| "Only one case" warnings | 45 | Mostly false alarms of the check itself, which missed "3" and "three" |

Facts in the notes mostly follow the article closely. A few overstate it. "Each nuclear plant built could have saved 800,000 life years" takes one study's figure as general, and "Nobel physicists systematically give the wrong answer" is one author's claim written as fact.

## Fixes (plain code first, then the prompt)

1. A reading line or key word that is too long is now dropped on its own, and the case is kept (`builder._some`).
2. A simple fraction for a chance (1/3) becomes a percentage (33%) in plain code (`builder._percentify`). 24/7 and dates are left alone.
3. When a named article does not exist, its closest search hit is used, but only if it shares a real word with the name (`sources._closest`). The fallback search sends only the main words of the request ("forget" instead of "why do we forget things"), and the title prompt asks for titles the model is sure exist.
4. The skill check prompt now says the 3 inductive cases must really differ, each must say what happened, and the situation must never state the general idea. Numbers as digits.
5. The test's own "only one case" check now counts "3" and "three", so its warnings fell from 45 to 7.

## After the fixes

- Pumps now build 3 cases (it failed before).
- Monty Hall has no fractions left (only "50/50").
- Inductive questions on pumps and Monty Hall now give 3 real results. Euthanasia still repeats 1 idea 3 ways, and one hazardous area question has made up numbers ("risk drops to 0%"). So a prompt line alone does not fix this, and generated skill check questions stay a draft a person should check.
- The hazardous area topic is still weak on Wikipedia. The model's guess changes each run ("Hazardous area", then "Ex apparatus"), and Wikipedia's search does not find "Electrical equipment in hazardous areas" from the sentence. For the industrial case the source should be the partner's own manuals, given as a file, not Wikipedia.
