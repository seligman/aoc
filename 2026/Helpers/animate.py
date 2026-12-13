#!/usr/bin/env python3

import os
import subprocess
import math
import shutil

def get_font(font_size):
    from PIL import Image, ImageDraw, ImageFont
    import os
    source_code = os.path.join('Helpers', 'Font-SourceCodePro-Bold.ttf')
    source_code = ImageFont.truetype(source_code, int(float(font_size) * 1.5))
    return source_code

def get_font_size(font_size):
    from PIL import Image, ImageDraw, ImageFont
    import os
    source_code = os.path.join('Helpers', 'Font-SourceCodePro-Bold.ttf')
    source_code = ImageFont.truetype(source_code, int(float(font_size) * 1.5))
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

_frame_no = 0
def save_frame(im, dr):
    global _frame_no
    im.save("frame_%05d.png" % (_frame_no,))
    _frame_no += 1
    im.close()

def copy_last_frame(copies=30):
    import shutil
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

def lerp(start, end, amount):
    return start + (end - start) * amount

GHOST_COLOR = (28, 28, 28)

def segment_font(font_size):
    from PIL import ImageFont
    return ImageFont.truetype(os.path.join("Helpers", "Font-DSEG14Classic-Bold.ttf"), font_size)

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

def draw_from_calc(day_num, calc, values, mode):
    from dummylog import DummyLog
    import animate
    print("Drawing frames...")
    prep()
    calc(DummyLog(), values, mode, draw=animate)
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
