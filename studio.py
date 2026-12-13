"""Practice workspace with a timer, four-beat click track and ear drills."""

from datetime import date
import io
from pathlib import Path
import random
import tempfile
import time
import tkinter as tk
from display import Diagram, px
import wave

from audio import RATE, synth, winsound
from practice import DRILLS, STAGES, F
from theme import BG, PANEL, INK, MUTED, CYAN, GOLD, FONT, EDGE
from theory import note_name, OPEN


def click_track(bpm, volume):
    """Render one 4/4 bar with a high downbeat, at sample-accurate spacing."""
    beat = round(RATE * 60 / bpm)
    pcm = bytearray()
    for pitch in (88, 81, 81, 81):
        with wave.open(io.BytesIO(synth([((pitch,), 0.075)], volume))) as tone:
            pcm.extend(tone.readframes(beat).ljust(2 * beat, b"\0"))
    result = io.BytesIO()
    with wave.open(result, "wb") as out:
        out.setparams((1, 2, RATE, 0, "NONE", ""))
        out.writeframes(pcm)
    return result.getvalue()


class Studio(tk.Frame):
    def __init__(self, app, button):
        super().__init__(app, bg=BG)
        self.app = app
        self.stage = self.index = 0
        self.remaining = 0
        self.job = self.deadline = self.track = None
        self.phrase = ()
        self.playing = False
        self.bpm = tk.IntVar(value=60)
        self.heading = self.label(self, "", 20, INK)
        self.heading.pack(anchor="w", pady=px((5, 12)))
        tabs = tk.Frame(self, bg=BG)
        tabs.pack(fill="x")
        self.tabs = []
        for i, title in enumerate(STAGES):
            tab = button(
                tabs, f"0{i+1}    {title}", lambda i=i: self.select(i, 0), height=44
            )
            tab.pack(side="left", expand=True, fill="x", padx=px(3))
            self.tabs.append(tab)
        main = tk.Frame(self, bg=BG)
        main.pack(fill="both", expand=True, pady=px(16))
        rail = tk.Frame(main, bg=PANEL, padx=px(14), pady=px(16))
        rail.pack(side="left", fill="y", padx=px((0, 14)))
        self.progress = self.label(rail, "", 11, CYAN)
        self.progress.pack(anchor="w", padx=px(6))
        self.bar = Diagram(
            rail, height=px(5), width=px(245), bg=EDGE, highlightthickness=0
        )
        self.bar.pack(pady=px((12, 18)))
        self.rows = []
        for i in range(5):
            row = button(
                rail,
                "",
                lambda i=i: self.select(self.stage, i),
                width=262,
                height=53,
                font_size=10,
            )
            row.pack(pady=px(3))
            self.rows.append(row)
        self.label(rail, "按实际演奏自评，次日重新记录", 9, MUTED).pack(side="bottom")
        card = tk.Frame(main, bg=PANEL, padx=px(24), pady=px(18))
        card.pack(fill="both", expand=True)
        self.meta = self.label(card, "", 10, CYAN)
        self.meta.pack(anchor="w")
        self.title = self.label(card, "", 20, INK)
        self.title.pack(anchor="w", pady=px((3, 12)))
        self.pattern = self.label(card, "", 14, GOLD)
        self.pattern.configure(bg=BG, padx=px(12), pady=px(12), anchor="center")
        self.pattern.pack(fill="x")
        self.action = self.label(card, "", 11, INK)
        self.action.pack(fill="x", pady=px((14, 10)))
        self.check = self.label(card, "", 11, CYAN)
        self.check.pack(fill="x", pady=px((0, 8)))
        self.fix = self.label(card, "", 10, MUTED)
        self.fix.pack(fill="x")
        card.bind("<Configure>", self.wrap)
        tools = tk.Frame(card, bg=PANEL)
        tools.pack(side="bottom", fill="x", pady=px((8, 0)))
        self.demo = button(tools, "听示范", self.play, width=116, fill=BG)
        self.reveal = button(tools, "揭晓", self.show_phrase, width=86, fill=BG)
        self.roll = button(tools, "换一句", self.new_phrase, width=96, fill=BG)
        self.done = button(tools, "", self.mark, width=138, fill=CYAN, fg=BG)
        self.done.pack(side="right")
        self.shapes = Diagram(
            card, bg=PANEL, highlightthickness=0, height=px(1), width=px(1)
        )
        self.shapes.pack(fill="both", expand=True)
        self.shapes.bind("<Configure>", self.draw_shapes)
        foot = tk.Frame(self, bg=BG)
        foot.pack(fill="x", pady=px((0, 8)))
        self.clock = self.label(foot, "", 19, INK)
        self.clock.configure(width=6)
        self.clock.pack(side="left")
        self.timer = button(foot, "开始计时", self.toggle_timer, width=116)
        self.timer.pack(side="left", padx=px(6))
        button(foot, "重置", self.reset, width=76).pack(side="left")
        button(foot, "下一项  →", self.advance, width=122, fill=GOLD, fg=BG).pack(
            side="right"
        )
        self.click = button(foot, "节拍器", self.metronome, width=118)
        self.click.pack(side="right", padx=px(10))
        self.tempo = self.label(foot, "", 11, CYAN)
        self.tempo.configure(width=9)
        self.tempo.pack(side="right")
        tk.Scale(
            foot,
            variable=self.bpm,
            from_=40,
            to=160,
            orient="horizontal",
            showvalue=False,
            bg=BG,
            troughcolor=EDGE,
            activebackground=CYAN,
            highlightthickness=0,
            bd=0,
            length=px(150),
            width=px(8),
            sliderlength=px(18),
            command=self.change_speed,
        ).pack(side="right")
        self.message = self.label(self, "", 10, MUTED)
        self.message.pack(anchor="w", pady=px((2, 8)))
        self.select(0, 0)

    def draw_shapes(self, event=None):
        c = self.shapes
        c.delete("all")
        w, h = c.logical_width(), c.logical_height()
        if not self.drill.chords or h < 25:
            return
        labels = self.drill.pattern.split("|")
        if len(labels) != len(self.drill.chords):
            labels = (
                ["F", "G", "F", "G"]
                if self.drill.chords[0] == F
                else ["G", "D", "Em", "C"]
            )
        for i, chord in enumerate(self.drill.chords):
            x = (i + 0.5) * w / len(labels)
            if h < 94:
                positions = "×" * (6 - len(chord)) + "".join(
                    str(n - base) for n, base in zip(chord, OPEN[-len(chord) :])
                )
                c.create_text(
                    x,
                    h / 2,
                    text=f"{labels[i].strip()}  {positions}",
                    fill=CYAN,
                    font=(FONT, 10, "bold"),
                )
                continue
            string_step = min(17, w / 30)
            dy = min(19, (h - 33) / 5)
            top = (h - 5 * dy - 25) / 2 + 21
            c.create_text(
                x, top - 13, text=labels[i].strip(), font=(FONT, 10, "bold"), fill=GOLD
            )
            for fret in range(6):
                y = top + dy * fret
                c.create_line(
                    x - 2.5 * string_step,
                    y,
                    x + 2.5 * string_step,
                    y,
                    fill=MUTED if not fret else "#40536E",
                    width=2 if not fret else 1,
                )
            for j, base in enumerate(OPEN):
                sx = x + (j - 2.5) * string_step
                c.create_line(
                    sx, top, sx, top + dy * 5, fill="#647A96", width=2 if j < 3 else 1
                )
                k = j + len(chord) - 6
                fret = chord[k] - base if k >= 0 else -1
                if fret > 0:
                    y = top + (fret - 0.5) * dy
                    r = min(6, dy * 0.43)
                    c.create_oval(sx - r, y - r, sx + r, y + r, fill=CYAN, outline="")
                else:
                    c.create_text(
                        sx,
                        top + 5 * dy + 8,
                        text="×" if fret < 0 else "○",
                        fill=MUTED if fret < 0 else CYAN,
                        font=(FONT, 8),
                    )

    def label(self, parent, text, size, color):
        return tk.Label(
            parent,
            text=text,
            bg=parent.cget("bg"),
            fg=color,
            anchor="w",
            justify="left",
            font=(FONT, size, "bold" if size >= 14 else "normal"),
        )

    def wrap(self, event):
        for widget in (self.action, self.check, self.fix, self.pattern):
            widget.configure(wraplength=max(280, event.width - px(78)))

    @property
    def drill(self):
        return DRILLS[self.stage][self.index]

    def refresh(self):
        today = date.today().isoformat()
        if self.app.practice_log.get("day") != today:
            self.app.practice_log = {"day": today, "done": []}
        done = self.app.practice_log["done"]
        for i, tab in enumerate(self.tabs):
            tab.set(
                fill=CYAN if i == self.stage else PANEL,
                fg=BG if i == self.stage else INK,
            )
        minutes = 0
        for i, item in enumerate(DRILLS[self.stage]):
            checked = f"{self.stage}-{i}" in done
            if checked:
                minutes += item.minutes
            prefix = "✓" if checked else f"0{i+1}"
            self.rows[i].set(
                text=f"{prefix}   {item.title}    {item.minutes} 分",
                fill="#213C4A" if i == self.index else BG,
                fg=CYAN if checked or i == self.index else INK,
            )
        self.heading.configure(text=f"练琴计划    /    {STAGES[self.stage]}")
        self.progress.configure(text=f"今日完成    {minutes} / 30 分钟计划")
        self.bar.delete("all")
        self.bar.create_rectangle(0, 0, 245 * minutes / 30, 5, fill=CYAN, outline="")
        self.done.set(
            text="撤销达标" if f"{self.stage}-{self.index}" in done else "✓  标记达标"
        )

    def select(self, stage, index):
        self.stop_sound()
        self.stage, self.index = stage, index
        d = self.drill
        self.reset()
        self.bpm.set(d.bpm)
        self.tempo.configure(text=f"{d.bpm} BPM")
        self.refresh()
        self.meta.configure(
            text=f"练习  {index+1} / 5     ·     {d.minutes} 分钟     ·     建议 {d.bpm} BPM"
        )
        self.title.configure(text=d.title)
        self.action.configure(text=d.action)
        self.check.configure(text="达标    " + d.check)
        self.fix.configure(text="卡住时    " + d.fix)
        self.pattern.configure(text=d.pattern)
        self.draw_shapes()
        for b in (self.demo, self.roll, self.reveal):
            b.pack_forget()
        self.phrase = ()
        if d.notes or d.chords or d.title == "短句听写":
            self.demo.pack(side="left", padx=px((0, 5)))
            self.demo.set(text="▶  播放短句" if d.title == "短句听写" else "▶  听示范")
            if d.title == "短句听写":
                self.reveal.pack(side="left", padx=px(3))
                self.roll.pack(side="left", padx=px(3))
                self.new_phrase()
        self.message.configure(
            text="每个阶段可反复练习。先弹稳，再逐步提速。节拍器为四拍，第一拍重音。"
        )

    def mark(self):
        self.refresh()
        key = f"{self.stage}-{self.index}"
        done = self.app.practice_log["done"]
        if key in done:
            done.remove(key)
        else:
            done.append(key)
            self.pause()
            self.stop_sound()
        self.refresh()
        self.app.save()

    def advance(self):
        self.select((self.stage + (self.index == 4)) % 4, (self.index + 1) % 5)

    def pause(self):
        if self.deadline is not None:
            self.remaining = max(0, self.deadline - time.monotonic())
        self.deadline = None
        if self.job is not None:
            self.after_cancel(self.job)
            self.job = None
        self.timer.set(
            text="继续计时" if self.remaining < self.drill.minutes * 60 else "开始计时"
        )

    def reset(self):
        self.pause()
        self.remaining = self.drill.minutes * 60
        self.clock.configure(text=f"{self.drill.minutes:02}:00")
        self.timer.set(text="开始计时")

    def toggle_timer(self):
        if self.deadline is not None:
            self.pause()
        else:
            if not self.remaining:
                self.reset()
            self.deadline = time.monotonic() + self.remaining
            self.timer.set(text="暂停")
            self.tick()

    def tick(self):
        self.job = None
        self.remaining = max(0, self.deadline - time.monotonic())
        seconds = int(self.remaining + 0.999)
        self.clock.configure(text=f"{seconds//60:02}:{seconds%60:02}")
        if self.remaining:
            self.job = self.after(150, self.tick)
        else:
            self.pause()
            self.stop_sound()
            self.timer.set(text="再练一次")
            self.message.configure(text="时间到。按达标标准回听或自评，练稳后再标记。")

    def new_phrase(self):
        self.stop_sound()
        self.message.configure(text="新短句已准备好，先听再唱。")
        self.phrase = tuple(random.choices((60, 62, 64, 65, 67), k=4))
        self.pattern.configure(text="？      ？      ？      ？")

    def show_phrase(self):
        self.pattern.configure(
            text="    ".join(note_name(n) for n in self.phrase)
            + "     /     二弦 "
            + "  ".join(str(n - 59) for n in self.phrase)
            + " 品"
        )

    def finish_demo(self):
        self.playing = False
        self.demo.set(text="▶  播放短句" if self.phrase else "▶  听示范")

    def play(self):
        if self.playing:
            self.stop_sound()
            self.message.configure(text="示范已停止。")
            return
        self.stop_sound()
        beat = 60 / self.bpm.get()
        events = []
        for pitch in self.phrase or self.drill.notes:
            events.extend([((pitch,), beat * 0.86), ((), beat * 0.14)])
        for chord in self.drill.chords:
            events.extend([(chord, beat * 1.6), ((), beat * 2.4)])
        self.playing = True
        self.demo.set(text="■  停止示范")
        self.app.audio_token = self.app.player.play(
            events,
            self.app.settings["volume"],
            lambda token, error: self.app.events.put((token, error)),
        )
        self.message.configure(text="正在播放，点同一个按钮可停止。")

    def change_speed(self, value):
        self.tempo.configure(text=f"{value} BPM")
        if self.track:
            self.stop_sound()
            self.message.configure(text="速度已更改，点节拍器重新开始。")

    def stop_sound(self):
        self.finish_demo()
        self.app.stop_audio()
        if self.track:
            self.track.unlink(missing_ok=True)
            self.track = None
        self.click.set(text="▶  节拍器", fill=PANEL, fg=INK)

    def metronome(self):
        running = bool(self.track)
        self.stop_sound()
        if running:
            self.message.configure(text="节拍器已停止。")
            return
        try:
            if not winsound:
                raise RuntimeError("节拍器需要 Windows 音频输出")
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as file:
                self.track = Path(file.name)
                file.write(click_track(self.bpm.get(), self.app.settings["volume"]))
            winsound.PlaySound(
                str(self.track),
                winsound.SND_FILENAME
                | winsound.SND_ASYNC
                | winsound.SND_LOOP
                | winsound.SND_NODEFAULT,
            )
            self.click.set(text="■  停止节拍", fill=CYAN, fg=BG)
            self.message.configure(text="四拍循环中，第一拍为高音。")
        except (RuntimeError, OSError) as error:
            self.stop_sound()
            self.message.configure(text=str(error))
