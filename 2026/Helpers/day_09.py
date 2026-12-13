#!/usr/bin/env python3

DAY_NUM = 9
DAY_DESC = 'Day 9: Peaceful Parlor'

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

TRACE_DIRECTIONS = {
    "|": ((0, -1), (0, 1)),
    "-": ((-1, 0), (1, 0)),
    "F": ((0, 1), (1, 0)),
    "7": ((0, 1), (-1, 0)),
    "L": ((0, -1), (1, 0)),
    "J": ((0, -1), (-1, 0)),
}

BASE_PRINT_TIMES = {"|": 2, "-": 3, "F": 5, "7": 7, "L": 11, "J": 13}

def print_time(shape, x_pos, y_pos):
    return BASE_PRINT_TIMES.get(shape, 0) * (1 + x_pos * 1000 + y_pos)

def board_print_time(grid):
    return sum(print_time(grid[x_pos, y_pos], x_pos, y_pos) for x_pos in grid.x_range() for y_pos in grid.y_range())

def board_tiles(grid):
    return {(x_pos, y_pos): grid[x_pos, y_pos] for x_pos in grid.x_range() for y_pos in grid.y_range()}

def decision_order(trail, open_tiles):
    connection_counts = {}
    order = []
    for action, *details in trail:
        if action == "on":
            for tile in details:
                connection_counts[tile] = connection_counts.get(tile, 0) + 1
                if connection_counts[tile] == 2 and tile in open_tiles:
                    order.append(tile)
    return order

def trace_loop(forced):
    start = min(forced)
    loop = [start]
    previous, current = start, min(forced[start])
    while current != start:
        loop.append(current)
        previous, current = current, next(iter(forced[current] - {previous}))
    return loop

def calc(log, values, mode, draw=None):
    from grid import Grid, Point
    grid = Grid.from_text(values)
    sweeps = []
    if draw is not None:
        start_board = board_tiles(grid)

    def compare(other, pattern):
        for a, b in zip(other, pattern):
            if b == "#" and a != "#": return False
            elif b == "t" and a not in "|F7": return False
            elif b == "b" and a not in "|LJ": return False
            elif b == "l" and a not in "-LF": return False
            elif b == "r" and a not in "-J7": return False
        return True

    def to_str(cell):
        if cell == 0:
            return "#"
        else:
            return cell

    shapes = {
        frozenset("TB"): "|",
        frozenset("LR"): "-",
        frozenset("TL"): "J",
        frozenset("TR"): "L",
        frozenset("BR"): "F",
        frozenset("BL"): "7",
    }

    neighbors = [
        ("T",  0, -1, "|F7"),
        ("B",  0,  1, "|LJ"),
        ("L", -1,  0, "-FL"),
        ("R",  1,  0, "-J7"),
    ]

    directions = frozenset("TBLR")

    possible = []
    for x in grid.x_range():
        for y in grid.y_range():
            if grid[x, y] == ".":
                possible.append((x, y))


    while True:
        next_possible = []

        for x, y in possible:
            required = set()
            blocked = set()

            for d, dx, dy, connects in neighbors:
                c = to_str(grid[x + dx, y + dy])
                if c in connects:
                    required.add(d)
                elif c != ".":
                    blocked.add(d)

            temp = False

            if len(required) == 2:
                grid[x, y] = shapes[frozenset(required)]
            elif len(blocked) == 2:
                grid[x, y] = shapes[directions - blocked]
            else:
                temp = True

            if temp:
                next_possible.append((x, y))

        if len(next_possible) == len(possible):
            break
        if draw is not None:
            still_open = set(next_possible)
            sweeps.append((possible, {tile: grid[tile] for tile in possible if tile not in still_open}))
        possible = next_possible

    if draw is not None:
        part_one_time = board_print_time(grid)

    if mode == 2:
        from collections import deque
        from math import comb

        shapes = {
            "|": ((0, -1), (0, 1)),
            "-": ((-1, 0), (1, 0)),
            "F": ((0, 1), (1, 0)),
            "7": ((0, 1), (-1, 0)),
            "L": ((0, -1), (1, 0)),
            "J": ((0, -1), (-1, 0)),
        }

        cells = {
            (x, y)
            for x in grid.x_range()
            for y in grid.y_range()
            if grid[x, y] != "#"
        }

        n = len(cells)

        # Possible connections for each cell
        allowed = {}
        for x, y in cells:
            allowed[x, y] = {
                (x + dx, y + dy)
                for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0))
                if (x + dx, y + dy) in cells
            }

        # Required connections for each cell
        forced = {p: set() for p in cells}

        # Each path tracks its opposite endpoint and length.
        # Initially, every tile is a path of length one.
        end = {p: p for p in cells}
        size = {p: 1 for p in cells}

        todo = deque(cells)
        trail = []

        def forbid(p, q):
            if q in allowed[p]:
                allowed[p].remove(q)
                allowed[q].remove(p)

                trail.append(("off", p, q))
                todo.extend((p, q))

        def force(p, q):
            if q in forced[p]:
                return

            a, b = end[p], end[q]

            if a != q:
                # Merge the two paths.
                s, t = size[p], size[q]

                trail.append(("merge", a, b, p, q, s, t))

                end[a], end[b] = b, a
                size[a] = size[b] = s + t

            forced[p].add(q)
            forced[q].add(p)

            trail.append(("on", p, q))
            todo.extend((p, q))

            if a != q and size[a] < n:
                if b in allowed[a] and b not in forced[a]:
                    forbid(a, b)

        def propagate():
            while todo:
                p = todo.popleft()

                if len(forced[p]) == 2:
                    for q in allowed[p] - forced[p]:
                        forbid(p, q)

                elif len(allowed[p]) == 2:
                    for q in allowed[p] - forced[p]:
                        force(p, q)

        def rollback(mark):
            todo.clear()

            while len(trail) > mark:
                action, *args = trail.pop()

                if action == "on":
                    p, q = args
                    forced[p].remove(q)
                    forced[q].remove(p)

                elif action == "off":
                    p, q = args
                    allowed[p].add(q)
                    allowed[q].add(p)

                elif action == "merge":
                    a, b, p, q, s, t = args
                    end[a], end[b] = p, q
                    size[a], size[b] = s, t

        for x, y in cells:
            c = grid[x, y]

            if c in shapes:
                p = (x, y)
                wanted = {
                    (x + dx, y + dy)
                    for dx, dy in shapes[c]
                }

                for q in wanted:
                    force(p, q)

                for q in allowed[p] - wanted:
                    forbid(p, q)

        propagate()

        # If deduction alone isn't sufficient, try connections and
        # backtrack whenever a contradiction is discovered.
        stack = []

        while True:
            # Pick the tile with the fewest possible remaining shapes.
            p = min(
                (p for p in cells if len(forced[p]) < 2),
                key=lambda p: comb(
                    len(allowed[p]) - len(forced[p]),
                    2 - len(forced[p]),
                ),
                default=None,
            )

            if p is None:
                break

            q = min(allowed[p] - forced[p])

            stack.append((len(trail), p, q, False))

            while stack:
                mark, p, q, tried_on = stack.pop()

                rollback(mark)

                if not tried_on:
                    stack.append((mark, p, q, True))
                    force(p, q)
                else:
                    forbid(p, q)

                propagate()
                break

            else:
                raise ValueError("No single loop exists")

        # Convert the required connections back into trace characters.
        reverse = {
            frozenset(dirs): c
            for c, dirs in shapes.items()
        }

        for x, y in cells:
            grid[x, y] = reverse[frozenset(
                (qx - x, qy - y)
                for qx, qy in forced[x, y]
            )]

    total = board_print_time(grid)

    if draw is not None and mode == 2:
        draw_board(start_board, sweeps, decision_order(trail, set(possible)), trace_loop(forced), board_tiles(grid), (part_one_time, total), draw)

    return total

def draw_board(start_board, sweeps, decisions, loop, final_board, answers, draw):
    from PIL import Image, ImageDraw, ImageFont
    import math
    import os

    helpers = draw.get_helpers()

    frame_width, frame_height, supersample = 1920, 1080, 2
    view_left, view_top, view_size = 40, 40, 1000
    panel_left, row_height, text_height = 1100, 72, 62
    tile_pixels, sprite_scale, board_margin, full_tile_size = 28, 4, 2, 7
    start_hold_frames, end_hold_frames, pause_frames = 60, 150, 30
    first_sweep_frames, base_sweep_frames, sweep_frames_per_decade = 210, 20, 10
    zoom_start_frame, zoom_frames, close_view_size = 40, 150, 36
    decision_frames, pulse_frames, pulse_length = 360, 360, 600
    cool_frames, glow_steps = 24, 12
    bar_top, bar_height, bar_fill = 545, 140, 0.7

    background_color = (0, 0, 0)
    board_color = (10, 38, 26)
    pad_color = (36, 88, 60)
    chip_color = (20, 22, 26)
    chip_edge_color = (78, 82, 92)
    pin_color = (140, 140, 128)
    glow_color = (255, 255, 255)
    active_color = (255, 110, 60)
    done_color = (90, 230, 110)
    text_color = (255, 255, 255)
    dim_color = (100, 100, 100)
    ghost_color = (28, 28, 28)
    future_color = (40, 40, 40)
    lit_tint = (255, 246, 224)

    def blend(start_color, end_color, amount):
        return tuple(round(start + (end - start) * amount) for start, end in zip(start_color, end_color))

    def fade(value, start, end):
        return max(0, min(1, (value - start) / (end - start)))

    category_colors = {
        "intact": (200, 132, 66),
        "part one": (182, 188, 198),
        "part two": (82, 204, 196),
    }
    lit_colors = {category: blend(color, lit_tint, 0.45) for category, color in category_colors.items()}
    loop_swatch_color = blend(category_colors["intact"], lit_tint, 0.7)

    width = max(x_pos for x_pos, y_pos in final_board) + 1
    height = max(y_pos for x_pos, y_pos in final_board) + 1
    intact_tiles = [tile for tile, shape in start_board.items() if shape in TRACE_DIRECTIONS]
    part_one_tiles = {tile for possible, solved in sweeps for tile in solved}
    part_one_total = len(part_one_tiles)
    sweep_sizes = [len(solved) for possible, solved in sweeps]

    def category(tile):
        if start_board[tile] in TRACE_DIRECTIONS:
            return "intact"
        return "part one" if tile in part_one_tiles else "part two"

    sprite_cache = {}
    def tile_sprite(shape, color):
        key = (shape, color)
        if key not in sprite_cache:
            big = tile_pixels * sprite_scale
            middle = big / 2
            sprite = Image.new("RGB", (big, big), board_color)
            sprite_drawer = ImageDraw.Draw(sprite)
            ring = big * 0.24
            sprite_drawer.ellipse((middle - ring, middle - ring, middle + ring, middle + ring), outline=pad_color, width=round(big * 0.07))
            if shape in TRACE_DIRECTIONS:
                half_width = big * 0.17
                for step_x, step_y in TRACE_DIRECTIONS[shape]:
                    end_x, end_y = middle + step_x * middle, middle + step_y * middle
                    sprite_drawer.rectangle((
                        min(middle, end_x) - half_width * (step_x == 0),
                        min(middle, end_y) - half_width * (step_y == 0),
                        max(middle, end_x) + half_width * (step_x == 0) - 1,
                        max(middle, end_y) + half_width * (step_y == 0) - 1,
                    ), color)
                sprite_drawer.ellipse((middle - half_width, middle - half_width, middle + half_width, middle + half_width), color)
            sprite_cache[key] = sprite.reduce(sprite_scale)
        return sprite_cache[key]

    state = Image.new("RGB", ((width + 2 * board_margin) * tile_pixels, (height + 2 * board_margin) * tile_pixels), background_color)
    state_drawer = ImageDraw.Draw(state)

    def tile_corner(tile):
        return (tile[0] + board_margin) * tile_pixels, (tile[1] + board_margin) * tile_pixels

    def is_chip(tile):
        return start_board.get(tile) == "#"

    def paint_chip(tile):
        left, top = tile_corner(tile)
        inset = round(tile_pixels * 0.16)
        west, east, north, south = (
            0 if is_chip((tile[0] + step_x, tile[1] + step_y)) else inset
            for step_x, step_y in ((-1, 0), (1, 0), (0, -1), (0, 1))
        )
        right, bottom = left + tile_pixels - 1, top + tile_pixels - 1
        box_left, box_top, box_right, box_bottom = left + west, top + north, right - east, bottom - south
        state_drawer.rectangle((box_left, box_top, box_right, box_bottom), chip_color)
        for fraction in (0.3, 0.7):
            pin_x, pin_y = left + round(tile_pixels * fraction), top + round(tile_pixels * fraction)
            if west:
                state_drawer.rectangle((left + 1, pin_y - 1, box_left - 1, pin_y + 1), pin_color)
            if east:
                state_drawer.rectangle((box_right + 1, pin_y - 1, right - 1, pin_y + 1), pin_color)
            if north:
                state_drawer.rectangle((pin_x - 1, top + 1, pin_x + 1, box_top - 1), pin_color)
            if south:
                state_drawer.rectangle((pin_x - 1, box_bottom + 1, pin_x + 1, bottom - 1), pin_color)
        if west:
            state_drawer.line((box_left, box_top, box_left, box_bottom), chip_edge_color, 2)
        if east:
            state_drawer.line((box_right, box_top, box_right, box_bottom), chip_edge_color, 2)
        if north:
            state_drawer.line((box_left, box_top, box_right, box_top), chip_edge_color, 2)
        if south:
            state_drawer.line((box_left, box_bottom, box_right, box_bottom), chip_edge_color, 2)

    border = tile_pixels // 2
    board_left, board_top = tile_corner((0, 0))
    board_right, board_bottom = tile_corner((width, height))
    state_drawer.rounded_rectangle((board_left - border, board_top - border, board_right + border - 1, board_bottom + border - 1), radius=border, fill=board_color)
    for tile, shape in start_board.items():
        if shape == "#":
            paint_chip(tile)
        else:
            state.paste(tile_sprite(shape, category_colors["intact"]), tile_corner(tile))

    frame_number = 0
    glowing = {}
    def solder(tile, shape, final_color):
        glowing[tile] = (frame_number, shape, final_color)

    def refresh_glow():
        for tile, (start, shape, final_color) in list(glowing.items()):
            amount = round(fade(frame_number - start, 0, cool_frames) * glow_steps) / glow_steps
            state.paste(tile_sprite(shape, blend(glow_color, final_color, amount)), tile_corner(tile))
            if amount >= 1:
                del glowing[tile]

    full_view = (width / 2, height / 2, view_size / full_tile_size)
    close_view = (close_view_size / 2 - 1, close_view_size / 2 - 1, close_view_size)

    def zoom_view(start, end, amount):
        (start_x, start_y, start_size), (end_x, end_y, end_size) = start, end
        fixed_x = start_x + (end_x - start_x) * start_size / (start_size - end_size)
        fixed_y = start_y + (end_y - start_y) * start_size / (start_size - end_size)
        size = math.exp(math.log(start_size) + (math.log(end_size) - math.log(start_size)) * draw.ease(amount))
        return (fixed_x + (start_x - fixed_x) * size / start_size, fixed_y + (start_y - fixed_y) * size / start_size, size)

    canvas_size = view_size * supersample
    segment_font_name = os.path.join("Helpers", "Font-DSEG14Classic-Bold.ttf")
    counter_digits = len(str(answers[1]))
    test_font = ImageFont.truetype(segment_font_name, 100)
    counter_size = int(100 * (frame_width - panel_left - view_left) * supersample / test_font.getlength("~" * counter_digits))
    counter_font = ImageFont.truetype(segment_font_name, counter_size)
    title_font = helpers["get_font"](44 * supersample / 1.5)
    subtitle_font = helpers["get_font"](24 * supersample / 1.5)
    row_font = helpers["get_font"](text_height * 0.3 * supersample / 1.5)
    label_font = helpers["get_font"](text_height * 0.45 * supersample / 1.5)

    progress = {
        "sweep": None,
        "part one solved": 0,
        "part one time": sum(print_time(start_board[tile], *tile) for tile in intact_tiles),
        "part two decided": 0,
        "part two time": None,
        "lit": 0,
    }

    def panel_rows():
        sweep = progress["sweep"]
        if sweep is None:
            part_one_title = "Part 1: sweeps"
        elif sweep < len(sweeps):
            part_one_title = f"Part 1: sweep {sweep + 1} of {len(sweeps)}"
        else:
            part_one_title = f"Part 1: {len(sweeps)} sweeps"
        return [
            (category_colors["intact"], "Intact traces", ""),
            (category_colors["part one"], part_one_title, ""),
            (category_colors["part two"], "Part 2: propagation", ""),
            (loop_swatch_color, "The closed loop", ""),
        ]

    def draw_panel(frame_drawer, stage):
        pixel_left = panel_left * supersample
        frame_drawer.text((pixel_left, view_top * supersample), DAY_DESC, text_color, font=title_font, anchor="la")
        frame_drawer.text((pixel_left, (view_top + 66) * supersample), "Repairing the soft-serve machine's board", dim_color, font=subtitle_font, anchor="la")
        for row, (swatch_color, title, detail) in enumerate(panel_rows()):
            row_top = (view_top + 130 + row * row_height) * supersample
            swatch = int(row_height * 0.8) * supersample
            row_left = (panel_left + 30) * supersample
            current = row == stage
            if current:
                middle = row_top + swatch / 2
                frame_drawer.polygon([(pixel_left, middle - 8 * supersample), (pixel_left, middle + 8 * supersample), (pixel_left + 14 * supersample, middle)], text_color)
            frame_drawer.rectangle((row_left, row_top, row_left + swatch, row_top + swatch), swatch_color if current else blend(swatch_color, background_color, 0.6))
            color = text_color if current else dim_color
            frame_drawer.text((row_left + swatch + 20 * supersample, row_top), title, color, font=label_font, anchor="la")
            frame_drawer.text((row_left + swatch + 20 * supersample, row_top + swatch), detail, color, font=row_font, anchor="ld")

        chart_width = frame_width - view_left - panel_left
        slot = chart_width / len(sweeps)
        frame_drawer.text((pixel_left, (bar_top - 45) * supersample), "Tiles forced per sweep", text_color, font=label_font, anchor="ls")
        largest = math.log10(max(sweep_sizes) + 1)
        sweep = progress["sweep"]
        for index, size in enumerate(sweep_sizes):
            bar = bar_height * math.log10(size + 1) / largest
            bar_left = (panel_left + index * slot) * supersample
            bar_right = bar_left + slot * bar_fill * supersample
            bar_bottom = (bar_top + bar_height) * supersample
            if sweep is None or index > sweep:
                color = future_color
            elif index == sweep:
                color = text_color
                frame_drawer.text(((bar_left + bar_right) / 2, bar_bottom - bar * supersample - 8 * supersample), f"{size:,}", text_color, font=row_font, anchor="md")
            else:
                color = category_colors["part one"]
            frame_drawer.rectangle((bar_left, bar_bottom - bar * supersample, bar_right, bar_bottom), color)
        frame_drawer.text((pixel_left, (bar_top + bar_height + 30) * supersample), f"Real counts, on a log scale: {max(sweep_sizes):,} down to {sweep_sizes[-1]:,}", dim_color, font=row_font, anchor="ls")

        def draw_counter(baseline, label, value, answer):
            frame_drawer.text((pixel_left, baseline - counter_size - 16 * supersample), label, text_color, font=label_font, anchor="ls")
            frame_drawer.text((pixel_left, baseline), "~" * counter_digits, ghost_color, font=counter_font, anchor="ls")
            if value is not None:
                frame_drawer.text((pixel_left, baseline), str(value).rjust(counter_digits, "!"), done_color if value == answer else text_color, font=counter_font, anchor="ls")

        lower_baseline = (frame_height - view_top) * supersample
        upper_baseline = lower_baseline - counter_size - 60 * supersample
        draw_counter(upper_baseline, "Part 1 print time (\xb5s)", progress["part one time"], answers[0])
        draw_counter(lower_baseline, "Part 2 print time (\xb5s)", progress["part two time"], answers[1])

    loop_path = loop + [loop[0]]

    def draw_pulse(overlay_drawer, to_pixels, scale, head):
        head_index = int(head)
        first_index = max(0, head_index - pulse_length)
        chunk = 20
        for chunk_start in range(first_index, head_index + 1, chunk):
            chunk_end = min(head_index + 1, chunk_start + chunk + 1)
            points = [to_pixels(*loop_path[index]) for index in range(chunk_start, chunk_end)]
            if len(points) < 2:
                continue
            amount = (head - chunk_start) / pulse_length
            line_width = max(2, round(scale * (0.4 - 0.25 * amount)))
            overlay_drawer.line(points, blend(active_color, glow_color, min(1, amount * 4)), width=line_width, joint="curve")
        head_x, head_y = to_pixels(*loop_path[min(len(loop_path) - 1, head_index)])
        radius = max(6 * supersample, scale * 0.6)
        overlay_drawer.ellipse((head_x - radius, head_y - radius, head_x + radius, head_y + radius), active_color, background_color, supersample)

    def save_scene(view, stage, scan_tile=None, pulse_head=None):
        nonlocal frame_number
        refresh_glow()
        center_x, center_y, size = view
        left, top = center_x - size / 2, center_y - size / 2
        box = tuple((value + board_margin) * tile_pixels for value in (left, top, left + size, top + size))
        board_view = state.resize((canvas_size, canvas_size), Image.Resampling.BOX, box=box)
        overlay_drawer = ImageDraw.Draw(board_view)
        scale = canvas_size / size

        def to_pixels(tile_x, tile_y):
            return (tile_x + 0.5 - left) * scale, (tile_y + 0.5 - top) * scale

        if scan_tile is not None:
            scan_x, scan_y = to_pixels(*scan_tile)
            line_width = max(2, round(scale * 0.1))
            overlay_drawer.line((scan_x, (-0.5 - top) * scale, scan_x, (height - 0.5 - top) * scale), blend(active_color, board_color, 0.5), line_width)
            half = scale / 2
            overlay_drawer.rectangle((scan_x - half, scan_y - half, scan_x + half, scan_y + half), outline=active_color, width=max(2, round(scale * 0.12)))
        if pulse_head is not None:
            draw_pulse(overlay_drawer, to_pixels, scale, pulse_head)

        frame, frame_drawer = helpers["new_frame"](frame_width * supersample, frame_height * supersample, background_color)
        frame.paste(board_view, (view_left * supersample, view_top * supersample))
        draw_panel(frame_drawer, stage)
        helpers["save_frame"](frame.reduce(supersample), frame_drawer)
        frame_number += 1
        if frame_number % 100 == 0:
            print(f"Working on frame {frame_number}...")

    for frame in range(start_hold_frames):
        save_scene(close_view, 0)

    for sweep_index, (possible, solved) in enumerate(sweeps):
        progress["sweep"] = sweep_index
        if sweep_index == 0:
            sweep_frames = first_sweep_frames
        else:
            sweep_frames = base_sweep_frames + round(sweep_frames_per_decade * math.log10(len(solved)))
        ordered = [(index, tile) for index, tile in enumerate(possible) if tile in solved]
        revealed = 0
        for frame in range(1, sweep_frames + 1):
            head_index = len(possible) * frame / sweep_frames
            while revealed < len(ordered) and ordered[revealed][0] < head_index:
                tile = ordered[revealed][1]
                solder(tile, solved[tile], category_colors["part one"])
                progress["part one solved"] += 1
                progress["part one time"] += print_time(solved[tile], *tile)
                revealed += 1
            if sweep_index == 0:
                view = zoom_view(close_view, full_view, fade(frame, zoom_start_frame, zoom_start_frame + zoom_frames))
            else:
                view = full_view
            save_scene(view, 1, scan_tile=possible[min(len(possible) - 1, int(head_index))])
    if progress["part one time"] != answers[0]:
        raise Exception("The sweeps don't add up to the part 1 answer!")

    progress["sweep"] = len(sweeps)
    for frame in range(pause_frames):
        save_scene(full_view, 1)

    progress["part two time"] = answers[0]
    for frame in range(1, decision_frames + 1):
        target = len(decisions) * frame // decision_frames
        while progress["part two decided"] < target:
            tile = decisions[progress["part two decided"]]
            solder(tile, final_board[tile], category_colors["part two"])
            progress["part two decided"] += 1
            progress["part two time"] += print_time(final_board[tile], *tile)
        save_scene(full_view, 2)
    if progress["part two time"] != answers[1]:
        raise Exception("The decisions don't add up to the part 2 answer!")

    for frame in range(pause_frames):
        save_scene(full_view, 2)

    for frame in range(1, pulse_frames + 1):
        head = len(loop) * draw.ease(frame / pulse_frames)
        while progress["lit"] < len(loop) and progress["lit"] <= head:
            tile = loop[progress["lit"]]
            solder(tile, final_board[tile], lit_colors[category(tile)])
            progress["lit"] += 1
        save_scene(full_view, 3, pulse_head=head if frame < pulse_frames else None)

    for frame in range(cool_frames + 1):
        save_scene(full_view, 3)
    helpers["copy_last_frame"](end_hold_frames - cool_frames - 1)

def test(log):
    values = log.decode_values("""
..........
.|.F..|...
..|....-..
...L.F-..J
L...#...-.
.....-...|
..7#L..|..
|.........
..||..-.-.
..........
    """)

    log.test(calc(log, values, 1), '1853455')
    log.test(calc(log, values, 2), '2663193')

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
