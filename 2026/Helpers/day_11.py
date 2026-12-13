#!/usr/bin/env python3

DAY_NUM = 11
DAY_DESC = 'Day 11: Sprawling Warehouse'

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

def calc(log, values, mode, draw=None):
    import re
    acc = 2026

    from collections import Counter

    big = 10 ** 30
    ranges = Counter({(-big, big): 1})
    steps = []

    for row in values:
        next_ranges = Counter()
        acc_before = acc
        match = re.match("acc = ([ac0-9-]+) ([+-]) (([ac0-9-]+))( if acc ([<>]) ([ac0-9-]+))?", row)
        if match is None:
            raise Exception(row)

        use_row = True
        if match.group(5) is not None:
            if match.group(6) == "<":
                if acc >= int(match.group(7)):
                    use_row = False
            elif match.group(6) == ">":
                if acc <= int(match.group(7)):
                    use_row = False
            else:
                # print(match.group(6))
                raise Exception(row)

        if use_row:
            val1 = match.group(1)
            op = match.group(2)
            val2 = match.group(3)

            val1 = acc if val1 == "acc" else int(val1)
            val2 = acc if val2 == "acc" else int(val2)

            if op == "-": op = lambda x, y: x - y
            elif op == "+": op = lambda x, y: x + y
            else:
                raise Exception(row)

            acc = op(val1, val2)

        moves = []
        amount = int(match.group(3)) if match.group(1) == "acc" else int(match.group(1))
        for (low, high), count in ranges.items():
            if match.group(5) is None:
                hit, miss = (low, high), None
            else:
                threshold = int(match.group(7))
                if match.group(6) == "<":
                    hit, miss = (low, min(high, threshold - 1)), (max(low, threshold), high)
                elif match.group(6) == ">":
                    hit, miss = (max(low, threshold + 1), high), (low, min(high, threshold))

            if miss and miss[0] <= miss[1]:
                next_ranges[miss] += count
                moves.append(((low, high), miss, count, miss, False))
            if hit[0] <= hit[1]:
                source = hit
                if match.group(1) == "acc":
                    hit = (hit[0] + amount, hit[1] + amount)
                else:
                    hit = (amount - hit[1], amount - hit[0])
                next_ranges[hit] += count
                moves.append(((low, high), source, count, hit, True))

        ranges = next_ranges
        if draw is not None:
            steps.append({
                "row": row,
                "mirror": match.group(1) != "acc",
                "amount": amount,
                "condition": None if match.group(5) is None else (match.group(6), int(match.group(7))),
                "acc": (acc_before, acc, use_row),
                "moves": moves,
                "ranges": dict(ranges),
            })

    located = sum(count for (low, high), count in ranges.items() if low <= 2026 <= high)
    if draw is not None:
        draw_warehouse(steps, acc, located, draw)
    return acc if mode == 1 else located

def draw_warehouse(steps, final_acc, answer, draw):
    from PIL import Image, ImageDraw, ImageFont
    import math
    import os

    helpers = draw.get_helpers()

    frame_width, frame_height, supersample = 1920, 1080, 2
    view_left, view_top, view_size = 40, 40, 1000
    panel_left, row_height, visible_rows = 1100, 62, 7
    plot_left, plot_right, axis_y, stack_top = 40, 960, 870, 150
    start_hold_frames, end_hold_frames = 60, 150
    prelude_frames_per_line, prelude_hold_frames = 1.2, 45
    full_view_frames, zoom_in_frames = 45, 45
    shift_frames, mirror_frames, cut_frames = 5, 8, 2
    finale_pause_frames, highlight_frames, tower_stagger, tower_move_frames, big_move_frames = 20, 30, 4, 20, 60
    piece_gap, min_piece_width, max_pitch, level_gap = 4, 3, 18, 2
    tower_width, trail_lines, trail_samples, dot_radius = 70, 4, 48, 9
    full_span, camera_lookback, camera_lookahead, camera_margin, camera_smoothing = 30.6, 2, 6, 0.12, 0.3
    target = 2026

    background_color = (0, 0, 0)
    axis_color = (120, 120, 120)
    tick_color = (90, 90, 90)
    active_color = (255, 110, 60)
    trail_color = (255, 255, 255)
    mirror_color = (192, 192, 255)
    cut_color = (255, 255, 255)
    done_color = (90, 230, 110)
    text_color = (255, 255, 255)
    dim_color = (100, 100, 100)
    ghost_color = (28, 28, 28)
    plasma_colors = [
        (13, 8, 135), (75, 3, 161), (125, 3, 168), (168, 34, 150), (203, 70, 121),
        (229, 107, 93), (248, 148, 65), (253, 195, 40), (240, 249, 33),
    ]

    def blend(start_color, end_color, amount):
        return tuple(round(start + (end - start) * amount) for start, end in zip(start_color, end_color))

    def fade(value, start, end):
        return max(0, min(1, (value - start) / (end - start)))

    def lerp(start, end, amount):
        return start + (end - start) * amount

    def to_log(value):
        return math.copysign(math.log10(1 + abs(value)), value)

    def grouped(value):
        return f"{value:,}"

    def half_text(doubled):
        whole, remainder = divmod(abs(doubled), 2)
        return ("-" if doubled < 0 else "") + grouped(whole) + (".5" if remainder else "")

    max_layers = max(max(step["ranges"].values()) for step in steps)
    top_exponent = math.log10(max_layers)

    def layer_color(count):
        position = (0.12 + 0.88 * math.log10(count) / top_exponent) * (len(plasma_colors) - 1)
        index = min(len(plasma_colors) - 2, int(position))
        return blend(plasma_colors[index], plasma_colors[index + 1], position - index)

    def key_points(step):
        points = []
        if step["condition"] is not None:
            points.append(step["condition"][1])
        if step["mirror"]:
            points.append(step["amount"] / 2)
        return [to_log(point) for point in points]

    def fit_camera(points, margin_floor):
        low, high = min(points), max(points)
        margin = max(camera_margin * (high - low), margin_floor)
        return (low - margin, high + margin)

    def smooth(values):
        result = [values[0]]
        for value in values[1:]:
            result.append(result[-1] + (value - result[-1]) * camera_smoothing)
        return result

    anchors = [0, to_log(target)]
    camera_targets = [
        fit_camera(anchors + [point for step in steps[max(0, index - camera_lookback):index + camera_lookahead] for point in key_points(step)], 0.6)
        for index in range(len(steps) + 1)
    ]
    lows = smooth(smooth([low for low, high in camera_targets])[::-1])[::-1]
    highs = smooth(smooth([high for low, high in camera_targets])[::-1])[::-1]
    lows = [min(low, target_low) for low, (target_low, target_high) in zip(lows, camera_targets)]
    highs = [max(high, target_high) for high, (target_low, target_high) in zip(highs, camera_targets)]
    cameras = list(zip(lows, highs))
    full_camera = (-full_span, full_span)
    acc_path = [target] + [step["acc"][1] for step in steps]
    prelude_camera = fit_camera([to_log(value) for value in acc_path] + anchors, 0.6)

    def mix_camera(start, end, amount):
        return (lerp(start[0], end[0], amount), lerp(start[1], end[1], amount))

    def screen_x(value_log, camera):
        low, high = camera
        return plot_left + (value_log - low) / (high - low) * (plot_right - plot_left)

    def piece_span(piece, camera):
        left, right = screen_x(to_log(piece[0]), camera), screen_x(to_log(piece[1]), camera)
        if right - left < min_piece_width:
            middle = (left + right) / 2
            left, right = middle - min_piece_width / 2, middle + min_piece_width / 2
        return max(left, -60), min(right, view_size + 60)

    def stack_pieces(pieces, preferred, camera):
        levels, occupied = {}, []
        spans = {piece: piece_span(piece, camera) for piece in pieces}
        for piece in sorted(pieces, key=lambda piece: (preferred.get(piece, 0), spans[piece][0], piece)):
            left, right = spans[piece]
            level = 0
            while level < len(occupied) and any(left < other_right + piece_gap and other_left < right + piece_gap for other_left, other_right in occupied[level]):
                level += 1
            if level == len(occupied):
                occupied.append([])
            occupied[level].append((left, right))
            levels[piece] = level
        return levels

    big_piece = (-10 ** 30, 10 ** 30)
    layouts = [{big_piece: 0}]
    for index, step in enumerate(steps):
        preferred = {}
        for parent, source, count, dest, moved in step["moves"]:
            preferred[dest] = min(preferred.get(dest, math.inf), layouts[-1][parent])
        layouts.append(stack_pieces(step["ranges"], preferred, cameras[index + 1]))
    deepest = max(max(layout.values()) + 1 for layout in layouts)
    pitches = [min(max_pitch, (axis_y - stack_top) / (max(layout.values()) + 1)) for layout in layouts]

    def level_y(level, pitch):
        return axis_y - (level + 1) * pitch

    def strip_height(pitch):
        return pitch - min(level_gap, pitch * 0.25)

    final_ranges = steps[-1]["ranges"]
    tower_pieces = sorted((piece for piece in final_ranges if piece[0] <= target <= piece[1]), key=lambda piece: (final_ranges[piece], piece))
    if sum(final_ranges[piece] for piece in tower_pieces) != answer:
        raise Exception("The tower doesn't match the answer!")
    tower_weights = [1 + math.log10(final_ranges[piece]) for piece in tower_pieces]
    tower_unit = (axis_y - stack_top) * 0.8 / sum(tower_weights)

    canvas_size = view_size * supersample
    title_font = helpers["get_font"](46 * supersample / 1.5)
    subtitle_font = helpers["get_font"](26 * supersample / 1.5)
    label_font = helpers["get_font"](row_height * 0.45 * supersample / 1.5)
    row_font = helpers["get_font"](row_height * 0.3 * supersample / 1.5)
    swatch_font = helpers["get_font"](row_height * 0.5 * supersample / 1.5)
    caption_font = helpers["get_font"](22 * supersample / 1.5)
    tick_font = helpers["get_font"](18 * supersample / 1.5)
    marker_font = helpers["get_font"](20 * supersample / 1.5)

    segment_font_name = os.path.join("Helpers", "Font-DSEG14Classic-Bold.ttf")
    big_digits = len(str(answer))
    small_digits = 3
    test_font = ImageFont.truetype(segment_font_name, 100)
    big_size = int(100 * (frame_width - panel_left - view_left) * supersample / test_font.getlength("~" * big_digits))
    small_size = int(100 * (frame_width - panel_left - view_left) * 0.36 * supersample / test_font.getlength("~" * small_digits))
    big_font = ImageFont.truetype(segment_font_name, big_size)
    small_font = ImageFont.truetype(segment_font_name, small_size)

    instruction_hues = {False: 0.5, True: 0.72}
    import colorsys
    instruction_colors = {mirror: tuple(round(value * 255) for value in colorsys.hsv_to_rgb(hue, 0.55, 0.7)) for mirror, hue in instruction_hues.items()}

    legend_width, legend_height = frame_width - panel_left - view_left, 22
    legend_bar = Image.new("RGB", (legend_width * supersample, legend_height * supersample))
    legend_drawer = ImageDraw.Draw(legend_bar)
    for column in range(legend_width * supersample):
        legend_drawer.line((column, 0, column, legend_height * supersample), layer_color(10 ** (top_exponent * column / (legend_width * supersample - 1))))

    def instruction_parts(step):
        action, condition = step["row"], "always"
        if " if " in step["row"]:
            action, condition = step["row"].split(" if ")
            condition = "if " + condition
        return action, condition

    def caption_text(step):
        if step["condition"] is None:
            who = "Everything"
        else:
            operator, threshold = step["condition"]
            who = f"Everything {'below' if operator == '<' else 'above'} {grouped(threshold)}"
        if step["mirror"]:
            return f"{who} flips over {half_text(step['amount'])}"
        return f"{who} slides by {'+' if step['amount'] >= 0 else ''}{grouped(step['amount'])}"

    def dashed_line(drawer, pixel_x, top, bottom, color, width):
        dash = 12 * supersample
        position = top
        while position < bottom:
            drawer.line((pixel_x, position, pixel_x, min(bottom, position + dash * 0.6)), color, width)
            position += dash

    def draw_axis(drawer, camera, strength):
        low, high = camera
        span = high - low
        tick_step = next(size for size in (1, 2, 5, 10) if span / size <= 9)
        drawer.line((plot_left * supersample - 20 * supersample, axis_y * supersample, plot_right * supersample + 20 * supersample, axis_y * supersample), blend(background_color, axis_color, strength), supersample * 2)
        first = math.ceil(low / tick_step) * tick_step
        exponent = first
        while exponent <= high:
            pixel_x = screen_x(exponent, camera) * supersample
            if exponent == 0:
                label = "0"
            else:
                label = ("-" if exponent < 0 else "") + f"10^{abs(exponent)}"
            drawer.line((pixel_x, axis_y * supersample, pixel_x, (axis_y + 10) * supersample), blend(background_color, axis_color, strength), supersample * 2)
            drawer.text((pixel_x, (axis_y + 16) * supersample), label, blend(background_color, tick_color, strength), font=tick_font, anchor="ma")
            exponent += tick_step
        target_x = screen_x(to_log(target), camera) * supersample
        drawer.line((target_x, stack_top * supersample, target_x, (axis_y + 40) * supersample), blend(background_color, blend(done_color, background_color, 0.65), strength), supersample)
        drawer.text((target_x, (axis_y + 44) * supersample), str(target), blend(background_color, done_color, strength), font=marker_font, anchor="ma")

    def draw_strip(drawer, left, right, top, height, color, outline):
        box = (left * supersample, top * supersample, max(left + 1, right) * supersample, (top + height) * supersample)
        drawer.rectangle(box, color, outline, supersample if outline != background_color else max(1, supersample // 2))

    def draw_counter(drawer, pixel_x, baseline, label, text, digits, font, size, color):
        drawer.text((pixel_x, baseline - size - 16 * supersample), label, text_color, font=label_font, anchor="ls")
        drawer.text((pixel_x, baseline), "~" * digits, ghost_color, font=font, anchor="ls")
        drawer.text((pixel_x, baseline), text.rjust(digits, "!"), color, font=font, anchor="ls")

    def draw_panel(drawer, part, scroll, current, prelude):
        left = panel_left * supersample
        drawer.text((left, view_top * supersample), "Day 11: Sprawling Warehouse", text_color, font=title_font, anchor="la")
        subtitle = "Part 1: following item 2026 through the program" if part == 1 else "Part 2: folding the whole number line"
        drawer.text((left, (view_top + 62) * supersample), subtitle, dim_color, font=subtitle_font, anchor="la")
        list_top = view_top + 135
        middle_row = visible_rows // 2
        for index in range(math.floor(scroll) - middle_row - 1, math.ceil(scroll) + middle_row + 2):
            if not 0 <= index < len(steps):
                continue
            offset = index - scroll
            if abs(offset) > middle_row + 0.5:
                continue
            visibility = 1 - fade(abs(offset), middle_row - 0.5, middle_row + 0.5)
            row_top = (list_top + (offset + middle_row) * row_height) * supersample
            step = steps[index]
            is_current = index == current
            color = blend(background_color, text_color if is_current else dim_color, visibility)
            swatch = int(row_height * 0.8) * supersample
            row_left = (panel_left + 30) * supersample
            if is_current:
                middle = row_top + swatch / 2
                drawer.polygon([(left, middle - 8 * supersample), (left, middle + 8 * supersample), (left + 14 * supersample, middle)], color)
            swatch_color = instruction_colors[step["mirror"]]
            if not is_current:
                swatch_color = blend(swatch_color, background_color, 0.6)
            drawer.rectangle((row_left, row_top, row_left + swatch, row_top + swatch), blend(background_color, swatch_color, visibility))
            drawer.text((row_left + swatch / 2, row_top + swatch / 2), "-" if step["mirror"] else "+", background_color, font=swatch_font, anchor="mm")
            action, condition = instruction_parts(step)
            drawer.text((row_left + swatch + 20 * supersample, row_top), f"{index + 1:3d}  {action}", color, font=label_font, anchor="la")

        legend_top = list_top + visible_rows * row_height + 30
        drawer.text((left, legend_top * supersample), "Pieces, colored by how many numbers are stacked in them", text_color, font=row_font, anchor="la")
        return legend_top + 32

    def save_scene(scene):
        frame, frame_drawer = helpers["new_frame"](frame_width * supersample, frame_height * supersample, background_color)
        canvas = Image.new("RGB", (canvas_size, canvas_size), background_color)
        drawer = ImageDraw.Draw(canvas)
        camera = scene["camera"]
        draw_axis(drawer, camera, 1)

        for strip in scene["strips"]:
            draw_strip(drawer, *strip)

        for kind, value_log, strength in scene["markers"]:
            pixel_x = screen_x(value_log, camera) * supersample
            color = blend(background_color, mirror_color if kind == "mirror" else cut_color, strength)
            label_top = stack_top - (70 if kind == "mirror" else 40)
            dashed_line(drawer, pixel_x, label_top * supersample, axis_y * supersample, color, supersample * 2)
            label_width = marker_font.getlength(kind)
            label_x = min(max(pixel_x, label_width / 2 + 10 * supersample), canvas_size - label_width / 2 - 10 * supersample)
            drawer.text((label_x, (label_top - 6) * supersample), kind, color, font=marker_font, anchor="md")

        for arc_box, strength in scene["arcs"]:
            drawer.arc([value * supersample for value in arc_box], 200, 340, blend(background_color, mirror_color, strength * 0.7), supersample * 2)

        if scene["trail"]:
            points = scene["trail"]
            for index in range(1, len(points)):
                amount = index / len(points)
                drawer.line((points[index - 1][0] * supersample, points[index - 1][1] * supersample, points[index][0] * supersample, points[index][1] * supersample), blend(background_color, trail_color, amount), supersample * 3)
        if scene["dot"] is not None:
            dot_x, dot_y, dot_color = scene["dot"]
            radius = dot_radius * supersample
            drawer.ellipse((dot_x * supersample - radius, dot_y * supersample - radius, dot_x * supersample + radius, dot_y * supersample + radius), dot_color, background_color, supersample)

        for text_x, text_y, text, color in scene["labels"]:
            drawer.text((text_x * supersample, text_y * supersample), text, color, font=marker_font, anchor="rm")

        if scene["caption"]:
            text, strength = scene["caption"]
            drawer.text((plot_left * supersample, 20 * supersample), text, blend(background_color, text_color, strength), font=caption_font, anchor="la")

        frame.paste(canvas, (view_left * supersample, view_top * supersample))
        legend_top = draw_panel(frame_drawer, scene["part"], scene["scroll"], scene["current"], scene["part"] == 1)
        frame.paste(legend_bar, (panel_left * supersample, legend_top * supersample))
        legend_labels = [(0, "1"), (5, "10^5"), (10, "10^10"), (math.floor(top_exponent), f"10^{math.floor(top_exponent)}")]
        for exponent, text in legend_labels:
            pixel_x = (panel_left + legend_width * exponent / top_exponent) * supersample
            anchor = "la" if exponent == 0 else "ra" if exponent == legend_labels[-1][0] else "ma"
            frame_drawer.text((pixel_x, (legend_top + legend_height + 6) * supersample), text, dim_color, font=row_font, anchor=anchor)

        baseline = (frame_height - view_top) * supersample
        small_baseline = baseline - big_size - 90 * supersample
        pieces_text, line_text = scene["pieces"], scene["line"]
        draw_counter(frame_drawer, panel_left * supersample, small_baseline, "Pieces", pieces_text, small_digits, small_font, small_size, text_color)
        draw_counter(frame_drawer, (panel_left + (frame_width - panel_left - view_left) * 0.5) * supersample, small_baseline, "Line", line_text, small_digits, small_font, small_size, text_color)
        big_label, big_text, big_color = scene["big"]
        draw_counter(frame_drawer, panel_left * supersample, baseline, big_label, big_text, big_digits, big_font, big_size, big_color)

        helpers["save_frame"](frame.reduce(supersample), frame_drawer)

    plan = []

    def base_scene(**changes):
        scene = {
            "camera": full_camera, "strips": [], "markers": [], "arcs": [], "trail": [], "dot": None, "labels": [],
            "caption": None, "part": 2, "scroll": 0, "current": -1, "pieces": "1", "line": "0",
            "big": ("Thickest piece, in numbers", "1", text_color),
        }
        scene.update(changes)
        return scene

    def layout_strips(layout, ranges, camera, strength):
        strips = []
        for piece, level in layout.items():
            left, right = piece_span(piece, camera)
            strips.append((left, right, level_y(level, pitches[0]), strip_height(pitches[0]), blend(background_color, layer_color(ranges[piece]), strength), background_color))
        return strips

    initial_ranges = {big_piece: 1}

    def prelude_scene(position):
        line_index = min(len(steps), int(position))
        within = position - line_index
        trail = []
        for sample in range(trail_samples + 1):
            sample_position = max(0, position - trail_lines * (trail_samples - sample) / trail_samples)
            sample_index = min(len(steps), int(sample_position))
            sample_within = sample_position - sample_index
            start_log = to_log(acc_path[sample_index])
            end_log = to_log(acc_path[min(len(steps), sample_index + 1)])
            lift = 0
            if sample_index < len(steps) and steps[sample_index]["mirror"] and steps[sample_index]["acc"][2]:
                lift = math.sin(math.pi * sample_within) * min(300, 40 + abs(end_log - start_log) * 20)
            point = (screen_x(lerp(start_log, end_log, sample_within), prelude_camera), axis_y - pitches[0] / 2 - lift)
            trail.append(point)
        finished = line_index >= len(steps)
        dot = trail[-1] + (done_color if finished else active_color,)
        acc_value = acc_path[line_index]
        current = min(len(steps) - 1, line_index)
        return base_scene(
            camera=prelude_camera, part=1, strips=layout_strips(layouts[0], initial_ranges, prelude_camera, 0.35),
            trail=trail, dot=dot, scroll=min(len(steps) - 1, line_index + within), current=current,
            line=str(min(len(steps), line_index + 1)), pieces="1",
            caption=("", 1),
            big=("Accumulator", str(acc_value), done_color if finished and acc_value == final_acc else text_color),
        )

    for frame_number in range(start_hold_frames):
        plan.append(prelude_scene(0))
    prelude_frames = int(len(steps) * prelude_frames_per_line)
    for frame_number in range(1, prelude_frames + 1):
        plan.append(prelude_scene(frame_number / prelude_frames_per_line))
    for frame_number in range(prelude_hold_frames):
        plan.append(prelude_scene(len(steps)))

    def part_two_scene(camera, strength, caption, **changes):
        return base_scene(
            camera=camera, strips=layout_strips(layouts[0], initial_ranges, camera, strength),
            caption=caption, **changes,
        )

    for frame_number in range(1, full_view_frames + 1):
        amount = draw.ease(frame_number / full_view_frames)
        plan.append(part_two_scene(mix_camera(prelude_camera, full_camera, amount), lerp(0.35, 1, amount), ("Part 2: the whole number line, -10^30 to 10^30", amount)))
    for frame_number in range(1, zoom_in_frames + 1):
        amount = draw.ease(frame_number / zoom_in_frames)
        plan.append(part_two_scene(mix_camera(full_camera, cameras[0], amount), 1, ("Part 2: the whole number line, -10^30 to 10^30", 1)))

    def line_scenes(index):
        step = steps[index]
        previous_layout, next_layout = layouts[index], layouts[index + 1]
        previous_ranges = steps[index - 1]["ranges"] if index > 0 else initial_ranges
        next_ranges = step["ranges"]
        conditional = step["condition"] is not None
        total_frames = (mirror_frames if step["mirror"] else shift_frames) + (cut_frames if conditional else 0)
        cut_share = cut_frames / total_frames if conditional else 0
        mirror_log = to_log(step["amount"] / 2) if step["mirror"] else None
        threshold_log = to_log(step["condition"][1]) if conditional else None
        for frame_number in range(1, total_frames + 1):
            time = frame_number / total_frames
            camera = mix_camera(cameras[index], cameras[index + 1], draw.ease(time))
            progress = draw.ease(fade(time, cut_share, 1))
            highlight = fade(time, 0, max(cut_share, 0.2)) * (1 - fade(time, 0.85, 1))
            still, moving, arcs = [], [], []
            height = strip_height(lerp(pitches[index], pitches[index + 1], progress))
            for parent, source, count, dest, moved in step["moves"]:
                source_left, source_right = piece_span(source, camera)
                dest_left, dest_right = piece_span(dest, camera)
                start_y, end_y = level_y(previous_layout[parent], pitches[index]), level_y(next_layout[dest], pitches[index + 1])
                lift = 0
                if moved and step["mirror"]:
                    first, second = lerp(source_left, dest_right, progress), lerp(source_right, dest_left, progress)
                    left, right = min(first, second), max(first, second)
                    distance = abs((source_left + source_right) - (dest_left + dest_right)) / 2
                    lift = math.sin(math.pi * progress) * min(axis_y - stack_top - 80, 30 + distance * 0.45)
                else:
                    left, right = lerp(source_left, dest_left, progress), lerp(source_right, dest_right, progress)
                    if moved:
                        lift = math.sin(math.pi * progress) * min(30, abs(dest_left - source_left) * 0.3)
                top = lerp(start_y, end_y, progress) - lift
                if conditional and moved:
                    cut_x = screen_x(threshold_log, camera)
                    if abs(source_left - cut_x) < 1 and progress < 1:
                        left += 2 * (1 - progress)
                    if abs(source_right - cut_x) < 1 and progress < 1:
                        right -= 2 * (1 - progress)
                color = blend(layer_color(count), layer_color(next_ranges[dest]), fade(time, 0.8, 1))
                if moved:
                    moving.append((left, right, top, height, color, blend(background_color, active_color, highlight)))
                else:
                    still.append((left, right, top, height, color, background_color))
            markers = []
            strength = 1 - fade(time, 0.85, 1) * 0.5
            if conditional:
                markers.append(("acc " + step["condition"][0] + " " + grouped(step["condition"][1]), threshold_log, strength))
            if step["mirror"]:
                markers.append(("mirror", mirror_log, strength))
            pieces = len(previous_ranges) if time < 0.85 else len(next_ranges)
            thickest = max(previous_ranges.values()) if time < 0.85 else max(next_ranges.values())
            plan.append(base_scene(
                camera=camera, strips=still + moving, markers=markers, arcs=arcs,
                caption=(caption_text(step), 1), scroll=lerp(index - 1, index, draw.ease(min(1, time * 2))) if index > 0 else 0,
                current=index, pieces=str(pieces), line=str(index + 1),
                big=("Thickest piece, in numbers", str(thickest), text_color),
            ))

    for index in range(len(steps)):
        line_scenes(index)

    last_layout, last_camera = layouts[-1], cameras[-1]
    last_count = len(steps)

    def finale_scene(dim_amount, tower_progress, caption):
        strips = []
        tower_bottom = axis_y
        tower_x = screen_x(to_log(target), last_camera)
        located = 0
        labels = []
        for piece, level in last_layout.items():
            if piece not in tower_pieces:
                left, right = piece_span(piece, last_camera)
                strips.append((left, right, level_y(level, pitches[-1]), strip_height(pitches[-1]), blend(layer_color(final_ranges[piece]), background_color, dim_amount * 0.8), background_color))
        for piece, weight, progress in zip(tower_pieces, tower_weights, tower_progress):
            left, right = piece_span(piece, last_camera)
            top = level_y(last_layout[piece], pitches[-1])
            height = tower_unit * weight
            amount = draw.ease(progress)
            final_top = tower_bottom - height
            current_left = lerp(left, tower_x - tower_width / 2, amount)
            current_right = lerp(right, tower_x + tower_width / 2, amount)
            current_top = lerp(top, final_top, amount)
            current_height = lerp(strip_height(pitches[-1]), height - level_gap, amount)
            strips.append((current_left, current_right, current_top, current_height, layer_color(final_ranges[piece]), blend(background_color, active_color, dim_amount * (1 - amount))))
            located += final_ranges[piece] * amount
            tower_bottom -= height
            if progress >= 1 and piece == tower_pieces[-1]:
                labels.append((tower_x - tower_width / 2 - 14, final_top + height / 2, f"{grouped(final_ranges[piece])} land exactly on 2026", done_color))
        if all(progress >= 1 for progress in tower_progress[:-1]):
            rest = tower_pieces[:-1]
            labels.append((tower_x - tower_width / 2 - 14, (axis_y + axis_y - tower_unit * sum(tower_weights[:-1])) / 2, f"{len(rest)} more pieces hold {grouped(sum(final_ranges[piece] for piece in rest))}", text_color))
        located = round(located)
        return base_scene(
            camera=last_camera, strips=strips, labels=labels, caption=(caption, 1), scroll=last_count - 1, current=last_count - 1,
            pieces=str(len(final_ranges)), line=str(last_count),
            big=("Locations giving 2026", str(located), done_color if located == answer else text_color),
        )

    idle = [0] * len(tower_pieces)
    for frame_number in range(finale_pause_frames):
        plan.append(finale_scene(0, idle, "Every piece that holds 2026 ..."))
    for frame_number in range(1, highlight_frames + 1):
        plan.append(finale_scene(frame_number / highlight_frames, idle, "Every piece that holds 2026 ..."))
    starts, durations = [], []
    for order, piece in enumerate(tower_pieces):
        starts.append(order * tower_stagger)
        durations.append(big_move_frames if order == len(tower_pieces) - 1 else tower_move_frames)
    tower_frames = starts[-1] + durations[-1]
    for frame_number in range(1, tower_frames + 1):
        progress = [fade(frame_number, start, start + duration) for start, duration in zip(starts, durations)]
        plan.append(finale_scene(1, progress, "... piles up into a tower at 2026"))
    for frame_number in range(end_hold_frames):
        plan.append(finale_scene(1, [1] * len(tower_pieces), "... piles up into a tower at 2026"))

    for frame_number, scene in enumerate(plan):
        if frame_number % 100 == 0:
            print(f"Working on frame {frame_number} of {len(plan)}...")
        save_scene(scene)

def test(log):
    values = log.decode_values("""
acc = acc + 48 if acc < 460
acc = 1538 - acc
acc = 2109 - acc if acc > 1055
acc = acc + 513
acc = acc + -8 if acc > 1554
acc = 3937 - acc
acc = 4773 - acc if acc > 2385
acc = acc + 1 if acc > 2380
acc = 4765 - acc if acc < 2382
acc = acc + -1 if acc < 2384
acc = 4769 - acc if acc < 2385
acc = acc + -359

    """)

    log.test(calc(log, values, 1), '3545')
    log.test(calc(log, values, 2), '40')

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
