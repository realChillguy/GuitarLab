import random
import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from curriculum import (
    STAFF_KEYS,
    key_scale,
    signature_notes,
    third_cycle,
    triad,
    note_pc,
    triad_fragment,
    staff_step,
    spelled_midi,
    scale_staff,
    composition_question,
    fragment_question,
    staff_question,
)
from theory import KEYS, SHAPES, OPEN, LETTERS, scale


class CurriculumTests(unittest.TestCase):
    def test_all_fifteen_signatures_apply_to_scale(self):
        for key in STAFF_KEYS:
            self.assertEqual(scale(key), key_scale(key))
            changes = {n[0]: n for n in signature_notes(key)}
            expected = [changes.get(letter, letter) for letter in LETTERS]
            self.assertEqual(set(key_scale(key)), set(expected), key)
        self.assertEqual(key_scale("C♭"), ["C♭", "D♭", "E♭", "F♭", "G♭", "A♭", "B♭"])
        self.assertEqual(key_scale("C♯"), ["C♯", "D♯", "E♯", "F♯", "G♯", "A♯", "B♯"])
        self.assertEqual(signature_notes("D"), ["F♯", "C♯"])
        self.assertEqual(signature_notes("E♭"), ["B♭", "E♭", "A♭"])

    def test_thirds_cycle_produces_all_degree_triads(self):
        for key in STAFF_KEYS:
            cycle = third_cycle(key)
            for d in range(1, 8):
                name, tones = triad(key, d)
                start = cycle.index(tones[0])
                self.assertEqual(tones, tuple(cycle[(start + i) % 7] for i in range(3)))
                pcs = [(note_pc(n) - note_pc(tones[0])) % 12 for n in tones]
                self.assertEqual(
                    pcs,
                    [0, 3, 6] if d == 7 else [0, 3, 7] if d in (2, 3, 6) else [0, 4, 7],
                )
        self.assertEqual(triad("G", 7), ("F♯dim", ("F♯", "A", "C")))
        self.assertEqual(triad("G", 5), ("D", ("D", "F♯", "A")))

    def test_all_420_fragments_have_correct_notes_and_roles(self):
        for key in KEYS:
            for degree in range(1, 8):
                for shape in SHAPES:
                    fragment = triad_fragment(key, degree, shape)
                    chord, tones = triad(key, degree)
                    self.assertEqual(len(fragment), 3)
                    self.assertEqual(
                        [p["note"] for p in fragment], [tones[2], tones[0], tones[1]]
                    )
                    self.assertEqual(
                        [p["string"] for p in fragment],
                        sorted(p["string"] for p in fragment),
                    )
                    for p in fragment:
                        self.assertGreaterEqual(p["fret"], 0)
                        self.assertEqual(
                            (OPEN[p["string"]] + p["fret"]) % 12,
                            note_pc(p["note"]),
                            (key, degree, shape, p),
                        )

    def test_reading_positions_and_written_pitches(self):
        self.assertEqual(staff_step("E", 4), 0)
        self.assertEqual(staff_step("F", 4), 1)
        self.assertEqual(staff_step("F", 5), 8)
        self.assertEqual(spelled_midi("C♭", 4), 59)
        self.assertEqual(spelled_midi("B♯", 4), 72)
        for key in STAFF_KEYS:
            written = [spelled_midi(n, octave) for n, octave, step in scale_staff(key)]
            self.assertEqual(
                [b - a for a, b in zip(written, written[1:])],
                [2, 2, 1, 2, 2, 2, 1],
                key,
            )

    def test_all_new_questions_are_four_unique_options(self):
        random.seed(709)
        for key in STAFF_KEYS:
            for stage in range(3):
                q = staff_question(key, stage)
                self.assertEqual(len(set(q.options)), 4)
                self.assertEqual(q.options.count(q.answer), 1)
        for key in KEYS:
            for degree in range(1, 8):
                for q in [
                    composition_question(key, degree),
                    fragment_question(key, degree, random.choice("CAGED")),
                ]:
                    self.assertEqual(len(set(q.options)), 4)
                    self.assertEqual(q.options.count(q.answer), 1)


if __name__ == "__main__":
    unittest.main()
