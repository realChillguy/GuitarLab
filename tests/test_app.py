"""Regression checks for the refactored training flow.

These tests use Tk widgets and mute the audio player. They skip automatically
when Tk cannot open a display; pure theory/audio tests still run normally.
"""

import json
from pathlib import Path
import sys
import tempfile
import tkinter as tk
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import GuitarLab, RoundedButton, MODULES, STAGES, CHORD_AUDITION_LABELS
from curriculum import STAFF_STAGES
from training_modes import (
    TrainingMode,
    CagedStage,
    StaffStage,
    StaffCourseLesson,
    ChordPracticeMode,
    CHORD_MODE_LABELS,
)
from theory import CHORDS, TRIAD_QUALITIES, EMPTY_OPTION, PCS, note_name
from types import SimpleNamespace


class TrainingFlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            probe = tk.Tk()
            probe.destroy()
        except tk.TclError as error:
            raise unittest.SkipTest(f"Tk display unavailable: {error}")

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.data_path = Path(self.temporary.name) / "progress.json"
        self.player_patch = patch("app.Player")
        self.player = self.player_patch.start().return_value
        self.player.play.return_value = 1
        self.addCleanup(self.player_patch.stop)
        self.addCleanup(self.temporary.cleanup)
        self.app = GuitarLab(data_path=self.data_path)
        self.app.withdraw()
        self.addCleanup(self.app.close)

    def test_every_mode_scores_only_the_first_answer(self):
        for mode in TrainingMode:
            with self.subTest(mode=mode):
                self.app.switch_module(mode)
                question = self.app.question
                correct_index = question.options.index(question.answer)
                self.app.answer(correct_index)
                self.app.answer(correct_index)
                self.assertEqual(
                    self.app.stats[MODULES[mode]], {"total": 1, "correct": 1}
                )
                self.assertTrue(self.app.next_button.active)
                self.assertFalse(
                    any(button.active for button in self.app.answer_buttons)
                )
                self.app.new_question()
                self.assertFalse(self.app.answered)
                self.assertFalse(self.app.next_button.active)

    def test_every_caged_stage_supports_study_and_quiz(self):
        for stage in CagedStage:
            with self.subTest(stage=stage):
                self.app.stage_var.set(STAGES[stage])
                self.app.stage_changed()
                self.assertEqual(self.app.stage, stage)
                self.app.toggle_study()
                self.app.update_idletasks()
                self.assertTrue(self.app.study)
                self.assertTrue(self.app.lesson.winfo_manager())
                self.assertFalse(self.app.answers_frame.winfo_manager())
                self.app.toggle_study()
                self.app.update_idletasks()
                self.assertFalse(self.app.study)
                self.assertFalse(self.app.lesson.winfo_manager())
                self.assertTrue(self.app.answers_frame.winfo_manager())
                self.assertFalse(self.app.answered)

    def test_signature_quiz_hides_key_selector_and_playback(self):
        self.app.switch_module(TrainingMode.STAFF)
        self.assertEqual(self.app.staff_stage, StaffStage.KEY_SIGNATURE)
        self.assertFalse(self.app.staff_key_control.winfo_manager())
        self.assertFalse(self.app.play_button.active)
        self.app.play_question()
        self.player.play.assert_not_called()
        question = self.app.question
        self.app.answer(question.options.index(question.answer))
        self.app.play_question()
        self.player.play.assert_called_once()
        self.app.toggle_study()
        self.assertTrue(self.app.staff_key_control.winfo_manager())

    def test_staff_stages_keep_written_to_sounding_octave_conversion(self):
        self.app.switch_module(TrainingMode.STAFF)
        # The guided course chooses its own worked examples; selected-key
        # exercises keep the original C-flat notation/playback check.
        for stage in (
            StaffStage.KEY_SIGNATURE,
            StaffStage.SCALE_NOTES,
            StaffStage.SCALE_DEGREE,
        ):
            with self.subTest(stage=stage):
                self.app.staff_stage_var.set(STAFF_STAGES[stage])
                self.app.staff_context_changed()
                self.app.toggle_study()
                self.app.staff_key_var.set("C♭")
                self.app.staff_context_changed()
                self.app.draw_visual()
                self.app.play_question()
                events = self.player.play.call_args.args[0]
                self.assertEqual(
                    [notes[0] for notes, _ in events], [47, 49, 51, 52, 54, 56, 58, 59]
                )
                self.app.toggle_study()

    def test_chord_menu_fixes_root_and_limits_answers_to_four_triads(self):
        self.app.settings["chord_types"] = list(CHORDS)
        self.app.switch_module(TrainingMode.CHORD)
        self.assertTrue(self.app.chord_controls.winfo_manager())
        self.assertFalse(self.app.chord_root_control.winfo_manager())
        self.app.chord_mode_var.set(CHORD_MODE_LABELS[ChordPracticeMode.FIXED_ROOT])
        self.app.chord_root_var.set("F♯")
        self.app.chord_context_changed()
        self.assertTrue(self.app.chord_root_control.winfo_manager())
        for _ in range(12):
            self.assertEqual(self.app.question.notes[0], 66)
            self.assertEqual(set(self.app.question.options), set(TRIAD_QUALITIES))
            self.assertEqual(
                self.app._build_audio_events()[0][0], self.app.question.notes
            )
            self.app.new_question()
        self.app.chord_root_var.set("B♭")
        self.app.chord_context_changed()
        self.assertEqual(self.app.question.notes[0], 70)
        self.app.answer(self.app.question.options.index(self.app.question.answer))
        self.assertEqual(
            self.app.stats[MODULES[TrainingMode.CHORD]], {"total": 1, "correct": 1}
        )

    def test_chord_mode_switch_restores_selected_random_pool(self):
        self.app.settings["chord_types"] = list(CHORDS)
        self.app.switch_module(TrainingMode.CHORD)
        self.app.chord_mode_var.set(CHORD_MODE_LABELS[ChordPracticeMode.FIXED_ROOT])
        self.app.chord_context_changed()
        self.app.chord_mode_var.set(CHORD_MODE_LABELS[ChordPracticeMode.RANDOM])
        with patch("theory.random.choice", return_value="属七和弦"):
            self.app.chord_context_changed()
        self.assertEqual(self.app.question.answer, "属七和弦")
        self.assertFalse(self.app.chord_root_control.winfo_manager())
        self.assertEqual(set(self.app.settings["chord_types"]), set(CHORDS))
        self.app.switch_module(TrainingMode.INTERVAL)
        self.assertFalse(self.app.chord_controls.winfo_manager())

    def test_chord_mode_and_root_settings_survive_reload(self):
        self.app.switch_module(TrainingMode.CHORD)
        self.app.chord_mode_var.set(CHORD_MODE_LABELS[ChordPracticeMode.FIXED_ROOT])
        self.app.chord_root_var.set("A♭")
        self.app.chord_context_changed()
        self.app.chord_octave_scale.set(6)
        self.app.update_idletasks()
        self.app.settings["chord_mode"] = ChordPracticeMode.RANDOM.value
        self.app.settings["chord_root"] = "C"
        self.app.settings["chord_octave"] = 2
        self.app.load()
        self.assertEqual(self.app.chord_practice_mode, ChordPracticeMode.FIXED_ROOT)
        self.assertEqual(self.app.settings["chord_root"], "A♭")
        self.assertEqual(self.app.settings["chord_octave"], 6)
        self.assertEqual(self.app._generate_question().notes[0], 92)

    def test_fixed_root_slider_covers_five_octaves_and_matches_playback(self):
        self.app.switch_module(TrainingMode.CHORD)
        self.app.chord_mode_var.set(CHORD_MODE_LABELS[ChordPracticeMode.FIXED_ROOT])
        self.app.chord_context_changed()
        self.assertEqual(self.app.settings["chord_octave"], 4)
        self.assertEqual(self.app.question.notes[0], 60)
        for octave in range(2, 7):
            self.app.chord_octave_scale.set(octave)
            self.app.update_idletasks()
            for pitch_class, root_name in enumerate(PCS):
                with self.subTest(octave=octave, root=root_name):
                    self.app.chord_root_var.set(root_name)
                    self.app.chord_context_changed()
                    expected = 12 * (octave + 1) + pitch_class
                    self.assertEqual(self.app.question.notes[0], expected)
                    self.assertEqual(
                        self.app.chord_octave_text.get(), note_name(expected)
                    )
                    self.assertEqual(
                        self.app._build_audio_events()[0][0], self.app.question.notes
                    )
                    self.assertEqual(
                        set(self.app.question.options), set(TRIAD_QUALITIES)
                    )
        self.app.answer(self.app.question.options.index(self.app.question.answer))
        self.app.chord_octave_scale.set(4)
        self.app.update_idletasks()
        self.assertFalse(self.app.answered)
        self.assertFalse(self.app.next_button.active)

    def test_fixed_root_octave_does_not_change_random_practice(self):
        self.app.switch_module(TrainingMode.CHORD)
        self.assertFalse(self.app.chord_root_control.winfo_manager())
        original_question = self.app.question
        self.app.chord_octave_scale.set(6)
        self.app.update_idletasks()
        self.assertIs(self.app.question, original_question)
        with patch("theory.random.randint", return_value=48) as choose_root:
            question = self.app._generate_question()
        choose_root.assert_called_once_with(48, 59)
        self.assertEqual(question.notes[0], 48)

    def test_random_chord_x_slots_ignore_clicks_and_number_keys(self):
        total = 0
        for count in (1, 2, 3):
            with self.subTest(count=count):
                selected = list(CHORDS)[:count]
                self.app.settings["chord_types"] = selected
                self.app.switch_module(TrainingMode.CHORD)
                question = self.app.question
                for index, option in enumerate(question.options):
                    button = self.app.answer_buttons[index]
                    if option == EMPTY_OPTION:
                        self.assertEqual(button.label, "X")
                        self.assertFalse(button.active)
                        button.invoke()
                        self.app.answer(index)
                        self.assertFalse(self.app.answered)
                        self.assertFalse(self.app.next_button.active)
                        self.assertEqual(
                            self.app.stats[MODULES[TrainingMode.CHORD]]["total"], total
                        )
                    else:
                        self.assertTrue(button.active)
                        self.assertIn(option, selected)
                self.app.answer_buttons[
                    question.options.index(question.answer)
                ].invoke()
                total += 1
                self.assertTrue(self.app.answered)
                self.assertEqual(
                    self.app.stats[MODULES[TrainingMode.CHORD]],
                    {"total": total, "correct": total},
                )

    def test_settings_checkboxes_save_selected_types_and_reject_an_empty_pool(self):
        self.app.switch_module(TrainingMode.CHORD)
        self.app.open_settings()
        dialog = next(
            child
            for child in self.app.winfo_children()
            if isinstance(child, tk.Toplevel)
        )
        widgets = list(dialog.winfo_children())
        for widget in widgets:
            widgets.extend(widget.winfo_children())
        checkboxes = {
            widget.cget("text"): widget
            for widget in widgets
            if isinstance(widget, tk.Checkbutton)
        }
        self.assertEqual(set(checkboxes), set(CHORD_AUDITION_LABELS.values()))
        save = next(
            widget
            for widget in widgets
            if isinstance(widget, RoundedButton) and widget.label == "保存设置"
        )
        previous = self.app.settings["chord_types"].copy()
        for checkbox in checkboxes.values():
            if checkbox.getvar(checkbox.cget("variable")):
                checkbox.invoke()
        save.invoke()
        self.assertTrue(dialog.winfo_exists())
        self.assertEqual(self.app.settings["chord_types"], previous)
        selected = ["挂二和弦", "大七和弦", "小七和弦"]
        for quality in selected:
            checkboxes[CHORD_AUDITION_LABELS[quality]].invoke()
        save.invoke()
        self.assertFalse(dialog.winfo_exists())
        self.assertEqual(set(self.app.settings["chord_types"]), set(selected))
        self.assertIn(self.app.question.answer, selected)
        self.assertEqual(self.app.question.options.count(EMPTY_OPTION), 1)
        self.app.settings["chord_types"] = list(CHORDS)
        self.app.load()
        self.assertEqual(set(self.app.settings["chord_types"]), set(selected))
        self.app.new_question()
        self.assertIn("3 种", self.app.subtitle.get())
        self.app.chord_mode_var.set(CHORD_MODE_LABELS[ChordPracticeMode.FIXED_ROOT])
        self.app.chord_context_changed()
        self.assertEqual(set(self.app.question.options), set(TRIAD_QUALITIES))
        self.enter_chord_audition()
        self.assertEqual(set(self.app.chord_audition_buttons), set(CHORDS))

    def test_legacy_beginner_pool_migrates_and_explicit_types_take_precedence(self):
        for settings, expected in (
            ({"advanced": False}, set(TRIAD_QUALITIES)),
            ({"advanced": True, "chord_types": ["挂四和弦"]}, {"挂四和弦"}),
        ):
            with self.subTest(settings=settings):
                self.data_path.write_text(
                    json.dumps({"settings": settings}), encoding="utf-8"
                )
                self.app.load()
                self.assertEqual(set(self.app.settings["chord_types"]), expected)
                self.app.save()
                saved = json.loads(self.data_path.read_text(encoding="utf-8"))[
                    "settings"
                ]
                self.assertNotIn("advanced", saved)
                self.assertEqual(set(saved["chord_types"]), expected)

    def enter_chord_audition(self):
        self.app.switch_module(TrainingMode.CHORD)
        self.app.chord_mode_var.set(CHORD_MODE_LABELS[ChordPracticeMode.AUDITION])
        self.app.chord_context_changed()

    def test_chord_audition_buttons_play_each_requested_quality(self):
        self.enter_chord_audition()
        self.assertIsNone(self.app.question)
        self.assertEqual(set(self.app.chord_audition_buttons), set(CHORDS))
        self.assertTrue(self.app.chord_audition_panel.winfo_manager())
        self.assertFalse(self.app.answers_frame.winfo_manager())
        self.assertFalse(self.app.next_button.winfo_manager())
        for quality, intervals in CHORDS.items():
            with self.subTest(quality=quality):
                self.app.chord_audition_buttons[quality].invoke()
                events = self.player.play.call_args.args[0]
                self.assertEqual(
                    events, [(tuple(60 + step for step in intervals), 1.6)]
                )
                self.assertEqual(self.app.chord_audition_quality, quality)
                self.assertIn(quality, self.app.q_var.get())
        self.assertEqual(self.player.play.call_count, len(CHORDS))

    def test_chord_audition_root_changes_wait_for_a_click_and_do_not_score(self):
        self.app.stats[MODULES[TrainingMode.CHORD]] = {"total": 7, "correct": 4}
        self.enter_chord_audition()
        self.app.chord_audition_buttons["挂二和弦"].invoke()
        self.player.play.reset_mock()
        self.app.chord_root_var.set("F♯")
        self.app.chord_context_changed()
        self.app.chord_octave_scale.set(2)
        self.app.update_idletasks()
        self.app.answer(0)
        self.app.enter_key(SimpleNamespace(widget=self.app))
        self.app.after(300, self.app.quit)
        self.app.mainloop()
        self.player.play.assert_not_called()
        self.assertIsNone(self.app.autoplay_id)
        self.assertFalse(self.app.next_button.active)
        self.assertIn("不计分", self.app.score.get())
        self.app.play_button.invoke()
        self.assertEqual(self.player.play.call_args.args[0], [((42, 44, 49), 1.6)])
        self.app.space_key(SimpleNamespace(widget=self.app))
        self.assertEqual(self.player.play.call_args.args[0], [((42, 44, 49), 1.6)])
        self.assertEqual(
            self.app.stats[MODULES[TrainingMode.CHORD]], {"total": 7, "correct": 4}
        )

    def test_chord_audition_settings_reload_and_switch_back_to_quizzes(self):
        self.enter_chord_audition()
        self.app.chord_root_var.set("B♭")
        self.app.chord_context_changed()
        self.app.chord_octave_scale.set(6)
        self.app.update_idletasks()
        self.app.settings["chord_mode"] = ChordPracticeMode.RANDOM.value
        self.app.settings["chord_root"] = "C"
        self.app.settings["chord_octave"] = 4
        self.app.load()
        self.app.new_question()
        self.assertTrue(self.app.is_chord_audition)
        self.assertEqual(self.app.chord_root_midi, 94)
        self.assertIsNone(self.app.autoplay_id)
        self.app.chord_audition_buttons["小七和弦"].invoke()
        self.assertEqual(
            self.player.play.call_args.args[0], [((94, 97, 101, 104), 1.6)]
        )
        for mode in (ChordPracticeMode.FIXED_ROOT, ChordPracticeMode.RANDOM):
            self.app.chord_mode_var.set(CHORD_MODE_LABELS[mode])
            self.app.chord_context_changed()
            self.assertFalse(self.app.chord_audition_panel.winfo_manager())
            self.assertTrue(self.app.circle.winfo_manager())
            self.assertTrue(self.app.board.winfo_manager())
            self.assertTrue(self.app.answers_frame.winfo_manager())
            self.assertTrue(self.app.next_button.winfo_manager())
            self.assertEqual(len(self.app.question.options), 4)
            self.assertIsNotNone(self.app.autoplay_id)
            self.assertIn("答对", self.app.score.get())
        self.app.switch_module(TrainingMode.CAGED)
        self.assertFalse(self.app.chord_audition_panel.winfo_manager())
        self.assertTrue(self.app.question)

    def enter_staff_course(self):
        self.app.switch_module(TrainingMode.STAFF)
        self.app.staff_stage_var.set(STAFF_STAGES[StaffStage.GUIDED_COURSE])
        self.app.staff_context_changed()

    def test_guided_course_opens_example_then_hides_answers_in_practice(self):
        self.enter_staff_course()
        self.assertTrue(self.app.study)
        self.assertTrue(self.app.staff_course_controls.winfo_manager())
        self.assertFalse(self.app.staff_key_control.winfo_manager())
        self.assertFalse(self.app.answers_frame.winfo_manager())
        self.assertEqual(self.app.stats[MODULES[TrainingMode.STAFF]]["total"], 0)
        self.app.next_button.invoke()
        self.assertFalse(self.app.study)
        self.assertFalse(self.app.play_button.active)
        self.app.play_question()
        self.player.play.assert_not_called()
        answer = self.app.question.answer
        canvas_text = [
            self.app.board.itemcget(item, "text")
            for item in self.app.board.find_all()
            if self.app.board.type(item) == "text"
        ]
        self.assertNotIn(answer, canvas_text)
        self.assertNotIn("BEADGCF", " ".join(canvas_text))
        self.app.answer(self.app.question.options.index(answer))
        canvas_text = [
            self.app.board.itemcget(item, "text")
            for item in self.app.board.find_all()
            if self.app.board.type(item) == "text"
        ]
        self.assertIn(answer, canvas_text)

    def test_guided_course_counts_once_resets_streak_and_advances_after_three(self):
        self.enter_staff_course()
        self.app.toggle_study()
        correct = self.app.question.options.index(self.app.question.answer)
        self.app.answer(correct)
        self.app.answer(correct)
        self.assertEqual(self.app.staff_course.streak, 1)
        self.app.new_question()
        wrong = next(
            i
            for i, answer in enumerate(self.app.question.options)
            if answer != self.app.question.answer
        )
        self.app.answer(wrong)
        self.assertEqual(self.app.staff_course.streak, 0)
        for _ in range(3):
            self.app.new_question()
            self.app.answer(self.app.question.options.index(self.app.question.answer))
        self.assertTrue(
            self.app.staff_course.mastered[StaffCourseLesson.SIGNATURE_ORDER]
        )
        self.assertEqual(self.app.next_button.label, "下一课 →")
        self.app.enter_key(SimpleNamespace(widget=self.app))
        self.assertEqual(self.app.staff_course.lesson, StaffCourseLesson.SHARP_KEYS)
        self.assertTrue(self.app.study)

    def test_guided_course_all_lessons_render_and_progress_survives_reload(self):
        self.enter_staff_course()
        for lesson in StaffCourseLesson:
            self.app.staff_course_lesson_changed(lesson)
            self.app.draw_visual()
            self.assertTrue(self.app.study)
            for _ in range(3):
                if self.app.study:
                    self.app.toggle_study()
                else:
                    self.app.new_question()
                self.app.draw_visual()
                self.app.answer(
                    self.app.question.options.index(self.app.question.answer)
                )
            self.assertTrue(self.app.staff_course.mastered[lesson])
        self.app.save()
        expected = self.app.staff_course.to_dict()
        self.app.load()
        self.assertEqual(self.app.staff_course.to_dict(), expected)
        self.app.switch_module(TrainingMode.CHORD)
        self.assertFalse(self.app.staff_course_controls.winfo_manager())
        self.app.switch_module(TrainingMode.STAFF)
        self.assertTrue(self.app.study)
        self.assertEqual(self.app.staff_course.lesson, StaffCourseLesson.THIRDS_CYCLE)

    def test_same_audio_waits_for_completion_or_stop(self):
        self.app.switch_module(TrainingMode.PITCH)
        self.app.play_button.invoke()
        for _ in range(5):
            self.app.play_button.invoke()
            self.app.space_key(SimpleNamespace(widget=self.app))
        self.player.play.assert_called_once()
        self.player.play.call_args.args[2](1, None)
        self.app.after(150, self.app.quit)
        self.app.mainloop()
        self.app.play_button.invoke()
        self.assertEqual(self.player.play.call_count, 2)
        self.app.stop_audio()
        self.app.play_button.invoke()
        self.assertEqual(self.player.play.call_count, 3)

    def test_switching_chords_ignores_stale_audio_completion(self):
        self.enter_chord_audition()
        self.player.play.side_effect = [11, 12, 13]
        major = self.app.chord_audition_buttons["大三和弦"]
        minor = self.app.chord_audition_buttons["小三和弦"]
        major.invoke()
        major.invoke()
        self.player.play.assert_called_once()
        minor.invoke()
        self.assertEqual(self.app.audio_token, 12)
        self.app.events.put((11, None))
        self.app.after(150, self.app.quit)
        self.app.mainloop()
        minor.invoke()
        self.assertEqual(self.player.play.call_count, 2)
        self.app.events.put((12, "test error"))
        self.app.after(150, self.app.quit)
        self.app.mainloop()
        minor.invoke()
        self.assertEqual(self.app.audio_token, 13)

    def test_manual_pitch_play_cancels_pending_autoplay(self):
        self.app.switch_module(TrainingMode.PITCH)
        self.app.play_question()
        self.app.after(300, self.app.quit)
        self.app.mainloop()
        self.assertEqual(self.player.play.call_count, 1)

    def test_stop_cancels_a_pitch_question_that_has_not_started(self):
        self.app.switch_module(TrainingMode.PITCH)
        self.app.stop_audio()
        self.app.after(300, self.app.quit)
        self.app.mainloop()
        self.player.play.assert_not_called()

    def test_rapid_next_questions_autoplay_only_the_latest_complete_reference(self):
        self.app.switch_module(TrainingMode.PITCH)
        for _ in range(6):
            self.app.new_question()
        self.app.after(300, self.app.quit)
        self.app.mainloop()
        self.player.play.assert_called_once()
        events = self.player.play.call_args.args[0]
        sounding = [notes[0] for notes, duration in events if notes]
        self.assertEqual(sounding[:8], [60, 62, 64, 65, 67, 69, 71, 72])
        self.assertEqual(sounding[-1], self.app.question.notes[0])
        self.assertIsNone(self.app.autoplay_id)

    def test_existing_score_labels_and_settings_survive_reload(self):
        legacy = {
            "stats": {MODULES[TrainingMode.CAGED]: {"total": 10, "correct": 7}},
            "settings": {
                "volume": 0.25,
                "speed": 1.2,
                "low": 60,
                "high": 71,
                "advanced": True,
            },
        }
        self.data_path.write_text(
            json.dumps(legacy, ensure_ascii=False), encoding="utf-8"
        )
        self.app.load()
        self.assertEqual(
            self.app.stats[MODULES[TrainingMode.CAGED]], {"total": 10, "correct": 7}
        )
        expected_settings = {
            **{
                key: value
                for key, value in legacy["settings"].items()
                if key != "advanced"
            },
            "chord_types": list(CHORDS),
            "chord_mode": ChordPracticeMode.RANDOM.value,
            "chord_root": "C",
            "chord_octave": 4,
        }
        self.assertEqual(self.app.settings, expected_settings)
        self.app.save()
        saved = json.loads(self.data_path.read_text(encoding="utf-8"))
        self.assertEqual(
            saved["stats"][MODULES[TrainingMode.CAGED]],
            legacy["stats"][MODULES[TrainingMode.CAGED]],
        )
        self.assertEqual(saved["settings"], expected_settings)


if __name__ == "__main__":
    unittest.main()
