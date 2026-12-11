import csv
import json
from pathlib import Path
from collections import defaultdict
from statistics import mean, median

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


enrollments = read_csv(DATA / "enrollments.csv")
questions = read_csv(DATA / "questions.csv")
responses = read_csv(DATA / "responses.csv")
assessments = read_csv(DATA / "assessments.csv")
grades = read_csv(ROOT / "grades.csv")
traces = read_csv(ROOT / "grade_trace.csv")

active = {
    row["student_id"]: row
    for row in enrollments
    if row["status"] == "active"
}

question_lookup = {
    row["question_id"]: row
    for row in questions
}

assessment_lookup = {
    row["assessment_id"]: row
    for row in assessments
}

grade_lookup = {
    row["student_id"]: float(row["grade"])
    for row in grades
    if row["student_id"] in active
}

AS_OF = "2026-11-20 12:00:00"


def timestamp(value):
    return value.replace("T", " ")[:19]


# Retain the latest eligible graded response.
latest = {}

for row in responses:
    if row["student_id"] not in active:
        continue

    if not row["score"] or not row["graded_at"]:
        continue

    if timestamp(row["graded_at"]) > AS_OF:
        continue

    if timestamp(row["submitted_at"]) > AS_OF:
        continue

    key = (row["student_id"], row["question_id"])

    if key not in latest or (
        row["graded_at"], row["response_id"]
    ) > (
        latest[key]["graded_at"],
        latest[key]["response_id"]
    ):
        latest[key] = row


# Class-wide grade distribution.
values = list(grade_lookup.values())

print("=" * 70)
print("1. CLASS OVERVIEW")
print("=" * 70)

print("Active students:", len(active))
print("Students with grades:", len(values))
print(f"Mean grade: {mean(values):.2f}%")
print(f"Median grade: {median(values):.2f}%")

bands = [
    (90, 101),
    (80, 90),
    (70, 80),
    (60, 70),
    (50, 60),
    (0, 50),
]

for lower, upper in bands:
    count = sum(lower <= grade < upper for grade in values)
    print(f"{lower} to <{upper}: {count}")


# Topic-level learning performance.
topics = defaultdict(
    lambda: {
        "earned": 0,
        "possible": 0,
        "students": set(),
        "questions": set(),
        "responses": 0,
    }
)

question_stats = defaultdict(
    lambda: {
        "earned": 0,
        "possible": 0,
        "responses": 0,
    }
)

student_topics = defaultdict(
    lambda: defaultdict(lambda: [0, 0])
)

for row in latest.values():
    question = question_lookup[row["question_id"]]

    topic = question["topic"]
    score = float(row["score"])
    points = float(question["points"])
    student_id = row["student_id"]

    stats = topics[topic]

    stats["earned"] += score
    stats["possible"] += points
    stats["students"].add(student_id)
    stats["questions"].add(row["question_id"])
    stats["responses"] += 1

    qstats = question_stats[row["question_id"]]
    qstats["earned"] += score
    qstats["possible"] += points
    qstats["responses"] += 1

    student_topics[student_id][topic][0] += score
    student_topics[student_id][topic][1] += points


print("\n" + "=" * 70)
print("2. CLASS TOPIC PERFORMANCE")
print("=" * 70)

for topic, stats in sorted(
    topics.items(),
    key=lambda item: (
        item[1]["earned"] / item[1]["possible"]
    ),
):
    percentage = (
        100 * stats["earned"] / stats["possible"]
    )

    print(
        f"{topic}: {percentage:.2f}% | "
        f"Points={stats['earned']:.0f}/"
        f"{stats['possible']:.0f} | "
        f"Students={len(stats['students'])} | "
        f"Questions={len(stats['questions'])} | "
        f"Responses={stats['responses']}"
    )


# Questions with the weakest performance.
print("\n" + "=" * 70)
print("3. LOWEST-SCORING QUESTIONS")
print("=" * 70)

for question_id, stats in sorted(
    question_stats.items(),
    key=lambda item: (
        item[1]["earned"] / item[1]["possible"]
    ),
)[:10]:

    question = question_lookup[question_id]
    percentage = (
        100 * stats["earned"] / stats["possible"]
    )

    print(
        f"{question_id} | "
        f"{question['topic']} | "
        f"{percentage:.2f}% | "
        f"Responses={stats['responses']}"
    )


# Sensitivity analysis for suspicious question.
suspect = "quiz3_q4"
suspect_topic = question_lookup[suspect]["topic"]

topic_stats = topics[suspect_topic]
suspect_stats = question_stats[suspect]

adjusted_earned = (
    topic_stats["earned"] - suspect_stats["earned"]
)

adjusted_possible = (
    topic_stats["possible"] - suspect_stats["possible"]
)

print("\n" + "=" * 70)
print("4. SUSPICIOUS QUESTION SENSITIVITY")
print("=" * 70)

print("Question:", suspect)
print("Topic:", suspect_topic)

print(
    f"Topic performance including question: "
    f"{100 * topic_stats['earned'] / topic_stats['possible']:.2f}%"
)

print(
    f"Topic performance excluding question: "
    f"{100 * adjusted_earned / adjusted_possible:.2f}%"
)

answer_distribution = defaultdict(int)

for row in latest.values():
    if row["question_id"] == suspect:
        answer_distribution[row["answer"]] += 1

print("Answer distribution:", dict(answer_distribution))


# Assessment-level operational issues.
print("\n" + "=" * 70)
print("5. PENDING ASSESSMENTS")
print("=" * 70)

for row in traces:
    if row["status"] == "pending":
        print(
            row["student_id"],
            row["assessment_id"],
            row.get("pending_question_ids", ""),
            row.get("source_ids", ""),
        )


print("\n" + "=" * 70)
print("6. MISSING OVERDUE ASSESSMENTS")
print("=" * 70)

missing_students = set()

for row in traces:
    missing = row["status"] == "missing"

    dropped_missing = (
        row["status"] == "dropped"
        and not json.loads(row["source_ids"] or "[]")
        and float(row["adjusted_score"] or 0) == 0
    )

    if missing or dropped_missing:
        missing_students.add(row["student_id"])

        print(
            row["student_id"],
            row["assessment_id"],
            row["status"],
        )


# Students who may benefit from academic support.
print("\n" + "=" * 70)
print("7. ACADEMIC SUPPORT CANDIDATES")
print("=" * 70)

pending_students = {
    row["student_id"]
    for row in traces
    if row["status"] == "pending"
}

for student_id, grade in sorted(grade_lookup.items()):

    if grade >= 60:
        continue

    print(f"\n{student_id}: {grade:.2f}%")

    if student_id in pending_students:
        print("  Note: Pending grading may affect current grade.")

    if student_id in missing_students:
        print("  Note: Missing overdue assessment.")

    weak_topics = []

    for topic, (earned, possible) in (
        student_topics[student_id].items()
    ):
        if possible >= 6:
            percentage = 100 * earned / possible

            if percentage < 50:
                weak_topics.append(
                    (percentage, topic, earned, possible)
                )

    for percentage, topic, earned, possible in sorted(
        weak_topics
    )[:3]:

        print(
            f"  {topic}: {percentage:.2f}% "
            f"({earned:.0f}/{possible:.0f})"
        )


# Section-level aggregates.
print("\n" + "=" * 70)
print("8. SECTION-LEVEL PERFORMANCE")
print("=" * 70)

sections = defaultdict(list)

for student_id, grade in grade_lookup.items():
    section = active[student_id]["section"]
    sections[section].append(grade)

for section, section_grades in sorted(sections.items()):
    print(
        f"Section {section}: "
        f"Students={len(section_grades)} | "
        f"Mean={mean(section_grades):.2f}% | "
        f"Median={median(section_grades):.2f}%"
    )

print("\nAnalysis completed successfully.")
