# Make the Gradebook Explain Itself

**Course:** CS 115 — Intro to Data Structures, Fall 2026  
**Snapshot:** 2026-11-20 12:00 UTC

## 1. Engineering approach

The solution implements a reproducible, syllabus-driven grading pipeline using Python and DuckDB, with independent verification against the source CSV files.

The pipeline follows five stages:

1. **Ingestion:** Read the original assessment, enrollment, response, submission and regrade records without modifying source data.
2. **Validation:** Check identifiers, relationships, score ranges, timestamps, duplicate responses and grading completeness.
3. **Grade calculation:** Resolve regrades, apply late penalties, distinguish missing from pending assessments, drop the lowest eligible quiz and normalize category weights.
4. **Traceability:** Generate final grades and assessment-level calculation records containing source identifiers, adjustments and exclusion reasons.
5. **Analytics:** Produce individual explanations, student learning recommendations and instructor-level insights.

The implementation separates official grade calculation from learning diagnostics. Dropped quizzes and available graded questions from pending assessments remain useful for identifying conceptual weaknesses without contributing incorrectly to official grades.

## 2. Results and data-quality findings

The dataset contains 52 enrolled students, including three dropped students. The pipeline produces 49 current grades and 539 assessment-level trace records.

The current class mean is 76.90%, and the median is 76.10%.

| Finding | Treatment | Numerical impact if handled incorrectly |
|---|---|---|
| Six superseded response records | Retain latest scores and preserve regrade history | Five grades inflated by up to 2.40 pp if both versions are counted |
| Suspicious answer key in `quiz3_q4` | Preserve official scores; flag for instructor review | Hypothetical key correction affects 32 grades, with maximum absolute change of 2.14 pp |
| Twelve pending assessments | Exclude the entire assessment until fully graded | Treating pending work as zero reduces grades by up to 27.11 pp |
| Nine missing overdue assessments | Assign zero before applying the quiz-drop rule | Incorrect exclusion inflates nine grades by up to 28.34 pp |
| Nineteen late submissions | Apply syllabus penalties before quiz exclusion | Ignoring penalties increases 15 grades by up to 6.00 pp |
| Lowest quiz exclusion | Drop one eligible quiz after adjustments | Disabling the rule reduces all 49 grades by up to 6.43 pp |
| Three dropped students | Exclude from grade generation and analytics | Prevents three ineligible grade records |

*pp = percentage points. Counterfactual impacts are calculated by changing one grading decision at a time.*

No duplicate primary identifiers, invalid score ranges, tested orphan relationships or inconsistent grading timestamps were identified by the implemented validation checks.

### Suspicious assessment question

For `quiz3_q4`, 38 of 48 active respondents selected C, while only eight selected the recorded correct answer, B.

Trees performance increases from 69.35% to 78.12% when this question is excluded solely from learning diagnostics. Recursion remains the clearest class-wide learning gap at 61.86%.

The available data does not establish that the answer key is incorrect. No official scores have been changed.

## 3. Explainability and academic insights

| Student | Current grade | Key explanation |
|---|---:|---|
| s1004 | 73.27% | Latest midterm regrade, late penalties and lowest quiz exclusion |
| s1012 | 72.71% | Missing quiz dropped; pending midterm excluded and weights redistributed |
| s1007 | 87.27% | Deterministic handling of tied lowest quizzes |
| s1018 | 52.90% | Evidence-based learning priorities and pending assignment |

The student view identifies recursion, hashing, and stacks and queues as the primary learning gaps for s1018.

The professor view identifies class-wide learning difficulties, outstanding grading, missing submissions and four students who may benefit from additional academic support.

## 4. Validation and reproducibility

Validation was performed at three levels:

- **Source validation:** Eighteen data-quality checks covering integrity, completeness and assessment anomalies.
- **Regression testing:** Twenty automated tests covering grading rules, reference students, traceability and grade reconstruction.
- **Independent verification:** All 49 grades independently recalculated from the source CSV files, matching the primary implementation within 0.005 percentage points.

The independent calculation also evaluates six counterfactual grading scenarios to quantify the consequences of incorrect data handling.

To reproduce the results:

```bash
pip install -r requirements.txt
python explore_data.py
python validate_data.py
python investigate_findings.py
python calculate_grades.py
python test_grades.py
python analyze_impact.py
python professor_analysis.py
```

## 5. AI usage and verification

AI assistance was used during implementation, debugging and documentation.

One generated DuckDB inspection approach incorrectly attempted to use `.show()` on the result of `execute()`. A subsequent approach also encountered an unfinished-result error. Both were corrected by explicitly fetching and formatting query results.

An AI-assisted manual calculation also initially overstated s1007's midterm score as 44/50. Inspection of the question-level records established the correct score of 43/50 and the corresponding final grade of 87.27%.

These corrections demonstrate why generated code and numerical explanations require execution, source-level verification and regression testing. Further details are recorded in `AI_NOTES.md`.

## 6. Assumptions, limitations and responsible disclosure

- The export timestamp is fixed, and all timestamps are interpreted as UTC.
- Adjusted assessment scores are floored at zero.
- Tied lowest quizzes are resolved deterministically using assessment ID.
- Multiple distinct submission attempts require explicit resolution rather than silent selection.
- Topic diagnostics use available graded question scores; assignment-level scores cannot establish individual topic mastery.
- Academic intervention thresholds are analytical choices, not official passing requirements.
- Written views represent the supplied snapshot and require regeneration or review when source data or syllabus rules change.
- The suspicious answer key remains unchanged pending academic confirmation.

Identifiable student rankings and email addresses are intentionally withheld from generated analytical views. The professor's request is addressed through authorized private reporting and privacy-preserving alternatives. Small-cohort aggregates require additional care because of potential re-identification.

The solution prioritizes correctness, reproducibility, traceability and responsible interpretation over speculative data correction or unnecessary interface development.