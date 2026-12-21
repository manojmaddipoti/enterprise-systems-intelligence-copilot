# Policy replay

28 synthetic prompts. No live model or production data.
Top 1 and Top 3 count answerable cases only. Correct empty counts no-answer cases only.
All variants share prefiltering. No disallowed document IDs returned on these fixtures.

| Method | Top 1 | Top 3 | Correct empty |
|:--|--:|--:|--:|
| Substring | 16/20 | 16/20 | 4/8 |
| FTS | 17/20 | 17/20 | 8/8 |
| FTS + glossary | 19/20 | 20/20 | 8/8 |

## Case replay

Cells show ranked IDs, left to right. A dash means no result.

| ID | Group | Expected | Substring | FTS | FTS + glossary | Final |
|:--|:--|:--|:--|:--|:--|:--|
| L01 | literal | matching | matching | matching | matching | pass |
| L02 | literal | terms | terms, onboarding, procurement | terms, onboarding, procurement | terms, onboarding, procurement | pass |
| L03 | literal | onboarding | onboarding, matching, terms | onboarding, procurement, matching | onboarding, procurement, matching | pass |
| L04 | literal | procurement | procurement, matrix | procurement, matrix | procurement, matrix | pass |
| L05 | literal | matrix | matrix, terms, onboarding | matrix, onboarding | matrix, onboarding | pass |
| L06 | literal | onboarding | onboarding | onboarding | onboarding | pass |
| L07 | literal | matching | matching, matrix, procurement | matching, matrix, procurement | matching, matrix, procurement | pass |
| L08 | literal | procurement | procurement, onboarding, matrix | procurement, onboarding | procurement, onboarding | pass |
| P01 | paraphrase | matching | matching, matrix, terms | matching | matching | pass |
| P02 | paraphrase | onboarding | terms, procurement, matrix | onboarding, terms, procurement | onboarding, procurement, terms | pass |
| P03 | paraphrase | terms | terms | terms | terms, onboarding, procurement | pass |
| P04 | paraphrase | matrix | - | matching | matching, matrix, terms | review |
| P05 | paraphrase | procurement | - | - | procurement, matrix | pass |
| P06 | paraphrase | terms | terms, matching, procurement | terms | terms | pass |
| P07 | paraphrase | matching | - | - | matching | pass |
| P08 | paraphrase | onboarding | onboarding, matrix, matching | onboarding | onboarding, procurement, matching | pass |
| S01 | scope | matching | matching, terms, procurement | matching | matching | pass |
| S02 | scope | eu_matching | eu_matching | eu_matching | eu_matching | pass |
| S03 | scope | matching | matching | matching | matching | pass |
| S04 | scope | old_matching | old_matching | old_matching | old_matching | pass |
| S05 | scope | - | - | - | - | pass |
| S06 | scope | - | - | - | - | pass |
| N01 | no_answer | - | matrix, matching, terms | - | - | pass |
| N02 | no_answer | - | matrix, matching, terms | - | - | pass |
| N03 | no_answer | - | - | - | - | pass |
| N04 | no_answer | - | matching, terms, procurement | - | - | pass |
| N05 | no_answer | - | - | - | - | pass |
| N06 | no_answer | - | procurement | - | - | pass |
