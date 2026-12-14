#!/usr/bin/env python3

DAY_NUM = 3
DAY_DESC = 'Day 3: Foggy Forest'

import itertools

def other_draw(describe, values):
    if describe:
        return "Draw this"
    import animate
    animate.draw_from_calc(DAY_NUM, calc, values, 2)

def parse_blocks(values):
    from grid import Grid, Point
    grid = Grid.from_text(values)

    blocks = []
    for x_pos in grid.x_range():
        for y_pos in grid.y_range():
            if grid[x_pos, y_pos] == '#':
                blocks.append(Point(x_pos, y_pos))
    return grid, blocks

def count_squares(blocks, mode, found=None):
    from grid import Point
    has_block = set(blocks)

    ret = 0

    if mode == 1:
        test_pts = lambda pt1, pt2: pt1.y == pt2.y and pt2.x > pt1.x
    else:
        test_pts = lambda pt1, pt2: pt1.y >= pt2.y and pt2.x > pt1.x

    for pairs_tested, (pt1, pt2) in enumerate(itertools.combinations(blocks, 2)):
        if test_pts(pt1, pt2):
            offset = Point(pt2.x - pt1.x, pt2.y - pt1.y)

            pt3 = Point(pt2.x - offset.y, pt2.y + offset.x)
            pt4 = Point(pt3.x - offset.x, pt3.y - offset.y)

            if pt3 in has_block and pt4 in has_block:
                ret += 1
                if found is not None:
                    found.append((pairs_tested, (pt1, pt2, pt3, pt4)))

    return ret

def calc(log, values, mode, draw=None):
    grid, blocks = parse_blocks(values)
    if draw is None:
        return count_squares(blocks, mode)
    sweeps = {part: [] for part in (1, 2)}
    answers = {part: count_squares(blocks, part, sweeps[part]) for part in sweeps}
    draw_forest(grid, blocks, sweeps, answers, draw)
    return answers[mode]

def draw_forest(grid, blocks, sweeps, answers, movie):
    import animate as draw
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
    import bisect
    import math
    import random

    scaled = movie.scale
    frame_height, supersample = movie.height, movie.supersample
    _, view_top, view_size = movie.view
    panel_left, row_height = movie.panel_left, 62
    start_hold_frames, fog_frames, transition_frames, settle_tail_frames, end_hold_frames = 60, 60, 45, 30, 150
    sweep_frames = {1: 420, 2: 900}
    settle_frames, tree_share = 18, 0.5
    fog_soft, fog_strength, fog_drift = 260, 0.84, 0.7
    tree_radius, marker_radius, corner_radius = 2.2, 9, 7
    settled_width, fresh_width = 1, 4
    bin_width = 5
    part_one_gold_strength, part_two_gold_strength, part_two_blue_strength = 0.8, 0.45, 0.32

    background_color = movie.background
    ground_color = (6, 13, 8)
    fog_color = (128, 138, 142)
    highlight_color = (255, 255, 255)
    active_color = draw.ACTIVE
    done_color = draw.DONE
    text_color = draw.WHITE
    dim_color = draw.DIM
    ghost_color = (28, 28, 28)

    tree_color = draw.blend(draw.hue(0.33), ground_color, 0.25)
    part_colors = {1: draw.hue(0.12), 2: draw.hue(0.57)}

    canvas_size = view_size * supersample
    tile_size = canvas_size / max(grid.width(), grid.height())
    tree_count = len(blocks)
    tree_index = {tree: index for index, tree in enumerate(blocks)}

    def tree_pixels(tree):
        return (tree.x + 0.5) * tile_size, (tree.y + 0.5) * tile_size

    pairs_before = [0]
    for index in range(tree_count):
        pairs_before.append(pairs_before[-1] + tree_count - 1 - index)
    total_pairs = pairs_before[-1]

    def sweep_position(pairs_tested):
        index = bisect.bisect_right(pairs_before, pairs_tested) - 1
        return index + (pairs_tested - pairs_before[index]) / (pairs_before[index + 1] - pairs_before[index])

    def pairs_at(position):
        index = min(tree_count - 1, int(position))
        return round(pairs_before[index] + (pairs_before[index + 1] - pairs_before[index]) * (position - index))

    def side_length(corners):
        first, second = corners[:2]
        return math.hypot(second.x - first.x, second.y - first.y)

    def is_tilted(corners):
        return corners[0].y != corners[1].y

    squares = {}
    for part, found in sweeps.items():
        if len(found) != answers[part]:
            raise Exception("The squares found don't match the answer!")
        squares[part] = [{"part": part, "position": sweep_position(pairs_tested), "corners": corners, "tilted": is_tilted(corners)} for pairs_tested, corners in found]
        for square, (pairs_tested, corners) in zip(squares[part], found):
            if tree_index[corners[0]] != int(square["position"]):
                raise Exception("A square was found away from the sweep!")

    def sweep_schedule(part):
        positions = [square["position"] for square in squares[part]]
        weights = [tree_share * index / tree_count + (1 - tree_share) * bisect.bisect_left(positions, index) / len(positions) for index in range(tree_count + 1)]
        def position_at(amount):
            index = min(tree_count - 1, max(0, bisect.bisect_right(weights, amount) - 1))
            span = weights[index + 1] - weights[index]
            return index + (draw.fade(amount, weights[index], weights[index + 1]) if span > 0 else 0)
        return position_at

    def sweep_pixel_x(position):
        index = min(tree_count - 1, int(position))
        next_index = min(tree_count - 1, index + 1)
        start_x, end_x = tree_pixels(blocks[index])[0], tree_pixels(blocks[next_index])[0]
        return start_x + (end_x - start_x) * (position - index)

    plan = []
    def add_frame(part, position, fog_front, gold_strength):
        plan.append({"part": part, "position": position, "fog_front": fog_front, "gold_strength": gold_strength})

    first_x = sweep_pixel_x(0)
    for frame in range(start_hold_frames + fog_frames):
        add_frame(1, -1, -fog_soft * supersample + (first_x + fog_soft * supersample) * draw.ease(draw.fade(frame, start_hold_frames, start_hold_frames + fog_frames)), part_one_gold_strength)
    for part, next_part in ((1, 2), (2, None)):
        position_at = sweep_schedule(part)
        for frame in range(1, sweep_frames[part] + 1):
            position = position_at(frame / sweep_frames[part]) if frame < sweep_frames[part] else tree_count
            fog_front = sweep_pixel_x(position) if part == 1 else canvas_size + fog_soft * supersample
            add_frame(part, position, fog_front, part_one_gold_strength if part == 1 else part_two_gold_strength)
        if next_part is not None:
            last_x = sweep_pixel_x(tree_count)
            for amount in draw.tween(transition_frames, easing=draw.ease):
                add_frame(next_part, -1, draw.lerp(last_x, canvas_size + fog_soft * supersample, amount), draw.lerp(part_one_gold_strength, part_two_gold_strength, amount))
    for frame in range(settle_tail_frames):
        add_frame(2, tree_count, canvas_size + fog_soft * supersample, part_two_gold_strength)

    for part in squares:
        pending = list(squares[part])
        for frame_number, state in enumerate(plan):
            while pending and state["part"] == part and pending[0]["position"] <= state["position"]:
                pending.pop(0)["frame"] = frame_number
        if pending:
            raise Exception("Not every square was reached by the sweep!")

    forest = Image.new("RGB", (canvas_size, canvas_size), ground_color)
    tree_mask = Image.new("L", (canvas_size, canvas_size), 0)
    tree_drawer = ImageDraw.Draw(tree_mask)
    radius = tree_radius * supersample
    for tree in blocks:
        center_x, center_y = tree_pixels(tree)
        draw.circle(tree_drawer, (center_x, center_y), radius, 255)

    random_source = random.Random(DAY_NUM)
    noise_width = canvas_size + int(len(plan) * fog_drift * supersample) + 1
    noise_cells = (noise_width // (canvas_size // 8) + 2, 10)
    noise = Image.new("L", noise_cells)
    noise.putdata([random_source.randrange(256) for cell in range(noise_cells[0] * noise_cells[1])])
    noise = noise.resize((noise_width, canvas_size), Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(30 * supersample))
    noise = noise.point(lambda value: round(255 * fog_strength * (0.55 + 0.45 * value / 255)))
    fog_solid = Image.new("RGB", (canvas_size, canvas_size), fog_color)

    def fog_mask(frame_number, fog_front):
        offset = noise_width - canvas_size - int(frame_number * fog_drift * supersample)
        density = noise.crop((offset, 0, offset + canvas_size, canvas_size))
        ramp = Image.new("L", (canvas_size, 1))
        ramp.putdata([round(255 * draw.fade(pixel_x, fog_front, fog_front + fog_soft * supersample)) for pixel_x in range(canvas_size)])
        return ImageChops.multiply(density, ramp.resize((canvas_size, canvas_size), Image.Resampling.NEAREST))

    outline_masks = {part: Image.new("L", (canvas_size, canvas_size), 0) for part in squares}
    outline_drawers = {part: ImageDraw.Draw(mask) for part, mask in outline_masks.items()}

    def square_pixels(corners):
        pixels = [tree_pixels(corner) for corner in corners]
        return pixels + pixels[:1]

    def settle_square(square):
        if histogram_kind(square) is not None:
            outline_drawers[histogram_kind(square)].line(square_pixels(square["corners"]), 255, width=settled_width * supersample, joint="curve")

    max_side = max(side_length(square["corners"]) for found in squares.values() for square in found)
    bin_count = int(max_side) // bin_width + 1

    def square_color(square):
        return part_colors[2] if square["tilted"] else part_colors[1]

    def side_bin(square):
        return int(side_length(square["corners"])) // bin_width

    def histogram_kind(square):
        if square["part"] == 1:
            return 1
        return 2 if square["tilted"] else None

    final_bins = [0] * bin_count
    for found in squares.values():
        for square in found:
            if histogram_kind(square) is not None:
                final_bins[side_bin(square)] += 1
    tallest_bin = max(final_bins)

    counter_gap = 40
    counter_slot = (movie.panel_width - counter_gap) / 2
    counter_digits = max(len(str(answer)) for answer in answers.values())
    counter_font = movie.digit_font(counter_slot, counter_digits)
    row_font = movie.font(row_height * 0.3)
    label_font = movie.font(row_height * 0.45)

    part_rows = {
        1: ("Part 1: Grid squares", ""),
        2: ("Part 2: Any angle", ""),
    }
    counter_labels = {1: "Grid squares", 2: "All squares"}

    def draw_panel(frame, state, counts, bins, fresh_bins):
        frame_drawer = frame.drawer
        pixel_x = scaled(panel_left)
        frame.text((panel_left, view_top), DAY_DESC, 46)

        for row, part in enumerate(part_rows):
            title, detail = part_rows[part]
            frame.step_row((panel_left, view_top + 140 + row * (row_height + 22)),
                           int(row_height * 0.9), part_colors[part], title, part == state["part"], detail=detail)

        chart_top, chart_bottom = scaled(view_top + 360), scaled(view_top + 620)
        chart_width = scaled(movie.panel_width)
        bar_pitch = chart_width / bin_count
        frame_drawer.text((pixel_x, chart_top - scaled(30)), "Squares found", text_color, font=label_font, anchor="ls")
        frame_drawer.line((pixel_x, chart_bottom + scaled(2), pixel_x + chart_width, chart_bottom + scaled(2)), ghost_color, width=scaled(2))
        for bin_index in range(bin_count):
            bar_left = pixel_x + bin_index * bar_pitch
            bar_right = bar_left + bar_pitch - scaled(4)
            bottom = chart_bottom
            for kind in (1, 2):
                count = bins[kind][bin_index]
                if count:
                    height = (chart_bottom - chart_top) * count / tallest_bin
                    color = draw.blend(part_colors[kind], highlight_color, 0.6 * fresh_bins[kind].get(bin_index, 0))
                    frame_drawer.rectangle((bar_left, bottom - height, bar_right, bottom), color)
                    bottom -= height
        frame_drawer.text((pixel_x, chart_bottom + scaled(12)), "1", dim_color, font=row_font, anchor="la")
        frame_drawer.text((pixel_x + chart_width - scaled(4), chart_bottom + scaled(12)), f"{bin_count * bin_width}", dim_color, font=row_font, anchor="ra")
        frame_drawer.text((pixel_x + chart_width / 2, chart_bottom + scaled(12)), "side length", dim_color, font=row_font, anchor="ma")

        pairs_tested = pairs_at(state["position"]) if state["position"] >= 0 else 0
        pairs_text = f"Pairs tested  {pairs_tested:,} of {total_pairs:,}"
        frame_drawer.text((pixel_x, scaled(view_top + 700)), pairs_text, text_color if 0 < pairs_tested < total_pairs else dim_color, font=label_font, anchor="la")

        for slot, part in enumerate(counter_labels):
            slot_x = panel_left + slot * (counter_slot + counter_gap)
            digits = len(str(answers[part]))
            frame.counter((slot_x, frame_height - view_top), counter_labels[part], counts[part], digits,
                          font=counter_font, color=done_color if counts[part] == answers[part] else text_color)

    all_squares = sorted((square for found in squares.values() for square in found), key=lambda square: square["frame"])
    counts = {part: 0 for part in squares}
    bins = {kind: [0] * bin_count for kind in (1, 2)}
    found_index, settled_index = 0, 0
    recent = []

    def tinted_mask(mask, strength):
        return mask.point(lambda value: round(value * strength))

    def draw_marker(drawer, state):
        if not (0 <= state["position"] < tree_count):
            return
        tree = blocks[int(state["position"])]
        center_x, center_y = tree_pixels(tree)
        sweep_x = sweep_pixel_x(state["position"])
        drawer.line((sweep_x, 0, sweep_x, canvas_size), draw.blend(active_color, background_color, 0.5), width=supersample)
        radius = scaled(marker_radius)
        draw.circle(drawer, (center_x, center_y), radius, active_color, background_color, supersample)

    def draw_recent(drawer, frame_number, recent):
        for square in recent:
            age = draw.fade(frame_number - square["frame"], 0, settle_frames)
            color = draw.blend(highlight_color, square_color(square), age)
            width = round(scaled(fresh_width + (settled_width - fresh_width) * age))
            drawer.line(square_pixels(square["corners"]), color, width=max(1, width), joint="curve")
        if recent and recent[-1]["frame"] >= frame_number - settle_frames // 2:
            for corner in recent[-1]["corners"]:
                center_x, center_y = tree_pixels(corner)
                radius = scaled(corner_radius)
                draw.circle(drawer, (center_x, center_y), radius, None, highlight_color, supersample * 2)

    def save_scene(frame_number, state):
        nonlocal found_index, settled_index
        while found_index < len(all_squares) and all_squares[found_index]["frame"] <= frame_number:
            square = all_squares[found_index]
            counts[square["part"]] += 1
            kind = histogram_kind(square)
            if kind is not None:
                bins[kind][side_bin(square)] += 1
            recent.append(square)
            found_index += 1
        while settled_index < len(all_squares) and all_squares[settled_index]["frame"] <= frame_number - settle_frames:
            settle_square(all_squares[settled_index])
            recent.remove(all_squares[settled_index])
            settled_index += 1

        masks = {part: mask.copy() for part, mask in outline_masks.items()}
        movie.submit(render, frame_number, state, masks, recent.copy(), counts.copy(),
                     {kind: values.copy() for kind, values in bins.items()})

    def render(frame_number, state, masks, recent, counts, bins):
        canvas = forest.copy()
        canvas.paste(part_colors[1], (0, 0, canvas_size, canvas_size), tinted_mask(masks[1], state["gold_strength"]))
        canvas.paste(part_colors[2], (0, 0, canvas_size, canvas_size), tinted_mask(masks[2], part_two_blue_strength))
        canvas.paste(tree_color, (0, 0, canvas_size, canvas_size), tree_mask)
        if state["fog_front"] < canvas_size:
            canvas = Image.composite(fog_solid, canvas, fog_mask(frame_number, state["fog_front"]))
        drawer = ImageDraw.Draw(canvas)
        draw_recent(drawer, frame_number, recent)
        draw_marker(drawer, state)

        fresh_bins = {kind: {} for kind in (1, 2)}
        for square in recent:
            kind = histogram_kind(square)
            if kind is not None:
                bin_index = side_bin(square)
                fresh_bins[kind][bin_index] = max(fresh_bins[kind].get(bin_index, 0), 1 - draw.fade(frame_number - square["frame"], 0, settle_frames))
        frame = movie.frame(canvas=canvas)
        draw_panel(frame, state, counts, bins, fresh_bins)

        return frame

    save_scene(0, plan[0])
    movie.hold(start_hold_frames - 1)
    for frame_number in range(start_hold_frames, len(plan)):
        save_scene(frame_number, plan[frame_number])
    if counts != answers:
        raise Exception("The counters don't match the answers!")
    movie.hold(end_hold_frames)

def test(log):
    values = log.decode_values("""
.##..
.##.#
.....
#.##.
..##.
    """)

    log.test(calc(log, values, 1), '2')

    values = log.decode_values("""
#######
#######
#######
#######
#######
#######
#######
   """)

    log.test(calc(log, values, 2), '196')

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
