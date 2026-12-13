"""Guided key-signature lessons, worked examples, and practice milestones.

Course logic is independent of Tk so it can be tested separately.
"""

from dataclasses import dataclass, field
import random

from curriculum import (
    SHARPS,
    FLATS,
    THIRDS,
    SIGNATURES,
    STAFF_KEYS,
    signature_notes,
    signature_rule,
    key_scale,
    composition_question,
)
from theory import LETTERS, Question, choices
from training_modes import StaffCourseLesson

SIGNATURE_MNEMONIC = "Battle Ends And Down Goes Charles' Father"
SIGNATURE_WORDS = ("Battle", "Ends", "And", "Down", "Goes", "Charles'", "Father")
THIRDS_MNEMONIC = "Every Good Band Deserves Fans And Cash"
REQUIRED_STREAK = 3


@dataclass
class StaffCourseProgress:
    """Persist lesson choice and milestones separately from cumulative scores."""

    lesson: StaffCourseLesson = StaffCourseLesson.SIGNATURE_ORDER
    streaks: list[int] = field(default_factory=lambda: [0] * len(StaffCourseLesson))
    mastered: list[bool] = field(
        default_factory=lambda: [False] * len(StaffCourseLesson)
    )

    @property
    def streak(self) -> int:
        return self.streaks[self.lesson]

    def record_answer(self, correct: bool) -> None:
        if correct:
            self.streaks[self.lesson] = min(REQUIRED_STREAK, self.streak + 1)
        else:
            self.streaks[self.lesson] = 0
        if self.streak == REQUIRED_STREAK:
            self.mastered[self.lesson] = True

    def badge(self) -> str:
        status = (
            "已通过"
            if self.mastered[self.lesson]
            else f"连续答对 {self.streak}/{REQUIRED_STREAK}"
        )
        core_count = StaffCourseLesson.THIRDS_CYCLE.value
        return f"本课{status} · 核心 {sum(self.mastered[:core_count])}/{core_count} 课"

    def to_dict(self) -> dict:
        return {
            "lesson": self.lesson.value,
            "streaks": self.streaks[:],
            "mastered": self.mastered[:],
        }

    @classmethod
    def from_dict(cls, data: dict | None) -> "StaffCourseProgress":
        progress = cls()
        if not isinstance(data, dict):
            return progress
        try:
            progress.lesson = StaffCourseLesson(data.get("lesson", 0))
            for index, value in enumerate(
                data.get("streaks", [])[: len(StaffCourseLesson)]
            ):
                progress.streaks[index] = max(0, min(REQUIRED_STREAK, int(value)))
            for index, value in enumerate(
                data.get("mastered", [])[: len(StaffCourseLesson)]
            ):
                progress.mastered[index] = bool(value)
        except (TypeError, ValueError):
            return cls()
        return progress


def _signature_question(key: str, *, focus_task: bool) -> Question:
    count = SIGNATURES[key]
    notes = signature_notes(key)
    focus = len(notes) - 1 if count > 0 else max(0, len(notes) - 2)
    if focus_task:
        answer = notes[focus]
        symbol = "♯" if count > 0 else "♭"
        prompt = (
            "先找关键音：最后一个升音是什么？"
            if count > 0
            else "先找关键音：倒数第二个降音是什么？"
        )
        question = Question(
            prompt,
            answer,
            choices(answer, [letter + symbol for letter in LETTERS]),
            f"关键音是 {answer}。{signature_rule(key)}\n先认字母，再保留符号；E♭ 与 E 是不同的音。",
            meta={"key": key, "course_task": "focus_note", "focus_index": focus},
        )
    else:
        answer = key + " 大调"
        question = Question(
            "按本课规则推导：这个调号对应哪个大调？",
            answer,
            choices(answer, [name + " 大调" for name in STAFF_KEYS]),
            signature_rule(key)
            + "\n无升降号为 C 大调；一个 B♭ 为 F 大调。这两种情况单独记。",
            meta={"key": key, "course_task": "major_key", "focus_index": focus},
        )
    return question


def staff_course_question(
    lesson: StaffCourseLesson, *, study: bool, streak: int = 0
) -> Question:
    """Return one question; later questions apply the skill introduced first.

    Sharp-key practice begins by finding the last sharp. Flat-key practice
    begins by finding the next-to-last flat, then checks the one-flat F-major
    and no-accidental C-major exceptions. Worked examples use fixed keys and never count as answers.
    """
    lesson = StaffCourseLesson(lesson)
    if lesson == StaffCourseLesson.SIGNATURE_ORDER:
        direction = "flat" if study else random.choice(("flat", "sharp"))
        order = FLATS if direction == "flat" else SHARPS
        index = 3 if study else random.randrange(7)
        answer = order[index]
        word = "降号" if direction == "flat" else "升号"
        prefix = "–".join(order[:index]) or "（起点）"
        question = Question(
            f"{word}顺序：{prefix} → ？ 第 {index + 1} 个字母是什么？",
            answer,
            choices(answer, LETTERS),
            f"{word}顺序为 {'–'.join(order)}，本题是 {answer}。\n口诀首字母为 BEADGCF；降号正读，升号倒读。",
            meta={
                "key": "C",
                "course_task": "signature_order",
                "direction": direction,
                "order_index": index,
            },
        )
    elif lesson == StaffCourseLesson.SHARP_KEYS:
        pool = [key for key in STAFF_KEYS if SIGNATURES[key] > 0]
        key = "A" if study else random.choice(pool)
        question = _signature_question(key, focus_task=streak == 0 and not study)
    elif lesson == StaffCourseLesson.FLAT_KEYS:
        if study:
            key = "E♭"
        elif streak == 0:
            key = random.choice([name for name in STAFF_KEYS if SIGNATURES[name] < -1])
        elif streak == 1:
            key = "F"
        elif streak == 2:
            key = "C"
        else:
            key = random.choice([name for name in STAFF_KEYS if SIGNATURES[name] < 0])
        question = _signature_question(key, focus_task=streak == 0 and not study)
    elif lesson == StaffCourseLesson.SCALE_SPELLING:
        if study:
            key = "G"
        elif streak == 0:
            key = "C"
        else:
            key = random.choice(STAFF_KEYS)
        degree = 7 if study else random.randint(2, 7)
        note = key_scale(key)[degree - 1]
        question = Question(
            f"{key} 大调：先写七个字母。字母 {note[0]} 应按调号写成哪个音？",
            note,
            choices(note, [note[0] + "♭", note[0], note[0] + "♯", note[0] + "♯♯"]),
            f"{key} 大调为 {' · '.join(key_scale(key))}，此音为 {note}。\n调号作用于同名音的所有八度；无升降号时保留自然音。",
            meta={
                "key": key,
                "degree": degree,
                "note": note,
                "course_task": "scale_note",
            },
        )
    elif not study and streak == 0:
        index = random.randint(1, 6)
        answer = THIRDS[index]
        question = Question(
            f"三度口诀顺序：{'–'.join(THIRDS[:index])} → ？",
            answer,
            choices(answer, LETTERS),
            f"Every Good Band Deserves Fans And Cash：E–G–B–D–F–A–C。\n本题是 {answer}。这个循环按字母取三度，半音距离不必相同。",
            meta={"key": "C", "order_index": index, "course_task": "thirds_order"},
        )
    else:
        key = "G" if study else random.choice(STAFF_KEYS)
        degree = 5 if study else random.randint(1, 7)
        question = composition_question(key, degree)
        question.meta["course_task"] = "thirds_chord"
    question.meta["course_lesson"] = lesson.value
    return question


def staff_course_lesson_text(lesson: StaffCourseLesson) -> str:
    """Short method + worked example, shown before independent practice."""
    lessons = {
        StaffCourseLesson.SIGNATURE_ORDER: (
            "口诀 Battle Ends And Down Goes Charles' Father，取每词首字母为 BEADGCF。"
            "降号从左向右：B–E–A–D–G–C–F；升号从右向左：F–C–G–D–A–E–B。先记字母顺序，再加 ♭ / ♯。"
            "\n感谢 Ricky Comiskey 在 YouTube 上分享这句调号口诀。"
        ),
        StaffCourseLesson.SHARP_KEYS: (
            "① 从谱表左向右找最后一个升音；② 把该音升高半音，得到大调主音。"
            "示范：F♯、C♯、G♯，最后是 G♯，升半音得到 A，所以是 A 大调。"
        ),
        StaffCourseLesson.FLAT_KEYS: (
            "两个及以上降号时，倒数第二个降音就是大调主音。示范：B♭、E♭、A♭，倒数第二个为 E♭，即 E♭ 大调。"
            "只有一个 B♭ 时单独记 F 大调；没有升降号时为 C 大调。"
        ),
        StaffCourseLesson.SCALE_SPELLING: (
            "① 从主音写出七个不同字母；② 按调号修改对应字母。G 大调先写 G A B C D E F，再把 F 改成 F♯。"
            "调号作用于所有八度，保留 E♯、C♭ 等正确拼写。"
        ),
        StaffCourseLesson.THIRDS_CYCLE: (
            "口诀 Every Good Band Deserves Fans And Cash，首字母为 EGBDFAC。先套本调升降号，再从和弦根音连取三音。"
            "G 大调 V 级从 D 取 D–F♯–A；三度循环与五度圆的排列用途不同。"
        ),
    }
    return lessons[lesson]
