"""Native Windows pixel density and antialiased control backgrounds."""

import ctypes
from functools import lru_cache
import math
import sys
import tkinter as tk


def enable_native_resolution():
    # Set the process mode before Tk creates its first window.
    if sys.platform == "win32":
        ctypes.windll.user32.SetProcessDPIAware()


def px(value):
    """Convert layout units, including pairs of margins, to device pixels."""
    if isinstance(value, tuple):
        return tuple(px(n) for n in value)
    return round(value * SCALE)


SCALE = 1.0


def measure_display(root):
    global SCALE
    SCALE = round(root.winfo_fpixels("1i") / 96, 2)


class Diagram(tk.Canvas):
    """Keep diagrams in 96-dpi coordinates. Tk scales point fonts itself."""

    def fifths_ring(self, cx, cy, radius, accent):
        size = px(radius)
        key = (size, self.cget("bg"), accent, SCALE)
        if getattr(self, "_ring_key", None) != key:
            self._ring_key = key
            self._ring = tk.PhotoImage(
                master=self, data=ring_surface(*key), format="PPM"
            )
            self.markers = {}
        self._center = (px(cx), px(cy))
        self.create_image(*self._center, image=self._ring)

    def marker(self, x, y, *, fill, edge, tag):
        # Keep the ring visible through the corners of each circular hit target.
        center = px(x), px(y)
        offset = tuple(a - b for a, b in zip(center, self._center))
        key = offset, fill, edge
        if key not in self.markers:
            r = px(18)
            image = tk.PhotoImage(master=self, width=2 * r, height=2 * r)
            start = self._ring.width() // 2 - r
            left, top = start + offset[0], start + offset[1]
            image.tk.call(
                image, "copy", self._ring, "-from", left, top, left + 2 * r, top + 2 * r
            )
            data = button_surface(2 * r, 2 * r, self.cget("bg"), edge, fill, px(1), r)
            disk = tk.PhotoImage(master=self, data=data, format="PPM")
            # Copy horizontal spans so no opaque rectangular corners cover the arc.
            for row in range(2 * r):
                span = math.ceil(math.sqrt((r + 0.5) ** 2 - (row + 0.5 - r) ** 2))
                span = min(r, span)
                image.tk.call(
                    image,
                    "copy",
                    disk,
                    "-from",
                    r - span,
                    row,
                    r + span,
                    row + 1,
                    "-to",
                    r - span,
                    row,
                )
            self.markers[key] = image
        self.create_image(*center, image=self.markers[key], tags=(tag,))

    def logical_width(self):
        return self.winfo_width() / SCALE

    def logical_height(self):
        return self.winfo_height() / SCALE

    def _draw(self, method, coords, options):
        if "width" in options:
            options["width"] = px(options["width"])
        return method(*(v * SCALE for v in coords), **options)

    def create_line(self, *coords, **options):
        return self._draw(super().create_line, coords, options)

    def create_rectangle(self, *coords, **options):
        return self._draw(super().create_rectangle, coords, options)

    def create_oval(self, *coords, **options):
        return self._draw(super().create_oval, coords, options)

    def create_text(self, *coords, **options):
        return self._draw(super().create_text, coords, options)


def blend(a, b, coverage):
    amount = max(0, min(1, coverage))
    return bytes(round(x + (y - x) * amount) for x, y in zip(a, b))


@lru_cache(maxsize=64)
def button_surface(w, h, background, edge, fill, stroke, radius):
    """Make a PPM background. Only corner pixels need fractional coverage."""
    bg, border, inside = (bytes.fromhex(c[1:]) for c in (background, edge, fill))
    r = min(radius, w // 2, h // 2)
    rows = []
    for y in range(r):
        corner = bytearray()
        for x in range(r):
            coverage = r + 0.5 - math.hypot(r - x - 0.5, r - y - 0.5)
            pixel = blend(bg, border, coverage)
            corner.extend(blend(pixel, inside, coverage - stroke))
        right = b"".join(corner[i : i + 3] for i in range(len(corner) - 3, -1, -3))
        rows.append(
            bytes(corner) + (border if y < stroke else inside) * (w - 2 * r) + right
        )
    middle = border * stroke + inside * (w - 2 * stroke) + border * stroke
    return (
        f"P6\n{w} {h}\n255\n".encode()
        + b"".join(rows)
        + middle * (h - 2 * r)
        + b"".join(reversed(rows))
    )


def ring_surface(radius, background, accent, scale):
    """Rasterize the ring and round-ended ticks using subpixel edge coverage."""
    center = radius + round(20 * scale)
    size = 2 * center
    bg = bytes.fromhex(background[1:])
    pixels = bytearray(bg * (size * size))

    def paint(x, y, color, coverage):
        pos = 3 * (y * size + x)
        pixels[pos : pos + 3] = blend(bg, color, coverage)

    # Only visit the narrow band around the circumference.
    outer = radius + scale + 0.5
    inner = radius - scale - 0.5
    ring = bytes.fromhex("40536E")
    for y in range(math.ceil(outer)):
        start = int(math.sqrt(max(0, inner**2 - (y + 0.5) ** 2)))
        stop = math.ceil(math.sqrt(max(0, outer**2 - (y + 0.5) ** 2)))
        for x in range(start, stop):
            coverage = scale + 0.5 - abs(math.hypot(x + 0.5, y + 0.5) - radius)
            for xx in (center + x, center - x - 1):
                for yy in (center + y, center - y - 1):
                    paint(xx, yy, ring, coverage)

    for index in range(60):
        angle = math.tau * index / 60
        dx, dy = math.cos(angle), math.sin(angle)
        major = index % 5 == 0
        color = bytes.fromhex(accent[1:] if major else "415B77")
        length = (8 if major else 3) * scale
        x0 = center + (radius - 30 * scale) * dx
        y0 = center + (radius - 30 * scale) * dy
        reach = 0.5 + scale / 2

        def bounds(origin, delta):
            end = origin + delta * length
            return range(
                math.floor(min(origin, end) - reach),
                math.ceil(max(origin, end) + reach),
            )

        for y in bounds(y0, dy):
            for x in bounds(x0, dx):
                u, v = x + 0.5 - x0, y + 0.5 - y0
                along = max(0, min(length, u * dx + v * dy))
                distance = math.hypot(u - along * dx, v - along * dy)
                if distance < reach:
                    paint(x, y, color, reach - distance)
    return f"P6\n{size} {size}\n255\n".encode() + pixels
