"""GuitarLab — a standalone, dependency-free Windows learning app."""

import json
import math
import os
from pathlib import Path
import queue
import random
import time
import tkinter as tk
from display import (
    Diagram,
    px,
    button_surface,
    blend,
    enable_native_resolution,
    measure_display,
)

from theory import (
    KEYS,
    KEY_PC,
    OPEN,
    PCS,
    CHORDS,
    TRIAD_QUALITIES,
    EMPTY_OPTION,
    Question,
    voicing,
    interval_question,
    pitch_question,
    chord_question,
    caged_question,
    spelled_midi,
    note_name,
)
from studio import Studio
from theme import EDGE
from audio import AudioEvent, Player, reference_events
from curriculum import (
    STAFF_KEYS,
    STAFF_STAGES,
    ROMAN,
    composition_question,
    fragment_question,
    staff_question,
    caged_lesson,
    staff_lesson,
    triad_fragment,
    scale_staff,
)
from lesson_views import (
    draw_composition,
    draw_fragment,
    draw_staff,
    draw_signature_reminder,
)
from training_modes import (
    TrainingMode,
    ChordPracticeMode,
    CHORD_MODE_LABELS,
    CagedStage,
    StaffStage,
    StaffCourseLesson,
    STAFF_COURSE_LABELS,
    MODE_LABELS,
    CAGED_STAGE_LABELS,
)
from theme import BG, PANEL, INK, MUTED, CYAN, GOLD, RED, GREEN, FONT
from staff_course import (
    StaffCourseProgress,
    staff_course_question,
    staff_course_lesson_text,
    REQUIRED_STREAK,
)
from staff_course_views import draw_staff_course

# Menu order and saved score labels stay compatible with earlier versions.
# Fixed-root quizzes and chord audition share this octave selector.
CHORD_OCTAVES = range(2, 7)
DEFAULT_CHORD_OCTAVE = 4
CHORD_AUDITION_LABELS = {
    "大三和弦": "大三和弦 · major",
    "小三和弦": "小三和弦 · minor",
    "增三和弦": "增三和弦 · aug",
    "减三和弦": "减三和弦 · dim",
    "挂二和弦": "挂二和弦 · sus2",
    "挂四和弦": "挂四和弦 · sus4",
    "属七和弦": "属七和弦 · 7",
    "大七和弦": "大七和弦 · maj7",
    "小七和弦": "小七和弦 · m7",
}
MODULES = list(MODE_LABELS.values())
STAGES = list(CAGED_STAGE_LABELS.values())
LESSONS = [
    "先记 CAGED 的根音八度骨架，再添加三音和五音。C、A、G、E、D 是五种指型名称，实际和弦名由根音决定。图中 R 连线表示同名根音的八度关系；第 1 弦在上，第 6 弦在下。",
    "同一个大三和弦可以用五种形状连接整个指板。循环次序是 C → A → G → E → D → C；实际从哪个形状开始，取决于调和把位。先练局部三音，不必强行按完整 G / C 大横按。",
    "五度圆用于组织调与和声，CAGED 用于组织指板位置。顺时针走一格是上行纯五度（7 半音）；逆时针走一格是上行纯四度（5 半音）。先读调名，再把同一指型移到新根音。",
    "大调音阶按全全半全全全半排列；每个音叠三度得到：I、ii、iii、IV、V、vi、vii°。先说出根音和性质，再在五弦或六弦找位置。当前指板只展示主和弦的大三和弦 CAGED 图。",
]


class RoundedButton(tk.Canvas):
    def __init__(
        self,
        parent,
        text,
        command,
        width=160,
        height=44,
        fill=PANEL,
        fg=INK,
        font_size=11,
    ):
        super().__init__(
            parent,
            width=px(width),
            height=px(height),
            highlightthickness=0,
            bg=parent.cget("bg"),
            cursor="hand2",
        )
        self.label = text
        self.command = command
        self.color = fill
        self.fg = fg
        self.active = True
        self.font_size = font_size
        self.press = 0.0
        self.hovered = False
        self.animation = None
        self.bind("<Destroy>", self.cancel_animation)
        self.bind("<Configure>", lambda e: self.draw())
        self.bind("<Button-1>", lambda e: self.invoke())
        self.bind("<Enter>", lambda e: self.draw(True))
        self.bind("<Leave>", lambda e: self.draw(False))
        self.configure(takefocus=1)
        self.bind("<Return>", lambda e: self.invoke())
        self.bind("<space>", lambda e: self.invoke())
        self.bind("<FocusIn>", lambda e: self.draw(True))
        self.bind("<FocusOut>", lambda e: self.draw(False))

    def cancel_animation(self, event=None):
        if self.animation is not None:
            self.after_cancel(self.animation)
            self.animation = None

    def animate(self):
        # Use elapsed time so busy frames never stretch the motion or queue clicks.
        elapsed = time.perf_counter() - self.press_start
        self.press = max(0, min(elapsed / 0.05, (0.14 - elapsed) / 0.09))
        self.draw()
        self.animation = self.after(10, self.animate) if elapsed < 0.14 else None

    def draw(self, hover=None):
        if hover is not None:
            self.hovered = hover
        hover = self.hovered and self.active
        self.delete("all")
        w = self.winfo_width()
        h = self.winfo_height()
        if w < 8 or h < 8:
            return
        fill = self.color if self.active or self.color in (GREEN, RED) else PANEL
        dark = fill in (PANEL, BG, "#213C4A")
        if self.press:
            target = INK if dark else BG
            fill = (
                "#"
                + blend(
                    bytes.fromhex(fill[1:]),
                    bytes.fromhex(target[1:]),
                    self.press * 0.16,
                ).hex()
            )
        edge = CYAN if hover else (EDGE if dark else fill)
        inset = px(2 * self.press)
        data = button_surface(
            w - 2 * inset,
            h - 2 * inset,
            self.cget("bg"),
            edge,
            fill,
            px(2 if hover else 1),
            px(12),
        )
        self.surface = tk.PhotoImage(master=self, data=data, format="PPM")
        self.create_image(inset, inset, anchor="nw", image=self.surface)
        self.create_text(
            w / 2,
            h / 2 + px(self.press),
            text=self.label,
            fill=self.fg if self.active or self.color in (GREEN, RED) else MUTED,
            font=(FONT, self.font_size, "bold"),
            width=max(px(60), w - px(20)),
        )

    def set(self, text=None, fill=None, fg=None, active=None):
        if text is not None:
            self.label = text
        if fill is not None:
            self.color = fill
        if fg is not None:
            self.fg = fg
        if active is not None:
            self.active = active
        self.draw()

    def invoke(self):
        if self.active:
            if self.winfo_ismapped() and self.animation is None:
                self.press_start = time.perf_counter()
                self.animation = self.after(8, self.animate)
            self.command()


class GuitarLab(tk.Tk):
    """Coordinate exercise state, widgets, score persistence, and playback."""

    def __init__(self, data_path: str | Path | None = None):
        enable_native_resolution()
        super().__init__()
        measure_display(self)
        self.title("GuitarLab · 吉他乐理练习室")
        self.geometry(f"{px(1200)}x{px(820)}")
        self.minsize(px(1000), px(740))
        self.configure(bg=BG)
        base = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "GuitarLab"
        self.data_path = Path(data_path) if data_path else base / "progress.json"
        self.settings = {
            "volume": 0.35,
            "speed": 1.0,
            "low": 36,
            "high": 95,
            "chord_types": list(TRIAD_QUALITIES),
            "chord_mode": ChordPracticeMode.RANDOM.value,
            "chord_root": "C",
            "chord_octave": DEFAULT_CHORD_OCTAVE,
        }
        self.stats = {m: {"total": 0, "correct": 0} for m in MODULES}
        self.practice_log = {}
        self.in_studio = False
        self.staff_course = StaffCourseProgress()
        self.load()
        self.mode = TrainingMode.CAGED
        self.key = "C"
        self.shape = "C"
        self.stage = CagedStage.ROOT_LOCATION
        self.degree = 1
        self.staff_stage = StaffStage.KEY_SIGNATURE
        self.question = None
        self.chord_audition_quality = "大三和弦"
        self.answered = False
        self.study = False
        self.player = Player()
        self.events = queue.Queue()
        self.audio_token = None
        self.playing_events = None
        self.autoplay_id = None
        self.poll_id = None
        self.build()
        self.new_question()
        self.poll_id = self.after(80, self.poll)
        self.protocol("WM_DELETE_WINDOW", self.close)
        for i in range(4):
            self.bind(str(i + 1), lambda e, i=i: self.answer(i))
        self.bind("<space>", self.space_key)
        self.bind("<Return>", self.enter_key)
        self.bind("<Escape>", lambda e: self.hide_drawer())

    def load(self):
        try:
            data = json.loads(self.data_path.read_text(encoding="utf-8"))
            for m in MODULES:
                s = data.get("stats", {}).get(m, {})
                total = max(0, int(s.get("total", 0)))
                correct = max(0, min(total, int(s.get("correct", 0))))
                self.stats[m] = {"total": total, "correct": correct}
            self.staff_course = StaffCourseProgress.from_dict(data.get("staff_course"))
            log = data.get("practice", {})
            if isinstance(log, dict) and isinstance(log.get("done"), list):
                self.practice_log = log
            settings = data.get("settings", {})
            self.settings["volume"] = max(
                0.05, min(0.8, float(settings.get("volume", 0.35)))
            )
            self.settings["speed"] = max(0.6, min(1.5, float(settings.get("speed", 1))))
            selected_types = settings.get("chord_types")
            if isinstance(selected_types, list):
                selected_types = [name for name in CHORDS if name in selected_types]
            else:
                # Preserve the old beginner/advanced pool on the first upgrade.
                selected_types = list(
                    CHORDS if settings.get("advanced") else TRIAD_QUALITIES
                )
            self.settings["chord_types"] = selected_types or list(TRIAD_QUALITIES)
            if settings.get("chord_mode") in [mode.value for mode in ChordPracticeMode]:
                self.settings["chord_mode"] = int(settings["chord_mode"])
            if settings.get("chord_root") in PCS:
                self.settings["chord_root"] = settings["chord_root"]
            if settings.get("chord_octave") in CHORD_OCTAVES:
                self.settings["chord_octave"] = int(settings["chord_octave"])
            if (settings.get("low"), settings.get("high")) in [
                (36, 95),
                (60, 71),
                (48, 95),
            ]:
                self.settings["low"] = settings["low"]
                self.settings["high"] = settings["high"]
        except (OSError, ValueError, TypeError):
            pass

    def save(self):
        try:
            self.data_path.parent.mkdir(parents=True, exist_ok=True)
            temp = self.data_path.with_suffix(".tmp")
            temp.write_text(
                json.dumps(
                    {
                        "practice": self.practice_log,
                        "stats": self.stats,
                        "settings": self.settings,
                        "staff_course": self.staff_course.to_dict(),
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
            temp.replace(self.data_path)
        except OSError:
            self.status.set("成绩暂未保存：请检查本地目录写入权限。")

    def label(self, parent, text, size=11, color=INK, **kwargs):
        return tk.Label(
            parent,
            text=text,
            bg=parent.cget("bg"),
            fg=color,
            font=(FONT, size),
            **kwargs,
        )

    def build(self) -> None:
        """Create window sections in their visual order."""
        self._build_header()
        self.body = tk.Frame(self, bg=BG)
        self.body.pack(fill="both", expand=True, padx=px(26), pady=px((4, 12)))
        self._build_training_controls()
        self._build_chord_controls()
        self._build_staff_course_controls()
        self._build_diagrams()
        self._build_chord_audition_panel()
        self._build_question_panel()
        self._build_footer()
        self._build_drawer()
        self.studio = Studio(self, RoundedButton)

    def _build_header(self) -> None:
        header = tk.Frame(self, bg=BG)
        header.pack(fill="x", padx=px(24), pady=px((16, 8)))
        RoundedButton(
            header, "☰", self.toggle_drawer, width=48, fill=PANEL, font_size=17
        ).pack(side="left")
        tk.Label(
            header, text="GuitarLab", bg=BG, fg=INK, font=("Segoe UI", 20, "bold")
        ).pack(side="left", padx=px((14, 24)))
        self.quiz_tab = RoundedButton(
            header, "专项训练", self.show_quiz, width=112, height=40, fill=CYAN, fg=BG
        )
        self.quiz_tab.pack(side="left")
        self.studio_tab = RoundedButton(
            header, "练琴计划", self.show_studio, width=112, height=40
        )
        self.studio_tab.pack(side="left", padx=px(6))
        tk.Frame(self, bg=EDGE, height=1).pack(fill="x", padx=px(26), pady=px((4, 10)))
        RoundedButton(header, "练习设置", self.open_settings, width=120).pack(
            side="right"
        )
        self.score = tk.StringVar()
        tk.Label(header, textvariable=self.score, bg=BG, fg=CYAN, font=(FONT, 11)).pack(
            side="right", padx=px(20)
        )

    def _build_training_controls(self) -> None:
        title_row = tk.Frame(self.body, bg=BG)
        title_row.pack(fill="x")
        self.title_var = tk.StringVar()
        tk.Label(
            title_row,
            textvariable=self.title_var,
            bg=BG,
            fg=INK,
            font=(FONT, 20, "bold"),
        ).pack(side="left")
        self.mode_button = RoundedButton(
            title_row, "学习图解", self.toggle_study, width=130, fill=CYAN, fg=BG
        )
        self.mode_button.pack(side="right")
        self.subtitle = tk.StringVar()
        tk.Label(
            self.body,
            textvariable=self.subtitle,
            bg=BG,
            fg=MUTED,
            font=(FONT, 10),
            anchor="w",
        ).pack(fill="x", pady=px((4, 8)))
        self.controls = tk.Frame(self.body, bg=BG)
        self.controls.pack(fill="x", pady=px((0, 8)))
        self.key_var = tk.StringVar(value="C")
        self.shape_var = tk.StringVar(value="C")
        self.stage_var = tk.StringVar(value=STAGES[0])
        self.degree_var = tk.StringVar(value="1 · I")
        self.label(self.controls, "调").pack(side="left", padx=px((0, 5)))
        self.menu(self.controls, self.key_var, KEYS, self.context_changed).pack(
            side="left"
        )
        self.label(self.controls, "指型").pack(side="left", padx=px((16, 5)))
        self.menu(
            self.controls, self.shape_var, list("CAGED"), self.context_changed
        ).pack(side="left")
        self.menu(self.controls, self.stage_var, STAGES, self.stage_changed).pack(
            side="left", padx=px(16)
        )
        self.degree_control = tk.Frame(self.controls, bg=BG)
        self.label(self.degree_control, "级数").pack(side="left", padx=px((0, 5)))
        self.menu(
            self.degree_control,
            self.degree_var,
            [f"{i+1} · {r}" for i, r in enumerate(ROMAN)],
            self.context_changed,
        ).pack(side="left")
        RoundedButton(
            self.controls, "随机调 / 指型", self.random_context, width=154, height=36
        ).pack(side="right")
        self.staff_controls = tk.Frame(self.body, bg=BG)
        self.staff_key_var = tk.StringVar(value="G")
        self.staff_stage_var = tk.StringVar(value=STAFF_STAGES[0])
        self.staff_key_control = tk.Frame(self.staff_controls, bg=BG)
        self.label(self.staff_key_control, "大调").pack(side="left", padx=px((0, 6)))
        self.menu(
            self.staff_key_control,
            self.staff_key_var,
            STAFF_KEYS,
            self.staff_context_changed,
        ).pack(side="left")
        self.staff_key_control.pack(side="left", padx=px((0, 16)))
        self.staff_stage_menu = self.menu(
            self.staff_controls,
            self.staff_stage_var,
            STAFF_STAGES,
            self.staff_context_changed,
        )
        self.staff_stage_menu.pack(side="left")
        self.staff_hint_label = self.label(
            self.staff_controls, "识别调号题随机抽调 · 只考大调", 10, MUTED
        )
        self.staff_hint_label.pack(side="right")

    @property
    def chord_practice_mode(self) -> ChordPracticeMode:
        """Read the persisted practice mode rather than maintaining a second copy."""
        return ChordPracticeMode(self.settings["chord_mode"])

    @property
    def chord_root_midi(self) -> int:
        """Combine the selected pitch class and octave for fixed-root practice."""
        return 12 * (self.settings["chord_octave"] + 1) + PCS.index(
            self.settings["chord_root"]
        )

    @property
    def is_chord_audition(self) -> bool:
        return (
            self.mode == TrainingMode.CHORD
            and self.chord_practice_mode == ChordPracticeMode.AUDITION
        )

    def _build_chord_controls(self) -> None:
        self.chord_controls = tk.Frame(self.body, bg=BG)
        self.chord_mode_var = tk.StringVar(
            value=CHORD_MODE_LABELS[self.chord_practice_mode]
        )
        self.chord_root_var = tk.StringVar(value=self.settings["chord_root"])
        self.label(self.chord_controls, "练习方式").pack(side="left", padx=px((0, 6)))
        self.menu(
            self.chord_controls,
            self.chord_mode_var,
            list(CHORD_MODE_LABELS.values()),
            self.chord_context_changed,
        ).pack(side="left")
        self.chord_root_control = tk.Frame(self.chord_controls, bg=BG)
        self.label(self.chord_root_control, "根音").pack(side="left", padx=px((16, 6)))
        self.menu(
            self.chord_root_control,
            self.chord_root_var,
            PCS,
            self.chord_context_changed,
        ).pack(side="left")
        self.chord_octave_var = tk.IntVar(value=self.settings["chord_octave"])
        self.chord_octave_text = tk.StringVar(value=note_name(self.chord_root_midi))
        self.label(self.chord_root_control, "八度", 10, MUTED).pack(
            side="left", padx=px((16, 4))
        )
        self.chord_octave_scale = tk.Scale(
            self.chord_root_control,
            variable=self.chord_octave_var,
            from_=CHORD_OCTAVES.start,
            to=CHORD_OCTAVES.stop - 1,
            resolution=1,
            tickinterval=1,
            orient="horizontal",
            showvalue=False,
            length=px(210),
            width=px(10),
            sliderlength=px(22),
            bd=0,
            highlightthickness=0,
            bg=BG,
            fg=MUTED,
            troughcolor=PANEL,
            activebackground=CYAN,
            font=(FONT, 9),
        )
        self.chord_octave_scale.pack(side="left")
        self.chord_octave_var.trace_add("write", self.chord_octave_changed)
        tk.Label(
            self.chord_root_control,
            textvariable=self.chord_octave_text,
            bg=BG,
            fg=CYAN,
            font=(FONT, 11, "bold"),
            width=5,
        ).pack(side="left", padx=px((8, 0)))
        self.chord_hint_label = self.label(self.chord_controls, "", 10, MUTED)
        self.chord_hint_label.pack(side="right")

    @property
    def is_staff_course(self) -> bool:
        return (
            self.mode == TrainingMode.STAFF
            and self.staff_stage == StaffStage.GUIDED_COURSE
        )

    def _build_staff_course_controls(self) -> None:
        self.staff_course_controls = tk.Frame(self.body, bg=BG)
        self.staff_course_lesson_var = tk.StringVar(
            value=STAFF_COURSE_LABELS[self.staff_course.lesson]
        )
        self.menu(
            self.staff_course_controls,
            self.staff_course_lesson_var,
            list(STAFF_COURSE_LABELS.values()),
            self.staff_course_lesson_changed,
        ).pack(side="left")
        self.course_previous = RoundedButton(
            self.staff_course_controls,
            "← 上一课",
            lambda: self.move_staff_course(-1),
            width=100,
            height=34,
        )
        self.course_previous.pack(side="left", padx=px((12, 4)))
        self.course_next = RoundedButton(
            self.staff_course_controls,
            "下一课 →",
            lambda: self.move_staff_course(1),
            width=100,
            height=34,
        )
        self.course_next.pack(side="left")
        self.course_progress = tk.StringVar(value=self.staff_course.badge())
        tk.Label(
            self.staff_course_controls,
            textvariable=self.course_progress,
            bg=BG,
            fg=CYAN,
            font=(FONT, 10),
        ).pack(side="right")

    def _refresh_staff_course_controls(self) -> None:
        self.staff_course_lesson_var.set(STAFF_COURSE_LABELS[self.staff_course.lesson])
        self.course_progress.set(self.staff_course.badge())
        self.course_previous.set(
            active=self.staff_course.lesson > StaffCourseLesson.SIGNATURE_ORDER
        )
        self.course_next.set(
            text=(
                "补充课 →"
                if self.staff_course.lesson == StaffCourseLesson.SCALE_SPELLING
                else "下一课 →"
            ),
            active=self.staff_course.lesson < StaffCourseLesson.THIRDS_CYCLE,
        )

    def _build_diagrams(self) -> None:
        self.visual = tk.Frame(self.body, bg=PANEL)
        self.visual.pack(fill="both", expand=True, pady=px((0, 10)))
        self.circle = Diagram(
            self.visual, bg=PANEL, highlightthickness=0, width=px(280), height=px(215)
        )
        self.circle.pack(side="left", fill="y", padx=px(8), pady=px(8))
        self.board = Diagram(
            self.visual, bg=PANEL, highlightthickness=0, height=px(215)
        )
        self.board.pack(
            side="left", fill="both", expand=True, padx=px((2, 14)), pady=px(8)
        )
        self.circle.bind("<Configure>", lambda e: self.draw_visual())
        self.board.bind("<Configure>", lambda e: self.draw_visual())

    def _build_chord_audition_panel(self) -> None:
        self.chord_audition_panel = tk.Frame(
            self.visual, bg=PANEL, padx=px(24), pady=px(16)
        )
        self.label(self.chord_audition_panel, "点击和弦，比较听感", 20).pack(
            anchor="w", pady=px((0, 4))
        )
        self.label(
            self.chord_audition_panel,
            "固定根音和八度，先比较大、小、增、减，再听挂留与七和弦。",
            11,
            MUTED,
        ).pack(anchor="w", pady=px((0, 14)))
        grid = tk.Frame(self.chord_audition_panel, bg=PANEL)
        grid.pack(fill="both", expand=True)
        self.chord_audition_buttons = {}
        for index, (quality, label) in enumerate(CHORD_AUDITION_LABELS.items()):
            row, column = divmod(index, 3)
            grid.columnconfigure(column, weight=1, uniform="chord_audition")
            grid.rowconfigure(row, weight=1, uniform="chord_audition")
            button = RoundedButton(
                grid,
                label,
                lambda quality=quality: self.play_chord(quality),
                height=56,
                fill=BG,
                font_size=13,
            )
            button.grid(row=row, column=column, sticky="nsew", padx=px(6), pady=px(6))
            self.chord_audition_buttons[quality] = button

    def _show_chord_audition(self) -> None:
        self.feedback_label.configure(height=2)
        self.answers_frame.pack_forget()
        for button in self.answer_buttons:
            button.set(active=False)
        self.next_button.set(active=False)
        self.next_button.pack_forget()
        root = note_name(self.chord_root_midi)
        quality = self.chord_audition_quality
        self.q_var.set(f"根音 {root} · {quality}")
        notes = self._build_audio_events()[0][0]
        self.feedback.set(
            "组成音（音高）："
            + " · ".join(note_name(note) for note in notes)
            + "\n播放中可切换和弦。听完后点击同一按钮或按空格重播。"
        )
        for name, button in self.chord_audition_buttons.items():
            selected = name == quality
            button.set(fill=CYAN if selected else BG, fg=BG if selected else INK)

    def play_chord(self, quality: str) -> None:
        """Audition one chosen quality at the current root, without scoring."""
        if not self.is_chord_audition:
            return
        if self.chord_audition_quality != quality:
            self.chord_audition_quality = quality
            self._show_chord_audition()
        self.play_question()

    def _build_question_panel(self) -> None:
        self.lesson = tk.Label(
            self.body,
            bg=PANEL,
            fg=INK,
            font=(FONT, 11),
            anchor="w",
            justify="left",
            wraplength=px(1080),
            padx=px(16),
            pady=px(12),
        )
        self.lesson.bind(
            "<Configure>",
            lambda e: self.lesson.configure(wraplength=max(300, e.width - px(32))),
        )
        self.q_var = tk.StringVar()
        self.q_label = tk.Label(
            self.body,
            textvariable=self.q_var,
            bg=BG,
            fg=INK,
            font=(FONT, 15, "bold"),
            anchor="w",
            wraplength=px(1100),
        )
        self.q_label.pack(fill="x", pady=px((4, 6)))
        self.q_label.bind(
            "<Configure>",
            lambda e: self.q_label.configure(wraplength=max(300, e.width - px(8))),
        )
        self.answers_frame = tk.Frame(self.body, bg=BG)
        self.answers_frame.pack(fill="x")
        self.answer_buttons = []
        for i in range(4):
            self.answers_frame.columnconfigure(i, weight=1, uniform="answers")
            b = RoundedButton(
                self.answers_frame,
                "",
                lambda i=i: self.answer(i),
                height=56,
                font_size=12,
            )
            b.grid(row=0, column=i, sticky="ew", padx=px((0, 8 if i < 3 else 0)))
            self.answer_buttons.append(b)
        self.feedback = tk.StringVar(value="")
        self.feedback_label = tk.Label(
            self.body,
            textvariable=self.feedback,
            bg=BG,
            fg=MUTED,
            font=(FONT, 11),
            justify="left",
            anchor="w",
            wraplength=px(1090),
            height=3,
        )
        self.feedback_label.pack(fill="x", pady=px((8, 5)))
        self.feedback_label.bind(
            "<Configure>",
            lambda e: self.feedback_label.configure(
                wraplength=max(300, e.width - px(8))
            ),
        )

    def _build_footer(self) -> None:
        footer = tk.Frame(self.body, bg=BG)
        footer.pack(fill="x")
        self.play_button = RoundedButton(
            footer, "▶ 播放", self.play_question, width=180, fill=CYAN, fg=BG
        )
        self.play_button.pack(side="left")
        RoundedButton(footer, "■ 停止", self.stop_audio, width=94).pack(
            side="left", padx=px(8)
        )
        self.next_button = RoundedButton(
            footer, "下一题 →", self.new_question, width=160, fill=GOLD, fg=BG
        )
        self.next_button.pack(side="right")
        self.status = tk.StringVar(value="")
        tk.Label(
            self.body,
            textvariable=self.status,
            bg=BG,
            fg=MUTED,
            font=(FONT, 9),
            anchor="w",
        ).pack(fill="x", pady=px((8, 0)))

    def _build_drawer(self) -> None:
        self.drawer = tk.Frame(
            self, bg=PANEL, highlightbackground="#334761", highlightthickness=1
        )
        self.label(self.drawer, "训练系统", 16).pack(
            anchor="w", padx=px(20), pady=px((14, 8))
        )
        RoundedButton(
            self.drawer,
            "练琴计划    /    每日 30 分钟",
            self.show_studio,
            width=244,
            height=44,
            fill=CYAN,
            fg=BG,
        ).pack(pady=px(4))
        self.nav_buttons = []
        for i, m in enumerate(MODULES):
            item = RoundedButton(
                self.drawer,
                f"0{i+1}     {m}",
                lambda i=i: self.switch_module(i),
                width=244,
                height=46,
                fill=BG,
            )
            item.pack(padx=px(12), pady=px(3))
            self.nav_buttons.append(item)
        self.label(
            self.drawer,
            "1–4 选择答案\n空格重播 · Enter 下一题\nEsc 收起菜单",
            10,
            MUTED,
            justify="left",
        ).pack(anchor="w", padx=px(22), pady=px(14))
        RoundedButton(self.drawer, "关闭菜单", self.hide_drawer, width=240).pack(
            padx=px(12)
        )

    def menu(self, parent, var, items, command):
        widget = tk.OptionMenu(parent, var, *items, command=lambda _: command())
        # Replace the native raised menu indicator with a small flat chevron.
        arrow = tk.PhotoImage(master=widget, width=px(20), height=px(12))
        for x in range(-px(4), px(4) + 1):
            y = px(8) - abs(x)
            arrow.put(MUTED, to=(px(14) + x, y, px(14) + x + 1, y + px(1)))
        widget.arrow = arrow
        widget.configure(
            image=arrow,
            compound="right",
            relief="flat",
            indicatoron=False,
            padx=px(12),
            pady=px(5),
            anchor="center",
            bg=PANEL,
            fg=INK,
            activebackground=CYAN,
            activeforeground=BG,
            highlightthickness=0,
            bd=0,
            font=(FONT, 10),
        )
        widget["menu"].configure(
            bg=PANEL,
            fg=INK,
            activebackground=CYAN,
            activeforeground=BG,
            font=(FONT, 11),
        )
        return widget

    def toggle_drawer(self):
        if self.drawer.winfo_ismapped():
            self.hide_drawer()
        else:
            for i, item in enumerate(self.nav_buttons):
                item.set(fg=CYAN if not self.in_studio and self.mode == i else INK)
            self.drawer.place(x=px(18), y=px(76), width=px(274), height=px(550))
            self.drawer.lift()

    def hide_drawer(self):
        self.drawer.place_forget()

    def show_studio(self):
        self.hide_drawer()
        if self.in_studio:
            return
        self.stop_audio()
        self.in_studio = True
        self.body.pack_forget()
        self.studio.pack(fill="both", expand=True, padx=px(26), pady=px((0, 12)))
        self.studio.refresh()
        self.studio.message.configure(
            text="空格开始或暂停计时。节拍器每四拍循环，第一拍为重音。"
        )
        self.score.set("今日练习    ·    自评达标")
        self.studio_tab.set(fill=CYAN, fg=BG)
        self.quiz_tab.set(fill=PANEL, fg=INK)
        self.focus_set()

    def show_quiz(self):
        self.hide_drawer()
        if not self.in_studio:
            return
        self.studio.pause()
        self.studio.stop_sound()
        self.studio.pack_forget()
        self.body.pack(fill="both", expand=True, padx=px(26), pady=px((4, 12)))
        self.in_studio = False
        self.quiz_tab.set(fill=CYAN, fg=BG)
        self.studio_tab.set(fill=PANEL, fg=INK)
        self.update_score()
        self.status.set("空格重播  ·  数字 1–4 作答  ·  Enter 下一题")
        self.focus_set()

    def switch_module(self, index: TrainingMode | int) -> None:
        self.show_quiz()
        self.stop_audio()
        self.mode = TrainingMode(index)
        self.study = self.is_staff_course
        self.hide_drawer()
        self.new_question()

    def context_changed(self):
        self.key = self.key_var.get()
        self.shape = self.shape_var.get()
        self.degree = int(self.degree_var.get().split(" · ")[0])
        self.new_question()

    def stage_changed(self):
        self.stage = CagedStage(STAGES.index(self.stage_var.get()))
        self.new_question()

    def staff_context_changed(self) -> None:
        self.staff_stage = StaffStage(STAFF_STAGES.index(self.staff_stage_var.get()))
        if self.is_staff_course:
            self.study = True
        self.new_question()

    def staff_course_lesson_changed(
        self, lesson: StaffCourseLesson | None = None
    ) -> None:
        """Browsing a lesson always opens its worked example before practice."""
        if lesson is None:
            lesson = next(
                item
                for item, label in STAFF_COURSE_LABELS.items()
                if label == self.staff_course_lesson_var.get()
            )
        self.staff_course.lesson = StaffCourseLesson(lesson)
        self.study = True
        self.save()
        self.new_question()

    def move_staff_course(self, offset: int) -> None:
        index = max(
            0, min(len(StaffCourseLesson) - 1, self.staff_course.lesson + offset)
        )
        self.staff_course_lesson_changed(StaffCourseLesson(index))

    def chord_context_changed(self) -> None:
        """Apply mode/root selection and replace the previous exercise."""
        selected_mode = next(
            mode
            for mode, label in CHORD_MODE_LABELS.items()
            if label == self.chord_mode_var.get()
        )
        self.settings["chord_mode"] = selected_mode.value
        self.settings["chord_root"] = self.chord_root_var.get()
        self.save()
        self.new_question()

    def chord_octave_changed(self, *_trace_args) -> None:
        """Keep the selected note in sync, even before the slider is redrawn."""
        octave = self.chord_octave_var.get()
        if octave == self.settings["chord_octave"]:
            return
        self.settings["chord_octave"] = octave
        self.chord_octave_text.set(note_name(self.chord_root_midi))
        self.save()
        if (
            self.mode == TrainingMode.CHORD
            and self.chord_practice_mode != ChordPracticeMode.RANDOM
        ):
            self.new_question()

    def random_context(self):
        if self.mode == TrainingMode.STAFF:
            self.staff_key_var.set(random.choice(STAFF_KEYS))
            self.new_question()
            return
        self.key_var.set(random.choice(KEYS))
        self.shape_var.set(random.choice("CAGED"))
        self.context_changed()

    def toggle_study(self):
        if self.mode not in (TrainingMode.CAGED, TrainingMode.STAFF):
            return
        self.study = not self.study
        # Returning from the lesson starts a fresh question so the answer is hidden.
        self.new_question()

    def new_question(self) -> None:
        """Start one exercise, then render it and schedule optional playback."""
        self.stop_audio()
        self.answered = False
        self.feedback_label.configure(
            fg=MUTED, height=1 if self.study else 3
        )
        self.question = None if self.is_chord_audition else self._generate_question()
        self._configure_training_controls()
        if self.is_chord_audition:
            self._show_chord_audition()
        elif self.study:
            self._show_study_mode()
        else:
            self._show_question_mode()
        self._update_training_header()
        self.update_score()
        self.draw_visual()
        if (
            self.mode in (TrainingMode.PITCH, TrainingMode.CHORD)
            and not self.is_chord_audition
        ):
            self.autoplay_id = self.after(200, self._autoplay_question, self.question)

    def _cancel_autoplay(self) -> None:
        if self.autoplay_id is not None:
            self.after_cancel(self.autoplay_id)
            self.autoplay_id = None

    def _autoplay_question(self, expected_question: Question) -> None:
        self.autoplay_id = None
        if self.question is expected_question:
            self.play_question()

    def _generate_question(self) -> Question:
        """Select question logic without updating widgets or playing audio."""
        if self.mode == TrainingMode.CAGED:
            if self.stage == CagedStage.CHORD_TONES:
                return composition_question(self.key, self.degree)
            if self.stage == CagedStage.TRIAD_FRAGMENT:
                return fragment_question(self.key, self.degree, self.shape)
            return caged_question(self.key, self.shape, self.stage)
        if self.mode == TrainingMode.INTERVAL:
            return interval_question()
        if self.mode == TrainingMode.PITCH:
            return pitch_question(self.settings["low"], self.settings["high"])
        if self.mode == TrainingMode.CHORD:
            if self.chord_practice_mode == ChordPracticeMode.FIXED_ROOT:
                return chord_question(root=self.chord_root_midi)
            return chord_question(qualities=self.settings["chord_types"])
        if self.is_staff_course:
            return staff_course_question(
                self.staff_course.lesson,
                study=self.study,
                streak=self.staff_course.streak,
            )
        # Signature quizzes choose a hidden random key. Other staff lessons use
        # the selected key, so students can work on one key at a time.
        if self.staff_stage == StaffStage.KEY_SIGNATURE and not self.study:
            key = random.choice(STAFF_KEYS)
        else:
            key = self.staff_key_var.get()
        return staff_question(key, self.staff_stage)

    def _configure_training_controls(self) -> None:
        """Show only the controls relevant to the current training mode."""
        self.title_var.set(MODE_LABELS[self.mode])
        self.controls.pack_forget()
        self.staff_controls.pack_forget()
        self.chord_controls.pack_forget()
        self.staff_course_controls.pack_forget()
        self.mode_button.pack_forget()
        self.lesson.pack_forget()
        self.chord_audition_panel.pack_forget()
        if self.is_chord_audition:
            self.circle.pack_forget()
            self.board.pack_forget()
            self.chord_audition_panel.pack(fill="both", expand=True)
        else:
            self.circle.pack(side="left", fill="y", padx=px(8), pady=px(8))
            self.board.pack(
                side="left", fill="both", expand=True, padx=px((2, 14)), pady=px(8)
            )
            self.next_button.pack(side="right")
        if self.mode == TrainingMode.CAGED:
            self.controls.pack(fill="x", pady=px((0, 8)), before=self.visual)
            self.degree_control.pack_forget()
            if self.stage in (CagedStage.CHORD_TONES, CagedStage.TRIAD_FRAGMENT):
                self.degree_control.pack(side="left")
        if self.mode == TrainingMode.STAFF:
            self.staff_controls.pack(fill="x", pady=px((0, 8)), before=self.visual)
            self.staff_key_control.pack_forget()
            # Hiding this selector prevents it from revealing the quiz answer.
            if not self.is_staff_course and (
                self.study or self.staff_stage != StaffStage.KEY_SIGNATURE
            ):
                self.staff_key_control.pack(side="left", before=self.staff_stage_menu)
            if self.is_staff_course:
                self.staff_hint_label.configure(
                    text="先看示范，再练习 · 调号按大调判断"
                )
                self.staff_course_controls.pack(
                    fill="x", pady=px((0, 8)), before=self.visual
                )
                self._refresh_staff_course_controls()
            else:
                self.staff_hint_label.configure(text="识别调号题随机抽调 · 只考大调")
        if self.mode == TrainingMode.CHORD:
            self.chord_controls.pack(fill="x", pady=px((0, 8)), before=self.visual)
            self.chord_root_control.pack_forget()
            if self.chord_practice_mode != ChordPracticeMode.RANDOM:
                self.chord_root_control.pack(side="left", before=self.chord_hint_label)
                self.chord_octave_text.set(note_name(self.chord_root_midi))
                self.chord_hint_label.configure(
                    text=(
                        "根位 · 点击试听"
                        if self.is_chord_audition
                        else "根位 · 大 / 小 / 增 / 减"
                    )
                )
            else:
                self.chord_hint_label.configure(
                    text="随机根音 · 在「练习设置」勾选类型"
                )
        if self.mode in (TrainingMode.CAGED, TrainingMode.STAFF):
            self.mode_button.pack(side="right")
            if self.is_staff_course:
                self.mode_button.set(text="开始练习" if self.study else "返回示范")
            else:
                self.mode_button.set(text="开始问答" if self.study else "学习图解")

    def _study_content(self) -> tuple[str, str, str]:
        """Return lesson text, heading and a short practice instruction."""
        if self.is_staff_course:
            return (
                staff_course_lesson_text(self.staff_course.lesson),
                STAFF_COURSE_LABELS[self.staff_course.lesson] + " · 示范",
                "示范不计分。每课连续答对 3 题标记通过；可用上方课次菜单复习。",
            )
        if self.mode == TrainingMode.STAFF:
            key = self.question.meta["key"]
            return (
                staff_lesson(key, self.staff_stage),
                f"{key} 大调 · {STAFF_STAGES[self.staff_stage]}",
                "先认调号，再读调内音与级数。",
            )
        if self.stage in (CagedStage.CHORD_TONES, CagedStage.TRIAD_FRAGMENT):
            lesson = caged_lesson(self.key, self.degree, self.stage)
            heading = f"{self.key} 大调 · {ROMAN[self.degree-1]} 级 · {self.shape} 指型"
        else:
            lesson = LESSONS[self.stage]
            heading = f"{self.key} 大三和弦 · {self.shape} 指型"
        return (
            lesson,
            heading,
            "先说组成音，再在指板找根音、三音和五音。",
        )

    def _show_study_mode(self) -> None:
        lesson, heading, reminder = self._study_content()
        self.lesson.configure(text=lesson)
        self.lesson.pack(fill="x", before=self.q_label, pady=px((0, 8)))
        self.q_var.set(heading)
        self.answers_frame.pack_forget()
        self.feedback.set(reminder)
        self.next_button.set(
            text="随机调" if self.mode == TrainingMode.STAFF else "随机调 / 指型",
            active=True,
        )
        self.next_button.command = self.random_context
        if self.is_staff_course:
            self.next_button.set(text="开始练习 →")
            self.next_button.command = self.toggle_study

    def _show_question_mode(self) -> None:
        self.answers_frame.pack(fill="x", after=self.q_label)
        self.q_var.set(self.question.prompt)
        for index, button in enumerate(self.answer_buttons):
            option = self.question.options[index]
            is_empty = option == EMPTY_OPTION
            button.set(
                text=EMPTY_OPTION if is_empty else f"{index+1}   {option}",
                fill=PANEL,
                fg=MUTED if is_empty else INK,
                active=not is_empty,
            )
        if self.mode in (TrainingMode.CAGED, TrainingMode.INTERVAL, TrainingMode.STAFF):
            self.feedback.set("先作答，再看解释。")
        else:
            self.feedback.set("请选择最后的考察音 / 和弦。需要时可重播。")
        self.next_button.set(text="下一题 →", active=False)
        self.next_button.command = self.new_question
        if self.is_staff_course:
            self.next_button.set(text="继续练习 →")
            self.feedback.set("先回忆本课的方法再作答；回答后会显示推导过程。")

    def _update_training_header(self) -> None:
        chord_scope = f'已勾选 {len(self.settings["chord_types"])} 种和弦'
        chord_subtitle = "随机抽测 · 直接播放和弦 · " + chord_scope
        if self.chord_practice_mode == ChordPracticeMode.FIXED_ROOT:
            root_name = note_name(self.chord_root_midi)
            chord_subtitle = (
                f"自选根音 {root_name} · 大 / 小 / 增 / 减三和弦 · 根位播放"
            )
        if self.is_chord_audition:
            chord_subtitle = f"和弦试听 · 根音 {note_name(self.chord_root_midi)} · 点击播放 · 自由比较"
        subtitles = {
            TrainingMode.CAGED: f"从根音到指型，再到调与级数  ·  {STAGES[self.stage]}",
            TrainingMode.INTERVAL: "向上音程 · 同度至八度 · 同时考察字母跨度与半音数",
            TrainingMode.PITCH: (
                "C4–C5 音阶 → A4 × 2 → 考察音  ·  范围 "
                f'{note_name(self.settings["low"])}–{note_name(self.settings["high"])}（不考 A4）'
            ),
            TrainingMode.CHORD: chord_subtitle,
            TrainingMode.STAFF: "BEADGCF 调号顺序 · 15 个大调拼写 · "
            + STAFF_STAGES[self.staff_stage],
        }
        if self.is_staff_course:
            subtitles[TrainingMode.STAFF] = (
                "调号入门 · " + STAFF_COURSE_LABELS[self.staff_course.lesson]
            )
        playback_labels = {
            TrainingMode.CAGED: "▶ 播放和弦",
            TrainingMode.INTERVAL: "▶ 播放两音",
            TrainingMode.PITCH: "▶ 完整参照 + 考察音",
            TrainingMode.CHORD: "▶ 播放和弦",
            TrainingMode.STAFF: "▶ 播放本调音阶",
        }
        self.subtitle.set(subtitles[self.mode])
        self.status.set(
            "快捷键：1–4 作答 · 空格重播 · Enter 下一题  |  设置与成绩自动保存在本机"
        )
        hide_playback = (
            self.mode == TrainingMode.STAFF
            and self.staff_stage in (StaffStage.KEY_SIGNATURE, StaffStage.GUIDED_COURSE)
            and not self.study
        )
        if self.is_chord_audition:
            playback_labels[TrainingMode.CHORD] = "▶ 重播所选和弦"
            self.status.set("点击和弦按钮试听 · 空格重播 · 自由试听不计分")
        self.play_button.set(text=playback_labels[self.mode], active=not hide_playback)

    def update_score(self):
        if self.is_chord_audition:
            self.score.set("自由试听 · 不计分")
            return
        s = self.stats[MODULES[self.mode]]
        pct = round(100 * s["correct"] / s["total"]) if s["total"] else 0
        self.score.set(f'答对 {s["correct"]} / {s["total"]}  ·  {pct}%')

    def answer(self, index: int) -> None:
        """Score the first submitted answer once, then reveal its explanation."""
        if self.in_studio or self.study or self.answered or not self.question:
            return
        q = self.question
        selected = q.options[index]
        if selected == EMPTY_OPTION:
            return
        self.answered = True
        good = selected == q.answer
        s = self.stats[MODULES[self.mode]]
        s["total"] += 1
        s["correct"] += int(good)
        for option_index, button in enumerate(self.answer_buttons):
            is_correct = q.options[option_index] == q.answer
            is_selected = option_index == index
            if is_correct:
                color = GREEN
            elif is_selected:
                color = RED
            else:
                color = PANEL
            button.set(
                fill=color,
                fg=BG if is_correct or is_selected else MUTED,
                active=False,
            )
        self.feedback_label.configure(fg=GREEN if good else GOLD)
        self.feedback.set(
            ("✓ 正确。" if good else f"再巩固一下：正确答案是 {q.answer}。")
            + "\n"
            + q.explanation
        )
        self.next_button.set(active=True)
        if self.is_staff_course:
            self.staff_course.record_answer(good)
            self._refresh_staff_course_controls()
            if (
                self.staff_course.streak == REQUIRED_STREAK
                and self.staff_course.lesson < StaffCourseLesson.THIRDS_CYCLE
            ):
                label = (
                    "补充课 →"
                    if self.staff_course.lesson == StaffCourseLesson.SCALE_SPELLING
                    else "下一课 →"
                )
                self.next_button.set(text=label)
                self.next_button.command = lambda: self.move_staff_course(1)
            self.status.set(
                "本课已通过，可以进入下一课或返回示范复习。"
                if self.staff_course.mastered[self.staff_course.lesson]
                else "答错会重置本课连续答对数；可返回示范重看方法。"
            )
        self.update_score()
        self.draw_visual()
        self.save()
        if self.mode == TrainingMode.STAFF:
            self.play_button.set(active=True)

    def play_question(self) -> None:
        """Play the current exercise; audio callbacks are marshalled to poll()."""
        self._cancel_autoplay()
        if self.in_studio or (not self.question and not self.is_chord_audition):
            return
        if (
            self.mode == TrainingMode.STAFF
            and self.staff_stage in (StaffStage.KEY_SIGNATURE, StaffStage.GUIDED_COURSE)
            and not self.study
            and not self.answered
        ):
            return
        events = self._build_audio_events()
        if self.audio_token is not None and self.playing_events == events:
            return
        self.playing_events = events
        self.status.set(
            "正在合成并播放…"
            + (
                "  C 大调音阶 → 两次 A4 → 考察音"
                if self.mode == TrainingMode.PITCH
                else ""
            )
        )
        self.audio_token = self.player.play(
            events,
            self.settings["volume"],
            lambda token, error: self.events.put((token, error)),
        )

    def _build_audio_events(self) -> list[AudioEvent]:
        """Describe what to play; synthesis and Windows playback live in audio.py."""
        speed = self.settings["speed"]
        if self.mode == TrainingMode.CAGED:
            if self.stage in (CagedStage.CHORD_TONES, CagedStage.TRIAD_FRAGMENT):
                notes = tuple(
                    OPEN[position["string"]] + position["fret"]
                    for position in triad_fragment(self.key, self.degree, self.shape)
                )
            else:
                notes = tuple(
                    OPEN[string_index] + fret
                    for string_index, fret in enumerate(voicing(self.key, self.shape))
                    if fret is not None
                )
            return [(notes, 1.5 / speed)]
        if self.mode == TrainingMode.INTERVAL:
            return [((note,), 0.7 / speed) for note in self.question.notes]
        if self.mode == TrainingMode.PITCH:
            return reference_events(self.question.notes[0], speed)
        if self.mode == TrainingMode.CHORD:
            if self.is_chord_audition:
                notes = tuple(
                    self.chord_root_midi + offset
                    for offset in CHORDS[self.chord_audition_quality]
                )
                return [(notes, 1.6 / speed)]
            return [(self.question.notes, 1.6 / speed)]
        # Standard guitar notation sounds an octave below its written pitches.
        return [
            ((spelled_midi(note, octave) - 12,), 0.4 / speed)
            for note, octave, _ in scale_staff(self.question.meta["key"])
        ]

    def stop_audio(self):
        self._cancel_autoplay()
        self.player.stop()
        self.audio_token = None
        self.playing_events = None
        if hasattr(self, "status"):
            self.status.set("播放已停止。")

    def poll(self):
        try:
            while True:
                token, error = self.events.get_nowait()
                if token != self.audio_token:
                    continue
                self.audio_token = None
                self.playing_events = None
                if self.in_studio:
                    self.studio.finish_demo()
                    self.studio.message.configure(
                        text=error or "播放完成。试着唱一遍，再在琴上找。"
                    )
                else:
                    self.status.set(
                        "音频错误：" + error
                        if error
                        else (
                            "播放完成 · 点击其他和弦比较，或空格重播。"
                            if self.is_chord_audition
                            else "播放完成 · 可重播，或选择答案。"
                        )
                    )
        except queue.Empty:
            pass
        self.poll_id = self.after(80, self.poll)

    def space_key(self, event):
        if isinstance(event.widget, (tk.Scale, tk.Entry, RoundedButton)):
            return
        if self.in_studio:
            self.studio.toggle_timer()
        else:
            self.play_question()
        return "break"

    def enter_key(self, event):
        if isinstance(event.widget, RoundedButton):
            return
        if self.answered and not self.in_studio:
            self.next_button.invoke()
        return "break"

    def draw_visual(self) -> None:
        """Pass explicit musical data and reveal state to each diagram."""
        if not self.question:
            return
        self.circle.delete("all")
        self.board.delete("all")
        show_answer = self.study or self.answered
        if self.mode == TrainingMode.CAGED:
            self.draw_circle()
            if self.stage == CagedStage.CHORD_TONES:
                draw_composition(
                    self.board,
                    key=self.key,
                    degree=self.degree,
                    show_answer=show_answer,
                )
            elif self.stage == CagedStage.TRIAD_FRAGMENT:
                draw_fragment(
                    self.board,
                    key=self.key,
                    degree=self.degree,
                    shape=self.shape,
                    show_answer=show_answer,
                    target_string=self.question.meta.get("target_string"),
                )
            else:
                self.draw_board()
        elif self.mode == TrainingMode.INTERVAL:
            self.draw_interval()
        elif self.is_staff_course:
            draw_staff_course(
                self.circle,
                self.board,
                question=self.question,
                lesson=self.staff_course.lesson,
                show_answer=show_answer,
                study_mode=self.study,
            )
        elif self.mode == TrainingMode.STAFF:
            draw_signature_reminder(self.circle)
            draw_staff(
                self.board,
                key=self.question.meta["key"],
                stage=self.staff_stage,
                show_answer=show_answer,
                study_mode=self.study,
                target_degree=self.question.meta.get("degree"),
                target_note=self.question.meta.get("note"),
            )
        else:
            self.draw_listening()

    def draw_circle(self):
        c = self.circle
        w = c.logical_width()
        h = c.logical_height()
        cx = w / 2
        cy = (h - 18) / 2
        radius = min(w, h - 18) / 2 - 23
        if radius < 32:
            return
        c.fifths_ring(cx, cy, radius, CYAN)
        for i, key in enumerate(KEYS):
            angle = math.radians(i * 30 - 90)
            x = cx + radius * math.cos(angle)
            y = cy + radius * math.sin(angle)
            selected = key == self.key
            c.marker(
                x,
                y,
                fill=CYAN if selected else BG,
                edge=CYAN if selected else "#40536E",
                tag=key,
            )
            hidden = (
                not self.study
                and not self.answered
                and self.stage == CagedStage.CIRCLE_OF_FIFTHS
                and not selected
            )
            c.create_text(
                x,
                y,
                text="?" if hidden else key,
                fill=BG if selected else INK,
                font=(FONT, 11, "bold"),
                tags=(key,),
            )
            if self.study:
                c.tag_bind(key, "<Button-1>", lambda e, key=key: self.select_key(key))
        c.create_text(cx, cy - 10, text="五度圆", fill=INK, font=(FONT, 15, "bold"))
        c.create_text(cx, cy + 18, text="顺时针 +7 半音", fill=MUTED, font=(FONT, 9))
        c.create_text(
            cx, h - 8, text="学习图解模式可点击换调", fill=MUTED, font=(FONT, 8)
        )

    def select_key(self, key):
        self.key_var.set(key)
        self.context_changed()

    def draw_board(self):
        c = self.board
        w = c.logical_width()
        h = c.logical_height()
        frets = voicing(self.key, self.shape)
        played = [f for f in frets if f is not None]
        left = max(0, min(played) - 1)
        right = max(5, max(played) + 1)
        x0 = 56
        x1 = w - 26
        y0 = 65
        y1 = h - 55
        if y1 - y0 < 85:
            y1 = y0 + 85
        dx = (x1 - x0) / (right - left + 1)
        dy = (y1 - y0) / 5
        c.create_text(
            16,
            18,
            text=f"{self.key} 大三和弦   /   {self.shape} 指型",
            anchor="w",
            fill=INK,
            font=(FONT, 13, "bold"),
        )
        c.create_text(
            16,
            39,
            text="同一指型整体移调 · 1 弦在上 / 6 弦在下",
            anchor="w",
            fill=MUTED,
            font=(FONT, 9),
        )
        hide = (
            not self.study
            and not self.answered
            and self.stage == CagedStage.ROOT_LOCATION
        )
        for f in range(left, right + 1):
            x = x0 + (f - left + 0.5) * dx
            c.create_text(x, y1 + 23, text=str(f), fill=MUTED, font=(FONT, 10))
            c.create_line(
                x + dx / 2, y0 - 10, x + dx / 2, y1 + 10, fill="#40536E", width=2
            )
            if f == 0:
                c.create_line(
                    x + dx / 2, y0 - 10, x + dx / 2, y1 + 10, fill=INK, width=4
                )
        for i in range(6):
            y = y1 - i * dy
            c.create_text(
                22, y, text=f"{6-i} · {PCS[OPEN[i]%12]}", fill=MUTED, font=(FONT, 9)
            )
            c.create_line(x0, y, x1, y, fill="#788CA7", width=max(1, 3 - i // 2))
        if not hide:
            roots = [
                (x0 + (f - left + 0.5) * dx, y1 - i * dy)
                for i, f in enumerate(frets)
                if f is not None and (OPEN[i] + f - KEY_PC[self.key]) % 12 == 0
            ]
            if len(roots) > 1:
                c.create_line(*[n for pt in roots for n in pt], fill="#357A7B", width=3)
        for i in range(6):
            y = y1 - i * dy
            f = frets[i]
            if f is None:
                c.create_text(x1 + 12, y, text="×", fill=MUTED, font=(FONT, 12))
                continue
            if hide:
                continue
            pc = (OPEN[i] + f - KEY_PC[self.key]) % 12
            label = {0: "R", 4: "3", 7: "5"}[pc]
            x = x0 + (f - left + 0.5) * dx
            color = CYAN if pc == 0 else GOLD
            c.create_oval(
                x - 12,
                y - 12,
                x + 12,
                y + 12,
                fill=color,
                outline=INK if f == 0 else color,
                width=2,
            )
            c.create_text(x, y, text=label, fill=BG, font=(FONT, 10, "bold"))
        bottom = (
            "先计算所问弦的根音品位，作答后显示完整指型。"
            if hide
            else "R 根音   3 大三度   5 纯五度   × 不弹   数字为实际品位"
        )
        c.create_text(16, h - 10, text=bottom, anchor="w", fill=MUTED, font=(FONT, 9))

    def draw_interval(self):
        c = self.circle
        w = c.logical_width()
        h = c.logical_height()
        c.create_text(
            w / 2, h / 2 - 38, text="音名 + 半音", fill=CYAN, font=(FONT, 22, "bold")
        )
        c.create_text(
            w / 2,
            h / 2 + 10,
            text="先数字母跨度\n再判断音程性质",
            fill=INK,
            font=(FONT, 13),
            justify="center",
        )
        c = self.board
        w = c.logical_width()
        h = c.logical_height()
        n = self.question.meta["semitones"]
        c.create_text(
            18,
            28,
            text="一个品位 = 一个半音",
            fill=INK,
            font=(FONT, 14, "bold"),
            anchor="w",
        )
        x0 = 30
        dx = (w - 60) / 12
        y = h / 2
        c.create_line(x0, y, w - 30, y, fill=MUTED, width=2)
        for i in range(13):
            x = x0 + i * dx
            c.create_line(x, y - 15, x, y + 15, fill="#40536E")
            c.create_text(
                x,
                y + 36,
                text=str(i) if self.answered else "·",
                fill=MUTED,
                font=(FONT, 11),
            )
        for pos in ([0, n] if self.answered else [0]):
            x = x0 + pos * dx
            c.create_oval(
                x - 12,
                y - 12,
                x + 12,
                y + 12,
                fill=CYAN if pos == 0 else GOLD,
                outline="",
            )
        c.create_text(
            w / 2,
            h - 32,
            text=(
                f"向上 {n} 半音 · {self.question.answer}"
                if self.answered
                else "半音距离将在作答后揭晓"
            ),
            fill=GOLD if self.answered else MUTED,
            font=(FONT, 12),
        )

    def draw_listening(self):
        c = self.circle
        w = c.logical_width()
        h = c.logical_height()
        for i in range(-12, 13):
            x = w / 2 + i * 8
            amplitude = 6 + abs(math.sin(i * 0.77 + 1.4)) * 42 * (1 - abs(i) / 14)
            c.create_line(
                x,
                h / 2 - 30 - amplitude,
                x,
                h / 2 - 30 + amplitude,
                width=4,
                capstyle="round",
                fill=CYAN if abs(i) < 8 else "#437B87",
            )
        c.create_text(
            w / 2,
            h / 2 + 35,
            text="音高听辨" if self.mode == TrainingMode.PITCH else "和弦听辨",
            fill=INK,
            font=(FONT, 16, "bold"),
        )
        c = self.board
        w = c.logical_width()
        h = c.logical_height()
        c.create_text(
            20,
            30,
            text="音高参照流程" if self.mode == TrainingMode.PITCH else "和弦性质辨听",
            fill=INK,
            font=(FONT, 14, "bold"),
            anchor="w",
        )
        if self.mode == TrainingMode.PITCH:
            text = "① C4–C5：do re mi fa sol la si do\n② A4（440 Hz）：两次 la\n③ 考察音：辨认音名 + 八度（不考 A4）"
        elif self.chord_practice_mode == ChordPracticeMode.FIXED_ROOT:
            root_name = note_name(self.chord_root_midi)
            text = (
                f"本轮固定根音：{root_name}\n"
                "随机播放大、小、增、减三和弦\n"
                "只判断性质；每题均为根位和弦"
            )
        else:
            text = "直接播放同时发声的和弦\n仅抽考「练习设置」中勾选的类型\n不足四种时，X 表示不可选的空位"
        c.create_text(
            20,
            max(60, h / 2 - 52),
            text=text,
            fill=MUTED,
            font=(FONT, 12),
            anchor="nw",
            width=w - 40,
        )
        if self.answered:
            c.create_text(
                20,
                h - 42,
                text="答案：" + self.question.answer,
                fill=GOLD,
                font=(FONT, 19, "bold"),
                anchor="w",
            )

    def open_settings(self):
        if self.in_studio:
            self.studio.pause()
            self.studio.stop_sound()
        self.stop_audio()
        win = tk.Toplevel(self)
        win.title("练习设置")
        win.configure(bg=BG)
        win.resizable(False, False)
        win.transient(self)
        win.grab_set()
        self.label(win, "练习设置", 20).pack(anchor="w", padx=px(24), pady=px((20, 12)))
        volume = tk.DoubleVar(value=self.settings["volume"])
        speed = tk.DoubleVar(value=self.settings["speed"])
        for title, var, low, high, res in [
            ("音量", volume, 0.05, 0.8, 0.05),
            ("播放速度", speed, 0.6, 1.5, 0.1),
        ]:
            self.label(win, title, 11, MUTED).pack(anchor="w", padx=px(26))
            tk.Scale(
                win,
                variable=var,
                from_=low,
                to=high,
                resolution=res,
                orient="horizontal",
                bg=BG,
                fg=INK,
                highlightthickness=0,
                troughcolor=PANEL,
                activebackground=CYAN,
                length=px(420),
            ).pack(padx=px(26))
        self.label(win, "标准听音范围", 11, MUTED).pack(
            anchor="w", padx=px(26), pady=px((12, 0))
        )
        ranges = [(36, 95), (60, 71), (48, 95)]
        current = ranges.index((self.settings["low"], self.settings["high"]))
        range_var = tk.IntVar(value=current)
        for i, text in enumerate(
            [
                "完整范围 C2–B6（默认，含半音）",
                "入门 C4–B4（含半音）",
                "进阶 C3–B6（含半音）",
            ]
        ):
            tk.Radiobutton(
                win,
                text=text,
                variable=range_var,
                value=i,
                bg=BG,
                fg=INK,
                selectcolor=PANEL,
                activebackground=BG,
                activeforeground=CYAN,
                font=(FONT, 11),
            ).pack(anchor="w", padx=px(24))
        self.label(win, "随机抽测 · 和弦类型", 11, MUTED).pack(
            anchor="w", padx=px(26), pady=px((14, 4))
        )
        chord_choices = tk.Frame(win, bg=BG)
        chord_choices.pack(fill="x", padx=px(24))
        chord_vars = {}
        for index, (quality, label) in enumerate(CHORD_AUDITION_LABELS.items()):
            variable = tk.BooleanVar(value=quality in self.settings["chord_types"])
            chord_vars[quality] = variable
            row, column = divmod(index, 3)
            chord_choices.columnconfigure(column, weight=1)
            tk.Checkbutton(
                chord_choices,
                text=label,
                variable=variable,
                bg=BG,
                fg=INK,
                selectcolor=PANEL,
                activebackground=BG,
                activeforeground=CYAN,
                font=(FONT, 10),
            ).grid(row=row, column=column, sticky="w", pady=px(3))
        self.label(win, "仅影响随机抽测；不足四种时，其余选项显示 X。", 10, MUTED).pack(
            anchor="w", padx=px(26), pady=px((4, 0))
        )
        selection_error = tk.StringVar(value="")
        tk.Label(
            win, textvariable=selection_error, bg=BG, fg=RED, font=(FONT, 10), height=1
        ).pack(anchor="w", padx=px(26))
        self.label(
            win,
            "音色：合成参考音 · A4 = 440 Hz\n设置保存后重新生成本模块题目。",
            10,
            MUTED,
            justify="left",
        ).pack(anchor="w", padx=px(26))

        def apply():
            selected_types = [
                name for name, variable in chord_vars.items() if variable.get()
            ]
            if not selected_types:
                selection_error.set("请至少勾选一种和弦。")
                return
            self.settings.update(
                volume=volume.get(), speed=speed.get(), chord_types=selected_types
            )
            self.settings["low"], self.settings["high"] = ranges[range_var.get()]
            self.save()
            win.destroy()
            if self.in_studio:
                self.show_quiz()
                self.new_question()
                self.show_studio()
            else:
                self.new_question()

        RoundedButton(win, "保存设置", apply, width=420, fill=CYAN, fg=BG).pack(
            padx=px(24), pady=px(14)
        )

        win.update_idletasks()
        win.geometry(f"{max(px(600),win.winfo_reqwidth())}x{win.winfo_reqheight()}")

    def close(self):
        if self.in_studio:
            self.studio.pause()
            self.studio.stop_sound()
        self.stop_audio()
        self.save()
        for timer in (self.poll_id, self.autoplay_id):
            if timer:
                self.after_cancel(timer)
        self.destroy()


if __name__ == "__main__":
    GuitarLab().mainloop()
