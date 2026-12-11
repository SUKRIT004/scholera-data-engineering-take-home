# Professor View — Class Performance and Academic Intervention

**Course:** CS 115 — Intro to Data Structures  
**Semester:** Fall 2026  
**Snapshot:** November 20, 2026, 12:00 UTC  
**Intended audience:** Authorized course instructors

## 1. Executive summary

The course currently has 49 active students with calculated grades. Three dropped students are excluded from grade calculations and class-level statistics.

The current class average is 76.90%, with a median of 76.10%.

The analysis identifies four immediate priorities:

- Recursion requires targeted class-wide revision.
- Question `quiz3_q4` requires academic review because of an unusual answer distribution.
- Twelve submitted assessments remain partially or completely ungraded.
- Four students have current grades below the proposed academic support threshold of 60%.

The current grades follow the recorded syllabus and official assessment scores. No speculative corrections have been applied.

## 2. Class performance overview

| Metric | Result |
|---|---:|
| Total enrolled students | 52 |
| Active students | 49 |
| Dropped students | 3 |
| Students with current grades | 49 |
| Mean current grade | 76.90% |
| Median current grade | 76.10% |

### Grade distribution

| Grade range | Students | Percentage of active class |
|---|---:|---:|
| 90–100% | 6 | 12.24% |
| 80–<90% | 16 | 32.65% |
| 70–<80% | 12 | 24.49% |
| 60–<70% | 11 | 22.45% |
| 50–<60% | 4 | 8.16% |
| Below 50% | 0 | 0.00% |

Twenty-two students currently have grades of at least 80%.

Four students have grades below 60% and may benefit from targeted academic support.

The 60% threshold is an analytical intervention criterion, not an official passing requirement specified by the syllabus.

## 3. Class-wide learning gaps

Topic performance is calculated as the total earned question points divided by the total possible points across eligible graded responses from active students.

Only the latest graded response version is used. Dropped quiz responses and graded questions from partially graded assessments are included for learning diagnostics, even when those assessments do not contribute to official grades.

| Topic | Earned / Possible | Performance | Students represented | Questions |
|---|---:|---:|---:|---:|
| Recursion | 519/839 | 61.86% | 49 | 6 |
| Trees | 466/672 | 69.35% | 49 | 4 |
| Heaps | 76/96 | 79.17% | 48 | 1 |
| Arrays | 420/530 | 79.25% | 49 | 4 |
| Stacks and queues | 610/768 | 79.43% | 49 | 5 |
| Linked lists | 684/856 | 79.91% | 49 | 6 |
| Hashing | 519/632 | 82.12% | 49 | 5 |
| Big-O | 328/392 | 83.67% | 49 | 4 |
| Sorting | No graded evidence | Not assessed | — | — |

### Priority 1 — Recursion

Recursion is the weakest class-wide topic, with an aggregate performance of 61.86%.

The weakness appears consistently across multiple questions and assessments.

| Question | Performance | Graded responses |
|---|---:|---:|
| `midterm_q9` | 55.35% | 43 |
| `quiz5_q3` | 60.42% | 48 |
| `midterm_q6` | 62.50% | 48 |
| `quiz5_q1` | 64.58% | 48 |
| `quiz5_q2` | 66.67% | 48 |
| `quiz5_q4` | 68.75% | 48 |

The consistency of these results suggests a broader learning difficulty rather than a single poorly performing question.

Recommended actions:

- Conduct a focused recursion revision session.
- Demonstrate base cases, recursive calls and call-stack behavior.
- Provide worked examples and additional practice exercises.
- Reinforce recursion before the upcoming Binary Search Tree assignment.
- Use a short formative assessment to evaluate improvement.

### Priority 2 — Trees

Recorded trees performance is 69.35%. However, one question contributes disproportionately to this result.

Excluding `quiz3_q4` solely from the learning diagnostic increases trees performance to 78.12%.

The difference of 8.77 percentage points suggests that the apparent class-wide weakness in trees should be interpreted cautiously until the question has been reviewed.

A targeted revision session covering tree traversal and binary search tree operations may still be useful, particularly before Assignment 4.

### Limited evidence — Heaps and sorting

Heaps currently has only one graded question, while sorting has no graded question responses.

The available evidence is insufficient to establish class-wide mastery of these topics.

Additional evidence should become available following Quiz 6.

## 4. Assessment-quality and grading issues

### Issue 1 — Suspicious answer key or question quality

**Question:** `quiz3_q4`  
**Topic:** Trees  
**Recorded answer key:** B  
**Possible points:** 2  
**Active respondents:** 48

| Selected answer | Responses | Percentage |
|---|---:|---:|
| A | 1 | 2.08% |
| B — recorded correct answer | 8 | 16.67% |
| C | 38 | 79.17% |
| D | 1 | 2.08% |

Only eight students received full credit, while 38 selected option C.

This distribution is sufficiently unusual to warrant review of the original question wording, answer choices and recorded answer key.

Possible explanations include an incorrect answer key, ambiguous wording or a widespread misconception.

The dataset does not contain the complete question wording, so the cause cannot be established from the available records.

#### Numerical impact

A hypothetical recalculation using C as the correct answer produces:

- 32 affected student grades.
- 27 grade increases.
- 5 grade decreases.
- 17 unchanged grades.
- Maximum absolute individual change of 2.1429 percentage points.
- Mean class-wide change of +0.6997 percentage points.

These results account for the lowest-quiz rule being reapplied after the hypothetical score change.

**Recommended action:** Review the original assessment before authorizing any correction. Preserve the official grades until a correction is confirmed.

### Issue 2 — Superseded response records

Six question responses have both original and updated grading records associated with documented regrades.

The grading engine retains the latest score rather than adding both versions together.

| Student | Question | Original score | Latest score | Regrade ID |
|---|---|---:|---:|---|
| s1004 | `midterm_q7` | 4 | 5 | `rg006` |
| s1011 | `midterm_q9` | 1 | 2 | `rg005` |
| s1013 | `midterm_q8` | 4 | 5 | `rg003` |
| s1028 | `midterm_q10` | 4 | 5 | `rg004` |
| s1036 | `midterm_q8` | 4 | 5 | `rg002` |
| s1039 | `midterm_q7` | 1 | 2 | `rg001` |

Incorrectly summing the original and updated response scores would inflate five current grades by up to 2.40 percentage points.

The sixth student, s1028, currently has a pending midterm, so the duplicate does not affect their current overall grade.

**Recommended action:** Preserve regrade history while ensuring downstream calculations select only the latest valid score.

### Issue 3 — Pending grading backlog

Twelve active students have submitted assessments that are not fully graded.

#### Pending midterms

All five pending midterms contain an ungraded response to `midterm_q9`.

| Student | Ungraded response |
|---|---|
| s1001 | `r000868` |
| s1009 | `r000948` |
| s1012 | `r000978` |
| s1027 | `r001128` |
| s1028 | `r001138` |

#### Pending Assignment 3 submissions

| Student | Submission ID |
|---|---|
| s1013 | `sub01596` |
| s1018 | `sub01601` |
| s1019 | `sub01602` |
| s1024 | `sub01606` |
| s1034 | `sub01616` |
| s1040 | `sub01622` |
| s1041 | `sub01623` |

The syllabus requires these assessments to be excluded until grading is complete.

Incorrectly treating them as zero would reduce the current grades of all twelve affected students.

The maximum individual reduction would be 27.1143 percentage points, and the mean class-wide reduction would be 3.6500 percentage points.

**Recommended action:** Prioritize the five outstanding midterm responses, followed by the seven Assignment 3 submissions. Communicate that affected current grades remain provisional.

### Issue 4 — Missing overdue submissions

Nine active students have an overdue assessment with no recorded submission.

| Student | Assessment | Current treatment |
|---|---|---|
| s1005 | Assignment 3 | Zero |
| s1012 | Quiz 5 | Zero, subsequently dropped |
| s1013 | Assignment 2 | Zero |
| s1020 | Assignment 1 | Zero |
| s1022 | Assignment 3 | Zero |
| s1026 | Quiz 2 | Zero, subsequently dropped |
| s1033 | Quiz 3 | Zero, subsequently dropped |
| s1039 | Quiz 2 | Zero, subsequently dropped |
| s1044 | Midterm | Zero |

Four missing quizzes are absorbed by the lowest-quiz rule. Five missing assessments continue to contribute zero to the current grade.

Incorrectly excluding missing work before applying the quiz-drop rule would inflate nine student grades.

The maximum inflation would be 28.3429 percentage points for s1044.

**Recommended action:** Verify submission records where appropriate and contact affected students privately. Do not confuse missing submissions with submitted but ungraded work.

### Issue 5 — Late submissions

The source data contains 19 late submissions across quizzes and assignments, including two assignments that remain ungraded.

Late penalties are applied to eligible graded assessments before selecting the lowest quiz.

Ignoring late penalties would increase 15 current student grades, with a maximum increase of 6.00 percentage points and a mean class-wide increase of 0.6730 percentage points.

**Recommended action:** Ensure deadlines and penalty rules are clearly communicated. Review any authorized exceptions separately rather than silently modifying recorded submission timestamps.

## 5. Students recommended for academic support

The following students have current grades below 60%.

The threshold is intended to identify potential support needs and should not be interpreted as a formal academic classification.

| Student | Current grade | Evidence-based learning priorities | Additional context |
|---|---:|---|---|
| s1010 | 52.30% | Linked lists: 3/18; Trees: 4/14; Recursion: 6/18 | Targeted foundational revision |
| s1018 | 52.90% | Recursion: 2/18; Hashing: 2/13; Stacks and queues: 3/16 | Assignment 3 pending |
| s1017 | 55.97% | Arrays: 2/11; Hashing: 4/13 | Targeted practice |
| s1028 | 59.38% | Arrays: 4/11 | Midterm pending |

### Recommended interventions

**s1010:** Provide additional linked list exercises, tree traversal practice and recursion examples.

**s1018:** Arrange a focused discussion of midterm performance, provide foundational recursion and hashing exercises, and review Assignment 3 feedback once available.

**s1017:** Provide practice with array operations, indexing and hash table fundamentals.

**s1028:** Review array-related mistakes and reassess the student's academic standing after the midterm is fully graded.

### Additional administrative follow-up

Student s1044 has no recorded midterm submission. Although this student is not below the selected 60% support threshold, the missing midterm warrants separate follow-up.

Students with missing submissions or pending grading should not automatically be classified as having poor conceptual understanding.

Individual outreach should occur through authorized private communication channels.

## 6. Upcoming course priorities

| Assessment | Deadline (UTC) | Possible points |
|---|---|---:|
| Quiz 6: Heaps and Sorting | November 27, 2026, 23:59 | 10 |
| Assignment 4: Binary Search Tree | December 4, 2026, 23:59 | 100 |

Before Quiz 6:

- Provide revision material covering heaps and sorting.
- Use formative questions to establish understanding of topics with limited existing evidence.

Before Assignment 4:

- Reinforce recursion and tree traversal.
- Provide examples of binary search tree insertion and searching.
- Resolve the flagged trees question where possible.

## 7. Recommended instructor action plan

| Priority | Action | Suggested timeframe |
|---|---|---|
| High | Review the answer key and wording of `quiz3_q4` | Within 1–2 days |
| High | Complete five pending midterm responses | Within 1–2 days |
| High | Conduct recursion revision | Before Quiz 6 |
| High | Privately contact four academic support candidates | Within one week |
| Medium | Complete seven pending Assignment 3 submissions | Within one week |
| Medium | Follow up on missing overdue submissions | Within one week |
| Medium | Provide heaps and sorting revision material | Before Quiz 6 |
| Medium | Reinforce recursion and trees | Before Assignment 4 |

These are suggested operational priorities rather than established course deadlines.

## 8. Section-level reporting and privacy

Section-level aggregates are available for authorized academic use.

Section C contains only three active students. Publishing its exact aggregate could increase the risk of inferring individual performance when combined with other available information.

Exact section averages are therefore reserved for appropriately authorized private reporting rather than unrestricted publication.

Student names, email addresses and individual class rankings are intentionally omitted from this view.

The academic support identifiers are intended for authorized instructors and should not be posted on a public course page.

## 9. Methodology and limitations

The analysis uses:

- `grades.csv`
- `grade_trace.csv`
- `data/enrollments.csv`
- `data/questions.csv`
- `data/responses.csv`
- `data/assessments.csv`
- `data/regrades.csv`
- `data/assignment_submissions.csv`
- `professor_analysis.py`
- `analyze_impact.py`

Important limitations:

- Current grades represent the export snapshot rather than final course grades.
- Topic scores are based on available graded question responses.
- Students with missing or ungraded responses contribute less evidence to topic diagnostics.
- Assignments are graded as whole assessments and cannot be decomposed reliably into question-level topic performance.
- Question-level diagnostics include dropped quiz responses and available graded responses from pending assessments.
- The suspicious answer key has not been confirmed as incorrect.
- Intervention thresholds are analytical choices rather than syllabus requirements.
- The dataset does not provide attendance, study habits, detailed feedback or other contextual factors.
- Section-level averages are calculated from the published two-decimal current grades.

The purpose of this analysis is to support instructor judgment, not replace it.

## 10. Reproducibility

Run the following commands from the repository root:

```bash
python calculate_grades.py
python test_grades.py
python analyze_impact.py
python professor_analysis.py
```

The grading engine, assessment-level trace, independent calculations and professor analysis provide an auditable path from source records to reported academic insights.