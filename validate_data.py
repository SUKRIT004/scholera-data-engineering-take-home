import duckdb
from pathlib import Path

# Configuration
EXPORT_TIME = "2026-11-20 12:00:00"

DB_PATH = Path(__file__).resolve().parent / "data" / "gradebook.duckdb"

con = duckdb.connect(str(DB_PATH), read_only=True)
con.execute("SET TimeZone = 'UTC'").fetchall()


def run_check(title, query):
    print("\n" + "=" * 90)
    print(title)
    print("=" * 90)

    result = con.execute(query)
    columns = [col[0] for col in result.description]
    rows = result.fetchall()

    if not rows:
        print("No matching records found.")
        return

    print(" | ".join(columns))
    print("-" * 90)

    for row in rows:
        print(" | ".join(str(value) for value in row))

    print(f"\nTotal matching rows: {len(rows)}")


# DQ01: Duplicate identifiers

primary_keys = {
    "students": "student_id",
    "assessments": "assessment_id",
    "questions": "question_id",
    "responses": "response_id",
    "assignment_submissions": "submission_id",
    "regrades": "regrade_id"
}

for table, column in primary_keys.items():
    run_check(
        f"DQ01 - DUPLICATE IDENTIFIERS: {table}",
        f"""
        SELECT
            {column},
            COUNT(*) AS record_count
        FROM {table}
        GROUP BY {column}
        HAVING COUNT(*) > 1
        """
    )


# DQ02: Duplicate enrollments

run_check(
    "DQ02 - DUPLICATE ENROLLMENTS",
    """
    SELECT
        student_id,
        course_id,
        COUNT(*) AS enrollment_count
    FROM enrollments
    GROUP BY student_id, course_id
    HAVING COUNT(*) > 1
    """
)


# DQ03: Duplicate responses within the same sitting

run_check(
    "DQ03 - DUPLICATE QUESTION RESPONSES",
    """
    SELECT
        student_id,
        question_id,
        submitted_at,
        COUNT(*) AS response_count,
        LIST(response_id ORDER BY response_id) AS response_ids,
        LIST(score ORDER BY response_id) AS scores
    FROM responses
    GROUP BY student_id, question_id, submitted_at
    HAVING COUNT(*) > 1
    ORDER BY student_id, question_id
    """
)


# DQ04: Multiple quiz or midterm attempts

run_check(
    "DQ04 - MULTIPLE ASSESSMENT ATTEMPTS",
    """
    SELECT
        r.student_id,
        q.assessment_id,
        COUNT(DISTINCT r.submitted_at) AS attempt_count,
        LIST(DISTINCT r.submitted_at) AS submission_times
    FROM responses r
    JOIN questions q
        ON r.question_id = q.question_id
    GROUP BY r.student_id, q.assessment_id
    HAVING COUNT(DISTINCT r.submitted_at) > 1
    ORDER BY r.student_id, q.assessment_id
    """
)


# DQ05: Multiple assignment submissions

run_check(
    "DQ05 - MULTIPLE ASSIGNMENT SUBMISSIONS",
    """
    SELECT
        student_id,
        assessment_id,
        COUNT(*) AS submission_count,
        LIST(submission_id ORDER BY submitted_at) AS submission_ids,
        LIST(score ORDER BY submitted_at) AS scores,
        LIST(submitted_at ORDER BY submitted_at) AS submission_times
    FROM assignment_submissions
    GROUP BY student_id, assessment_id
    HAVING COUNT(*) > 1
    ORDER BY student_id, assessment_id
    """
)


# DQ06: Invalid question scores

run_check(
    "DQ06 - QUESTION SCORES OUTSIDE VALID RANGE",
    """
    SELECT
        r.response_id,
        r.student_id,
        r.question_id,
        r.score,
        q.points AS maximum_points
    FROM responses r
    JOIN questions q
        ON r.question_id = q.question_id
    WHERE r.score < 0
       OR r.score > q.points
    ORDER BY r.student_id
    """
)


# DQ07: Invalid assignment scores

run_check(
    "DQ07 - ASSIGNMENT SCORES OUTSIDE VALID RANGE",
    """
    SELECT
        s.submission_id,
        s.student_id,
        s.assessment_id,
        s.score,
        a.points_possible
    FROM assignment_submissions s
    JOIN assessments a
        ON s.assessment_id = a.assessment_id
    WHERE s.score < 0
       OR s.score > a.points_possible
    ORDER BY s.student_id
    """
)


# DQ08: Orphan records

orphan_checks = [
    (
        "RESPONSES WITHOUT VALID STUDENTS",
        """
        SELECT r.response_id, r.student_id
        FROM responses r
        LEFT JOIN students s
            ON r.student_id = s.student_id
        WHERE s.student_id IS NULL
        """
    ),
    (
        "RESPONSES WITHOUT VALID QUESTIONS",
        """
        SELECT r.response_id, r.question_id
        FROM responses r
        LEFT JOIN questions q
            ON r.question_id = q.question_id
        WHERE q.question_id IS NULL
        """
    ),
    (
        "ASSIGNMENTS WITHOUT VALID STUDENTS",
        """
        SELECT a.submission_id, a.student_id
        FROM assignment_submissions a
        LEFT JOIN students s
            ON a.student_id = s.student_id
        WHERE s.student_id IS NULL
        """
    ),
    (
        "SUBMISSIONS WITHOUT VALID ASSESSMENTS",
        """
        SELECT s.submission_id, s.assessment_id
        FROM assignment_submissions s
        LEFT JOIN assessments a
            ON s.assessment_id = a.assessment_id
        WHERE a.assessment_id IS NULL
        """
    ),
    (
        "QUESTIONS WITHOUT VALID ASSESSMENTS",
        """
        SELECT q.question_id, q.assessment_id
        FROM questions q
        LEFT JOIN assessments a
            ON q.assessment_id = a.assessment_id
        WHERE a.assessment_id IS NULL
        """
    ),
    (
        "ENROLLMENTS WITHOUT VALID STUDENTS",
        """
        SELECT e.student_id, e.course_id
        FROM enrollments e
        LEFT JOIN students s
            ON e.student_id = s.student_id
        WHERE s.student_id IS NULL
        """
    ),
    (
        "REGRADES WITHOUT MATCHING RESPONSES",
        """
        SELECT
            g.regrade_id,
            g.student_id,
            g.question_id
        FROM regrades g
        WHERE NOT EXISTS (
            SELECT 1
            FROM responses r
            WHERE r.student_id = g.student_id
              AND r.question_id = g.question_id
        )
        """
    )
]

for title, query in orphan_checks:
    run_check(f"DQ08 - {title}", query)


# DQ09: Multiple-choice scoring inconsistencies
# These are candidates for investigation, not automatic corrections.

run_check(
    "DQ09 - MULTIPLE CHOICE SCORING INCONSISTENCIES",
    """
    SELECT
        r.response_id,
        r.student_id,
        q.question_id,
        q.topic,
        r.answer,
        q.answer_key,
        r.score AS recorded_score,
        CASE
            WHEN LOWER(TRIM(r.answer)) =
                 LOWER(TRIM(q.answer_key))
            THEN q.points
            ELSE 0
        END AS expected_score
    FROM responses r
    JOIN questions q
        ON r.question_id = q.question_id
    WHERE q.kind = 'multiple_choice'
      AND r.score IS NOT NULL
      AND q.answer_key IS NOT NULL
      AND r.score <> CASE
            WHEN LOWER(TRIM(r.answer)) =
                 LOWER(TRIM(q.answer_key))
            THEN q.points
            ELSE 0
        END
    ORDER BY q.question_id, r.student_id
    """
)


# DQ10: Compare latest regrade with stored response

run_check(
    "DQ10 - REGRADE SCORE COMPARISON",
    f"""
    WITH latest_regrades AS (
        SELECT *,
            ROW_NUMBER() OVER (
                PARTITION BY student_id, question_id
                ORDER BY regraded_at DESC, regrade_id DESC
            ) AS rn
        FROM regrades
        WHERE regraded_at <= TIMESTAMP '{EXPORT_TIME}'
    )
    SELECT
        g.regrade_id,
        g.student_id,
        g.question_id,
        r.response_id,
        r.score AS stored_score,
        g.old_score,
        g.new_score,
        g.regraded_at,
        CASE
            WHEN r.score = g.new_score
                THEN 'Already applied'
            WHEN r.score = g.old_score
                THEN 'Regrade not reflected'
            ELSE 'Needs investigation'
        END AS regrade_status
    FROM latest_regrades g
    JOIN responses r
        ON g.student_id = r.student_id
       AND g.question_id = r.question_id
    WHERE g.rn = 1
    ORDER BY g.student_id, g.question_id
    """
)


# DQ11: Inconsistent grading status

run_check(
    "DQ11 - RESPONSE GRADING STATUS MISMATCH",
    """
    SELECT
        response_id,
        student_id,
        question_id,
        score,
        graded_at
    FROM responses
    WHERE (score IS NULL AND graded_at IS NOT NULL)
       OR (score IS NOT NULL AND graded_at IS NULL)
    """
)

run_check(
    "DQ11 - ASSIGNMENT GRADING STATUS MISMATCH",
    """
    SELECT
        submission_id,
        student_id,
        assessment_id,
        score,
        graded_at
    FROM assignment_submissions
    WHERE (score IS NULL AND graded_at IS NOT NULL)
       OR (score IS NOT NULL AND graded_at IS NULL)
    """
)


# DQ12: Invalid timestamps

run_check(
    "DQ12 - RESPONSES GRADED BEFORE SUBMISSION",
    """
    SELECT
        response_id,
        student_id,
        question_id,
        submitted_at,
        graded_at
    FROM responses
    WHERE graded_at < submitted_at
       OR submitted_at IS NULL
    """
)

run_check(
    "DQ12 - ASSIGNMENTS GRADED BEFORE SUBMISSION",
    """
    SELECT
        submission_id,
        student_id,
        assessment_id,
        submitted_at,
        graded_at
    FROM assignment_submissions
    WHERE graded_at < submitted_at
       OR submitted_at IS NULL
    """
)

run_check(
    "DQ12 - INVALID REGRADE TIMESTAMPS",
    """
    SELECT *
    FROM regrades
    WHERE regraded_at < requested_at
    """
)


# DQ13: Records after export time

run_check(
    "DQ13 - RESPONSES AFTER EXPORT TIME",
    f"""
    SELECT
        response_id,
        student_id,
        question_id,
        submitted_at,
        graded_at
    FROM responses
    WHERE submitted_at > TIMESTAMP '{EXPORT_TIME}'
       OR graded_at > TIMESTAMP '{EXPORT_TIME}'
    """
)

run_check(
    "DQ13 - ASSIGNMENTS AFTER EXPORT TIME",
    f"""
    SELECT
        submission_id,
        student_id,
        assessment_id,
        submitted_at,
        graded_at
    FROM assignment_submissions
    WHERE submitted_at > TIMESTAMP '{EXPORT_TIME}'
       OR graded_at > TIMESTAMP '{EXPORT_TIME}'
    """
)

run_check(
    "DQ13 - REGRADES AFTER EXPORT TIME",
    f"""
    SELECT *
    FROM regrades
    WHERE regraded_at > TIMESTAMP '{EXPORT_TIME}'
       OR requested_at > TIMESTAMP '{EXPORT_TIME}'
    """
)


# DQ14: Incomplete assessment attempts

run_check(
    "DQ14 - INCOMPLETE QUIZ OR MIDTERM ATTEMPTS",
    """
    WITH expected_questions AS (
        SELECT
            assessment_id,
            COUNT(*) AS expected_count
        FROM questions
        GROUP BY assessment_id
    )
    SELECT
        r.student_id,
        q.assessment_id,
        r.submitted_at,
        COUNT(DISTINCT r.question_id) AS answered_questions,
        e.expected_count
    FROM responses r
    JOIN questions q
        ON r.question_id = q.question_id
    JOIN expected_questions e
        ON q.assessment_id = e.assessment_id
    GROUP BY
        r.student_id,
        q.assessment_id,
        r.submitted_at,
        e.expected_count
    HAVING COUNT(DISTINCT r.question_id) < e.expected_count
    ORDER BY r.student_id, q.assessment_id
    """
)


# DQ15: Late submissions
# Late submissions are expected grading conditions, not necessarily defects.

run_check(
    "DQ15 - LATE ASSIGNMENT SUBMISSIONS",
    """
    SELECT
        s.submission_id,
        s.student_id,
        s.assessment_id,
        a.due_at,
        s.submitted_at,
        s.score,
        CEIL(
            EPOCH(s.submitted_at - a.due_at) / 86400.0
        ) AS days_late,
        LEAST(
            50,
            CEIL(
                EPOCH(s.submitted_at - a.due_at) / 86400.0
            ) * 10
        ) AS penalty_percent
    FROM assignment_submissions s
    JOIN assessments a
        ON s.assessment_id = a.assessment_id
    WHERE s.submitted_at > a.due_at
    ORDER BY days_late DESC, s.student_id
    """
)

run_check(
    "DQ15 - LATE QUIZ OR MIDTERM SUBMISSIONS",
    """
    SELECT DISTINCT
        r.student_id,
        a.assessment_id,
        a.due_at,
        r.submitted_at,
        CEIL(
            EPOCH(r.submitted_at - a.due_at) / 86400.0
        ) AS days_late
    FROM responses r
    JOIN questions q
        ON r.question_id = q.question_id
    JOIN assessments a
        ON q.assessment_id = a.assessment_id
    WHERE r.submitted_at > a.due_at
    ORDER BY days_late DESC, r.student_id
    """
)


# DQ16: Ungraded assessments

run_check(
    "DQ16 - UNGRADED QUIZ OR MIDTERM RESPONSES",
    """
    SELECT
        r.response_id,
        r.student_id,
        q.assessment_id,
        r.question_id,
        r.submitted_at,
        r.score,
        r.graded_at
    FROM responses r
    JOIN questions q
        ON r.question_id = q.question_id
    WHERE r.score IS NULL
       OR r.graded_at IS NULL
    ORDER BY r.student_id, q.assessment_id
    """
)

run_check(
    "DQ16 - UNGRADED ASSIGNMENTS",
    """
    SELECT
        submission_id,
        student_id,
        assessment_id,
        submitted_at,
        score,
        graded_at
    FROM assignment_submissions
    WHERE score IS NULL
       OR graded_at IS NULL
    ORDER BY student_id, assessment_id
    """
)


# DQ17: Missing overdue assessments for active students

run_check(
    "DQ17 - MISSING OVERDUE ASSESSMENTS",
    f"""
    SELECT
        e.student_id,
        a.assessment_id,
        a.category,
        a.due_at
    FROM enrollments e
    CROSS JOIN assessments a
    WHERE e.status = 'active'
      AND a.due_at < TIMESTAMP '{EXPORT_TIME}'
      AND (
          (
              a.category = 'assignment'
              AND NOT EXISTS (
                  SELECT 1
                  FROM assignment_submissions s
                  WHERE s.student_id = e.student_id
                    AND s.assessment_id = a.assessment_id
                    AND s.submitted_at <= TIMESTAMP '{EXPORT_TIME}'
              )
          )
          OR
          (
              a.category IN ('quiz', 'midterm')
              AND NOT EXISTS (
                  SELECT 1
                  FROM responses r
                  JOIN questions q
                    ON r.question_id = q.question_id
                  WHERE r.student_id = e.student_id
                    AND q.assessment_id = a.assessment_id
                    AND r.submitted_at <= TIMESTAMP '{EXPORT_TIME}'
              )
          )
      )
    ORDER BY e.student_id, a.due_at
    """
)


# DQ18: Question performance
# Preliminary statistics using raw scores, before deduplication
# and regrade resolution.

run_check(
    "DQ18 - QUESTION PERFORMANCE ANALYSIS (RAW DATA)",
    f"""
    SELECT
        q.question_id,
        q.assessment_id,
        q.topic,
        q.answer_key,
        COUNT(r.score) AS graded_responses,
        COUNT(DISTINCT r.student_id) AS distinct_students,
        ROUND(AVG(r.score), 2) AS average_score,
        q.points AS maximum_score,
        ROUND(
            AVG(r.score) * 100.0 / NULLIF(q.points, 0),
            2
        ) AS average_percentage
    FROM questions q
    JOIN responses r
        ON q.question_id = r.question_id
    JOIN enrollments e
        ON r.student_id = e.student_id
    WHERE r.score IS NOT NULL
      AND e.status = 'active'
      AND r.submitted_at <= TIMESTAMP '{EXPORT_TIME}'
      AND r.graded_at <= TIMESTAMP '{EXPORT_TIME}'
    GROUP BY
        q.question_id,
        q.assessment_id,
        q.topic,
        q.answer_key,
        q.points
    ORDER BY average_percentage
    """
)


con.close()

print("\n" + "=" * 90)
print("DATA QUALITY INVESTIGATION COMPLETED")
print("=" * 90)