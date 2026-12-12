#!/usr/bin/env python3

from urllib.parse import urljoin
from urllib.request import urlopen, urlretrieve
import code
import json
import math
import os
import re
import subprocess
import sys
import shutil

def save_screenshot(msg, driver, path, times, files):
    from selenium.webdriver.common.by import By # type: ignore

    # times is a list of positions, in seconds, in the train's animation to grab a 
    # frame at.  None means to just grab the page as-is.
    original_size = driver.get_window_size()
    required_width = max(driver.execute_script('return document.body.parentNode.scrollWidth'), 900)
    required_height = max(driver.execute_script('return document.body.parentNode.scrollHeight'), 900)
    driver.set_window_size(required_width, required_height)
    body = driver.find_element(By.TAG_NAME, "body")
    for i, at in enumerate(times):
        if at is not None:
            # Pause the train's animation, and move it to the exact point we want, this
            # means the frames don't depend on how long it takes to grab a screenshot
            driver.execute_script("""
                var at = arguments[0];
                document.getAnimations().forEach(function(anim) {
                    anim.pause();
                    anim.currentTime = at;
                });
            """, at * 1000)
        files.append(os.path.join(path, f"temp_{i:04d}.png"))
        print(f"{msg}: Saving {files[-1]}" + ("" if at is None else f" at {at:.3f}s") + "...")
        body.screenshot(files[-1])
    driver.set_window_size(original_size['width'], original_size['height'])

def get_train_info(fn):
    # Returns the length of the train's animation in seconds, a dictionary of when 
    # the engine first arrives at each numbered spot on the track, and if the train
    # keeps looping around the track after it makes it to the end.
    # Normally the train's animations are named "anim-t#e" and "anim-t#w", on the 
    # final day the train's first run is "anim-1t#e" and "anim-1t#w", followed by
    # "anim-2t#..." that loops forever, and the train changes colors as it goes.
    with open(fn, "rt") as f:
        html = f.read()
    m = re.search(r"#train > div \{(?P<css>[^}]*)\}", html)
    if m is None:
        return None
    css = m["css"]
    m = re.search(r"animation-duration: *(?P<dur>[0-9.]+)s", css)
    if m is None:
        return None
    duration = float(m["dur"])
    loops = re.search(r"animation-iteration-count:[^;]*infinite", css) is not None
    arrives = {}
    for m in re.finditer(r"@keyframes anim-1?t(?P<spot>[0-9]+)e\{(?P<frames>.*?\})\}", html):
        for frame in re.finditer(r"(?P<at>[0-9.%,]+)\{visibility:visible;[^}]*\}", m["frames"]):
            at = min(float(x.rstrip("%")) for x in frame["at"].split(",")) * duration / 100
            spot = int(m["spot"])
            arrives[spot] = min(at, arrives.get(spot, at))
    if len(arrives) == 0:
        return None
    return {"duration": duration, "arrives": arrives, "last": max(arrives), "loops": loops}

def get_train_times(start, stop, fps=10):
    # All of the times between start and stop, always ending exactly on stop
    ret = []
    i = 0
    while start + i / fps < stop:
        ret.append(start + i / fps)
        i += 1
    ret.append(stop)
    return ret

def make_animation():
    make_animation_runner(False)

def make_animation_runner(single_frame):
    if 'VIRTUAL_ENV' not in os.environ:
        need_install = False
        if not os.path.isdir(".venv"):
            subprocess.check_call(["python3", "-m", "venv", ".venv"])
            need_install = True
        os.environ['VIRTUAL_ENV_PROMPT'] = '(.venv) '
        os.environ['VIRTUAL_ENV'] = os.path.join(os.getcwd(), ".venv")
        for cur in ["Scripts", "bin"]:
            if os.path.isdir(os.path.join(os.getcwd(), ".venv", cur)):
                venv_path = os.path.join(os.getcwd(), ".venv", cur)
                break
        for cur in ["python", "python.exe"]:
            if os.path.isfile(os.path.join(venv_path, cur)):
                venv_file = os.path.join(venv_path, cur)
                break
        os.environ['PATH'] = venv_path + (";" if ";" in os.environ['PATH'] else ":") + os.environ['PATH']
        if need_install:
            subprocess.call(["pip", "install", "-r", "requirements.txt"])
        exit(subprocess.call([venv_file, __file__] + sys.argv[1:]))

    make_animation_worker(single_frame)
    if single_frame:
        dest = os.path.join("..", "Puzzles", "main_page.png")
        dest2 = os.path.join("..", "Puzzles", "main_page_small.png")
        from PIL import Image, ImageDraw # type: ignore
        im = Image.open(os.path.join("screenshots", "frame_00000.png"))
        subprocess.check_call(["p4", "edit", dest])
        subprocess.check_call(["p4", "edit", dest2])
        im.save(dest, "PNG")
        print(f"Wrote {im.width}x{im.height} to {dest}")
        im = im.resize((im.width // 2, im.height // 2), Image.Resampling.BICUBIC)
        im.save(dest2, "PNG")
        print(f"Wrote {im.width}x{im.height} to {dest2}")

        with open(os.path.join("..", "README.md")) as f:
            for row in f:
                m = re.search('width="(?P<width>[0-9]+)" height="(?P<height>[0-9]+)"', row)
                if m is not None:
                    if int(m["width"]) != im.width or int(m["height"]) != im.height:
                        print("Warning: Need to change README.md size!")
                    else:
                        print("README.md has the correct size in it")
                    break

def update_preview():
    make_animation_runner(True)

def clean_up():
    for dn in ["screenshots", ".venv"]:
        if os.path.isdir(dn):
            print("$ rm -rf " + dn)
            shutil.rmtree(dn)
    for fn in ["animated.mp4"]:
        if os.path.isfile(fn):
            print("$ rm " + fn)
            os.unlink(fn)

def make_animation_worker(single_frame):
    from selenium import webdriver # type: ignore
    from PIL import Image, ImageDraw # type: ignore

    files = [
        "favicon.png",
        "highcontrast.css",
        "html5.js",
        "SourceCodePro.css",
        "SourceCodePro.ttf",
        "style.css",
    ]
    for cur in files:
        if not os.path.isfile(os.path.join("aoc", cur)):
            with open(os.path.join("..", "Puzzles", cur), "rb") as f_src:
                with open(os.path.join("aoc", cur), "wb") as f_dest:
                    f_dest.write(f_src.read())

    print("Loading main page...")
    options = webdriver.ChromeOptions()
    # Note: "options.headless = True" is silently ignored by newer versions of Selenium
    options.add_argument("--headless=new")
    # Keep one CSS pixel per screenshot pixel, even on a high-DPI display
    options.add_argument("--force-device-scale-factor=1")
    driver = webdriver.Chrome(options=options)
    driver.set_window_size(1000, 1000)

    todo = []
    for cur in sorted(os.listdir("aoc")):
        if cur.startswith("index_") and cur.endswith(".html"):
            todo.append({"fn": cur, "first": False, "last": False, 'single': False})

    todo[0]['first'] = True
    todo[-1]['last'] = True

    if not os.path.isdir("screenshots"):
        os.mkdir("screenshots")
    for cur in list(os.listdir("screenshots")):
        os.unlink(os.path.join("screenshots", cur))

    frame_number = 0

    if single_frame:
        todo = todo[-1:]
        todo[0]['single'] = True

    day = 1
    # The last spot on the track the train made it to on the previous page
    last_spot = None
    for cur in todo:
        print(f"Working on {cur['fn']}")

        # Figure out where the train is on this page.  It starts where the previous
        # page left off, so it looks like it drives along the track as it's built up.
        train = get_train_info(os.path.join(os.path.split(__file__)[0], "aoc", cur['fn']))
        if train is None:
            train_start, train_run = None, [None]
        else:
            train_start = train['arrives'].get(last_spot, 0)
            train_run = get_train_times(train_start, train['duration'])
            last_spot = train['last']

        if cur['single']: 
            steps = [
                {"dupes": 1, "times": train_run[-1:], "extra": "", "hide_stars": []},
            ]
        elif cur['first']:
            steps = [
                {"dupes": 10, "times": [None], "extra": "00:00:05", "hide_stars": []},
                {"dupes": 10, "times": [None], "extra": "00:00:04", "hide_stars": []},
                {"dupes": 10, "times": [None], "extra": "00:00:03", "hide_stars": []},
                {"dupes": 10, "times": [None], "extra": "00:00:02", "hide_stars": []},
                {"dupes": 10, "times": [None], "extra": "00:00:01", "hide_stars": []},
            ]
        else:
            steps = [
                {"dupes": 3, "times": [train_start], "extra": "", "hide_stars": [(day, 1), (day, 2)]},
                {"dupes": 3, "times": [train_start], "extra": "", "hide_stars": [(day, 2)]},
                {"dupes": 3, "times": [train_start], "extra": "", "hide_stars": []},
                {"dupes": 1, "times": train_run, "extra": "", "hide_stars": []},
            ]
            if cur['last']:
                if train is not None and train['loops']:
                    # On the final day the train keeps going around the track, so show it 
                    # doing that, for whole laps, ending where the lap starts again
                    laps = math.ceil(30 / train['duration'])
                    steps[-1]['times'] = train_run[:-1]
                    steps.append({"dupes": 1, "times": get_train_times(train['duration'], train['duration'] * (laps + 1)), "extra": "", "hide_stars": []})
                else:
                    # Hold on the final frame for a while
                    steps.append({"dupes": 300, "times": train_run[-1:], "extra": "", "hide_stars": []})
            day += 1

        for step in steps:
            files = []
            driver.get("about:blank")
            with open(os.path.join(os.path.split(__file__)[0], "aoc", cur['fn']), "rt") as f:
                html = f.read()
            for hide_day, hide_star in step['hide_stars']:
                html = html.split("\n")
                for i in range(len(html)):
                    if re.search('<span class="calendar-day"> *' + str(hide_day) + ' *</span>', html[i]) is not None:
                        if hide_star == 1:
                            html[i] = html[i].replace('<span class="calendar-mark-complete">*</span>', '', 1)
                        if hide_star == 2:
                            html[i] = html[i].replace('<span class="calendar-mark-verycomplete">*</span>', '', 1)
                html = "\n".join(html)

            html = re.sub('<p>.*?AI.*?</p>', '', html)
            with open(os.path.join(os.path.split(__file__)[0], "aoc", "_temp_.html"), "wt") as f:
                f.write(html)

            driver.get("file://" + os.path.join(os.path.split(__file__)[0], "aoc", "_temp_.html#" + step['extra']))
            # driver.get("https://www.google.com/")

            crop_x = 700
            crop_y = 23 * 27
            # Make sure the calendar, including the day numbers and stars, fits in the cropped frame
            right, bottom = driver.execute_script("""
                var right = 0, bottom = 0;
                document.querySelectorAll("pre.calendar, pre.calendar *").forEach(function(elem) {
                    var rect = elem.getBoundingClientRect();
                    if (elem.tagName != "PRE" && rect.width > 0) { right = Math.max(right, rect.right); }
                    bottom = Math.max(bottom, rect.bottom);
                });
                return [right, bottom];
            """)
            # (the countdown's last character box ends a fraction of a pixel past the edge, so allow a pixel of slack)
            if right > crop_x + 1 or bottom > crop_y + 1:
                raise Exception(f"{cur['fn']}: Calendar is {right:.0f}x{bottom:.0f}, which doesn't fit in the {crop_x}x{crop_y} frame!")

            save_screenshot(f"{cur['fn']} {step['extra']} {step['hide_stars']}", driver, "screenshots", step['times'], files)
            
            os.unlink(os.path.join(os.path.split(__file__)[0], "aoc", "_temp_.html"))

            for fn in files:
                im = Image.open(fn)
                im_crop = Image.new("RGB", (crop_x, crop_y), (15, 15, 35))
                im_crop.paste(im)
                for _ in range(step['dupes']):
                    im_crop.save(os.path.join("screenshots", f"frame_{frame_number:05d}.png"))
                    frame_number += 1
                im.close()

            for fn in files:
                os.unlink(fn)
        
    print("Close the driver")
    driver.close()

    # Only remove the old video when we're about to make a new one
    if not single_frame and os.path.isfile(os.path.join("animated.mp4")):
        os.unlink(os.path.join("animated.mp4"))
    
    if not single_frame:
        subprocess.check_call([
            "ffmpeg", 
            "-framerate", "10",
            "-i", os.path.join("screenshots", "frame_%05d.png"), 
            os.path.join("animated.mp4"),
        ])

def main():
    cmds = {
        "animate": ("Create animation", make_animation),
        "cleanup": ("Clean up temp files", clean_up),
        "preview": ("Update preview images", update_preview),
    }
    for cur in sys.argv[1:]:
        if cur in cmds:
            cmds[cur][1]()
            exit(0)
    
    print("Usage:")
    for cmd, (desc, func) in cmds.items():
        print(f"  {cmd} = {desc}")

if __name__ == "__main__":
    main()
