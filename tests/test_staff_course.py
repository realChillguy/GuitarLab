"""Question and milestone checks for the guided key-signature course."""

from pathlib import Path
import random
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from staff_course import (
    StaffCourseProgress,
    REQUIRED_STREAK,
    SIGNATURE_WORDS,
    SIGNATURE_MNEMONIC,
    THIRDS_MNEMONIC,
    staff_course_question,
    staff_course_lesson_text,
)
from curriculum import (
    FLATS,
    SHARPS,
    THIRDS,
    SIGNATURES,
    STAFF_KEYS,
    signature_notes,
    key_scale,
    triad,
)
from training_modes import StaffCourseLesson


class StaffCourseTests(unittest.TestCase):
    def test_mnemonic_initials_match_accidental_orders_and_reverse_correctly(self):
        self.assertEqual("".join(word[0] for word in SIGNATURE_WORDS), FLATS)
        self.assertEqual("".join(word[0] for word in SIGNATURE_MNEMONIC.split()), FLATS)
        self.assertEqual(FLATS[::-1], SHARPS)
        self.assertEqual("".join(word[0] for word in THIRDS_MNEMONIC.split()), THIRDS)

    def test_every_order_letter_can_be_asked_in_both_directions(self):
        for direction, order in [("flat", FLATS), ("sharp", SHARPS)]:
            for index, letter in enumerate(order):
                with (
                    patch("staff_course.random.choice", return_value=direction),
                    patch("staff_course.random.randrange", return_value=index),
                ):
                    question = staff_course_question(
                        StaffCourseLesson.SIGNATURE_ORDER, study=False
                    )
                self.assertEqual(question.answer, letter)
                self.assertEqual(question.meta["order_index"], index)

    def test_signature_rules_cover_all_sharp_and_flat_keys(self):
        for key, count in SIGNATURES.items():
            if count == 0:
                continue
            lesson = (
                StaffCourseLesson.SHARP_KEYS
                if count > 0
                else StaffCourseLesson.FLAT_KEYS
            )
            with patch("staff_course.random.choice", return_value=key):
                question = staff_course_question(lesson, study=False, streak=3)
            self.assertEqual(question.answer, key + " 大调")
            if count > 0 or count < -1:
                with patch("staff_course.random.choice", return_value=key):
                    question = staff_course_question(lesson, study=False, streak=0)
                index = count - 1 if count > 0 else abs(count) - 2
                self.assertEqual(question.answer, signature_notes(key)[index])

    def test_f_and_c_exceptions_are_taught_before_random_generalization(self):
        flat = staff_course_question(StaffCourseLesson.FLAT_KEYS, study=False, streak=1)
        self.assertEqual(flat.answer, "F 大调")
        self.assertIn("只有一个降号", flat.explanation)
        empty = staff_course_question(
            StaffCourseLesson.FLAT_KEYS, study=False, streak=2
        )
        self.assertEqual(empty.answer, "C 大调")
        self.assertIn("无升降号", empty.explanation)
        natural = staff_course_question(
            StaffCourseLesson.SCALE_SPELLING, study=False, streak=0
        )
        self.assertEqual(natural.meta["key"], "C")
        self.assertNotIn("♯", natural.answer)
        self.assertNotIn("♭", natural.answer)

    def test_scales_keep_correct_spelling_and_thirds_stack_from_the_root(self):
        for key in STAFF_KEYS:
            for degree in range(2, 8):
                with (
                    patch("staff_course.random.choice", return_value=key),
                    patch("staff_course.random.randint", return_value=degree),
                ):
                    question = staff_course_question(
                        StaffCourseLesson.SCALE_SPELLING, study=False, streak=1
                    )
                self.assertEqual(question.answer, key_scale(key)[degree - 1])
            for degree in range(1, 8):
                with (
                    patch("staff_course.random.choice", return_value=key),
                    patch("staff_course.random.randint", return_value=degree),
                ):
                    question = staff_course_question(
                        StaffCourseLesson.THIRDS_CYCLE, study=False, streak=1
                    )
                self.assertEqual(question.answer, " · ".join(triad(key, degree)[1]))

    def test_all_lessons_have_four_distinct_answers_and_an_explanation(self):
        random.seed(737)
        for lesson in StaffCourseLesson:
            self.assertTrue(staff_course_lesson_text(lesson))
            for study in (False, True):
                for streak in range(4):
                    for _ in range(12):
                        question = staff_course_question(
                            lesson, study=study, streak=streak
                        )
                        self.assertEqual(len(set(question.options)), 4)
                        self.assertEqual(question.options.count(question.answer), 1)
                        self.assertTrue(question.explanation)
                        self.assertIn(question.meta["key"], STAFF_KEYS)

    def test_milestones_require_three_consecutive_answers_and_persist(self):
        progress = StaffCourseProgress()
        progress.record_answer(True)
        progress.record_answer(False)
        self.assertEqual(progress.streak, 0)
        self.assertFalse(progress.mastered[0])
        for lesson in StaffCourseLesson:
            progress.lesson = lesson
            for _ in range(REQUIRED_STREAK):
                progress.record_answer(True)
            self.assertTrue(progress.mastered[lesson])
        restored = StaffCourseProgress.from_dict(progress.to_dict())
        self.assertEqual(restored.to_dict(), progress.to_dict())
        self.assertEqual(StaffCourseProgress.from_dict(None), StaffCourseProgress())
        self.assertEqual(StaffCourseProgress.from_dict({}), StaffCourseProgress())


if __name__ == "__main__":
    unittest.main()
