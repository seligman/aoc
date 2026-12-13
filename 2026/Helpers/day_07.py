#!/usr/bin/env python3

DAY_NUM = 7
DAY_DESC = 'Day 7: Lava Flows'

class HashableDict(dict):
    def __init__(self, value):
        self.values = tuple(value.items()) + tuple(value.values())
    def __hash__(self):
        return self.values.__hash__()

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
    from collections import defaultdict
    from math import gcd

    target = "SHOVEL" if mode == 1 else "X"
    equations = {}
    equation_sources = {}
    name_to_equations = defaultdict(set)
    directions = []

    _last_id = 0
    def add(equation, x_pos=0, y_pos=0, sources=frozenset()):
        nonlocal _last_id
        _last_id += 1
        equation = {key: value for key, value in equation.items() if value}
        equation.setdefault("x", int(x_pos))
        equation.setdefault("y", int(y_pos))

        equations[_last_id] = equation
        equation_sources[_last_id] = sources
        for key in equation:
            name_to_equations[key].add(_last_id)

    def remove(rule_id):
        equation = equations.pop(rule_id)
        for key in equation:
            name_to_equations[key].remove(rule_id)
        return equation, equation_sources.pop(rule_id)

    def show(log, equation):
        keys = sorted(equation)
        temp = []
        for key in keys:
            if key not in {"x", "y"}:
                temp.append(f"{equation[key]} * {key}")
        temp = " + ".join(temp) + f" = ({equation['x']}, {equation['y']})"
        log(temp)

    def location(equation, name):
        return equation["x"] // equation[name], equation["y"] // equation[name]

    def eliminate(name, pivot_id):
        other, other_sources = remove(pivot_id)
        # Eliminate the variable from all equations referencing it
        for equation_id in list(name_to_equations[name]):
            equation, sources = remove(equation_id)
            other_scale, equation_scale = other[name], equation[name]
            # Manage the size of the multipliers
            divisor = gcd(other_scale, equation_scale)
            other_scale, equation_scale = other_scale // divisor, equation_scale // divisor
            equation = {key: other_scale * equation.get(key, 0) - equation_scale * other.get(key, 0) for key in equation.keys() | other.keys()}
            # show(log, equation)
            add(equation, sources=sources | other_sources)
        return other

    def single_spots():
        found = {}
        for equation_id, equation in equations.items():
            if len(equation) == 3:
                found.setdefault(next(key for key in equation if key not in {"x", "y"}), equation_id)
        return found

    # Create all of the equations
    for line in values:
        if match := re.search(r"^([A-Z]+) is at ([+-]?\d+),([+-]?\d+)$", line):
            name, x_pos, y_pos = match.groups()
            terms = [(name, 1)]
            directions.append(("at", name, ()))
        elif match := re.search(r"^([A-Z]+) is ([+-]\d+),([+-]\d+) from ([A-Z]+)$", line):
            name, x_pos, y_pos, other = match.groups()
            terms = [(name, 1), (other, -1)]
            directions.append(("from", name, (other,)))
        elif match := re.search(r"^([A-Z]+) is between ([A-Z]+) and ([A-Z]+)$", line):
            name, first, second = match.groups()
            x_pos, y_pos = 0, 0
            terms = [(name, 2), (first, -1), (second, -1)]
            directions.append(("between", name, (first, second)))
        else:
            raise Exception(f"Line issue: {line}")

        equation = defaultdict(int)
        for name, value in terms:
            equation[name] += value
        add(equation, x_pos, y_pos, frozenset([len(directions) - 1]))

    known = {}
    rounds = []
    while target not in known:
        found = single_spots()
        if not found:
            break
        rounds.append({name: (location(equations[equation_id], name), equation_sources[equation_id]) for name, equation_id in found.items()})
        for name, equation_id in found.items():
            known[name] = rounds[-1][name][0]
            if name != target:
                eliminate(name, equation_id)

    # Keep solving till target is just one equation
    pivots = []
    answer = None
    while len(name_to_equations[target]) > 0:
        # Find the simplest equation containing the target
        equation_id = min(name_to_equations[target], key=lambda candidate: (len(equations[candidate]), candidate))

        # If the target equation only contains a value, we're done
        equation = equations[equation_id]
        if len(equation) == 3:
            answer = location(equation, target)
            break

        # Pick a variable to eliminate, trying simpler ones first
        name = min((key for key in equation if key != target), key=lambda key: (len(name_to_equations[key]), key))

        # Find the smallest equation to eliminate it with
        pivot_id = min(name_to_equations[name], key=lambda candidate: (candidate == equation_id, target in equations[candidate], len(equations[candidate]), candidate))
        front = [key for key in equation if key not in {"x", "y"}]
        pivots.append((name, eliminate(name, pivot_id), front))

    if answer is None:
        raise Exception(f"Unable to solve {target}!")

    if draw is not None:
        draw_lava(directions, rounds, pivots, target, answer, draw)

    return f"{answer[0]},{answer[1]}"

def draw_lava(directions, rounds, pivots, target, answer, draw):
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    from collections import defaultdict
    import math
    import os

    helpers = draw.get_helpers()

    frame_width, frame_height, supersample = 1920, 1080, 2
    view_left, view_top, view_size = 40, 40, 1000
    panel_left, row_height = 1100, 62
    start_hold_frames, end_hold_frames = 60, 150
    pin_drop_frames, pin_fall_frames, pin_spread_frames = 120, 24, 90
    found_hold_frames, trail_frames, trail_hold_frames, zoom_frames = 30, 180, 30, 75
    fade_frames, eliminate_frames, settle_frames, mark_frames = 60, 450, 45, 40
    flash_frames, map_margin, lava_resolution = 18, 0.05, 250
    spot_radius, line_width, arrow_size, pin_radius = 4, 2, 7, 4.5
    dash_length, gap_length, question_size = 6, 5, 19

    background_color = (0, 0, 0)
    rock_color = (14, 8, 6)
    lava_color = (120, 32, 8)
    pin_color = (255, 214, 120)
    early_color = (255, 220, 110)
    late_color = (170, 20, 12)
    active_color = (255, 110, 60)
    trail_color = (255, 255, 255)
    target_color = (192, 192, 255)
    done_color = (90, 230, 110)
    text_color = (255, 255, 255)
    dim_color = (100, 100, 100)
    ghost_color = (28, 28, 28)
    link_color = (60, 52, 70)
    unknown_color = (150, 150, 205)
    ember_color = (235, 125, 60)
    cooled_color = (90, 30, 12)

    def blend(start_color, end_color, amount):
        return tuple(round(start + (end - start) * amount) for start, end in zip(start_color, end_color))

    def fade(value, start, end):
        return max(0, min(1, (value - start) / (end - start)))

    found_round = {name: index for index, spots in enumerate(rounds) for name in spots}
    positions = {name: location for spots in rounds for name, (location, sources) in spots.items()}
    last_round = len(rounds) - 1
    round_colors = [pin_color] + [blend(early_color, late_color, (index / max(1, last_round - 1)) ** 0.5) for index in range(last_round)]
    shovel_location, shovel_sources = rounds[found_round["SHOVEL"]]["SHOVEL"]
    pin_names = sorted(rounds[0], key=lambda name: (positions[name][1], positions[name][0]))
    spot_total = len(positions)

    def link_names(direction):
        kind, name, others = direction
        return (name,) + others

    def link_round(direction):
        if all(name in found_round for name in link_names(direction)):
            return max(found_round[name] for name in link_names(direction))
        return None

    round_links = defaultdict(list)
    open_links = []
    for index, direction in enumerate(directions):
        if direction[0] != "at":
            resolved = link_round(direction)
            if resolved is None:
                open_links.append(index)
            else:
                round_links[resolved].append(index)

    unknown_names = sorted({name for direction in directions for name in link_names(direction)} - set(positions))
    neighbors = defaultdict(set)
    for direction in directions:
        for first in link_names(direction):
            neighbors[first].update(other for other in link_names(direction) if other != first)

    def layout_unknowns():
        center_x = sum(x_pos for x_pos, y_pos in positions.values()) / spot_total
        center_y = sum(y_pos for x_pos, y_pos in positions.values()) / spot_total
        layout = {name: (center_x, center_y) for name in unknown_names}
        for iteration in range(300):
            for name in unknown_names:
                points = [positions[other] if other in positions else layout[other] for other in neighbors[name]]
                layout[name] = (sum(point[0] for point in points) / len(points), sum(point[1] for point in points) / len(points))
        spread = 110
        for iteration in range(40):
            pushes = {name: [0, 0] for name in unknown_names}
            for index, first in enumerate(unknown_names):
                first_x, first_y = layout[first]
                for second in unknown_names[index + 1:]:
                    delta_x, delta_y = layout[second][0] - first_x, layout[second][1] - first_y
                    distance = math.hypot(delta_x, delta_y)
                    if distance < spread:
                        if distance == 0:
                            delta_x, delta_y, distance = math.cos(index), math.sin(index), 1
                        push = (spread - distance) / distance / 4
                        pushes[first][0] -= delta_x * push
                        pushes[first][1] -= delta_y * push
                        pushes[second][0] += delta_x * push
                        pushes[second][1] += delta_y * push
            layout = {name: (layout[name][0] + push_x, layout[name][1] + push_y) for name, (push_x, push_y) in pushes.items()}
        return layout

    layout = layout_unknowns()

    canvas_size = view_size * supersample

    def fit_view(points):
        min_x, max_x = min(point[0] for point in points), max(point[0] for point in points)
        min_y, max_y = min(point[1] for point in points), max(point[1] for point in points)
        span = max(max_x - min_x, max_y - min_y) * (1 + 2 * map_margin)
        return ((min_x + max_x) / 2 - span / 2, (min_y + max_y) / 2 - span / 2, span)

    all_points = list(positions.values()) + list(layout.values()) + [answer]
    part_one_view = fit_view(all_points)
    part_two_view = fit_view(list(layout.values()) + [answer])
    view = list(part_one_view)

    def to_pixels(point):
        map_left, map_top, span = view
        return ((point[0] - map_left) * canvas_size / span, (point[1] - map_top) * canvas_size / span)

    def spot_pixels(name):
        return to_pixels(positions[name] if name in positions else layout[name])

    def make_lava():
        all_points = list(positions.values()) + list(layout.values()) + [answer]
        heat = Image.new("L", (lava_resolution, lava_resolution), 0)
        heat_drawer = ImageDraw.Draw(heat)
        for point in all_points:
            pixel_x, pixel_y = to_pixels(point)
            spot_x, spot_y = pixel_x * lava_resolution / canvas_size, pixel_y * lava_resolution / canvas_size
            heat_drawer.ellipse((spot_x - 2, spot_y - 2, spot_x + 2, spot_y + 2), 60)
        heat = heat.filter(ImageFilter.GaussianBlur(lava_resolution / 14))
        peak = max(1, max(heat.getdata()))
        channels = [heat.point([round(rock + (lava - rock) * min(1, value / peak) ** 1.5) for value in range(256)]) for rock, lava in zip(rock_color, lava_color)]
        return Image.merge("RGB", channels).resize((canvas_size, canvas_size), Image.Resampling.BICUBIC)

    lava = make_lava()

    def partial_point(start, end, amount):
        return (start[0] + (end[0] - start[0]) * amount, start[1] + (end[1] - start[1]) * amount)

    def solid_line(drawer, start, end, color, width):
        drawer.line([start, end], color, width=max(1, round(width * supersample)))

    def dashed_line(drawer, start, end, color, width):
        length = math.hypot(end[0] - start[0], end[1] - start[1])
        period = (dash_length + gap_length) * supersample
        offset = 0
        while offset < length:
            dash_end = min(length, offset + dash_length * supersample)
            solid_line(drawer, partial_point(start, end, offset / length), partial_point(start, end, dash_end / length), color, width)
            offset += period

    def arrow_head(drawer, start, end, color, size):
        length = math.hypot(end[0] - start[0], end[1] - start[1])
        if length < 1:
            return
        unit_x, unit_y = (end[0] - start[0]) / length, (end[1] - start[1]) / length
        tip_x, tip_y = end[0] - unit_x * spot_radius * supersample, end[1] - unit_y * spot_radius * supersample
        back = size * supersample
        drawer.polygon([
            (tip_x, tip_y),
            (tip_x - unit_x * back - unit_y * back / 2, tip_y - unit_y * back + unit_x * back / 2),
            (tip_x - unit_x * back + unit_y * back / 2, tip_y - unit_y * back - unit_x * back / 2),
        ], color)

    def draw_link(drawer, index, color, amount=1, width=line_width, with_head=True):
        kind, name, others = directions[index]
        if amount <= 0:
            return
        if kind == "from":
            start, end = spot_pixels(others[0]), spot_pixels(name)
            solid_line(drawer, start, partial_point(start, end, amount), color, width)
            if amount >= 1 and with_head:
                arrow_head(drawer, start, end, color, arrow_size)
        else:
            first, second, middle = spot_pixels(others[0]), spot_pixels(others[1]), spot_pixels(name)
            dashed_line(drawer, first, partial_point(first, middle, amount), color, width)
            dashed_line(drawer, second, partial_point(second, middle, amount), color, width)

    def draw_spot(drawer, name, color, scale=1):
        pixel_x, pixel_y = spot_pixels(name)
        radius = spot_radius * supersample * scale
        drawer.ellipse((pixel_x - radius, pixel_y - radius, pixel_x + radius, pixel_y + radius), color, background_color, supersample)

    def draw_pin(drawer, name, color, drop=0):
        pixel_x, pixel_y = spot_pixels(name)
        pixel_y -= drop * supersample
        radius = pin_radius * supersample
        head_y = pixel_y - radius * 2.2
        drawer.polygon([(pixel_x - radius * 0.85, head_y + radius * 0.5), (pixel_x + radius * 0.85, head_y + radius * 0.5), (pixel_x, pixel_y)], color)
        drawer.ellipse((pixel_x - radius, head_y - radius, pixel_x + radius, head_y + radius), color, background_color, supersample)
        drawer.ellipse((pixel_x - radius * 0.35, head_y - radius * 0.35, pixel_x + radius * 0.35, head_y + radius * 0.35), blend(color, background_color, 0.6))

    segment_font_name = os.path.join("Helpers", "Font-DSEG14Classic-Bold.ttf")
    counter_digits = 3
    test_font = ImageFont.truetype(segment_font_name, 100)
    counter_size = int(100 * (frame_width - panel_left - view_left) * 0.42 * supersample / test_font.getlength("~" * counter_digits))
    counter_font = ImageFont.truetype(segment_font_name, counter_size)
    title_font = helpers["get_font"](40 * supersample / 1.5)
    subtitle_font = helpers["get_font"](22 * supersample / 1.5)
    label_font = helpers["get_font"](row_height * 0.45 * supersample / 1.5)
    small_font = helpers["get_font"](15 * supersample / 1.5)
    map_font = helpers["get_font"](20 * supersample / 1.5)
    big_font = helpers["get_font"](30 * supersample / 1.5)
    question_font = helpers["get_font"](question_size * supersample / 1.5)

    shovel_text = f"{shovel_location[0]},{shovel_location[1]}"
    answer_text = f"{answer[0]},{answer[1]}"
    round_counts = [len(spots) for spots in rounds]
    rows = [
        ("Fixed spots", "", pin_color),
        ("Rounds", "", round_colors[-1]),
        ("The shovel", "", trail_color),
        ("Unknowns", "", target_color),
        ("The X", "", done_color),
    ]

    def draw_panel(drawer, state):
        pixel_left = panel_left * supersample
        drawer.text((pixel_left, 50 * supersample), "Day 7: Lava Flows", text_color, font=title_font, anchor="lt")
        drawer.text((pixel_left, 105 * supersample), state["subtitle"], dim_color, font=subtitle_font, anchor="lt")
        for row, (title, detail, color) in enumerate(rows):
            current = row == state["row"]
            row_top = (170 + row * row_height) * supersample
            swatch = int(row_height * 0.75) * supersample
            row_left = (panel_left + 30) * supersample
            if current:
                middle = row_top + swatch / 2
                drawer.polygon([(pixel_left, middle - 8 * supersample), (pixel_left, middle + 8 * supersample), (pixel_left + 14 * supersample, middle)], text_color)
            drawer.rectangle((row_left, row_top, row_left + swatch, row_top + swatch), color if current else blend(color, background_color, 0.6))
            row_color = text_color if current else dim_color
            drawer.text((row_left + swatch + 20 * supersample, row_top - 2 * supersample), title, row_color, font=label_font, anchor="la")

        chart_top, chart_height = 520 * supersample, 150 * supersample
        chart_width = (frame_width - panel_left - view_left) * supersample
        drawer.text((pixel_left, chart_top), "Spots found each round", text_color, font=label_font, anchor="lt")
        bar_pitch = chart_width / len(rounds)
        baseline = chart_top + 45 * supersample + chart_height
        peak = max(round_counts)
        for index, count in enumerate(round_counts):
            amount = state["bars"][index]
            if amount <= 0:
                continue
            bar_left = pixel_left + index * bar_pitch
            bar_top = baseline - max(supersample, chart_height * count / peak * amount)
            drawer.rectangle((bar_left, bar_top, bar_left + bar_pitch * 0.78, baseline), round_colors[index])
            drawer.text((bar_left + bar_pitch * 0.39, baseline + 8 * supersample), str(index), dim_color, font=small_font, anchor="mt")
            if amount >= 1:
                drawer.text((bar_left + bar_pitch * 0.39, bar_top - 6 * supersample), str(count), dim_color, font=small_font, anchor="mb")

        baseline = (frame_height - view_top) * supersample
        value = state["counter"]
        text = str(value).rjust(counter_digits, "!")
        drawer.text((pixel_left, baseline - counter_size - 20 * supersample), state["counter_label"], text_color, font=label_font, anchor="ls")
        drawer.text((pixel_left, baseline), "~" * counter_digits, ghost_color, font=counter_font, anchor="ls")
        drawer.text((pixel_left, baseline), text, done_color if state["counter_done"] else text_color, font=counter_font, anchor="ls")

    frame_count = [0]

    def save_scene(canvas, state):
        frame, frame_drawer = helpers["new_frame"](frame_width * supersample, frame_height * supersample, background_color)
        frame.paste(canvas, (view_left * supersample, view_top * supersample))
        draw_panel(frame_drawer, state)
        helpers["save_frame"](frame.reduce(supersample), frame_drawer)
        frame_count[0] += 1
        if frame_count[0] % 100 == 0:
            print(f"Working on frame {frame_count[0]}...")

    def hold(frames):
        helpers["copy_last_frame"](frames)
        frame_count[0] += frames

    def label_spot(drawer, location, text, color):
        pixel_x, pixel_y = to_pixels(location)
        radius = 13 * supersample
        drawer.ellipse((pixel_x - radius, pixel_y - radius, pixel_x + radius, pixel_y + radius), None, color, 3 * supersample)
        drawer.text((pixel_x + radius + 8 * supersample, pixel_y), text, color, font=map_font, anchor="lm", stroke_width=3 * supersample, stroke_fill=background_color)

    state = {
        "subtitle": "Part 1: following the directions to the shovel",
        "row": 0, "shovel": False, "solved": False,
        "bars": [0] * len(rounds),
        "counter": 0, "counter_label": "Spots found", "counter_done": False,
    }

    base = lava.copy()
    base_drawer = ImageDraw.Draw(base)
    pins_landed = []
    pin_colors = {name: pin_color for name in pin_names}

    def part_one_canvas(extra=None):
        canvas = base.copy()
        drawer = ImageDraw.Draw(canvas)
        if extra is not None:
            extra(drawer)
        for name in pins_landed:
            draw_pin(drawer, name, pin_colors[name])
        return canvas, drawer

    save_scene(lava, state)
    hold(start_hold_frames - 1)

    pin_starts = {name: index * pin_spread_frames / len(pin_names) for index, name in enumerate(pin_names)}
    for frame in range(1, pin_drop_frames + 1):
        def falling_pins(drawer):
            for name in pin_names:
                amount = fade(frame, pin_starts[name], pin_starts[name] + pin_fall_frames)
                if 0 < amount < 1:
                    draw_pin(drawer, name, blend(background_color, pin_color, min(1, amount * 3)), drop=(1 - draw.ease(amount)) * 120)
        pins_landed[:] = [name for name in pin_names if frame >= pin_starts[name] + pin_fall_frames]
        state["bars"][0] = len(pins_landed) / len(pin_names)
        state["counter"] = len(pins_landed)
        save_scene(part_one_canvas(falling_pins)[0], state)

    state["row"] = 1
    for round_index in range(1, len(rounds)):
        links = round_links[round_index]
        new_spots = sorted(rounds[round_index])
        color = round_colors[round_index]
        frames = max(30, min(75, 15 + len(new_spots)))
        grow_frames = frames * 0.6
        for frame in range(1, frames + 1):
            grow = draw.ease(fade(frame, 0, grow_frames))
            pop = fade(frame, grow_frames * 0.8, frames)

            def growing_round(drawer):
                for index in links:
                    draw_link(drawer, index, color, grow)
                if pop > 0:
                    for name in new_spots:
                        draw_spot(drawer, name, blend(text_color, color, pop), 1 + 1.5 * (1 - pop))
            state["bars"][round_index] = pop
            state["counter"] = sum(round_counts[:round_index]) + round(len(new_spots) * pop)
            if round_index == last_round and frame == frames:
                state["shovel"], state["counter_done"] = True, True
            save_scene(part_one_canvas(growing_round)[0], state)
        for index in links:
            draw_link(base_drawer, index, color)
        for name in new_spots:
            draw_spot(base_drawer, name, color)

    def shovel_marker(drawer):
        label_spot(drawer, shovel_location, f"SHOVEL {shovel_text}", done_color)

    state["row"] = 2
    save_scene(part_one_canvas(shovel_marker)[0], state)
    hold(found_hold_frames - 1)

    trail_links = defaultdict(list)
    for index in shovel_sources:
        resolved = link_round(directions[index])
        if directions[index][0] == "at":
            trail_links[0].append(index)
        else:
            trail_links[resolved].append(index)
    trail_levels = sorted(trail_links, reverse=True)
    frames_per_level = trail_frames / len(trail_levels)
    for level_index, level in enumerate(trail_levels):
        frames = round(frames_per_level * (level_index + 1)) - round(frames_per_level * level_index)
        for frame in range(1, frames + 1):
            amount = frame / frames

            def tracing(drawer):
                for index in trail_links[level]:
                    if directions[index][0] != "at":
                        draw_link(drawer, index, trail_color, amount, line_width * 1.6, False)
                shovel_marker(drawer)
            if level == 0:
                for index in trail_links[level]:
                    pin_colors[directions[index][1]] = blend(pin_color, trail_color, amount)
            save_scene(part_one_canvas(tracing)[0], state)
        for index in trail_links[level]:
            if directions[index][0] != "at":
                draw_link(base_drawer, index, trail_color, 1, line_width * 1.6, False)
                for name in link_names(directions[index]):
                    draw_spot(base_drawer, name, trail_color, 0.8)
    hold(trail_hold_frames)

    def paint_part_one(drawer):
        for round_index in range(1, len(rounds)):
            for index in round_links[round_index]:
                draw_link(drawer, index, round_colors[round_index])
            for name in rounds[round_index]:
                draw_spot(drawer, name, round_colors[round_index])
        for level in trail_levels:
            for index in trail_links[level]:
                if directions[index][0] != "at":
                    draw_link(drawer, index, trail_color, 1, line_width * 1.6, False)
                    for name in link_names(directions[index]):
                        draw_spot(drawer, name, trail_color, 0.8)
        for name in pin_names:
            draw_pin(drawer, name, pin_colors[name])
        shovel_marker(drawer)

    def view_between(amount):
        (start_left, start_top, start_span), (end_left, end_top, end_span) = part_one_view, part_two_view
        span = math.exp(math.log(start_span) + (math.log(end_span) - math.log(start_span)) * amount)
        travel = (start_span - span) / (start_span - end_span)
        return (start_left + (end_left - start_left) * travel, start_top + (end_top - start_top) * travel, span)

    state.update({"subtitle": "Part 2: eliminating the unknowns to find the X", "row": 3, "counter": 0, "counter_label": "Unknowns eliminated", "counter_done": False})
    rock = Image.new("RGB", (canvas_size, canvas_size), rock_color)

    def zoomed_scene(amount):
        view[:] = view_between(draw.ease(amount))
        lava = Image.blend(make_lava(), rock, 0.45 * amount)
        canvas = lava.copy()
        paint_part_one(ImageDraw.Draw(canvas))
        return lava, canvas

    for frame in range(1, zoom_frames):
        save_scene(zoomed_scene(frame / zoom_frames)[1], state)
    lava, base = zoomed_scene(1)
    dimmed = Image.blend(base, lava, 0.7)

    link_layer = dimmed.copy()
    link_drawer = ImageDraw.Draw(link_layer)
    for index in open_links:
        draw_link(link_drawer, index, link_color, 1, 1, False)

    def draw_question(drawer, name, color):
        drawer.text(spot_pixels(name), "?", color, font=question_font, anchor="mm", stroke_width=supersample, stroke_fill=background_color)

    for frame in range(1, fade_frames + 1):
        amount = draw.ease(frame / fade_frames)
        canvas = Image.blend(base, link_layer, amount)
        drawer = ImageDraw.Draw(canvas)
        for name in unknown_names:
            draw_question(drawer, name, blend(background_color, unknown_color, amount))
        save_scene(canvas, state)

    eliminated_at = {}
    pivot_count = len(pivots)

    def step_at(frame):
        return min(pivot_count, math.ceil(pivot_count * (frame / eliminate_frames) ** 1.7))

    done_steps = 0
    for frame in range(1, eliminate_frames + 1):
        target_steps = step_at(frame)
        while done_steps < target_steps:
            name, equation, front = pivots[done_steps]
            eliminated_at[name] = frame
            for index in [index for index in open_links if name in link_names(directions[index])]:
                draw_link(link_drawer, index, blend(link_color, ember_color, 0.45), 1, 1.5, False)
            done_steps += 1
        for name, eliminated_frame in eliminated_at.items():
            if eliminated_frame == frame:
                draw_spot(link_drawer, name, ember_color, 0.8)
        front = pivots[min(done_steps, pivot_count - 1)][2]
        canvas = link_layer.copy()
        drawer = ImageDraw.Draw(canvas)
        for name in unknown_names:
            if name not in eliminated_at and name not in front:
                draw_question(drawer, name, unknown_color)
        for name, eliminated_frame in eliminated_at.items():
            age = frame - eliminated_frame
            if age < flash_frames:
                pixel_x, pixel_y = spot_pixels(name)
                radius = (6 + age) * supersample
                drawer.ellipse((pixel_x - radius, pixel_y - radius, pixel_x + radius, pixel_y + radius), None, blend(active_color, cooled_color, age / flash_frames), supersample * 2)
        for name in front:
            if name != target:
                draw_question(drawer, name, active_color)
                pixel_x, pixel_y = spot_pixels(name)
                radius = 13 * supersample
                drawer.ellipse((pixel_x - radius, pixel_y - radius, pixel_x + radius, pixel_y + radius), None, active_color, supersample * 2)
        pixel_x, pixel_y = spot_pixels(target)
        drawer.text((pixel_x, pixel_y), "?", target_color, font=big_font, anchor="mm", stroke_width=supersample * 2, stroke_fill=background_color)
        state["counter"] = done_steps
        save_scene(canvas, state)

    state["counter_done"] = True
    start_pixels = to_pixels(layout[target])
    end_pixels = to_pixels(answer)
    for frame in range(1, settle_frames + mark_frames + 1):
        canvas = link_layer.copy()
        drawer = ImageDraw.Draw(canvas)
        for name in unknown_names:
            if name not in eliminated_at and name != target:
                draw_question(drawer, name, unknown_color)
        move = draw.ease(frame / settle_frames)
        pixel_x, pixel_y = partial_point(start_pixels, end_pixels, move)
        mark = draw.ease(fade(frame, settle_frames, settle_frames + mark_frames))
        if mark <= 0:
            drawer.text((pixel_x, pixel_y), "?", target_color, font=big_font, anchor="mm", stroke_width=supersample, stroke_fill=background_color)
        else:
            state["solved"] = True
            state["row"] = 4
            arm = 40 * supersample
            mark_color = blend(target_color, done_color, mark)
            for direction in (1, -1):
                start = (pixel_x - arm, pixel_y - arm * direction)
                end = (pixel_x + arm, pixel_y + arm * direction)
                solid_line(drawer, start, partial_point(start, end, mark), background_color, 16)
                solid_line(drawer, start, partial_point(start, end, mark), mark_color, 10)
            if mark >= 1:
                drawer.text((pixel_x + arm + 14 * supersample, pixel_y), f"X {answer_text}", done_color, font=big_font, anchor="lm", stroke_width=3 * supersample, stroke_fill=background_color)
        save_scene(canvas, state)
    hold(end_hold_frames)

def test(log):
    values = log.decode_values("""
A is at 10606,13707
B is +17,-161 from A
C is -91,+60 from D
E is at 10379,13888
G is +0,-0 from H
SHOVEL is between F and C
F is at 9960,13817
D is between E and B
    """)

    log.test(calc(log, values, 1), '10185,13797')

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
