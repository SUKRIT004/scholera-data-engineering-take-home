import duckdb

# Connect to the database in read-only mode
# This ensures that the original data remains unchanged.
con = duckdb.connect(
    "data/gradebook.duckdb",
    read_only=True
)

# Set timezone according to the syllabus
con.execute("SET TimeZone = 'UTC'").fetchall()


# Reusable function to execute and display SQL queries
def run_query(title, query):
    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)

    result = con.execute(query)

    columns = [col[0] for col in result.description]
    rows = result.fetchall()

    print(" | ".join(columns))
    print("-" * 80)

    for row in rows:
        print(" | ".join(str(value) for value in row))

    print(f"\nTotal rows: {len(rows)}")


# 1. Display all available tables
run_query(
    "AVAILABLE TABLES",
    "SHOW TABLES"
)


# 2. Count records in each table
tables = [
    "students",
    "enrollments",
    "assessments",
    "questions",
    "responses",
    "assignment_submissions",
    "regrades"
]

print("\n" + "=" * 80)
print("TABLE RECORD COUNTS")
print("=" * 80)

for table in tables:
    count = con.execute(
        f"SELECT COUNT(*) FROM {table}"
    ).fetchall()[0][0]

    print(f"{table:25} {count}")


# 3. Enrollment status
run_query(
    "ENROLLMENT STATUS",
    """
    SELECT
        status,
        COUNT(*) AS student_count
    FROM enrollments
    GROUP BY status
    ORDER BY status
    """
)


# 4. Students by section and enrollment status
run_query(
    "STUDENTS BY SECTION AND STATUS",
    """
    SELECT
        section,
        status,
        COUNT(*) AS student_count
    FROM enrollments
    GROUP BY section, status
    ORDER BY section, status
    """
)


# 5. Assessment details
run_query(
    "ASSESSMENT DETAILS",
    """
    SELECT
        assessment_id,
        title,
        category,
        due_at,
        points_possible
    FROM assessments
    ORDER BY due_at
    """
)


# 6. Questions and total points by assessment
run_query(
    "QUESTIONS BY ASSESSMENT",
    """
    SELECT
        assessment_id,
        COUNT(*) AS question_count,
        SUM(points) AS total_question_points
    FROM questions
    GROUP BY assessment_id
    ORDER BY assessment_id
    """
)


# 7. Response grading status
run_query(
    "RESPONSE GRADING STATUS",
    """
    SELECT
        COUNT(*) AS total_responses,
        COUNT(score) AS responses_with_score,
        COUNT(*) - COUNT(score) AS responses_without_score,
        COUNT(graded_at) AS responses_with_graded_at
    FROM responses
    """
)


# 8. Assignment grading status
run_query(
    "ASSIGNMENT GRADING STATUS",
    """
    SELECT
        COUNT(*) AS total_submissions,
        COUNT(score) AS submissions_with_score,
        COUNT(*) - COUNT(score) AS submissions_without_score,
        COUNT(graded_at) AS submissions_with_graded_at
    FROM assignment_submissions
    """
)


# 9. Regrade history
run_query(
    "REGRADE HISTORY",
    """
    SELECT *
    FROM regrades
    ORDER BY student_id, question_id, regraded_at
    """
)


# 10. Topics covered in the course
run_query(
    "COURSE TOPICS",
    """
    SELECT
        topic,
        COUNT(*) AS question_count,
        SUM(points) AS total_points
    FROM questions
    GROUP BY topic
    ORDER BY topic
    """
)


# 11. Assessment points consistency
run_query(
    "ASSESSMENT POINTS CONSISTENCY",
    """
    SELECT
        a.assessment_id,
        a.title,
        a.points_possible AS assessment_points,
        SUM(q.points) AS question_points,
        a.points_possible - SUM(q.points) AS difference
    FROM assessments a
    JOIN questions q
        ON a.assessment_id = q.assessment_id
    GROUP BY
        a.assessment_id,
        a.title,
        a.points_possible
    ORDER BY a.assessment_id
    """
)


# 12. Assessment deadlines relative to export time
run_query(
    "ASSESSMENT DEADLINE STATUS",
    """
    SELECT
        assessment_id,
        title,
        category,
        due_at,
        CASE
            WHEN due_at <= TIMESTAMP '2026-11-20 12:00:00'
                THEN 'Due date passed'
            ELSE 'Upcoming'
        END AS deadline_status
    FROM assessments
    ORDER BY due_at
    """
)


# Close database connection
con.close()

print("\n" + "=" * 80)
print("DATA EXPLORATION COMPLETED SUCCESSFULLY")
print("=" * 80)