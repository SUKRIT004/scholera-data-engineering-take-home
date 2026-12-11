## AI Error: Incorrect Manual Grade Calculation

The AI initially calculated student s1007's expected grade
as 87.87%, using a midterm percentage of 88%.

The grade engine produced 87.27%.

Reviewing the original question-level response records
showed that the actual midterm score was 43/50 (86%).

The corrected manual calculation confirmed 87.27%.

Resolution:
- Verified the original source records.
- Corrected the independent reference calculation.
- Added the corrected value to automated regression tests.

Learning:
AI-generated calculations must be independently verified
against source data rather than accepted automatically.