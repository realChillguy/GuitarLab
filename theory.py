"""Pure music theory and question generation, independent of the UI."""

from collections.abc import Sequence
from dataclasses import dataclass, field
import random
from typing import TypedDict

from training_modes import CagedStage

LETTERS = "CDEFGAB"
NATURAL = [0, 2, 4, 5, 7, 9, 11]
PCS = ["C", "C♯", "D", "E♭", "E", "F", "F♯", "G", "A♭", "A", "B♭", "B"]
KEYS = ["C", "G", "D", "A", "E", "B", "F♯", "D♭", "A♭", "E♭", "B♭", "F"]
KEY_PC = dict(zip(KEYS, [0, 7, 2, 9, 4, 11, 6, 1, 8, 3, 10, 5]))
# Zero-based string indexes run from the thick sixth string (0) to the first (5).
# Values are sounding MIDI pitches: C4 = 60, A4 = 69.
OPEN = [40, 45, 50, 55, 59, 64]
MAJOR_SCALE_STEPS = (0, 2, 4, 5, 7, 9, 11)
TRIAD_SUFFIXES = ("", "m", "m", "", "", "m", "dim")
SHAPES = {
    "C": [None, 3, 2, 0, 1, 0],
    "A": [None, 0, 2, 2, 2, 0],
    "G": [3, 2, 0, 0, 0, 3],
    "E": [0, 2, 2, 1, 0, 0],
    "D": [None, None, 0, 2, 3, 2],
}
SHAPE_PC = {"C": 0, "A": 9, "G": 7, "E": 4, "D": 2}
CHORDS = {
    "大三和弦": (0, 4, 7),
    "小三和弦": (0, 3, 7),
    "减三和弦": (0, 3, 6),
    "增三和弦": (0, 4, 8),
    "属七和弦": (0, 4, 7, 10),
    "大七和弦": (0, 4, 7, 11),
    "小七和弦": (0, 3, 7, 10),
    "挂二和弦": (0, 2, 7),
    "挂四和弦": (0, 5, 7),
}
# Keep the beginner answer pool explicit instead of depending on dict order.
TRIAD_QUALITIES = ("大三和弦", "小三和弦", "减三和弦", "增三和弦")
# Unused answer slots are displayed as X and cannot be selected.
EMPTY_OPTION = "X"
INTERVALS = [
    ("纯一度", 1, 0),
    ("小二度", 2, 1),
    ("大二度", 2, 2),
    ("小三度", 3, 3),
    ("大三度", 3, 4),
    ("纯四度", 4, 5),
    ("增四度", 4, 6),
    ("减五度", 5, 6),
    ("纯五度", 5, 7),
    ("小六度", 6, 8),
    ("大六度", 6, 9),
    ("小七度", 7, 10),
    ("大七度", 7, 11),
    ("纯八度", 8, 12),
]


def note_name(midi: int) -> str:
    return f"{PCS[midi % 12]}{midi // 12 - 1}"


def accidental(n: int) -> str:
    return "♯" * n if n > 0 else "♭" * -n


def note_pc(name: str) -> int:
    """Return pitch class 0..11, preserving spelling in the caller's note name."""
    natural = NATURAL[LETTERS.index(name[0])]
    return (natural + name.count("♯") - name.count("♭")) % 12


def spelled_midi(name: str, octave: int) -> int:
    """Keep written octave spelling: C♭4 is 59, while B♯4 is 72."""
    natural = NATURAL[LETTERS.index(name[0])]
    return 12 * (octave + 1) + natural + name.count("♯") - name.count("♭")


def scale(key: str) -> list[str]:
    """Spell a major scale with seven different letters, including E♯ and C♭.

    KEYS lists twelve circle positions; this calculation also supports all
    fifteen conventional major-key signatures used by the staff lessons.
    """
    first_letter = LETTERS.index(key[0])
    root_pitch_class = note_pc(key)
    notes = []
    for degree_index, semitones in enumerate(MAJOR_SCALE_STEPS):
        letter_index = (first_letter + degree_index) % 7
        alteration = (root_pitch_class + semitones - NATURAL[letter_index] + 6) % 12 - 6
        notes.append(LETTERS[letter_index] + accidental(alteration))
    return notes


def diatonic_chords(key: str) -> list[str]:
    return [n + s for n, s in zip(scale(key), TRIAD_SUFFIXES)]


def voicing(key: str, shape: str) -> list[int | None]:
    shift = (KEY_PC[key] - SHAPE_PC[shape]) % 12
    return [None if f is None else f + shift for f in SHAPES[shape]]


class QuestionMetadata(TypedDict, total=False):
    """Only fields needed by the corresponding question's diagram are present.

    degree is one-based: 1..7 for scale degrees, 1..8 for intervals.
    root_string and target_string use OPEN indexes.
    semitones is a pitch distance, independent of note-letter spelling.
    """

    key: str
    degree: int
    semitones: int
    root_string: int
    target_string: int
    tones: tuple[str, ...]
    stage: int
    note: str
    course_lesson: int
    course_task: str
    direction: str
    order_index: int
    focus_index: int


@dataclass
class Question:
    """Four answer slots, optionally padded with X; notes are sounding MIDI pitches."""

    prompt: str
    answer: str
    options: list[str]
    explanation: str
    notes: tuple[int, ...] = ()
    meta: QuestionMetadata = field(default_factory=dict)


def choices(answer: str, pool: Sequence[str]) -> list[str]:
    others = list(dict.fromkeys(x for x in pool if x != answer))
    result = random.sample(others, min(3, len(others))) + [answer]
    random.shuffle(result)
    return result + [EMPTY_OPTION] * (4 - len(result))


def interval_question() -> Question:
    name, degree, semitones = random.choice(INTERVALS)
    start = random.randrange(7)
    alter = random.choice([-1, 0, 0, 0, 1])
    absolute = 60 + NATURAL[start] + alter
    end = start + degree - 1
    end_nat = 60 + NATURAL[end % 7] + 12 * (end // 7)
    delta = absolute + semitones - end_nat
    a = f"{LETTERS[start]}{accidental(alter)}4"
    b = f"{LETTERS[end%7]}{accidental(delta)}{4+end//7}"
    return Question(
        f"{a}  →  {b}",
        name,
        choices(name, [x[0] for x in INTERVALS]),
        f"由左音向上到右音：按字母（含首尾）数为 {degree} 度，音高相隔 {semitones} 个半音，因此是{name}。\n增四度与减五度都相隔 6 个半音，但字母跨度不同。",
        (absolute, absolute + semitones),
        {"semitones": semitones, "degree": degree},
    )


def pitch_question(low: int = 36, high: int = 95) -> Question:
    # A4 is the calibration pitch; other octaves of A remain eligible.
    candidates = [pitch for pitch in range(low, high + 1) if pitch != 69]
    n = random.choice(candidates)
    answer = note_name(n)
    pool = [note_name(pitch) for pitch in candidates]
    return Question(
        "听完参照音，辨认最后一个音的音名与八度",
        answer,
        choices(answer, pool),
        f"考察音是 {answer}，频率 {440*2**((n-69)/12):.2f} Hz。\nC4 是中央 C；八度数字变化意味着音高范围变化。升降号采用固定等音显示。",
        (n,),
    )


def chord_question(
    *, root: int | None = None, qualities: Sequence[str] = TRIAD_QUALITIES
) -> Question:
    """Random roots use selected qualities; fixed roots use the four triads.

    Random practice keeps the C3-B3 root range. Unused answer slots are X.
    """
    fixed_root = root is not None
    pool = list(dict.fromkeys(TRIAD_QUALITIES if fixed_root else qualities))
    if not pool:
        raise ValueError("请至少勾选一种和弦。")
    answer = random.choice(pool)
    if root is None:
        root = random.randint(48, 59)
    intervals = CHORDS[answer]
    prompt = "辨认同时响起的和弦性质"
    if fixed_root:
        prompt = f"根音 {note_name(root)}：辨认大、小、增、减三和弦"
    return Question(
        prompt,
        answer,
        choices(answer, pool),
        f"{answer}：相对根音的半音数为 "
        + "、".join(map(str, intervals))
        + f"。\n本题根音 {note_name(root)}；组成音："
        + " · ".join(note_name(root + x) for x in intervals),
        tuple(root + x for x in intervals),
    )


def caged_question(key: str, shape: str, stage: CagedStage) -> Question:
    pc = KEY_PC[key]
    frets = voicing(key, shape)
    if stage == CagedStage.ROOT_LOCATION:
        string = random.choice(
            [
                i
                for i, f in enumerate(frets)
                if f is not None and (OPEN[i] + f) % 12 == pc
            ]
        )
        answer = f"{frets[string]} 品"
        return Question(
            f"{key} 大三和弦的 {shape} 指型：第 {6-string} 弦根音在哪一品？",
            answer,
            choices(answer, [f"{i} 品" for i in range(16)]),
            f"第 {6-string} 弦空弦为 {note_name(OPEN[string])}，每升一品升一个半音。\n{shape} 是指型名称，实际和弦为 {key} 大三和弦。",
            meta={"root_string": string},
        )
    if stage == CagedStage.SHAPE_CONNECTION:
        nxt = "CAGED"[("CAGED".index(shape) + 1) % 5]
        return Question(
            f"C → A → G → E → D 的循环中，{shape} 指型后接哪个指型？",
            nxt + " 指型",
            choices(nxt + " 指型", [s + " 指型" for s in "CAGED"]),
            "顺序是 C → A → G → E → D → C。\n这是同一和弦在指板上的连接顺序，不是五度圆的调名顺序。",
        )
    if stage == CagedStage.CIRCLE_OF_FIFTHS:
        clockwise = random.choice([True, False])
        index = KEYS.index(key)
        answer = KEYS[(index + (1 if clockwise else -1)) % 12]
        direction = "顺时针纯五度" if clockwise else "逆时针纯四度"
        return Question(
            f"从 {key} 沿五度圆{direction}移动一格，得到哪个调？",
            answer,
            choices(answer, KEYS),
            f"{key} → {answer}。顺时针上行 7 个半音，逆时针上行 5 个半音（按音级取模）。\n圆上 F♯ 与 G♭ 等音，本软件在该位置显示 F♯。",
        )
    degree = random.randint(1, 7)
    chords = diatonic_chords(key)
    answer = chords[degree - 1]
    return Question(
        f"{key} 大调的第 {degree} 级三和弦是什么？",
        answer,
        choices(answer, chords),
        "大调三和弦性质：大、小、小、大、大、小、减。\n"
        + "   ".join(f"{i+1}={c}" for i, c in enumerate(chords)),
    )
