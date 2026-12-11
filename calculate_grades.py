import argparse
import csv
import json
import math

from collections import defaultdict
from datetime import datetime
from pathlib import Path

import duckdb


# ==========================================================
# CONFIGURATION
# ==========================================================

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "data" / "gradebook.duckdb"

AS_OF = datetime(2026, 11, 20, 12, 0, 0)

CATEGORY_WEIGHTS = {
    "quiz": 0.30,
    "assignment": 0.40,
    "midterm": 0.30
}


parser = argparse.ArgumentParser(
    description="Calculate explainable CS115 grades"
)

parser.add_argument(
    "--late-penalty",
    type=float,
    default=0.10,
    help="Daily late penalty as a fraction of possible points"
)

parser.add_argument(
    "--max-penalty",
    type=float,
    default=0.50,
    help="Maximum late penalty"
)

parser.add_argument(
    "--no-drop",
    action="store_true",
    help="Disable the lowest quiz drop rule"
)

parser.add_argument(
    "--output-dir",
    type=Path,
    default=ROOT,
    help="Directory for generated grade files"
)

args = parser.parse_args()

if not 0 <= args.late_penalty <= 1:
    parser.error("Late penalty must be between 0 and 1")

if not 0 <= args.max_penalty <= 1:
    parser.error("Maximum penalty must be between 0 and 1")

args.output_dir.mkdir(parents=True, exist_ok=True)


# ==========================================================
# DATABASE CONNECTION
# ==========================================================

con = duckdb.connect(
    str(DB_PATH),
    read_only=True
)

con.execute("SET TimeZone = 'UTC'").fetchall()


def fetch_rows(query, parameters=None):

    result = con.execute(query, parameters or [])

    columns = [
        column[0]
        for column in result.description
    ]

    rows = result.fetchall()

    return [
        dict(zip(columns, row))
        for row in rows
    ]


# ==========================================================
# LOAD SOURCE DATA
# ==========================================================

students = fetch_rows(
    """
    SELECT student_id, section
    FROM enrollments
    WHERE status = 'active'
      AND enrolled_at <= ?
    ORDER BY student_id
    """,
    [AS_OF]
)

assessments = fetch_rows(
    """
    SELECT *
    FROM assessments
    ORDER BY due_at, assessment_id
    """
)

questions = fetch_rows(
    """
    SELECT *
    FROM questions
    ORDER BY assessment_id, number
    """
)

responses = fetch_rows(
    """
    SELECT *
    FROM responses
    WHERE submitted_at <= ?
    ORDER BY student_id, question_id,
             graded_at DESC NULLS LAST,
             response_id DESC
    """,
    [AS_OF]
)

submissions = fetch_rows(
    """
    SELECT *
    FROM assignment_submissions
    WHERE submitted_at <= ?
    ORDER BY student_id, assessment_id
    """,
    [AS_OF]
)

regrades = fetch_rows(
    """
    SELECT *
    FROM regrades
    WHERE regraded_at <= ?
    ORDER BY regraded_at DESC, regrade_id DESC
    """,
    [AS_OF]
)

con.close()


# ==========================================================
# ORGANIZE SOURCE DATA
# ==========================================================

questions_by_assessment = defaultdict(list)

for question in questions:

    questions_by_assessment[
        question["assessment_id"]
    ].append(question)


response_versions = defaultdict(list)

for response in responses:

    key = (
        response["student_id"],
        response["question_id"]
    )

    response_versions[key].append(response)


latest_regrades = {}

for regrade in regrades:

    key = (
        regrade["student_id"],
        regrade["question_id"]
    )

    latest_regrades.setdefault(key, regrade)


assignment_lookup = {}

for submission in submissions:

    key = (
        submission["student_id"],
        submission["assessment_id"]
    )

    if key in assignment_lookup:

        raise ValueError(
            f"Unexpected multiple assignment submissions: {key}"
        )

    assignment_lookup[key] = submission


# ==========================================================
# RESOLVE QUESTION RESPONSE VERSIONS
# ==========================================================

def resolve_response(student_id, question_id):

    key = (student_id, question_id)

    versions = response_versions.get(key, [])

    if not versions:
        return None

    submission_times = {
        row["submitted_at"]
        for row in versions
    }

    if len(submission_times) > 1:

        raise ValueError(
            f"Multiple assessment attempts require review: {key}"
        )

    eligible_versions = [
        row for row in versions
        if row["graded_at"] is None
        or row["graded_at"] <= AS_OF
    ]

    selected = dict(
        eligible_versions[0]
        if eligible_versions
        else versions[0]
    )

    if (
        selected["graded_at"] is not None
        and selected["graded_at"] > AS_OF
    ):
        selected["score"] = None
        selected["graded_at"] = None

    selected["superseded_ids"] = [
        row["response_id"]
        for row in versions
        if row["response_id"] != selected["response_id"]
    ]

    selected["regrade_id"] = None

    regrade = latest_regrades.get(key)

    if regrade:

        if (
            selected["graded_at"] is None
            or regrade["regraded_at"] >= selected["graded_at"]
        ):

            selected["score"] = regrade["new_score"]
            selected["graded_at"] = regrade["regraded_at"]
            selected["regrade_id"] = regrade["regrade_id"]

    return selected


# ==========================================================
# LATE PENALTY CALCULATION
# ==========================================================

def calculate_late_penalty(
    submitted_at,
    due_at,
    possible_points
):

    seconds_late = (
        submitted_at - due_at
    ).total_seconds()

    days_late = max(
        0,
        math.ceil(seconds_late / 86400)
    )

    penalty_rate = min(
        days_late * args.late_penalty,
        args.max_penalty
    )

    penalty_points = (
        possible_points * penalty_rate
    )

    return days_late, penalty_points


# ==========================================================
# CALCULATE INDIVIDUAL ASSESSMENTS
# ==========================================================

def calculate_assessment(student_id, assessment):

    assessment_id = assessment["assessment_id"]
    category = assessment["category"]
    possible = float(assessment["points_possible"])
    due_at = assessment["due_at"]

    trace = {
        "student_id": student_id,
        "assessment_id": assessment_id,
        "category": category,
        "due_at": due_at.isoformat(),
        "submitted_at": None,
        "raw_score": None,
        "possible_points": possible,
        "days_late": 0,
        "penalty_points": 0,
        "adjusted_score": None,
        "status": None,
        "reason": "",
        "source_ids": [],
        "superseded_ids": [],
        "regrade_ids": [],
        "pending_question_ids": []
    }

    # ------------------------------------------------------
    # Assignments
    # ------------------------------------------------------

    if category == "assignment":

        submission = assignment_lookup.get(
            (student_id, assessment_id)
        )

        if submission is None:

            if due_at < AS_OF:

                trace["raw_score"] = 0
                trace["adjusted_score"] = 0
                trace["status"] = "missing"
                trace["reason"] = "Overdue without submission"

            else:

                trace["status"] = "upcoming"
                trace["reason"] = "Deadline has not passed"

            return trace

        trace["source_ids"] = [
            submission["submission_id"]
        ]

        submitted_at = submission["submitted_at"]

        trace["submitted_at"] = submitted_at.isoformat()

        if (
            submission["score"] is None
            or submission["graded_at"] is None
            or submission["graded_at"] > AS_OF
        ):

            trace["status"] = "pending"
            trace["reason"] = "Assignment not fully graded"

            return trace

        raw_score = float(submission["score"])

    # ------------------------------------------------------
    # Quizzes and midterm
    # ------------------------------------------------------

    else:

        expected_questions = questions_by_assessment[
            assessment_id
        ]

        selected_responses = []

        missing_questions = []

        for question in expected_questions:

            response = resolve_response(
                student_id,
                question["question_id"]
            )

            if response is None:

                missing_questions.append(
                    question["question_id"]
                )

            else:

                selected_responses.append(response)

        if not selected_responses:

            if due_at < AS_OF:

                trace["raw_score"] = 0
                trace["adjusted_score"] = 0
                trace["status"] = "missing"
                trace["reason"] = "Overdue without submission"

            else:

                trace["status"] = "upcoming"
                trace["reason"] = "Deadline has not passed"

            return trace

        submitted_at = max(
            response["submitted_at"]
            for response in selected_responses
        )

        trace["submitted_at"] = submitted_at.isoformat()

        trace["source_ids"] = [
            response["response_id"]
            for response in selected_responses
        ]

        trace["superseded_ids"] = [
            response_id
            for response in selected_responses
            for response_id in response["superseded_ids"]
        ]

        trace["regrade_ids"] = [
            response["regrade_id"]
            for response in selected_responses
            if response["regrade_id"] is not None
        ]

        pending_questions = [
            response["question_id"]
            for response in selected_responses
            if response["score"] is None
            or response["graded_at"] is None
        ]

        trace["pending_question_ids"] = (
            pending_questions + missing_questions
        )

        if trace["pending_question_ids"]:

            trace["status"] = "pending"

            trace["reason"] = (
                "Assessment contains ungraded or missing questions"
            )

            return trace

        raw_score = sum(
            float(response["score"])
            for response in selected_responses
        )

    # ------------------------------------------------------
    # Apply late penalty
    # ------------------------------------------------------

    if not 0 <= raw_score <= possible:

        raise ValueError(
            f"Invalid assessment score: "
            f"{student_id}, {assessment_id}, {raw_score}"
        )

    days_late, penalty_points = calculate_late_penalty(
        submitted_at,
        due_at,
        possible
    )

    adjusted_score = max(
        0,
        raw_score - penalty_points
    )

    trace["raw_score"] = raw_score
    trace["days_late"] = days_late
    trace["penalty_points"] = penalty_points
    trace["adjusted_score"] = adjusted_score
    trace["status"] = "included"

    trace["reason"] = (
        "Late penalty applied"
        if days_late > 0
        else "Fully graded assessment"
    )

    return trace


# ==========================================================
# CALCULATE STUDENT GRADES
# ==========================================================

all_traces = []
final_grades = []

COUNTING_STATUSES = {
    "included",
    "missing"
}


for student in students:

    student_id = student["student_id"]

    student_traces = [
        calculate_assessment(
            student_id,
            assessment
        )
        for assessment in assessments
    ]

    # ------------------------------------------------------
    # Drop lowest eligible quiz
    # ------------------------------------------------------

    eligible_quizzes = [
        trace
        for trace in student_traces
        if trace["category"] == "quiz"
        and trace["status"] in COUNTING_STATUSES
    ]

    if not args.no_drop and len(eligible_quizzes) >= 2:

        lowest_quiz = min(
            eligible_quizzes,
            key=lambda trace: (
                trace["adjusted_score"]
                / trace["possible_points"],
                trace["assessment_id"]
            )
        )

        lowest_quiz["status"] = "dropped"

        lowest_quiz["reason"] = (
            "Lowest eligible quiz after late penalties"
        )

    # ------------------------------------------------------
    # Calculate category scores
    # ------------------------------------------------------

    category_results = {}

    for category, weight in CATEGORY_WEIGHTS.items():

        counting_items = [
            trace
            for trace in student_traces
            if trace["category"] == category
            and trace["status"] in COUNTING_STATUSES
        ]

        earned = sum(
            trace["adjusted_score"]
            for trace in counting_items
        )

        possible = sum(
            trace["possible_points"]
            for trace in counting_items
        )

        percentage = (
            earned / possible * 100
            if possible > 0
            else None
        )

        category_results[category] = {
            "earned": earned,
            "possible": possible,
            "percentage": percentage,
            "original_weight": weight,
            "effective_weight": 0,
            "contribution": 0
        }

    # ------------------------------------------------------
    # Redistribute weights for empty categories
    # ------------------------------------------------------

    total_active_weight = sum(
        result["original_weight"]
        for result in category_results.values()
        if result["percentage"] is not None
    )

    final_grade = None

    if total_active_weight > 0:

        final_grade = 0

        for result in category_results.values():

            if result["percentage"] is None:
                continue

            effective_weight = (
                result["original_weight"]
                / total_active_weight
            )

            contribution = (
                result["percentage"]
                * effective_weight
            )

            result["effective_weight"] = effective_weight
            result["contribution"] = contribution

            final_grade += contribution

    # ------------------------------------------------------
    # Create traceability information
    # ------------------------------------------------------

    traceability = {
        "as_of": AS_OF.isoformat() + "Z",
        "categories": category_results,
        "included": [
            trace["assessment_id"]
            for trace in student_traces
            if trace["status"] in COUNTING_STATUSES
        ],
        "missing": [
            trace["assessment_id"]
            for trace in student_traces
            if trace["status"] == "missing"
        ],
        "pending": [
            trace["assessment_id"]
            for trace in student_traces
            if trace["status"] == "pending"
        ],
        "dropped": [
            trace["assessment_id"]
            for trace in student_traces
            if trace["status"] == "dropped"
        ],
        "upcoming": [
            trace["assessment_id"]
            for trace in student_traces
            if trace["status"] == "upcoming"
        ],
        "rules": {
            "daily_late_penalty": args.late_penalty,
            "maximum_late_penalty": args.max_penalty,
            "drop_lowest_quiz": not args.no_drop
        },
        "detail_file": "grade_trace.csv",
        "student_id": student_id
    }

    final_grades.append({
        "student_id": student_id,
        "grade": (
            f"{final_grade:.2f}"
            if final_grade is not None
            else ""
        ),
        "traceability": json.dumps(
            traceability,
            separators=(",", ":")
        )
    })

    all_traces.extend(student_traces)


# ==========================================================
# WRITE GRADES.CSV
# ==========================================================

grades_path = args.output_dir / "grades.csv"

with open(
    grades_path,
    "w",
    newline="",
    encoding="utf-8"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=[
            "student_id",
            "grade",
            "traceability"
        ]
    )

    writer.writeheader()
    writer.writerows(final_grades)


# ==========================================================
# WRITE DETAILED GRADE TRACE
# ==========================================================

trace_path = args.output_dir / "grade_trace.csv"

with open(
    trace_path,
    "w",
    newline="",
    encoding="utf-8"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=list(all_traces[0].keys())
    )

    writer.writeheader()

    for trace in all_traces:

        row = dict(trace)

        for field, value in row.items():

            if isinstance(value, list):

                row[field] = json.dumps(value)

        writer.writerow(row)


# ==========================================================
# DISPLAY RESULTS
# ==========================================================

print("\n" + "=" * 70)
print("GRADE CALCULATION COMPLETED")
print("=" * 70)

print(f"Active students: {len(students)}")
print(f"Grades generated: {len(final_grades)}")
print(f"Assessment trace records: {len(all_traces)}")

print(f"\nGrades file: {grades_path}")
print(f"Trace file: {trace_path}")

print("\nTARGET STUDENT GRADES")
print("-" * 40)

target_students = {
    "s1004",
    "s1007",
    "s1012",
    "s1018"
}

for grade in final_grades:

    if grade["student_id"] in target_students:

        print(
            f"{grade['student_id']}: "
            f"{grade['grade']}%"
        )

print("\nASSESSMENT STATUS SUMMARY")
print("-" * 40)

status_counts = defaultdict(int)

for trace in all_traces:

    status_counts[trace["status"]] += 1

for status, count in sorted(status_counts.items()):

    print(f"{status:15} {count}")

print("\nOriginal database was not modified.")