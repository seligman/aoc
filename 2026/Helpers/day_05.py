#!/usr/bin/env python3

DAY_NUM = 5
DAY_DESC = 'Day 5: Rhythmic Factory'

def other_draw(describe, values):
    if describe:
        return "Draw this"
    print("Drawing frames...")
    from dummylog import DummyLog
    import animate
    animate.prep()
    calc(DummyLog(), values, 2, draw=animate)
    print("Creating final mp4...")
    animate.create_mp4(DAY_NUM, rate=30)

def explore(values, mode, found=None):
    stack = [["0", values, []]]
    if found is not None:
        found["0"] = (0, None, None)

    valid = set()
    seen_msgs = set()
    while len(stack) > 0:
        msg, left, pressed =  stack.pop(0)
        if len(msg) > 0:
            try:
                value = int(msg)
                valid.add(value)
            except:
                pass

        if mode == 1:
            if len(pressed) == 3:
                continue

        start_msg = msg
        for index in range(len(left)):
            button = left[index]

            msg = start_msg

            try:
                if len(button) == 3:
                    if msg == "0":
                        msg = button[1]
                    else:
                        msg += button[1]
                elif len(button) == 4:
                    if button[1] == "*":
                        msg = str(int(msg) * int(button[2]))
                    elif button[1] == "/":
                        msg = str(int(int(msg) / int(button[2])))
                elif len(button) == 6 and button[2] == "-" and button[3] == ">":
                    msg = msg.replace(button[1], button[4])
                elif button == "[oct]":
                    msg = str(oct(int(msg)))[2:]
                elif button == "[bksp]":
                    if len(msg) <= 1:
                        msg = "0"
                    else:
                        msg = msg[:-1]
            except:
                if mode == 2:
                    msg = start_msg

            if len(msg) > 4:
                if mode == 2:
                    msg = start_msg

            if msg not in seen_msgs:
                stack.append((msg, left[:index] + left[index:], pressed + [button]))
                if found is not None and msg not in found:
                    found[msg] = (len(pressed) + 1, button, start_msg)
                if mode == 2:
                    seen_msgs.add(msg)

    return valid

def calc(log, values, mode, draw=None):
    buttons = values[0].split(' ')
    found = None if draw is None else {}
    ret = sum(explore(buttons, mode, found))
    if draw is not None:
        prelude = {}
        prelude_answer = sum(explore(buttons, 1, prelude))
        draw_factory(buttons, prelude, prelude_answer, found, ret, draw)
    return ret

def draw_factory(buttons, prelude, prelude_answer, found, answer, draw):
    from PIL import Image, ImageDraw, ImageFont
    import colorsys
    import math
    import os

    helpers = draw.get_helpers()

    frame_width, frame_height, supersample = 1920, 1080, 2
    view_left, view_top, view_size = 40, 40, 1000
    panel_left, panel_right = 1100, 1880
    grid_count, cell_gap = 100, 1
    start_hold_frames, end_hold_frames, prelude_hold_frames = 60, 150, 50
    wave_base_frames, wave_scale_frames, reveal_share = 60, 1.5, 0.7
    flash_frames, cool_frames, example_frames = 4, 34, 12
    settle_frames, hole_frames, hole_sweep_frames, hole_dim = 30, 180, 60, 0.6
    bar_top, bar_row_height, bar_max_width = 450, 26, 520

    background_color = (0, 0, 0)
    dark_cell_color = (22, 22, 22)
    flash_color = (255, 255, 255)
    active_color = (255, 110, 60)
    hole_color = (192, 192, 255)
    done_color = (90, 230, 110)
    text_color = (255, 255, 255)
    dim_color = (100, 100, 100)
    ghost_color = (28, 28, 28)
    button_color = (40, 40, 40)
    display_edge_color = (70, 70, 70)

    def blend(start_color, end_color, amount):
        return tuple(round(start + (end - start) * amount) for start, end in zip(start_color, end_color))

    def fade(value, start, end):
        return max(0, min(1, (value - start) / (end - start)))

    def on_grid(msg):
        return msg.isdigit() and int(msg) < grid_count * grid_count

    def gather_waves(records, depths):
        waves = {depth: [] for depth in depths}
        for msg, (depth, button, parent) in records.items():
            if depth in waves and on_grid(msg):
                waves[depth].append((int(msg), button, None if parent is None else int(parent)))
        return waves

    if sum(int(msg) for msg in prelude if on_grid(msg)) != prelude_answer:
        raise Exception("The part 1 numbers don't match the answer!")
    if sum(int(msg) for msg in found) != answer:
        raise Exception("The numbers found don't match the answer!")

    last_wave = max(depth for depth, button, parent in found.values())
    prelude_waves = gather_waves(prelude, range(4))
    later_waves = gather_waves(found, range(4, last_wave + 1))
    waves = {**prelude_waves, **later_waves}
    reached = {number for wave in waves.values() for number, button, parent in wave}
    holes = sorted(set(range(grid_count * grid_count)) - reached)
    wave_colors = {depth: tuple(round(value * 255) for value in colorsys.hsv_to_rgb((0.55 + 0.6 * depth / last_wave) % 1, 0.55, 0.7)) for depth in range(last_wave + 1)}
    biggest_wave = max(len(wave) for wave in waves.values())

    events = []
    plan = []

    def add_frames(frames, **state):
        plan.extend(dict(state) for frame in range(frames))

    events.append(waves[0][0] + (0, 0))
    add_frames(start_hold_frames, wave=0, part=1, holes=None)
    for depth in range(1, last_wave + 1):
        wave = waves[depth]
        wave_frames = round(wave_base_frames + wave_scale_frames * len(wave) ** 0.5)
        reveal_frames = wave_frames * reveal_share
        wave_start = len(plan)
        for index, (number, button, parent) in enumerate(wave):
            events.append((number, button, parent, depth, wave_start + int(index / len(wave) * reveal_frames)))
        add_frames(wave_frames, wave=depth, part=1 if depth <= 3 else 2, holes=None)
        if depth == 3:
            add_frames(prelude_hold_frames, wave=depth, part=1, holes=None)
    add_frames(settle_frames, wave=last_wave, part=2, holes=None)
    for frame in range(hole_frames):
        plan.append({"wave": last_wave, "part": 2, "holes": frame})
    add_frames(end_hold_frames, wave=last_wave, part=2, holes=hole_frames)

    examples = []
    revealed = 0
    current_example = 0
    for frame_number, state in enumerate(plan):
        while revealed < len(events) and events[revealed][4] <= frame_number:
            revealed += 1
        state["revealed"] = revealed
        if frame_number % example_frames == 0 and state["holes"] is None:
            current_example = revealed - 1
        examples.append(current_example)

    canvas_size = view_size * supersample
    pitch = canvas_size // grid_count
    gap = cell_gap * supersample

    def cell_box(number):
        row, column = divmod(number, grid_count)
        return (column * pitch + gap, row * pitch + gap, (column + 1) * pitch - gap - 1, (row + 1) * pitch - gap - 1)

    def cell_center(number):
        row, column = divmod(number, grid_count)
        return ((column + 0.5) * pitch, (row + 0.5) * pitch)

    base = Image.new("RGB", (canvas_size, canvas_size), background_color)
    base_drawer = ImageDraw.Draw(base)
    base_black = Image.new("RGB", (canvas_size, canvas_size), background_color)
    for number in range(grid_count * grid_count):
        base_drawer.rectangle(cell_box(number), dark_cell_color)

    segment_font_name = os.path.join("Helpers", "Font-DSEG14Classic-Bold.ttf")
    test_font = ImageFont.truetype(segment_font_name, 100)
    reached_digits, sum_digits, display_digits = 4, len(str(answer)), 4
    counter_gap = 40
    counter_size = int(100 * (panel_right - panel_left - counter_gap) * supersample / test_font.getlength("~" * (reached_digits + sum_digits)))
    counter_font = ImageFont.truetype(segment_font_name, counter_size)
    display_left, display_top, display_width, display_height = panel_left, 170, 420, 130
    display_size = int(100 * (display_width - 60) * supersample / test_font.getlength("~" * display_digits))
    display_font = ImageFont.truetype(segment_font_name, display_size)
    title_font = helpers["get_font"](40 * supersample / 1.5)
    subtitle_font = helpers["get_font"](20 * supersample / 1.5)
    label_font = helpers["get_font"](26 * supersample / 1.5)
    row_font = helpers["get_font"](17 * supersample / 1.5)
    button_font = helpers["get_font"](20 * supersample / 1.5)

    def button_label(button):
        return button[1:-1].replace("->", "\u2192")

    def scaled(*values):
        return tuple(value * supersample for value in values)

    def draw_counter(drawer, pixel_x, baseline, value, digits, color, font):
        drawer.text((pixel_x, baseline), "~" * digits, ghost_color, font=font, anchor="ls")
        drawer.text((pixel_x, baseline), str(value).rjust(digits, "!"), color, font=font, anchor="ls")

    def draw_buttons(drawer, active_button):
        columns = 3
        button_width, button_height, button_gap = 100, 36, 10
        left_edge = panel_right - columns * button_width - (columns - 1) * button_gap
        for index, button in enumerate(buttons):
            row, column = divmod(index, columns)
            left = left_edge + column * (button_width + button_gap)
            top = display_top + row * (button_height + button_gap)
            active = button == active_button
            drawer.rounded_rectangle(scaled(left, top, left + button_width, top + button_height), 6 * supersample, active_color if active else button_color)
            drawer.text(scaled(left + button_width / 2, top + button_height / 2), button_label(button), background_color if active else text_color, font=button_font, anchor="mm")

    def draw_display(drawer, event, color):
        drawer.rounded_rectangle(scaled(display_left, display_top, display_left + display_width, display_top + display_height), 14 * supersample, (12, 12, 12), display_edge_color, 3 * supersample)
        baseline = (display_top + display_height / 2) * supersample + display_size / 2
        pixel_x = (display_left + display_width - 30) * supersample - display_font.getlength("~" * display_digits)
        drawer.text((pixel_x, baseline), "~" * display_digits, ghost_color, font=display_font, anchor="ls")
        if event is not None:
            drawer.text((pixel_x, baseline), str(event[0]).rjust(display_digits, "!"), color, font=display_font, anchor="ls")

    def draw_bars(drawer, counts, current_wave):
        drawer.text(scaled(panel_left, bar_top - 20), "New numbers per press", text_color, font=label_font, anchor="ls")
        for depth in range(1, last_wave + 1):
            middle = (bar_top + (depth - 0.5) * bar_row_height) * supersample
            current = depth == current_wave
            color = text_color if current else dim_color
            if current:
                drawer.polygon([(panel_left * supersample, middle - 8 * supersample), (panel_left * supersample, middle + 8 * supersample), ((panel_left + 14) * supersample, middle)], text_color)
            drawer.text(((panel_left + 52) * supersample, middle), str(depth), color, font=row_font, anchor="rm")
            if depth > current_wave:
                continue
            bar_left = (panel_left + 64) * supersample
            bar_width = bar_max_width * supersample * counts[depth] / biggest_wave
            bar_color = wave_colors[depth] if current else blend(wave_colors[depth], background_color, 0.4)
            half_height = (bar_row_height * 0.34) * supersample
            drawer.rectangle((bar_left, middle - half_height, bar_left + max(supersample, bar_width), middle + half_height), bar_color)
            drawer.text((bar_left + bar_width + 10 * supersample, middle), f"{counts[depth]:,}", color, font=row_font, anchor="lm")

    def cell_color(event, frame_number):
        age = frame_number - event[4]
        return blend(flash_color, wave_colors[event[3]], fade(age, flash_frames, cool_frames))

    def hole_amount(number, frame):
        delay = (number // grid_count) / grid_count * hole_sweep_frames
        return math.sin(math.pi * fade(frame - delay, 0, hole_frames - hole_sweep_frames))

    baked = 0
    counts = {depth: 0 for depth in range(last_wave + 1)}
    total = 0
    counted = 0

    for frame_number, state in enumerate(plan):
        if frame_number % 100 == 0:
            print(f"Working on frame {frame_number} of {len(plan)}...")
        revealed = state["revealed"]
        while counted < revealed:
            number, button, parent, depth, reveal_frame = events[counted]
            counts[depth] += 1
            total += number
            counted += 1
        while baked < revealed and frame_number - events[baked][4] >= cool_frames:
            base_drawer.rectangle(cell_box(events[baked][0]), wave_colors[events[baked][3]])
            baked += 1

        canvas = base.copy()
        drawer = ImageDraw.Draw(canvas)
        for event in events[baked:revealed]:
            drawer.rectangle(cell_box(event[0]), cell_color(event, frame_number))
        if state["holes"] is not None and state["holes"] < hole_frames:
            canvas = Image.blend(canvas, base_black, hole_dim * math.sin(math.pi * state["holes"] / hole_frames))
            drawer = ImageDraw.Draw(canvas)
            for number in holes:
                amount = hole_amount(number, state["holes"])
                if amount > 0:
                    drawer.rectangle(cell_box(number), blend(dark_cell_color, hole_color, amount * 0.8))

        example = events[examples[frame_number]] if state["holes"] is None and examples[frame_number] > 0 else None
        if example is not None:
            child_x, child_y = cell_center(example[0])
            parent_x, parent_y = cell_center(example[2])
            drawer.line((parent_x, parent_y, child_x, child_y), flash_color, 2 * supersample)
            parent_box = cell_box(example[2])
            drawer.rectangle((parent_box[0] - 3 * supersample, parent_box[1] - 3 * supersample, parent_box[2] + 3 * supersample, parent_box[3] + 3 * supersample), None, flash_color, 2 * supersample)
            child_box = cell_box(example[0])
            drawer.rectangle((child_box[0] - 4 * supersample, child_box[1] - 4 * supersample, child_box[2] + 4 * supersample, child_box[3] + 4 * supersample), None, active_color, 3 * supersample)

        frame, frame_drawer = helpers["new_frame"](frame_width * supersample, frame_height * supersample, background_color)
        frame.paste(canvas, (view_left * supersample, view_top * supersample))

        frame_drawer.text(scaled(panel_left, 92), "Day 5: Rhythmic Factory", text_color, font=title_font, anchor="ls")
        if state["part"] == 1:
            subtitle = "Part 1: every number in at most three presses"
        else:
            subtitle = "Part 2: any number of presses, up to four digits"
        frame_drawer.text(scaled(panel_left, 132), subtitle, dim_color, font=subtitle_font, anchor="ls")

        display_color = blend(wave_colors[example[3]], text_color, 0.35) if example is not None else text_color
        draw_display(frame_drawer, example, display_color)
        draw_buttons(frame_drawer, example[1] if example is not None else None)
        caption_y = display_top + display_height + 36
        if example is not None:
            caption = f"{example[2]}  then  [{button_label(example[1])}]  makes  {example[0]}"
            frame_drawer.text(scaled(panel_left, caption_y), caption, text_color, font=label_font, anchor="ls")
            frame_drawer.text(scaled(panel_left, caption_y + 26), f"Reached in {example[3]} press{'es' if example[3] > 1 else ''}", dim_color, font=subtitle_font, anchor="ls")
        elif state["holes"] is not None:
            frame_drawer.text(scaled(panel_left, caption_y), f"{len(holes):,} numbers can never be made", hole_color, font=label_font, anchor="ls")
            frame_drawer.text(scaled(panel_left, caption_y + 26), f"{len(reached):,} of {grid_count * grid_count:,} can", dim_color, font=subtitle_font, anchor="ls")

        draw_bars(frame_drawer, counts, state["wave"])

        baseline = (frame_height - view_top) * supersample
        reached_x = panel_left * supersample
        sum_x = reached_x + counter_font.getlength("~" * reached_digits) + counter_gap * supersample
        label_y = baseline - counter_size - 20 * supersample
        frame_drawer.text((reached_x, label_y), "Reached", text_color, font=label_font, anchor="ls")
        frame_drawer.text((sum_x, label_y), "Part 1 sum" if state["part"] == 1 else "Part 2 sum", text_color, font=label_font, anchor="ls")
        draw_counter(frame_drawer, reached_x, baseline, counted, reached_digits, text_color, counter_font)
        finished = (state["part"] == 1 and total == prelude_answer) or (state["part"] == 2 and total == answer)
        draw_counter(frame_drawer, sum_x, baseline, total, sum_digits, done_color if finished else text_color, counter_font)

        helpers["save_frame"](frame.reduce(supersample), frame_drawer)

def test(log):
    values = log.decode_values("""
[9] [*9] [/2] [1->9] [oct] [bksp]

    """)

    log.test(calc(log, values, 1), '4268')
    log.test(calc(log, values, 2), '35332647')

def run(log, values):
    log("Part 1")
    log(calc(log, values, 1))
    log("Part 2")
    log(calc(log, values, 2))

if __name__ == "__main__":
    import sys, os
    def find_input_file():
        for fn in sys.argv[1:] + ["input.txt", f"day_{DAY_NUM:0d}_input.txt", f"day_{DAY_NUM:02d}_input.txt"]:
            for dn in ["", "Puzzles", "../Puzzles", "../../private/inputs/2024/Puzzles"]:
                cur = os.path.join(*(dn.split("/") + [fn]))
                if os.path.isfile(cur): return cur
    fn = find_input_file()
    if fn is None: print("Unable to find input file!\nSpecify filename on command line"); exit(1)
    print(f"Using '{fn}' as input file:")
    with open(fn) as f: values = [x.strip("\r\n") for x in f.readlines()]
    print(f"Running day {DAY_DESC}:")
    run(print, values)
