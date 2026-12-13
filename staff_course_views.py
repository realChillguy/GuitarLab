"""Canvas presentation for the guided key-signature course."""

import tkinter as tk

from curriculum import FLATS, SHARPS, THIRDS
from lesson_views import text, draw_staff, draw_composition
from staff_course import SIGNATURE_WORDS, SIGNATURE_MNEMONIC, THIRDS_MNEMONIC
from theory import Question
from training_modes import StaffCourseLesson, STAFF_COURSE_LABELS, StaffStage
from theme import BG, INK, MUTED, CYAN, GOLD


def _draw_lesson_index(
    canvas: tk.Canvas, lesson: StaffCourseLesson, *, show_answer: bool
) -> None:
    width, height = canvas.logical_width(), canvas.logical_height()
    text(canvas, width / 2, 23, "调号入门", 16, CYAN)
    line_height = min(25, max(17, (height - 110) / 5))
    for index, (item, label) in enumerate(STAFF_COURSE_LABELS.items()):
        text(
            canvas,
            14,
            52 + index * line_height,
            label,
            10,
            GOLD if item == lesson else MUTED,
            anchor="w",
        )
    top = min(height - 65, 62 + len(StaffCourseLesson) * line_height)
    if show_answer:
        mnemonic = (
            THIRDS_MNEMONIC
            if lesson == StaffCourseLesson.THIRDS_CYCLE
            else SIGNATURE_MNEMONIC
        )
        text(
            canvas,
            width / 2,
            top,
            mnemonic,
            10,
            INK,
            width=width - 28,
            anchor="n",
            justify="center",
        )
    else:
        text(
            canvas,
            width / 2,
            top,
            "先回忆步骤，再选择答案\n返回示范可以重新学习",
            10,
            MUTED,
            width=width - 24,
            anchor="n",
            justify="center",
        )


def _draw_order(
    canvas: tk.Canvas,
    question: Question,
    *,
    show_answer: bool,
    study_mode: bool,
    thirds: bool,
) -> None:
    width, height = canvas.logical_width(), canvas.logical_height()
    if thirds:
        order = THIRDS
        words = THIRDS_MNEMONIC.split()
        title = (
            "三度循环：取每个词的首字母"
            if show_answer
            else "回忆三度口诀，补全下一个字母"
        )
        direction = "顺着循环读完，再回到 E"
    else:
        order = FLATS if question.meta["direction"] == "flat" else SHARPS
        words = SIGNATURE_WORDS if order == FLATS else tuple(reversed(SIGNATURE_WORDS))
        title = (
            "升降号顺序：同一句口诀，两个方向"
            if show_answer
            else "按本题方向，回忆下一个字母"
        )
        direction = "降号按原口诀正读" if order == FLATS else "升号按原口诀倒读"
    text(canvas, 16, 24, title, 13, INK, anchor="w")
    dx = (width - 50) / 7
    y = height * 0.34 if show_answer else height * 0.48
    target = question.meta.get("order_index", 3)
    for index, letter in enumerate(order):
        x = 25 + (index + 0.5) * dx
        color = GOLD if index == target and not study_mode else CYAN
        canvas.create_oval(
            x - 18, y - 18, x + 18, y + 18, fill=BG, outline=color, width=2
        )
        if show_answer or index < target:
            label = letter
        elif index == target:
            label = "?"
        else:
            label = "·"
        text(canvas, x, y, label, 16, color)
        if show_answer:
            text(canvas, x, y + 27, words[index], 9, INK, width=dx - 4, anchor="n")
    if show_answer and not thirds:
        text(
            canvas,
            20,
            height * 0.64,
            "降号 →  B  E  A  D  G  C  F",
            13,
            GOLD,
            anchor="w",
        )
        text(
            canvas,
            20,
            height * 0.82,
            "升号 →  F  C  G  D  A  E  B",
            13,
            CYAN,
            anchor="w",
        )
    else:
        text(canvas, 20, height - 24, direction, 11, MUTED, anchor="w")


def draw_staff_course(
    lesson_canvas: tk.Canvas,
    diagram_canvas: tk.Canvas,
    *,
    question: Question,
    lesson: StaffCourseLesson,
    show_answer: bool,
    study_mode: bool,
) -> None:
    """Render explicit course data; never read or change window/session state."""
    _draw_lesson_index(lesson_canvas, lesson, show_answer=show_answer)
    task = question.meta["course_task"]
    if task in ("signature_order", "thirds_order"):
        _draw_order(
            diagram_canvas,
            question,
            show_answer=show_answer,
            study_mode=study_mode,
            thirds=task == "thirds_order",
        )
    elif task == "thirds_chord":
        draw_composition(
            diagram_canvas,
            key=question.meta["key"],
            degree=question.meta["degree"],
            show_answer=show_answer,
        )
    else:
        stage = (
            StaffStage.SCALE_NOTES if task == "scale_note" else StaffStage.KEY_SIGNATURE
        )
        draw_staff(
            diagram_canvas,
            key=question.meta["key"],
            stage=stage,
            show_answer=show_answer,
            study_mode=study_mode,
            target_degree=question.meta.get("degree"),
            target_note=question.meta.get("note"),
            highlight_signature_index=question.meta.get("focus_index"),
        )
