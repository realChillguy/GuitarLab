"""16-bit PCM synthesis and cancellable Windows playback, no dependencies."""

import io
import math
import os
import struct
import tempfile
import threading
import wave
from collections.abc import Callable, Sequence

# Each event is (simultaneous sounding MIDI pitches, duration in seconds).
# An empty pitches tuple represents silence.
AudioEvent = tuple[tuple[int, ...], float]
try:
    import winsound
except ImportError:
    winsound = None

RATE = 22050


def synth(events: Sequence[AudioEvent], volume: float = 0.35) -> bytes:
    data = bytearray()
    for notes, duration in events:
        count = int(RATE * duration)
        if not notes:
            data.extend(bytes(count * 2))
            continue
        frequencies = [440 * 2 ** ((n - 69) / 12) for n in notes]
        for i in range(count):
            t = i / RATE
            envelope = min(1, t / 0.018, (duration - t) / 0.055)
            value = 0
            for f in frequencies:
                value += (
                    math.sin(2 * math.pi * f * t)
                    + 0.18 * math.sin(4 * math.pi * f * t)
                    + 0.06 * math.sin(6 * math.pi * f * t)
                ) / 1.24
            value = value / max(1, len(notes)) * envelope * volume
            data.extend(struct.pack("<h", int(max(-1, min(1, value)) * 32767)))
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(data)
    return out.getvalue()


def reference_events(target: int, speed: float = 1) -> list[AudioEvent]:
    """C4-C5 scale, two A4 references, then the target; allow output to settle."""
    # Keep device startup time fixed even when the exercise is played faster.
    events: list[AudioEvent] = [((), 0.25)]
    for n in (60, 62, 64, 65, 67, 69, 71, 72):
        gap = 0.3 if n == 72 else 0.07
        events.extend([((n,), 0.32 / speed), ((), gap / speed)])
    for _ in range(2):
        events.extend([((69,), 0.6 / speed), ((), 0.3 / speed)])
    events.extend([((), 0.4 / speed), ((target,), 1.1 / speed)])
    return events


class Player:
    """Play on a worker thread; incrementing token invalidates older requests.

    on_done runs on the worker thread. Tkinter callers must enqueue its result
    and update widgets on the main thread, as GuitarLab.poll does.
    """

    def __init__(self):
        self.token = 0
        self.lock = threading.Lock()
        self.cancelled = threading.Event()

    def stop(self):
        # Serialize start/stop only. Never hold this lock while audio is sounding.
        with self.lock:
            self.token += 1
            self.cancelled.set()
            if winsound:
                winsound.PlaySound(None, 0)

    def play(
        self,
        events: Sequence[AudioEvent],
        volume: float,
        on_done: Callable[[int, str | None], None],
    ) -> int:
        self.stop()
        token = self.token
        cancelled = self.cancelled = threading.Event()

        def worker():
            error = None
            try:
                if not winsound:
                    raise RuntimeError("音频播放需要 Windows")
                blob = synth(events, volume)
                if cancelled.is_set():
                    return
                # winsound cannot play SND_MEMORY asynchronously. Keep a private
                # WAV alive until this request finishes or stop releases it.
                with tempfile.TemporaryDirectory(prefix="GuitarLab-") as folder:
                    path = os.path.join(folder, "exercise.wav")
                    with open(path, "wb") as output:
                        output.write(blob)
                    with wave.open(io.BytesIO(blob)) as wav:
                        duration = wav.getnframes() / wav.getframerate()
                    with self.lock:
                        if cancelled.is_set():
                            return
                        winsound.PlaySound(
                            path,
                            winsound.SND_FILENAME
                            | winsound.SND_ASYNC
                            | winsound.SND_NODEFAULT,
                        )
                    # Allow for Windows output buffering before releasing the WAV.
                    cancelled.wait(duration + 0.12)
                    with self.lock:
                        if cancelled.is_set():
                            return
                        winsound.PlaySound(None, 0)
            except Exception as exc:
                error = str(exc)
            if not cancelled.is_set():
                on_done(token, error)

        threading.Thread(target=worker, daemon=True).start()
        return token
