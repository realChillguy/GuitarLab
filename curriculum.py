"""Exercises for key signatures, the thirds cycle, and CAGED triads."""

from collections.abc import Sequence
import random
from typing import TypedDict

from theory import (
    LETTERS,
    OPEN,
    SHAPES,
    SHAPE_PC,
    TRIAD_SUFFIXES,
    Question,
    choices,
    note_pc,
    spelled_midi,
    scale as key_scale,
)
from training_modes import CagedStage, StaffStage, STAFF_STAGE_LABELS

SHARPS = "FCGDAEB"
FLATS = "BEADGCF"
THIRDS = "EGBDFAC"
SIGNATURES = {
    "C": 0,
    "G": 1,
    "D": 2,
    "A": 3,
    "E": 4,
    "B": 5,
    "F♯": 6,
    "C♯": 7,
    "F": -1,
    "B♭": -2,
    "E♭": -3,
    "A♭": -4,
    "D♭": -5,
    "G♭": -6,
    "C♭": -7,
}
STAFF_KEYS = list(SIGNATURES)
STAFF_STAGES = list(STAFF_STAGE_LABELS.values())
ROMAN = ["I", "ii", "iii", "IV", "V", "vi", "vii°"]
# Each selected three-string fragment has the roles fifth, root, third.
FRAGMENTS = {
    "C": (3, 4, 5),
    "A": (2, 3, 4),
    "G": (2, 3, 4),
    "E": (1, 2, 3),
    "D": (3, 4, 5),
}


def signature_notes(key: str) -> list[str]:
    count = SIGNATURES[key]
    return [
        n + ("♯" if count > 0 else "♭")
        for n in (SHARPS if count > 0 else FLATS)[: abs(count)]
    ]


def signature_rule(key: str) -> str:
    count = SIGNATURES[key]
    notes = signature_notes(key)
    if count == 0:
        return "无升降号：本模块按大调判断为 C 大调。"
    if count > 0:
        return f"最后一个升音 {notes[-1]} 再升半音，得到主音 {key}。"
    if count == -1:
        return "只有一个降号 B♭：单独记为 F 大调。"
    return f"倒数第二个降音 {notes[-2]} 就是大调主音 {key}。"


def third_cycle(key: str) -> list[str]:
    spelled = {n[0]: n for n in key_scale(key)}
    return [spelled[n] for n in THIRDS]


def triad(key: str, degree: int) -> tuple[str, tuple[str, ...]]:
    """Stack the one-based scale degree with its diatonic third and fifth."""
    notes = key_scale(key)
    i = degree - 1
    tones = tuple(notes[(i + x) % 7] for x in (0, 2, 4))
    suffix = TRIAD_SUFFIXES[i]
    return notes[i] + suffix, tones


class FretboardPosition(TypedDict):
    """A sounding note on the fretboard; string 0 is the thick sixth string."""

    string: int
    fret: int
    role: str
    note: str


def triad_fragment(key: str, degree: int, shape: str) -> list[FretboardPosition]:
    """Return three adjacent strings in fifth-root-third order.

    degree is one-based. Minor and diminished chords lower the major shape's
    third/fifth. If that would require a negative fret, move the fragment up
    one octave. Positions identify notes, not recommended finger numbers.
    """
    _, tones = triad(key, degree)
    root = note_pc(tones[0])
    has_minor_third = degree in (2, 3, 6, 7)
    third = 3 if has_minor_third else 4
    fifth = 6 if degree == 7 else 7
    shift = (root - SHAPE_PC[shape]) % 12
    result = []
    for string in FRAGMENTS[shape]:
        base = SHAPES[shape][string]
        role = (OPEN[string] + base - SHAPE_PC[shape]) % 12
        lower_third = role == 4 and third == 3
        lower_fifth = role == 7 and fifth == 6
        correction = -1 if lower_third or lower_fifth else 0
        result.append(
            {
                "string": string,
                "fret": base + shift + correction,
                "role": {
                    0: "R",
                    4: "♭3" if third == 3 else "3",
                    7: "♭5" if fifth == 6 else "5",
                }[role],
                "note": tones[{0: 0, 4: 1, 7: 2}[role]],
            }
        )
    if any(p["fret"] < 0 for p in result):
        for p in result:
            p["fret"] += 12
    return result


def tones_text(tones: Sequence[str]) -> str:
    return " · ".join(tones)


def composition_question(key: str, degree: int) -> Question:
    chord, tones = triad(key, degree)
    answer = tones_text(tones)
    pool = [tones_text(triad(key, d)[1]) for d in range(1, 8)]
    return Question(
        f"{key} 大调的 {ROMAN[degree-1]} 级 {chord}，组成音是哪三个？",
        answer,
        choices(answer, pool),
        f"先按调号修改音名；从根音 {tones[0]} 沿三度循环连续取 3 音：{answer}。\n在本调中取第 {degree}、{(degree+1)%7+1}、{(degree+3)%7+1} 级，得到 {chord}。",
        meta={"key": key, "degree": degree, "tones": tones},
    )


def fragment_question(key: str, degree: int, shape: str) -> Question:
    fragment = triad_fragment(key, degree, shape)
    target = random.choice(fragment)
    chord, tones = triad(key, degree)
    answer = f'{target["note"]}（{target["role"]}）'
    # Fragment order is 5-R-3; option order here is R-3-5.
    root, third, fifth = fragment[1], fragment[2], fragment[0]
    pool = [
        f'{position["note"]}（{position["role"]}）' for position in (root, third, fifth)
    ]
    # A fourth plausible distractor makes every exercise a genuine four-choice question.
    other = key_scale(key)[degree % 7]
    pool.append(f"{other}（2）")
    return Question(
        f'{chord} 的 {shape} 来源指型：第 {6-target["string"]} 弦 {target["fret"]} 品是什么音／角色？',
        answer,
        choices(answer, pool),
        f"{chord} = {tones_text(tones)}。\n三弦片段从粗到细按 5–R–3 排列；小和弦降三音，减和弦再降五音，根音不动。",
        meta={"key": key, "degree": degree, "target_string": target["string"]},
    )


def staff_question(key: str, stage: StaffStage) -> Question:
    if stage == StaffStage.KEY_SIGNATURE:
        answer = key + " 大调"
        return Question(
            "观察高音谱号后的调号：按大调判断，属于哪个调？",
            answer,
            choices(answer, [k + " 大调" for k in STAFF_KEYS]),
            signature_rule(key) + "\n同一调号也对应关系小调；本模块明确限定为大调。",
            meta={"key": key, "stage": stage},
        )
    degree = random.randint(1, 7)
    note = key_scale(key)[degree - 1]
    if stage == StaffStage.SCALE_NOTES:
        answer = note
        return Question(
            f"{key} 大调中，音名字母 {note[0]} 应写成哪个音？",
            answer,
            choices(answer, [note[0] + "♭", note[0], note[0] + "♯", note[0] + "♯♯"]),
            f"调号影响该音名在所有八度的音。{key} 大调：{tones_text(key_scale(key))}。\n{signature_rule(key)}",
            meta={"key": key, "stage": stage, "degree": degree, "note": note},
        )
    answer = f"{degree} 级 · {note}"
    return Question(
        f"读出五线谱中金色音符：它是 {key} 大调的第几级／哪个音？",
        answer,
        choices(answer, [f"{d} 级 · {n}" for d, n in enumerate(key_scale(key), 1)]),
        f"金色音符为 {note}，是 {key} 大调的第 {degree} 级。\n先读音符所在的线／间，再应用调号；没有临时还原号时，调号持续有效。",
        meta={"key": key, "stage": stage, "degree": degree, "note": note},
    )


def staff_step(note: str, octave: int) -> int:
    """Diatonic staff position relative to treble bottom line E4."""
    return (octave - 4) * 7 + LETTERS.index(note[0]) - 2


def scale_staff(key: str) -> list[tuple[str, int, int]]:
    result = []
    start = LETTERS.index(key[0])
    for i, n in enumerate(key_scale(key) + [key]):
        octave = 4 + (start + i) // 7
        result.append((n, octave, staff_step(n, octave)))
    return result


def caged_lesson(key: str, degree: int, stage: CagedStage) -> str:
    chord, tones = triad(key, degree)
    changes = "、".join(signature_notes(key)) or "无升降号"
    if stage == CagedStage.CHORD_TONES:
        return f"{key} 大调调号：{changes}。三度循环始终按 E–G–B–D–F–A–C 排列，再套用本调升降号。从 {tones[0]} 连续取三个音，得到 {chord} = {tones_text(tones)}。五度圆用来找调号，三度循环用来组和弦。"
    if degree == 7:
        quality = "R–♭3–♭5"
    elif degree in (2, 3, 6):
        quality = "R–♭3–5"
    else:
        quality = "R–3–5"
    return f"{key} 大调 {ROMAN[degree-1]} 级：{chord} = {tones_text(tones)}，相对该和弦根音为 {quality}。选取 CAGED 指型中的三根相邻弦，按 5–R–3 识别音位；小和弦降三音，减和弦再降五音。图为局部三和弦，不要求按完整横按。"


def staff_lesson(key: str, stage: StaffStage) -> str:
    rules = "升号 F–C–G–D–A–E–B；降号 B–E–A–D–G–C–F。"
    if stage == StaffStage.KEY_SIGNATURE:
        return (
            rules
            + " "
            + signature_rule(key)
            + " 调号本身不能区分关系大／小调，这里只练大调。"
        )
    if stage == StaffStage.SCALE_NOTES:
        return f"{key} 大调：{tones_text(key_scale(key))}。先按主音依次写七个不同字母，再按调号添加升降；例如 F♯ 大调保留 E♯ 的正确拼写。"
    return "高音谱号：由下到上五条线为 E–G–B–D–F，四个间为 F–A–C–E。先读线／间上的字母，再应用调号；每个调内音与主音比较即可得到级数。图中音符只使用调号，不含临时变音。"
