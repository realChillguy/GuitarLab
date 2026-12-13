"""Canvas diagrams for the new theory lessons."""

import math
import tkinter as tk
from curriculum import (
    ROMAN,
    SIGNATURES,
    third_cycle,
    triad,
    triad_fragment,
    signature_rule,
    scale_staff,
)
from theory import OPEN, PCS
from training_modes import StaffStage
from theme import BG, INK, MUTED, CYAN, GOLD, FONT


def text(c, x, y, value, size=11, color=INK, **kw):
    return c.create_text(x, y, text=value, fill=color, font=(FONT, size), **kw)


def draw_composition(
    canvas: tk.Canvas, *, key: str, degree: int, show_answer: bool
) -> None:
    """Draw the thirds cycle and seven triads without reading window state."""
    c = canvas
    w = c.logical_width()
    h = c.logical_height()
    reveal = show_answer
    chord, tones = triad(key, degree)
    text(c, 16, 18, f"{key} 大调 · 三度循环 → 各级和弦", 13, anchor="w")
    cx = w * 0.25
    cy = h * 0.54
    radius = min(w * 0.21, h * 0.32)
    c.create_oval(
        cx - radius, cy - radius, cx + radius, cy + radius, outline="#40536E", width=2
    )
    notes = third_cycle(key)
    for i, n in enumerate(notes):
        a = math.radians(i * 360 / 7 - 90)
        x = cx + radius * math.cos(a)
        y = cy + radius * math.sin(a)
        selected = n in tones and reveal
        c.create_oval(
            x - 22,
            y - 17,
            x + 22,
            y + 17,
            fill=CYAN if selected else BG,
            outline="#40536E",
        )
        text(c, x, y, n if reveal else n[0], 12, BG if selected else INK)
    text(c, cx, cy - 6, chord, 16, CYAN)
    text(c, cx, cy + 20, "根 → 三 → 五" if reveal else "先套调号，再取三音", 9, MUTED)
    x = w * 0.51
    y0 = 58
    step = min(30, (h - 92) / 7)
    for d in range(1, 8):
        name, ns = triad(key, d)
        yy = y0 + (d - 1) * step
        selected = d == degree
        text(c, x, yy, ROMAN[d - 1], 11, CYAN if selected else MUTED, anchor="w")
        text(c, x + 55, yy, name, 11, INK, anchor="w")
        text(
            c,
            x + 140,
            yy,
            " · ".join(ns) if reveal else "？ · ？ · ？",
            11,
            GOLD if selected else MUTED,
            anchor="w",
        )
    text(
        c,
        16,
        h - 12,
        "三度循环字母 E–G–B–D–F–A–C · 作答后显示调内升降号和组成音",
        9,
        MUTED,
        anchor="w",
    )


def draw_fragment(
    canvas: tk.Canvas,
    *,
    key: str,
    degree: int,
    shape: str,
    show_answer: bool,
    target_string: int | None = None,
) -> None:
    """Draw a three-string fragment; conceal only the requested position."""
    c = canvas
    w = c.logical_width()
    h = c.logical_height()
    fragment = triad_fragment(key, degree, shape)
    chord, tones = triad(key, degree)
    reveal = show_answer
    left = max(0, min(p["fret"] for p in fragment) - 1)
    right = max(4, max(p["fret"] for p in fragment) + 1)
    x0 = 58
    x1 = w - 35
    y0 = 70
    y1 = h - 60
    dx = (x1 - x0) / (right - left + 1)
    dy = (y1 - y0) / 5
    text(c, 16, 18, f"{chord} · {shape} 来源指型 · 5R3 三弦片段", 13, anchor="w")
    text(c, 16, 40, "5 / ♭5、R、3 / ♭3 是相对本和弦根音的角色", 9, MUTED, anchor="w")
    for f in range(left, right + 1):
        x = x0 + (f - left + 0.5) * dx
        c.create_line(
            x + dx / 2,
            y0 - 10,
            x + dx / 2,
            y1 + 10,
            fill="#40536E",
            width=4 if f == 0 else 2,
        )
        text(c, x, y1 + 22, str(f), 10, MUTED)
    for i in range(6):
        y = y1 - i * dy
        text(c, 22, y, f"{6-i} · {PCS[OPEN[i]%12]}", 9, MUTED)
        c.create_line(x0, y, x1, y, fill="#788CA7", width=max(1, 3 - i // 2))
    target = target_string
    points = []
    for p in fragment:
        x = x0 + (p["fret"] - left + 0.5) * dx
        y = y1 - p["string"] * dy
        points.append((x, y))
    c.create_line(*[n for pt in points for n in pt], fill="#5F777C", width=3)
    for p, (x, y) in zip(fragment, points):
        hidden = not reveal and p["string"] == target
        color = CYAN if not hidden and p["role"] == "R" else GOLD
        c.create_oval(
            x - 18,
            y - 18,
            x + 18,
            y + 18,
            fill=color,
            outline=INK if hidden else color,
            width=2,
        )
        text(c, x, y, "?" if hidden else p["role"], 11, BG)
        if reveal:
            text(c, x + 24, y, p["note"], 10, INK, anchor="w")
    text(
        c,
        16,
        h - 12,
        "只弹标出的三根弦 · 同名音跨八度仍是同一个和弦音",
        9,
        MUTED,
        anchor="w",
    )


def draw_signature_reminder(canvas: tk.Canvas) -> None:
    """Draw the reusable key-signature mnemonic beside the staff."""
    c = canvas
    w = c.logical_width()
    h = c.logical_height()
    text(c, w / 2, 28, "调号记忆", 17, CYAN)
    text(c, w / 2, 77, "升号 →", 12, INK)
    text(c, w / 2, 105, "F C G D A E B", 15, GOLD)
    text(c, w / 2, 148, "降号 →", 12, INK)
    text(c, w / 2, 176, "B E A D G C F", 15, GOLD)
    text(
        c,
        w / 2,
        min(h - 35, 234),
        "升：最后升音 + 半音\n降：倒数第二个降音\nC 无变音 · F 只有 B♭",
        10,
        MUTED,
        justify="center",
    )


def draw_staff(
    canvas: tk.Canvas,
    *,
    key: str,
    stage: StaffStage,
    show_answer: bool,
    study_mode: bool,
    target_degree: int | None = None,
    target_note: str | None = None,
    highlight_signature_index: int | None = None,
) -> None:
    """Draw written guitar pitches; staff_step 0 is the bottom E4 line.

    Quiz targets come from the Question metadata. Study mode displays the
    full scale. Signature questions reveal neither the key nor its scale.
    """
    reveal = show_answer
    c = canvas
    w = c.logical_width()
    h = c.logical_height()
    count = SIGNATURES[key]
    heading = (
        "观察调号，判断大调"
        if not reveal and stage == StaffStage.KEY_SIGNATURE
        else f"{key} 大调 · 高音谱表"
    )
    text(c, 16, 20, heading, 14, anchor="w")
    text(c, 16, 45, "高音谱号 · 吉他常用记谱（实际发声低八度）", 9, MUTED, anchor="w")
    unit = 9
    bottom = min(h - 76, max(150, h * 0.67))
    x0 = 14
    x1 = w - 18
    for step in (0, 2, 4, 6, 8):
        y = bottom - step * unit
        c.create_line(x0, y, x1, y, fill="#92A3BC", width=1)
    c.create_text(32, bottom - 38, text="𝄞", fill=INK, font=("Segoe UI Symbol", 48))
    sharp_steps = [8, 5, 9, 6, 3, 7, 4]
    flat_steps = [4, 7, 3, 6, 2, 5, 1]
    for i in range(abs(count)):
        x = 65 + i * 19
        step = (sharp_steps if count > 0 else flat_steps)[i]
        if i == highlight_signature_index:
            y = bottom - step * unit
            c.create_oval(x - 13, y - 18, x + 13, y + 18, outline=CYAN, width=2)
        text(c, x, bottom - step * unit, "♯" if count > 0 else "♭", 22, GOLD)
    signature_end = 80 + abs(count) * 19
    if stage == StaffStage.KEY_SIGNATURE and not reveal:
        text(c, (signature_end + x1) / 2, bottom - 36, "按调号判断", 15, MUTED)
        text(c, 16, h - 25, "调号只确定音的集合；本题限定大调。", 10, MUTED, anchor="w")
        return
    start = max(145, signature_end + 12)
    spacing = (x1 - start - 8) / 7
    if stage == StaffStage.SCALE_DEGREE and not study_mode:
        notes = [(target_degree - 1, scale_staff(key)[target_degree - 1])]
    else:
        notes = list(enumerate(scale_staff(key)))
    for i, (n, octave, step) in notes:
        x = start + i * spacing
        y = bottom - step * unit
        target = target_degree == i + 1 and not study_mode
        color = GOLD if target else CYAN
        if step < 0:
            for ledger in range(-2, step - 1, -2):
                c.create_line(
                    x - 13,
                    bottom - ledger * unit,
                    x + 13,
                    bottom - ledger * unit,
                    fill=MUTED,
                )
        if step > 8:
            for ledger in range(10, step + 1, 2):
                c.create_line(
                    x - 13,
                    bottom - ledger * unit,
                    x + 13,
                    bottom - ledger * unit,
                    fill=MUTED,
                )
        c.create_oval(x - 7, y - 5, x + 7, y + 5, fill=color, outline=color)
        if step < 4:
            c.create_line(x + 7, y, x + 7, y - 33, fill=color, width=2)
        else:
            c.create_line(x - 7, y, x - 7, y + 33, fill=color, width=2)
        same_letter = (
            stage == StaffStage.SCALE_NOTES and n[0] == (target_note or "?")[0]
        )
        show = reveal or stage == StaffStage.SCALE_NOTES and not same_letter
        if show:
            text(c, x, bottom + 27, n, 11, INK)
            text(c, x, bottom + 47, f"{i%7+1} 级", 9, MUTED)
    if reveal:
        text(c, 16, h - 12, signature_rule(key), 9, MUTED, anchor="w")
    else:
        text(
            c,
            16,
            h - 12,
            "先读线／间，再应用调号；金色音符的答案将在作答后显示。",
            9,
            MUTED,
            anchor="w",
        )
