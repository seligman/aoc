#!/usr/bin/env python3

"""Animation tools for the daily helpers.

draw_from_calc passes an Animation to calc as draw. A painter takes a pose and
returns a Frame. For example, to fly a dot across the screen in two seconds:

    def draw_flight(movie):
        def paint(t):
            frame = movie.frame()
            frame.circle(bezier((100, 540), (1820, 540), 0.3, t), 20, ACTIVE)
            frame.text((960, 980), f"{t:.0%}", 36, anchor="mm")
            return frame

        movie.play(tween(60, easing=ease), paint)
        movie.hold(30)

Frame coordinates and font sizes are in output pixels. Low-level functions
taking a Pillow drawer work in supersampled pixels. For incremental drawings
use submit(paint, *args) with a snapshot of any state that will change again.
Set AOC_DRAW_WORKERS to choose the number of rendering threads.
"""

from collections import deque
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import colorsys
import itertools
import math
import os
import shutil
import subprocess

@lru_cache(maxsize=128)
def get_font(font_size):
    from PIL import ImageFont
    path = os.path.join(os.path.dirname(__file__), "Font-SourceCodePro-Bold.ttf")
    return ImageFont.truetype(path, int(float(font_size) * 1.5))

def get_font_size(font_size):
    source_code = get_font(font_size)
    w, h = 0, 0
    for x in range(32, 126):
        test = source_code.getbbox(chr(x))
        w, h = max(w, test[2]), max(h, test[3])
    return w, h

def make_new_frame(image_width, image_height, background_color=(0,0,0)):
    from PIL import Image, ImageDraw
    im = Image.new('RGB', (image_width, image_height), background_color)
    dr = ImageDraw.Draw(im)
    return im, dr

# Compatibility for scripts using the original immediate-mode helpers.
_frame_no = 0
def save_frame(im, dr):
    global _frame_no
    im.save("frame_%05d.png" % (_frame_no,))
    _frame_no += 1
    im.close()

def copy_last_frame(copies=30):
    global _frame_no
    source_name = "frame_%05d.png" % (_frame_no - 1,)
    for _ in range(copies):
        shutil.copy(source_name, "frame_%05d.png" % (_frame_no,))
        _frame_no += 1

def get_helpers():
    global _frame_no
    _frame_no = 0
    return {
        "new_frame": make_new_frame,
        "save_frame": save_frame,
        "copy_last_frame": copy_last_frame,
        "get_font": get_font,
        "get_font_size": get_font_size,
    }

def show_colors(count):
    count = int(count)
    import matplotlib.pyplot as plt
    x = plt.get_cmap("plasma").colors
    print("colors = {")
    for i in range(count):
        cur = x[int(i / (count - 1) * (len(x) - 1))]
        print(f"    '{i}': ({int(cur[0] * 255)}, {int(cur[1] * 255)}, {int(cur[2] * 255)}),")
    print("}")

def prep():
    for cur in os.listdir('.'):
        if cur.startswith("frame_") and cur.endswith(".png"):
            os.unlink(cur)

def ease(value):
    value = max(0, min(1, value))
    if value < 0.5:
        return 4 * (value ** 3)
    else:
        return 1 - math.pow(-2 * value + 2, 3) / 2

def blend(start_color, end_color, amount):
    return tuple(round(start + (end - start) * amount) for start, end in zip(start_color, end_color))

def fade(value, start, end):
    return max(0, min(1, (value - start) / (end - start)))

def fade_in_out(value, fade_in, fade_out):
    return fade(value, *fade_in) * (1 - fade(value, *fade_out))

def lerp(start, end, amount):
    return start + (end - start) * amount

GHOST_COLOR = (28, 28, 28)

@lru_cache(maxsize=32)
def segment_font(font_size):
    from PIL import ImageFont
    return ImageFont.truetype(os.path.join(os.path.dirname(__file__), "Font-DSEG14Classic-Bold.ttf"), font_size)

def segment_font_size(pixel_width, digits):
    return int(100 * pixel_width / segment_font(100).getlength("~" * digits))

def draw_segment_digits(drawer, position, text, digits, font, color, show_ghost=True):
    if show_ghost:
        drawer.text(position, "~" * digits, GHOST_COLOR, font=font, anchor="ls")
    if text is not None:
        drawer.text(position, str(text).rjust(digits, "!"), color, font=font, anchor="ls")

def draw_labeled_counter(drawer, pixel_x, baseline, label, label_font, label_gap, text, digits, font, color, label_color=(255, 255, 255)):
    drawer.text((pixel_x, baseline - font.size - label_gap), label, label_color, font=label_font, anchor="ls")
    draw_segment_digits(drawer, (pixel_x, baseline), text, digits, font, color)

def draw_step_pointer(drawer, pixel_x, middle, supersample, color):
    drawer.polygon([(pixel_x, middle - 8 * supersample), (pixel_x, middle + 8 * supersample), (pixel_x + 14 * supersample, middle)], color)

WHITE = (255, 255, 255)
DIM = (100, 100, 100)
BLACK = (0, 0, 0)
DONE = (90, 230, 110)
ACTIVE = (255, 110, 60)

def hue(value, saturation=0.55, brightness=0.7):
    return tuple(round(channel * 255) for channel in colorsys.hsv_to_rgb(value, saturation, brightness))

def mix(start, end, amount):
    """Interpolate points, camera bounds or other sequences of coordinates."""
    return tuple(lerp(a, b, amount) for a, b in zip(start, end))

def bezier(start, end, bend, amount):
    """Follow a quadratic arc with a sideways bend proportional to the distance."""
    (start_x, start_y), (end_x, end_y) = start, end
    control_x = (start_x + end_x) / 2 + (end_y - start_y) * bend
    control_y = (start_y + end_y) / 2 - (end_x - start_x) * bend
    inverse = 1 - amount
    return (inverse * inverse * start_x + 2 * inverse * amount * control_x + amount * amount * end_x,
            inverse * inverse * start_y + 2 * inverse * amount * control_y + amount * amount * end_y)

def zoom_view(start, end, amount):
    """Zoom (center x, center y, span) around the point fixed in both views."""
    (start_x, start_y, start_size), (end_x, end_y, end_size) = start, end
    if start_size == end_size:
        return mix(start, end, ease(amount))
    fixed_x = start_x + (end_x - start_x) * start_size / (start_size - end_size)
    fixed_y = start_y + (end_y - start_y) * start_size / (start_size - end_size)
    size = math.exp(lerp(math.log(start_size), math.log(end_size), ease(amount)))
    return (fixed_x + (start_x - fixed_x) * size / start_size, fixed_y + (start_y - fixed_y) * size / start_size, size)

def view_transform(view, canvas_size):
    center_x, center_y, size = view
    scale = canvas_size / size
    left, top = center_x - size / 2, center_y - size / 2
    def to_pixels(x, y):
        return (x - left) * scale, (y - top) * scale
    return to_pixels, scale, (left, top, left + size, top + size)

def tween(frames, start=0, end=1, *, easing=None):
    """Skip the starting pose and include the final pose. Supports Fraction steps."""
    for index in range(1, frames + 1):
        if isinstance(start, (tuple, list)):
            amount = index / frames
            yield mix(start, end, easing(amount) if easing else amount)
        elif easing is None:
            yield start + (end - start) * index / frames
        else:
            yield lerp(start, end, easing(index / frames))

class Timeline:
    """Build a sequence of poses. Treat the values in a pose as read-only."""
    def __init__(self, **initial):
        self.state = initial
        self.frames = []

    def add(self, frames=1, **changes):
        """Override the current pose for this shot only."""
        self.frames.extend([dict(self.state, **changes)] * frames)

    def hold(self, frames, **changes):
        self.state.update(changes)
        self.add(frames)

    def sweep(self, frames, key, start, end, *, easing=None, **changes):
        self.state.update(changes)
        for value in tween(frames, start, end, easing=easing):
            self.state[key] = value
            self.add()

def centered_box(center, radius):
    x, y = center
    return x - radius, y - radius, x + radius, y + radius

def circle(drawer, center, radius, fill=None, outline=None, width=1):
    drawer.ellipse(centered_box(center, radius), fill, outline, width)

def ring(drawer, center, radius, color, width, dashes=0):
    if not dashes:
        circle(drawer, center, radius, outline=color, width=width)
    else:
        box = centered_box(center, radius)
        for dash in range(dashes):
            drawer.arc(box, dash * 360 / dashes, (dash + 0.6) * 360 / dashes, color, width)

def line(drawer, start, end, color, width=1, *, amount=1, dash=None, arrow=0, inset=0):
    """Draw part of a line. Dash is a pair of on/off lengths in pixels."""
    if amount <= 0:
        return
    tip = mix(start, end, amount) if amount != 1 else end
    width = max(1, round(width))
    if dash is None:
        drawer.line([start, tip], color, width)
    else:
        on, off = dash
        if on <= 0 or off < 0:
            raise ValueError("Invalid dash lengths")
        length = math.hypot(tip[0] - start[0], tip[1] - start[1])
        offset = 0
        while offset < length:
            tail = min(length, offset + on)
            # Avoid rounding exact vertical dash boundaries down by a pixel.
            if start[0] == tip[0] and tip[1] > start[1]:
                x, y = start
                drawer.line((x, y + offset, x, y + tail), color, width)
            else:
                drawer.line([mix(start, tip, offset / length), mix(start, tip, tail / length)], color, width)
            offset += on + off
    if arrow and amount >= 1:
        length = math.hypot(end[0] - start[0], end[1] - start[1])
        if length < 1:
            return
        dx, dy = (end[0] - start[0]) / length, (end[1] - start[1]) / length
        x, y = end[0] - dx * inset, end[1] - dy * inset
        drawer.polygon([
            (x, y),
            (x - dx * arrow - dy * arrow / 2, y - dy * arrow + dx * arrow / 2),
            (x - dx * arrow + dy * arrow / 2, y - dy * arrow - dx * arrow / 2),
        ], color)

def draw_tag(drawer, position, text, font, color, background, padding, width=1, anchor="ld"):
    left, top, right, bottom = drawer.textbbox(position, text, font=font, anchor=anchor)
    dx, dy = padding
    drawer.rectangle((left - dx, top - dy, right + dx, bottom + dy), background, color, width)
    drawer.text(position, text, color, font=font, anchor=anchor)

def draw_parts(drawer, center, baseline, parts, digit_font=None):
    """Center a line of (text, font, color) runs on a common baseline."""
    widths = [font.getlength(text) for text, font, color in parts]
    left = center - sum(widths) / 2
    for (text, font, color), width in zip(parts, widths):
        if font is digit_font:
            draw_segment_digits(drawer, (left, baseline), text, len(text), font, color)
        else:
            drawer.text((left, baseline), text, color, font=font, anchor="ls")
        left += width

def overlay(size):
    from PIL import Image, ImageDraw
    image = Image.new("RGBA", (size, size))
    return image, ImageDraw.Draw(image)

def composite(canvas, layer):
    from PIL import Image
    return Image.alpha_composite(canvas.convert("RGBA"), layer).convert("RGB")

class Frame:
    """Draw in output coordinates. Use image and drawer for raw Pillow pixels."""
    def __init__(self, movie, image=None):
        self.movie = movie
        if image is None:
            self.image, self.drawer = movie.surface()
        else:
            from PIL import ImageDraw
            self.image, self.drawer = image, ImageDraw.Draw(image)

    def paste(self, image, position=(0, 0)):
        self.image.paste(image, tuple(map(round, self.movie.scale(*position))))

    def text(self, position, text, size=28, color=WHITE, anchor="la", **options):
        self.drawer.text(self.movie.scale(*position), str(text), color, font=self.movie.font(size), anchor=anchor, **options)

    def circle(self, center, radius, color, outline=None, width=1):
        scale = self.movie.scale
        circle(self.drawer, scale(*center), scale(radius), color, outline, round(scale(width)))

    def line(self, start, end, color, width=1, *, amount=1, dash=None, arrow=0, inset=0):
        scale = self.movie.scale
        line(self.drawer, scale(*start), scale(*end), color, scale(width), amount=amount,
             dash=scale(*dash) if dash else None, arrow=scale(arrow), inset=scale(inset))

    def box(self, bounds, color, radius=0, outline=None, width=1):
        scale = self.movie.scale
        self.drawer.rounded_rectangle(scale(*bounds), scale(radius), color, outline, round(scale(width)))

    def counter(self, position, label, value, digits, width=None, color=WHITE, *, font=None, label_size=62 * 0.45, gap=20):
        """Fit digits to width, or pass a shared font for equally sized counters."""
        x, baseline = self.movie.scale(*position)
        if font is None:
            font = self.movie.digit_font(width if width is not None else self.movie.panel_width, digits)
        draw_labeled_counter(self.drawer, x, baseline, label, self.movie.font(label_size),
                             self.movie.scale(gap), value, digits, font, color)

    def step_row(self, position, swatch, color, title, active, *, detail="", symbol=None,
                 text_height=62, visibility=1, dim=0.6, title_offset=0, detail_anchor="ld"):
        """Draw a highlighted legend entry, optionally with a symbol and second line."""
        drawer = self.drawer
        x, top = self.movie.scale(*position)
        size = self.movie.scale(swatch)
        left, middle = x + self.movie.scale(30), top + size / 2
        ink = blend(self.movie.background, WHITE if active else DIM, visibility)
        if active:
            draw_step_pointer(drawer, x, middle, self.movie.supersample, ink)
        else:
            color = blend(color, self.movie.background, dim)
        drawer.rectangle((left, top, left + size, top + size), blend(self.movie.background, color, visibility))
        if symbol:
            drawer.text((left + size / 2, middle), symbol, self.movie.background, font=self.movie.font(text_height * 0.5), anchor="mm")
        label_x = left + size + self.movie.scale(20)
        drawer.text((label_x, top + self.movie.scale(title_offset)), title, ink, font=self.movie.font(text_height * 0.45), anchor="la")
        if detail:
            drawer.text((label_x, top + size), detail, ink, font=self.movie.font(text_height * 0.3), anchor=detail_anchor)

    def save(self, number):
        self.image.reduce(self.movie.supersample).save(f"frame_{number:05d}.png")

class Animation:
    """Queue independent painters returning Frames. Only a few images are live at once."""
    def __init__(self, width=1920, height=1080, supersample=2, background=BLACK, workers=None):
        self.width, self.height = width, height
        self.supersample, self.background = supersample, background
        # Standard square viewport on the left, labels and counters on the right.
        self.view = (40, 40, height - 80)
        self.panel_left = height + 20
        self.panel_width = width - self.panel_left - 40
        if workers is None:
            workers = int(os.environ.get("AOC_DRAW_WORKERS", min(4, os.cpu_count() or 1)))
        self.workers = workers
        self.count = 0
        self.pending = deque()

    def __enter__(self):
        self.pool = ThreadPoolExecutor(max_workers=self.workers)
        return self

    def __exit__(self, exc_type, exc, traceback):
        try:
            if exc_type is None:
                while self.pending:
                    self._finish()
        finally:
            self.pool.shutdown(wait=True, cancel_futures=True)

    def scale(self, value, *others):
        if others:
            return tuple(item * self.supersample for item in (value, *others))
        return value * self.supersample

    def pixel(self, value):
        return round(self.scale(value))

    def font(self, size):
        return get_font(self.scale(size) / 1.5)

    def digit_font(self, width, digits):
        return segment_font(segment_font_size(self.scale(width), digits))

    def surface(self):
        return make_new_frame(*self.scale(self.width, self.height), self.background)

    def frame(self, image=None, *, canvas=None):
        """Start blank or use a full-size image. Optionally place a square layer."""
        frame = Frame(self, image)
        if canvas is not None:
            frame.paste(canvas, self.view[:2])
        return frame

    @staticmethod
    def _render(number, paint, args):
        frame = paint(*args)
        frame.save(number)

    def _finish(self):
        number, job = self.pending.popleft()
        job.result()
        # A hold reserves numbers without scheduling another render. Copy only
        # after the source is on disk, even if later frames finished first.
        stop = self.pending[0][0] if self.pending else self.count
        for index in range(number + 1, stop):
            shutil.copyfile(f"frame_{number:05d}.png", f"frame_{index:05d}.png")

    def submit(self, paint, *args):
        """Pass immutable state or a snapshot. Workers may run in any order."""
        if len(self.pending) >= self.workers * 2:
            self._finish()
        if self.count % 100 == 0:
            print(f"Working on frame {self.count}...")
        job = self.pool.submit(self._render, self.count, paint, args)
        self.pending.append((self.count, job))
        self.count += 1

    def show(self, frame, frames=1):
        """Queue an already painted frame. Its image must stay unchanged."""
        self.submit(lambda: frame)
        self.hold(frames - 1)

    def hold(self, frames):
        """Repeat the last frame this many additional times."""
        if not self.pending or frames < 0:
            raise ValueError("A hold needs a preceding frame and a nonnegative duration")
        self.count += frames

    def play(self, plan, paint):
        """Render a sequence of poses, reusing consecutive equal poses."""
        for pose, group in itertools.groupby(plan):
            self.submit(paint, pose)
            self.hold(sum(1 for _ in group) - 1)

    def crossfade(self, start, end, frames, via=None):
        """Blend two Frames, optionally passing through a third at the midpoint."""
        from PIL import Image
        def paint(first, second, amount):
            return self.frame(Image.blend(first.image, second.image, ease(amount)))
        for amount in tween(frames):
            if via is None:
                self.submit(paint, start, end, amount)
            elif amount <= 0.5:
                self.submit(paint, start, via, amount * 2)
            else:
                self.submit(paint, via, end, amount * 2 - 1)

def draw_from_calc(day_num, calc, values, mode):
    from dummylog import DummyLog
    print("Drawing frames...")
    prep()
    with Animation() as movie:
        calc(DummyLog(), values, mode, draw=movie)
    print("Creating final mp4...")
    create_mp4(day_num, rate=30)

def rotate(origin, point, angle):
    angle = math.radians(angle)
    ox, oy = origin
    px, py = point
    qx = ox + math.cos(angle) * (px - ox) - math.sin(angle) * (py - oy)
    qy = oy + math.sin(angle) * (px - ox) + math.cos(angle) * (py - oy)
    return qx, qy

def create_mp4(day_num, extra="", keep_files=False, rate=10, final_secs=None):
    if final_secs is not None:
        last_frame = 0
        while True:
            if os.path.isfile(f"frame_{last_frame+1:05d}.png"):
                last_frame += 1
            else:
                break
        dest = last_frame
        for _ in range(final_secs * rate):
            dest += 1
            shutil.copy(f"frame_{last_frame:05d}.png", f"frame_{dest:05d}.png")

    os.makedirs("animations", exist_ok=True)
    cmd = [
        "ffmpeg", "-y",
        "-hide_banner",
        "-f", "image2",
        "-framerate", str(rate), 
        "-i", "frame_%05d.png", 
        "-c:v", "libx264", 
        "-profile:v", "main", 
        "-pix_fmt", "yuv420p", 
        "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2",
        "-an", 
        "-movflags", "+faststart",
        os.path.join("animations", f"animation_{day_num:02d}{extra}.mp4"),
    ]
    print("$ " + " ".join(cmd))
    subprocess.check_call(cmd)

    if not keep_files:
        prep()

def main():
    import sys
    cmds = [
        ("colors", " <num>", "Dump out colors from heat map", 1, show_colors),
    ]
    show_help = True
    for cmd, _args_desc, _desc, args, func in cmds:
        if len(sys.argv) == 2 + args and sys.argv[1].lower().replace("-", "_") == cmd:
            show_help = False
            func(*sys.argv[2:2+args])

    if show_help:
        print("Usage:")
        max_len = max(len(x[0] + x[1]) for x in cmds)
        for cmd, args_desc, desc, _args, _func in cmds:
            print(f"  {cmd}{args_desc}{' '*(max_len - len(cmd + args_desc))} - {desc}")

if __name__ == "__main__":
    main()
