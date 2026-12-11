import duckdb
from pathlib import Path

DB_PATH = (
    Path(__file__).resolve().parent
    / "data"
    / "gradebook.duckdb"
)

con = duckdb.connect(str(DB_PATH), read_only=True)

con.execute("SET TimeZone = 'UTC'").fetchall()


def run_query(title, query):
    print("\n" + "=" * 90)
    print(title)
    print("=" * 90)

    result = con.execute(query)
    columns = [col[0] for col in result.description]
    rows = result.fetchall()

    print(" | ".join(columns))
    print("-" * 90)

    for row in rows:
        print(" | ".join(str(value) for value in row))

    print(f"\nTotal rows: {len(rows)}")


# 1. Investigate the suspicious question's answer distribution

run_query(
    "SUSPICIOUS QUESTION - ANSWER DISTRIBUTION",
    """
    SELECT
        r.question_id,
        r.answer,
        q.answer_key,
        COUNT(*) AS student_count,
        AVG(r.score) AS average_score
    FROM responses r
    JOIN questions q
        ON r.question_id = q.question_id
    JOIN enrollments e
        ON r.student_id = e.student_id
    WHERE r.question_id = 'quiz3_q4'
      AND e.status = 'active'
    GROUP BY
        r.question_id,
        r.answer,
        q.answer_key
    ORDER BY student_count DESC
    """
)


# 2. Examine the suspicious question's metadata

run_query(
    "SUSPICIOUS QUESTION - METADATA",
    """
    SELECT *
    FROM questions
    WHERE question_id = 'quiz3_q4'
    """
)


# 3. Inspect both response versions for regraded questions

run_query(
    "REGRADED RESPONSE VERSIONS",
    """
    SELECT
        r.student_id,
        r.question_id,
        r.response_id,
        r.answer,
        r.score,
        r.submitted_at,
        r.graded_at,
        g.regrade_id,
        g.old_score,
        g.new_score,
        g.regraded_at
    FROM responses r
    JOIN regrades g
        ON r.student_id = g.student_id
       AND r.question_id = g.question_id
    ORDER BY
        r.student_id,
        r.question_id,
        r.graded_at
    """
)


# 4. Compare raw and deduplicated response counts

run_query(
    "RESPONSE COUNTS BEFORE AND AFTER DEDUPLICATION",
    """
    WITH ranked_responses AS (
        SELECT *,
            ROW_NUMBER() OVER (
                PARTITION BY student_id, question_id
                ORDER BY
                    graded_at DESC NULLS LAST,
                    response_id DESC
            ) AS rn
        FROM responses
    )
    SELECT
        COUNT(*) AS original_rows,
        COUNT(*) FILTER (
            WHERE rn = 1
        ) AS deduplicated_rows,
        COUNT(*) FILTER (
            WHERE rn > 1
        ) AS superseded_rows
    FROM ranked_responses
    """
)


# 5. Enrollment status of students required by the assignment

run_query(
    "TARGET STUDENT ENROLLMENT STATUS",
    """
    SELECT
        student_id,
        section,
        status,
        enrolled_at,
        dropped_at
    FROM enrollments
    WHERE student_id IN (
        's1004',
        's1012',
        's1007',
        's1018'
    )
    ORDER BY student_id
    """
)


# 6. Question-level evidence for target students

run_query(
    "TARGET STUDENTS - QUESTION RESPONSES",
    """
    SELECT
        r.student_id,
        q.assessment_id,
        q.question_id,
        q.topic,
        r.response_id,
        r.score,
        q.points AS possible_points,
        r.submitted_at,
        r.graded_at
    FROM responses r
    JOIN questions q
        ON r.question_id = q.question_id
    WHERE r.student_id IN (
        's1004',
        's1012',
        's1007',
        's1018'
    )
    ORDER BY
        r.student_id,
        q.assessment_id,
        q.question_id,
        r.graded_at
    """
)


# 7. Assignment evidence for target students

run_query(
    "TARGET STUDENTS - ASSIGNMENT SUBMISSIONS",
    """
    SELECT
        s.student_id,
        s.submission_id,
        s.assessment_id,
        a.title,
        s.score,
        a.points_possible,
        a.due_at,
        s.submitted_at,
        s.graded_at
    FROM assignment_submissions s
    JOIN assessments a
        ON s.assessment_id = a.assessment_id
    WHERE s.student_id IN (
        's1004',
        's1012',
        's1007',
        's1018'
    )
    ORDER BY
        s.student_id,
        a.due_at
    """
)


# 8. Verify whether upcoming assessments have submissions

run_query(
    "UPCOMING ASSESSMENT SUBMISSIONS",
    """
    SELECT
        a.assessment_id,
        COUNT(r.response_id) AS response_count
    FROM assessments a
    LEFT JOIN questions q
        ON a.assessment_id = q.assessment_id
    LEFT JOIN responses r
        ON q.question_id = r.question_id
    WHERE a.category IN ('quiz', 'midterm')
      AND a.due_at >
          TIMESTAMP '2026-11-20 12:00:00'
    GROUP BY a.assessment_id

    UNION ALL

    SELECT
        a.assessment_id,
        COUNT(s.submission_id) AS response_count
    FROM assessments a
    LEFT JOIN assignment_submissions s
        ON a.assessment_id = s.assessment_id
    WHERE a.category = 'assignment'
      AND a.due_at >
          TIMESTAMP '2026-11-20 12:00:00'
    GROUP BY a.assessment_id
    """
)


# 9. Enrollment timing

run_query(
    "ENROLLMENT TIMING",
    """
    SELECT
        status,
        MIN(enrolled_at) AS earliest_enrollment,
        MAX(enrolled_at) AS latest_enrollment,
        COUNT(*) AS student_count
    FROM enrollments
    GROUP BY status
    """
)


con.close()

print("\n" + "=" * 90)
print("TARGETED INVESTIGATION COMPLETED")
print("=" * 90)
