"""Practice workspace checks, using temporary progress and muted output."""

from pathlib import Path
import io
import tempfile
import unittest
from unittest.mock import patch
import wave
import tkinter as tk

from app import GuitarLab
from practice import DRILLS
from studio import click_track
from training_modes import TrainingMode


class PracticeTests(unittest.TestCase):
    def test_each_stage_fits_one_session(self):
        for drills in DRILLS:
            self.assertEqual(sum(d.minutes for d in drills), 30)

    def test_metronome_has_four_even_beats_and_an_accent(self):
        for bpm in (40, 73, 160):
            with wave.open(io.BytesIO(click_track(bpm, 0.25))) as wav:
                frames = round(wav.getframerate() * 60 / bpm)
                self.assertEqual(wav.getnframes(), 4 * frames)
                beats = [wav.readframes(frames) for _ in range(4)]
                self.assertNotEqual(beats[0], beats[1])
                self.assertEqual(beats[1], beats[2])
                self.assertEqual(beats[2], beats[3])


class StudioTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        player = patch("app.Player")
        self.player = player.start().return_value
        self.addCleanup(player.stop)
        try:
            self.app = GuitarLab(Path(folder.name) / "progress.json")
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.addCleanup(self.app.close)
        self.app.withdraw()
        self.app.switch_module(TrainingMode.PITCH)
        self.app.show_studio()
        self.page = self.app.studio

    def test_clock_and_scores_are_isolated(self):
        question = self.app.question
        self.assertIsNone(self.app.autoplay_id)
        self.app.answer(0)
        self.assertFalse(self.app.answered)
        self.page.toggle_timer()
        self.assertIsNotNone(self.page.job)
        self.page.mark()
        self.assertIsNone(self.page.job)
        self.app.practice_log = {}
        self.app.load()
        self.assertIn("0-0", self.app.practice_log["done"])
        self.page.mark()
        self.assertEqual(self.app.practice_log["done"], [])
        self.page.toggle_timer()
        self.app.show_quiz()
        self.assertIsNone(self.page.job)
        self.assertIs(self.app.question, question)
        self.app.answer(0)
        self.assertTrue(self.app.answered)

    def test_random_phrase_replays_before_reveal(self):
        self.page.select(3, 0)
        self.assertNotIn("品", self.page.pattern.cget("text"))
        self.page.play()
        first = self.player.play.call_args.args[0]
        self.page.stop_sound()
        self.page.play()
        self.assertEqual(self.player.play.call_args.args[0], first)
        self.page.show_phrase()
        self.assertIn("品", self.page.pattern.cget("text"))
        self.assertEqual(
            [notes[0] for notes, _ in first if notes], list(self.page.phrase)
        )

    def test_chord_demo_and_metronome_cleanup(self):
        self.page.select(1, 1)
        self.page.play()
        events = self.player.play.call_args.args[0]
        self.assertEqual([notes[0] for notes, _ in events if notes], [43, 50, 40, 48])
        self.assertAlmostEqual(sum(t for _, t in events), 16)
        with patch("studio.winsound") as sound:
            self.page.metronome()
            track = self.page.track
            self.assertTrue(track.exists())
            sound.PlaySound.assert_called_once()
            self.app.switch_module(TrainingMode.CHORD)
            self.assertFalse(track.exists())
            self.assertFalse(self.app.in_studio)
