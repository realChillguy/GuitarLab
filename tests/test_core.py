import io
import random
import sys
import unittest
import wave
from unittest.mock import patch
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from theory import (
    KEYS,
    CHORDS,
    TRIAD_QUALITIES,
    EMPTY_OPTION,
    KEY_PC,
    LETTERS,
    NATURAL,
    OPEN,
    SHAPES,
    INTERVALS,
    interval_question,
    pitch_question,
    chord_question,
    caged_question,
    voicing,
    scale,
    diatonic_chords,
    note_name,
)
from audio import reference_events, synth, RATE


class TheoryTests(unittest.TestCase):
    def test_all_caged_voicings(self):
        for key in KEYS:
            for shape in SHAPES:
                notes = [
                    (OPEN[i] + f - KEY_PC[key]) % 12
                    for i, f in enumerate(voicing(key, shape))
                    if f is not None
                ]
                self.assertEqual(set(notes), {0, 4, 7}, (key, shape))

    def test_key_spelling_and_diatonic_quality(self):
        self.assertEqual(scale("G"), ["G", "A", "B", "C", "D", "E", "F♯"])
        self.assertEqual(scale("F♯"), ["F♯", "G♯", "A♯", "B", "C♯", "D♯", "E♯"])
        self.assertEqual(
            diatonic_chords("D♭"), ["D♭", "E♭m", "Fm", "G♭", "A♭", "B♭m", "Cdim"]
        )
        for key in KEYS:
            notes = scale(key)
            self.assertEqual(len({x[0] for x in notes}), 7)
            for i, step in enumerate([0, 2, 4, 5, 7, 9, 11]):
                n = notes[i]
                pc = NATURAL[LETTERS.index(n[0])] + n.count("♯") - n.count("♭")
                self.assertEqual(pc % 12, (KEY_PC[key] + step) % 12)

    def test_interval_spelling_not_just_semitones(self):
        seen = set()
        random.seed(713)
        for _ in range(1500):
            q = interval_question()
            seen.add(q.answer)
            a, b = q.prompt.split("  →  ")
            letter_distance = (LETTERS.index(b[0]) - LETTERS.index(a[0])) % 7 + 1
            if q.meta["degree"] == 8:
                letter_distance = 8
            self.assertEqual(letter_distance, q.meta["degree"])
            self.assertEqual(q.notes[1] - q.notes[0], q.meta["semitones"])
            for spelling, midi in zip([a, b], q.notes):
                value = (
                    12 * (int(spelling[-1]) + 1)
                    + NATURAL[LETTERS.index(spelling[0])]
                    + spelling.count("♯")
                    - spelling.count("♭")
                )
                self.assertEqual(value, midi)
        self.assertEqual(seen, {i[0] for i in INTERVALS})

    def test_question_contract(self):
        random.seed(912)
        for _ in range(100):
            questions = [
                interval_question(),
                pitch_question(),
                chord_question(),
                chord_question(qualities=list(CHORDS)),
            ]
            questions += [
                caged_question(random.choice(KEYS), random.choice("CAGED"), s)
                for s in range(4)
            ]
            for q in questions:
                self.assertEqual(len(q.options), 4)
                self.assertEqual(len(set(q.options)), 4)
                self.assertEqual(q.options.count(q.answer), 1)
            self.assertTrue(36 <= questions[1].notes[0] <= 95)

    def test_calibration_a4_is_never_a_pitch_target_or_distractor(self):
        for low, high in ((36, 95), (60, 71), (48, 95)):
            for seed in range(120):
                random.seed(seed)
                question = pitch_question(low, high)
                self.assertNotEqual(question.notes[0], 69)
                self.assertNotIn("A4", question.options)

    def test_pitch_range_covers_five_octaves(self):
        import inspect

        defaults = inspect.signature(pitch_question).parameters
        low = defaults["low"].default
        high = defaults["high"].default
        self.assertEqual((note_name(low), note_name(high)), ("C2", "B6"))
        self.assertEqual(high - low + 1, 60)
        for target, label in [(low, "C2"), (high, "B6")]:
            with patch("theory.random.choice", return_value=target):
                self.assertEqual(pitch_question().answer, label)

    def test_a_notes_in_other_octaves_remain_available(self):
        for pitch in (45, 57, 81, 93):
            with self.subTest(pitch=pitch):
                with patch("theory.random.choice", return_value=pitch):
                    question = pitch_question()
                self.assertEqual(question.notes, (pitch,))
                self.assertIn(note_name(pitch), question.options)

    def test_chord_fixed_root_covers_all_twelve_roots_and_four_qualities(self):
        for root in range(48, 60):
            for quality in TRIAD_QUALITIES:
                with self.subTest(root=root, quality=quality):
                    with patch("theory.random.choice", return_value=quality):
                        question = chord_question(root=root)
                    self.assertEqual(question.answer, quality)
                    self.assertEqual(set(question.options), set(TRIAD_QUALITIES))
                    self.assertEqual(
                        question.notes,
                        tuple(root + offset for offset in CHORDS[quality]),
                    )
                    self.assertEqual(min(question.notes), root)
                    self.assertIn(note_name(root), question.prompt)

    def test_fixed_root_keeps_four_triads_regardless_of_selected_random_types(self):
        question = chord_question(root=49, qualities=["属七和弦"])
        self.assertEqual(question.notes[0], 49)
        self.assertEqual(set(question.options), set(TRIAD_QUALITIES))

    def test_random_chord_mode_keeps_original_root_range(self):
        for pool in (TRIAD_QUALITIES, list(CHORDS)):
            with self.subTest(pool=pool):
                with patch("theory.random.randint", return_value=59) as choose_root:
                    question = chord_question(qualities=pool)
                choose_root.assert_called_once_with(48, 59)
                self.assertEqual(question.notes[0], 59)
                self.assertTrue(set(question.options) <= set(pool))
        with patch("theory.random.choice", return_value="属七和弦"):
            self.assertEqual(chord_question(qualities=list(CHORDS)).answer, "属七和弦")

    def test_selected_chord_types_limit_targets_and_fill_unused_slots_with_x(self):
        for count in (1, 2, 3, 4, len(CHORDS)):
            selected = list(CHORDS)[:count]
            for seed in range(80):
                with self.subTest(count=count, seed=seed):
                    random.seed(seed)
                    question = chord_question(qualities=selected)
                    real_options = [
                        name for name in question.options if name != EMPTY_OPTION
                    ]
                    self.assertIn(question.answer, selected)
                    self.assertEqual(len(question.options), 4)
                    self.assertEqual(
                        question.options.count(EMPTY_OPTION), max(0, 4 - count)
                    )
                    self.assertEqual(len(real_options), len(set(real_options)))
                    self.assertTrue(set(real_options) <= set(selected))
                    self.assertEqual(question.options.count(question.answer), 1)
                    root = question.notes[0]
                    self.assertEqual(
                        question.notes,
                        tuple(root + step for step in CHORDS[question.answer]),
                    )

    def test_random_chord_practice_requires_at_least_one_type(self):
        with self.assertRaises(ValueError):
            chord_question(qualities=[])

    def test_circle_directions(self):
        for i, key in enumerate(KEYS):
            self.assertEqual((KEY_PC[KEYS[(i + 1) % 12]] - KEY_PC[key]) % 12, 7)
            self.assertEqual((KEY_PC[KEYS[(i - 1) % 12]] - KEY_PC[key]) % 12, 5)


class AudioTests(unittest.TestCase):
    def test_exact_reference_sequence(self):
        events = reference_events(36)
        sounding = [notes for notes, duration in events if notes]
        self.assertEqual(
            sounding, [(n,) for n in [60, 62, 64, 65, 67, 69, 71, 72, 69, 69, 36]]
        )
        self.assertAlmostEqual(
            sum(d for _, d in reference_events(36, 1.5)[1:]) * 1.5,
            sum(d for _, d in events[1:]),
        )

    def test_reference_has_fixed_startup_silence_at_every_speed(self):
        for speed in (0.75, 1, 1.5):
            with self.subTest(speed=speed):
                events = reference_events(36, speed)
                self.assertEqual(events[0], ((), 0.25))
                self.assertEqual(events[1][0], (60,))
                blob = synth(events[:2])
                with wave.open(io.BytesIO(blob)) as wav:
                    lead_frames = int(RATE * 0.25)
                    self.assertEqual(
                        wav.readframes(lead_frames), bytes(lead_frames * 2)
                    )
                    self.assertNotEqual(wav.readframes(1000), bytes(2000))

    def test_scale_to_first_a4_has_a_short_pause(self):
        elapsed = 0.0
        sounding = []
        for notes, duration in reference_events(36):
            if notes:
                sounding.append((notes[0], elapsed, elapsed + duration))
            elapsed += duration
        regular_gap = sounding[1][1] - sounding[0][2]
        scale_to_a = sounding[8][1] - sounding[7][2]
        self.assertAlmostEqual(regular_gap, 0.07)
        self.assertAlmostEqual(scale_to_a, 0.3)

    def test_wav_output_duration_and_silence(self):
        blob = synth([((69,), 0.1), ((), 0.1)], 0.35)
        with wave.open(io.BytesIO(blob)) as w:
            self.assertEqual(
                (w.getnchannels(), w.getsampwidth(), w.getframerate()), (1, 2, RATE)
            )
            self.assertEqual(w.getnframes(), 4410)
            pcm = w.readframes(4410)
            self.assertNotEqual(pcm[:4410], bytes(4410))
            self.assertEqual(pcm[4410:], bytes(4410))


if __name__ == "__main__":
    unittest.main()
