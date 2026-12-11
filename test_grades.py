import csv
import json
import unittest

from collections import Counter, defaultdict
from pathlib import Path

import duckdb


ROOT = Path(__file__).resolve().parent

GRADES_PATH = ROOT / "grades.csv"
TRACE_PATH = ROOT / "grade_trace.csv"
DB_PATH = ROOT / "data" / "gradebook.duckdb"


def read_csv(path):
    with open(path, encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


class GradeValidationTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.grades = read_csv(GRADES_PATH)
        cls.traces = read_csv(TRACE_PATH)

        cls.grade_lookup = {
            row["student_id"]: row
            for row in cls.grades
        }

        cls.trace_lookup = {
            (row["student_id"], row["assessment_id"]): row
            for row in cls.traces
        }

        cls.student_traces = defaultdict(list)

        for row in cls.traces:
            cls.student_traces[row["student_id"]].append(row)

        con = duckdb.connect(
            str(DB_PATH),
            read_only=True
        )

        cls.active_students = {
            row[0]
            for row in con.execute(
                """
                SELECT student_id
                FROM enrollments
                WHERE status = 'active'
                """
            ).fetchall()
        }

        cls.dropped_students = {
            row[0]
            for row in con.execute(
                """
                SELECT student_id
                FROM enrollments
                WHERE status = 'dropped'
                """
            ).fetchall()
        }

        con.close()

    # 1. All active students have grades

    def test_active_student_coverage(self):

        self.assertEqual(
            set(self.grade_lookup),
            self.active_students
        )

        self.assertEqual(len(self.grades), 49)

    # 2. Dropped students must not receive grades

    def test_dropped_students_excluded(self):

        self.assertFalse(
            set(self.grade_lookup)
            & self.dropped_students
        )

    # 3. No duplicate student grades

    def test_unique_student_grades(self):

        self.assertEqual(
            len(self.grades),
            len(self.grade_lookup)
        )

    # 4. Grades must be within valid bounds

    def test_grade_range(self):

        for row in self.grades:

            grade = float(row["grade"])

            self.assertGreaterEqual(grade, 0)
            self.assertLessEqual(grade, 100)

    # 5. Every active student has 11 assessment traces

    def test_trace_coverage(self):

        self.assertEqual(len(self.traces), 539)

        self.assertEqual(
            len(self.trace_lookup),
            len(self.traces)
        )

        for student_id in self.active_students:

            self.assertEqual(
                len(self.student_traces[student_id]),
                11
            )

    # 6. Independently calculated reference grades

    def test_reference_grades(self):

        expected = {
            "s1004": 73.27,
            "s1007": 87.27,
            "s1012": 72.71,
            "s1018": 52.90
        }

        for student_id, expected_grade in expected.items():

            with self.subTest(student=student_id):

                actual = float(
                    self.grade_lookup[student_id]["grade"]
                )

                self.assertAlmostEqual(
                    actual,
                    expected_grade,
                    places=2
                )

    # 7. Verify regrade handling for s1004

    def test_regrade_resolution(self):

        trace = self.trace_lookup[
            ("s1004", "midterm")
        ]

        self.assertEqual(
            float(trace["raw_score"]),
            37
        )

        source_ids = json.loads(trace["source_ids"])

        superseded_ids = json.loads(
            trace["superseded_ids"]
        )

        regrade_ids = json.loads(trace["regrade_ids"])

        self.assertIn("r001877", source_ids)
        self.assertNotIn("r000896", source_ids)
        self.assertIn("r000896", superseded_ids)
        self.assertIn("rg006", regrade_ids)

    # 8. Verify late assignment penalty

    def test_assignment_late_penalty(self):

        trace = self.trace_lookup[
            ("s1004", "hw2")
        ]

        self.assertEqual(
            int(trace["days_late"]),
            1
        )

        self.assertEqual(
            float(trace["raw_score"]),
            64
        )

        self.assertAlmostEqual(
            float(trace["penalty_points"]),
            10
        )

        self.assertAlmostEqual(
            float(trace["adjusted_score"]),
            54
        )

    # 9. Verify quiz drop after late penalty

    def test_quiz_drop_after_penalty(self):

        trace = self.trace_lookup[
            ("s1004", "quiz3")
        ]

        self.assertEqual(
            int(trace["days_late"]),
            4
        )

        self.assertAlmostEqual(
            float(trace["raw_score"]),
            10
        )

        self.assertAlmostEqual(
            float(trace["penalty_points"]),
            4
        )

        self.assertAlmostEqual(
            float(trace["adjusted_score"]),
            6
        )

        self.assertEqual(
            trace["status"],
            "dropped"
        )

    # 10. Verify exactly one quiz dropped per student

    def test_one_quiz_dropped(self):

        for student_id, traces in self.student_traces.items():

            dropped = [
                row for row in traces
                if row["status"] == "dropped"
            ]

            self.assertEqual(
                len(dropped),
                1,
                student_id
            )

            self.assertEqual(
                dropped[0]["category"],
                "quiz"
            )

    # 11. Verify pending midterm exclusion

    def test_pending_midterm(self):

        trace = self.trace_lookup[
            ("s1012", "midterm")
        ]

        self.assertEqual(
            trace["status"],
            "pending"
        )

        self.assertEqual(
            trace["adjusted_score"],
            ""
        )

        pending_questions = json.loads(
            trace["pending_question_ids"]
        )

        self.assertIn(
            "midterm_q9",
            pending_questions
        )

    # 12. Verify missing quiz is dropped

    def test_missing_quiz_drop(self):

        trace = self.trace_lookup[
            ("s1012", "quiz5")
        ]

        self.assertEqual(
            trace["status"],
            "dropped"
        )

        self.assertEqual(
            float(trace["adjusted_score"]),
            0
        )

        self.assertEqual(
            json.loads(trace["source_ids"]),
            []
        )

    # 13. Verify missing midterm counts as zero

    def test_missing_midterm(self):

        trace = self.trace_lookup[
            ("s1044", "midterm")
        ]

        self.assertEqual(
            trace["status"],
            "missing"
        )

        self.assertEqual(
            float(trace["adjusted_score"]),
            0
        )

        self.assertEqual(
            float(trace["possible_points"]),
            50
        )

    # 14. Verify ungraded assignment exclusion

    def test_pending_assignment(self):

        trace = self.trace_lookup[
            ("s1018", "hw3")
        ]

        self.assertEqual(
            trace["status"],
            "pending"
        )

        self.assertEqual(
            trace["adjusted_score"],
            ""
        )

    # 15. Verify weight redistribution

    def test_weight_redistribution(self):

        traceability = json.loads(
            self.grade_lookup["s1012"]["traceability"]
        )

        categories = traceability["categories"]

        self.assertIsNone(
            categories["midterm"]["percentage"]
        )

        self.assertAlmostEqual(
            categories["midterm"]["effective_weight"],
            0
        )

        self.assertAlmostEqual(
            categories["quiz"]["effective_weight"],
            3 / 7
        )

        self.assertAlmostEqual(
            categories["assignment"]["effective_weight"],
            4 / 7
        )

    # 16. Upcoming assessments must not count

    def test_upcoming_assessments(self):

        for student_id in self.active_students:

            for assessment_id in ["quiz6", "hw4"]:

                trace = self.trace_lookup[
                    (student_id, assessment_id)
                ]

                self.assertEqual(
                    trace["status"],
                    "upcoming"
                )

                self.assertEqual(
                    trace["adjusted_score"],
                    ""
                )

    # 17. Effective category weights sum to one

    def test_effective_weights(self):

        for row in self.grades:

            traceability = json.loads(
                row["traceability"]
            )

            categories = traceability["categories"]

            total_weight = sum(
                category["effective_weight"]
                for category in categories.values()
            )

            self.assertAlmostEqual(
                total_weight,
                1
            )

    # 18. Independently reconstruct grades from assessment traces

    def test_grade_reconstruction(self):

        weights = {
            "quiz": 0.30,
            "assignment": 0.40,
            "midterm": 0.30
        }

        for student_id, traces in self.student_traces.items():

            weighted_score = 0
            available_weight = 0

            for category, weight in weights.items():

                counting = [
                    row for row in traces
                    if row["category"] == category
                    and row["status"] in {
                        "included", "missing"
                    }
                ]

                earned = sum(
                    float(row["adjusted_score"])
                    for row in counting
                )

                possible = sum(
                    float(row["possible_points"])
                    for row in counting
                )

                if possible > 0:

                    weighted_score += (
                        earned / possible * 100 * weight
                    )

                    available_weight += weight

            reconstructed_grade = (
                weighted_score / available_weight
            )

            actual_grade = float(
                self.grade_lookup[student_id]["grade"]
            )

            self.assertAlmostEqual(
                actual_grade,
                reconstructed_grade,
                delta=0.005001,
                msg=student_id
            )

    # 19. Verify lowest quiz selection

    def test_lowest_quiz_selection(self):

        for student_id, traces in self.student_traces.items():

            quizzes = [
                row for row in traces
                if row["category"] == "quiz"
                and row["status"] in {
                    "included", "missing", "dropped"
                }
            ]

            dropped = next(
                row for row in quizzes
                if row["status"] == "dropped"
            )

            dropped_percentage = (
                float(dropped["adjusted_score"])
                / float(dropped["possible_points"])
            )

            for quiz in quizzes:

                percentage = (
                    float(quiz["adjusted_score"])
                    / float(quiz["possible_points"])
                )

                self.assertLessEqual(
                    dropped_percentage,
                    percentage + 1e-9,
                    student_id
                )

    # 20. Verify assessment status totals

    def test_status_counts(self):

        actual = Counter(
            row["status"]
            for row in self.traces
        )

        expected = {
            "dropped": 49,
            "included": 375,
            "missing": 5,
            "pending": 12,
            "upcoming": 98
        }

        self.assertEqual(
            dict(actual),
            expected
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)