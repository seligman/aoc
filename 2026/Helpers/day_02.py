#!/usr/bin/env python3

DAY_NUM = 2
DAY_DESC = 'Day 2: Fulminating Farmland'

def other_draw(describe, values):
    if describe:
        return "Draw this"
    import animate
    animate.draw_from_calc(DAY_NUM, calc, values, 2)

def follow_waypoints(values, mode, hops=None):
    path = list('roygbv')
    pos = 0

    if mode == 1:
        for instruction in values[0]:
            pos += 1
            while path[pos % len(path)] != instruction:
                pos += 1
            if hops is not None:
                hops.append((instruction, pos))
    else:
        from collections import defaultdict
        counts = defaultdict(int)
        left = 0
        for x in values[0]:
            counts[x] += 1
            left += 1

        while left >= 0:
            left -= 1
            best = 0
            best_char = ''
            for cur, left in counts.items():
                skip = 0
                if left > 0:
                    skip += 1
                    while path[(pos + skip) % len(path)] != cur:
                        skip += 1
                if skip > best:
                    best = skip
                    best_char = cur
            counts[best_char] -= 1
            pos += best
            if hops is not None and best > 0:
                hops.append((best_char, pos))

    return pos

def calc(log, values, mode, draw=None):
    hops = [] if draw is not None else None
    ret = follow_waypoints(values, mode, hops)
    if draw is not None:
        runs = {mode: (ret, hops)}
        for other_mode in {1, 2} - {mode}:
            other_hops = []
            runs[other_mode] = (follow_waypoints(values, other_mode, other_hops), other_hops)
        draw_race(runs[1], runs[2], draw)
    return ret

def draw_race(first_run, second_run, movie):
    import animate as draw
    from PIL import ImageDraw
    import bisect
    import math

    scaled = movie.scale
    frame_height, supersample = movie.height, movie.supersample
    _, view_top, view_size = movie.view
    panel_left, row_height = movie.panel_left, 62
    start_hold_frames, end_hold_frames = 60, 150
    first_hop_frames, fastest_hop_frames, hop_speedup = 10, 1, 0.97
    close_min_pads, close_margin_pads = 14, 10
    zoom_start_hop, zoom_frames, recent_hops = 14, 150, 12
    tape_length, tape_pitch, tape_swatch = 24, 32, 26
    samples_per_pad, pad_fraction, robot_radius, robot_outline = 8, 0.66, 10, 2.5
    glow_rings = ((15, 0.45), (19, 0.65), (23, 0.82))
    row_spacing, arc_base_height, arc_height_per_pad, arc_max_height = 1.35, 0.15, 0.08, 0.55
    trail_width, trail_min_width, recent_min_width, trail_edge, path_width = 0.09, 1.5, 3, 2, 0.12

    background_color = movie.background
    path_color = (36, 36, 36)
    first_robot_color = (255, 110, 60)
    first_trail_color = (255, 255, 255)
    second_robot_color = (192, 192, 255)
    second_trail_color = (192, 192, 255)
    done_color = draw.DONE
    text_color = draw.WHITE
    dim_color = draw.DIM

    waypoints = "roygbv"
    hues = {"r": 0, "o": 28, "y": 55, "g": 125, "b": 215, "v": 275}
    color_names = {"r": "Red", "o": "Orange", "y": "Yellow", "g": "Green", "b": "Blue", "v": "Violet"}
    pad_colors = {letter: draw.hue(hue / 360) for letter, hue in hues.items()}
    dim_pad_colors = {letter: draw.blend(color, background_color, 0.72) for letter, color in pad_colors.items()}

    runs = []
    for (answer, hops), robot_color, trail_color, lift_sign, title in (
        (first_run, first_robot_color, first_trail_color, -1, "Part 1: In order"),
        (second_run, second_robot_color, second_trail_color, 1, "Part 2: Best order"),
    ):
        if hops[-1][1] != answer:
            raise Exception("The hops don't match the answer!")
        runs.append({
            "answer": answer, "hops": hops, "robot": robot_color, "trail": trail_color, "lift": lift_sign, "title": title,
            "starts": [0] + [position for letter, position in hops[:-1]],
            "tape": [letter for letter, position in hops],
        })

    total_pads = max(run["answer"] for run in runs) + 1
    field_width = math.ceil(math.sqrt(total_pads * row_spacing))
    field_rows = math.ceil(total_pads / field_width)
    field_height = field_rows * row_spacing
    full_view = (field_width / 2, field_height / 2, max(field_width, field_height) + 1)

    total_hops = max(len(run["hops"]) for run in runs)
    hop_durations = [max(fastest_hop_frames, first_hop_frames * hop_speedup ** index) for index in range(total_hops)]
    hop_starts = []
    elapsed = 0
    for duration in hop_durations:
        hop_starts.append(elapsed)
        elapsed += duration
    race_frames = math.ceil(elapsed)
    zoom_start = hop_starts[min(zoom_start_hop, total_hops - 1)]

    def hop_progress(time):
        index = bisect.bisect_right(hop_starts, time) - 1
        if index < 0:
            return 0, 0
        fraction = (time - hop_starts[index]) / hop_durations[index]
        if fraction >= 1:
            return index + 1, 0
        return index, draw.ease(fraction)

    def run_progress(run, completed, fraction):
        if completed >= len(run["hops"]):
            return len(run["hops"]), 0
        return completed, fraction

    def pad_center(index):
        row, column = divmod(index, field_width)
        if row % 2 == 1:
            column = field_width - 1 - column
        return column + 0.5, (row + 0.5) * row_spacing

    def path_point(distance):
        index = math.floor(distance)
        part = distance - index
        start_x, start_y = pad_center(index)
        if part == 0:
            return start_x, start_y
        end_x, end_y = pad_center(index + 1)
        return draw.mix((start_x, start_y), (end_x, end_y), part)

    def path_normal(distance, lift_sign):
        index = math.floor(distance)
        if (index + 1) // field_width == index // field_width:
            return 0, lift_sign
        return (-lift_sign if pad_center(index)[0] > field_width / 2 else lift_sign), 0

    def arc_points(start, end, lift_sign, amount=1):
        length = end - start
        height = min(arc_max_height, arc_base_height + arc_height_per_pad * length)
        count = max(2, round(length * amount * samples_per_pad) + 1)
        points = []
        for step in range(count):
            travelled = length * amount * step / (count - 1)
            point_x, point_y = path_point(start + travelled)
            normal_x, normal_y = path_normal(start + travelled, lift_sign)
            lift = height * math.sin(math.pi * travelled / length)
            points.append((point_x + normal_x * lift, point_y + normal_y * lift))
        return points

    def robot_location(run, completed, fraction):
        completed, fraction = run_progress(run, completed, fraction)
        if completed >= len(run["hops"]):
            return pad_center(run["answer"])
        return arc_points(run["starts"][completed], run["hops"][completed][1], run["lift"], fraction)[-1]

    def robot_distance(run, completed, fraction):
        completed, fraction = run_progress(run, completed, fraction)
        if completed >= len(run["hops"]):
            return run["answer"]
        start, end = run["starts"][completed], run["hops"][completed][1]
        return draw.lerp(start, end, fraction)

    def camera(time, locations, distances):
        middle_x = sum(location[0] for location in locations) / len(locations)
        middle_y = sum(location[1] for location in locations) / len(locations)
        follow_size = min(full_view[2], max(close_min_pads, max(distances) - min(distances) + close_margin_pads))
        amount = draw.ease(draw.fade(time, zoom_start, zoom_start + zoom_frames))
        full_x, full_y, full_size = full_view
        size = math.exp(draw.lerp(math.log(follow_size), math.log(full_size), amount))

        def keep_inside(middle, field_size, full_middle):
            lowest, highest = size / 2 - 0.5, field_size - size / 2 + 0.5
            if lowest >= highest:
                return full_middle
            return max(lowest, min(highest, middle))

        return (keep_inside(middle_x, field_width, full_x), keep_inside(middle_y, field_height, full_y), size), amount

    canvas_size = view_size * supersample

    def draw_pad(drawer, to_pixels, scale, index, lit):
        center_x, center_y = to_pixels(*pad_center(index))
        half_pad = scale * pad_fraction / 2
        letter = waypoints[index % len(waypoints)]
        drawer.rounded_rectangle(
            draw.centered_box((center_x, center_y), half_pad),
            radius=half_pad * 0.3,
            fill=pad_colors[letter] if lit else dim_pad_colors[letter],
        )

    def line_width(scale):
        return max(trail_min_width * supersample, scale * trail_width)

    def draw_arc(drawer, to_pixels, scale, run, hop_index, amount=1, recent=True):
        start, end = run["starts"][hop_index], run["hops"][hop_index][1]
        points = [to_pixels(*point) for point in arc_points(start, end, run["lift"], amount)]
        if recent:
            width = round(max(recent_min_width * supersample, line_width(scale)))
            drawer.line(points, background_color, width=width + trail_edge * 2 * supersample, joint="curve")
            drawer.line(points, run["trail"], width=width, joint="curve")
        else:
            drawer.line(points, draw.blend(run["trail"], background_color, 0.6), width=round(line_width(scale) * 0.7), joint="curve")

    def draw_recent_arcs(drawer, to_pixels, scale, completed):
        for run in runs:
            for hop_index in range(max(0, completed - recent_hops), min(completed, len(run["hops"]))):
                draw_arc(drawer, to_pixels, scale, run, hop_index)

    def draw_field(view, completed):
        to_pixels, scale, (left, top, right, bottom) = draw.view_transform(view, canvas_size)
        canvas, drawer = draw.make_new_frame(canvas_size, canvas_size, background_color)
        first_row, last_row = max(0, math.floor(top / row_spacing - 1)), min(field_rows - 1, math.ceil(bottom / row_spacing + 1))
        first_column, last_column = max(0, math.floor(left - 1)), min(field_width - 1, math.ceil(right + 1))
        width = max(1, round(scale * path_width))
        for row in range(first_row, last_row + 1):
            row_start = row * field_width
            drawer.line([to_pixels(*pad_center(row_start)), to_pixels(*pad_center(row_start + field_width - 1))], path_color, width=width)
            if row + 1 < field_rows:
                drawer.line([to_pixels(*pad_center(row_start + field_width - 1)), to_pixels(*pad_center(row_start + field_width))], path_color, width=width)
        lit_pads = {0}
        for run in runs:
            lit_pads.update(position for letter, position in run["hops"][:completed])
        for row in range(first_row, last_row + 1):
            for column in range(first_column, last_column + 1):
                index = row * field_width + (column if row % 2 == 0 else field_width - 1 - column)
                draw_pad(drawer, to_pixels, scale, index, index in lit_pads)
        for run in runs:
            for hop_index in range(min(completed, len(run["hops"]))):
                draw_arc(drawer, to_pixels, scale, run, hop_index, recent=False)
        return canvas

    full_cache = {"canvas": None, "completed": 0, "lit": {0}}

    def full_field(completed):
        to_pixels, scale, edges = draw.view_transform(full_view, canvas_size)
        if full_cache["canvas"] is None:
            full_cache["canvas"] = draw_field(full_view, completed)
            full_cache["completed"] = completed
            for run in runs:
                full_cache["lit"].update(position for letter, position in run["hops"][:completed])
        drawer = ImageDraw.Draw(full_cache["canvas"])
        while full_cache["completed"] < completed:
            hop_index = full_cache["completed"]
            for run in runs:
                if hop_index < len(run["hops"]):
                    landing = run["hops"][hop_index][1]
                    if landing not in full_cache["lit"]:
                        full_cache["lit"].add(landing)
                        draw_pad(drawer, to_pixels, scale, landing, True)
                    draw_arc(drawer, to_pixels, scale, run, hop_index, recent=False)
            full_cache["completed"] += 1
        return full_cache["canvas"].copy()

    blocks = []
    for hop_index, (letter, position) in enumerate(runs[1]["hops"]):
        if blocks and blocks[-1]["letter"] == letter:
            blocks[-1]["last"] = hop_index
            blocks[-1]["end"] = position
        else:
            blocks.append({"letter": letter, "first": hop_index, "last": hop_index, "start": runs[1]["starts"][hop_index], "end": position})

    counter_digits = len(str(max(run["answer"] for run in runs)))
    counter_font = movie.digit_font(320, counter_digits)

    def draw_tape(frame, run, top, completed, fraction):
        middle = top + 14
        frame.circle((panel_left + 9, middle), 9, run["robot"])
        frame.text((panel_left + 30, middle), f"{run['title']} tape", row_height * 0.45, anchor="lm")
        completed, fraction = run_progress(run, completed, fraction)
        swatch_top = top + 40
        if completed >= len(run["tape"]):
            frame.text((panel_left, swatch_top + tape_swatch / 2), f"All {len(run['tape']):,} instructions used", row_height * 0.3, dim_color, "lm")
        for slot in range(tape_length + 1):
            index = completed + slot
            if index >= len(run["tape"]):
                break
            left = panel_left + (slot - fraction) * tape_pitch
            amount = fraction if slot == 0 else (1 - fraction if slot == tape_length else 0)
            color = draw.blend(pad_colors[run["tape"][index]], background_color, amount)
            box = (left, swatch_top, left + tape_swatch, swatch_top + tape_swatch)
            frame.box(box, color, radius=5)
            if slot == 0:
                frame.box(box, None, radius=5, outline=draw.blend(text_color, background_color, fraction), width=3)

    def draw_blocks(frame, top, completed):
        hop_index = min(completed, len(runs[1]["hops"]) - 1)
        frame.text((panel_left, top), "Part 2 color blocks", row_height * 0.45)
        for row, block in enumerate(blocks):
            current = block["first"] <= hop_index <= block["last"] and completed < len(runs[1]["hops"])
            hop_count = block["last"] - block["first"] + 1
            letter = block["letter"]
            frame.step_row((panel_left, top + 50 + row * row_height), int(row_height * 0.8),
                           pad_colors[letter], f"{color_names[letter]} \xd7 {hop_count:,}", current,
                           symbol=letter.upper(), detail=f"Pads {block['start']:,} to {block['end']:,}")

    def draw_counter(frame, run, baseline, distance):
        label_baseline = baseline - counter_font.size / supersample - 20
        frame.circle((panel_left + 9, label_baseline - 11), 9, run["robot"])
        frame.text((panel_left + 30, label_baseline), f"{run['title']} distance", row_height * 0.45, anchor="ls")
        draw.draw_segment_digits(frame.drawer, scaled(panel_left, baseline), int(distance), counter_digits,
                                 counter_font, done_color if distance == run["answer"] else text_color)

    def save_scene(time):
        completed, fraction = hop_progress(time)
        locations = [robot_location(run, completed, fraction) for run in runs]
        distances = [robot_distance(run, completed, fraction) for run in runs]
        view, amount = camera(time, locations, distances)
        # Advance the persistent trail in order, then hand off a private layer.
        canvas = full_field(completed) if amount >= 1 else None
        movie.submit(render, canvas, view, completed, fraction, locations, distances)

    def render(canvas, view, completed, fraction, locations, distances):
        if canvas is None:
            canvas = draw_field(view, completed)
        drawer = ImageDraw.Draw(canvas)
        to_pixels, scale, edges = draw.view_transform(view, canvas_size)
        draw_recent_arcs(drawer, to_pixels, scale, completed)
        for run in runs:
            run_completed, run_fraction = run_progress(run, completed, fraction)
            if run_completed < len(run["hops"]) and run_fraction > 0:
                draw_arc(drawer, to_pixels, scale, run, run_completed, run_fraction)
        for run, location in zip(runs, locations):
            center_x, center_y = to_pixels(*location)
            finished = completed >= len(run["hops"])
            marker_color = done_color if finished else run["robot"]
            for ring_radius, ring_fade in glow_rings[::-1]:
                ring = scaled(ring_radius)
                draw.circle(drawer, (center_x, center_y), ring, outline=draw.blend(marker_color, background_color, ring_fade), width=scaled(2))
            radius = scaled(robot_radius)
            draw.circle(drawer, (center_x, center_y), radius, marker_color, background_color, round(scaled(robot_outline)))

        frame = movie.frame(canvas=canvas)
        frame.text((panel_left, view_top), DAY_DESC, 44)
        draw_tape(frame, runs[0], 140, completed, fraction)
        draw_tape(frame, runs[1], 230, completed, fraction)
        draw_blocks(frame, 330, completed)
        draw_counter(frame, runs[0], 855, distances[0])
        draw_counter(frame, runs[1], frame_height - view_top, distances[1])
        return frame

    save_scene(0)
    movie.hold(start_hold_frames - 1)
    for time in range(1, race_frames + 1):
        save_scene(time)
    movie.hold(end_hold_frames)

def test(log):
    values = log.decode_values("""
roygbv
    """)

    log.test(calc(log, values, 1), '11')

    values = log.decode_values("""
rybryb
    """)

    log.test(calc(log, values, 2), '32')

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
