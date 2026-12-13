#!/usr/bin/env python3

DAY_NUM = 10
DAY_DESC = 'Day 10: Icy Expanse'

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
    # from parsers import get_ints, get_floats
    from grid import Grid, Point
    grid = Grid.from_text(values)

    robots = [[]]
    targets = [set()]
    cells = [set()]

    for y in grid.y_range():
        all_empty = True
        for x in grid.x_range():
            empty = False
            if grid[x, y] == "#":
                pass # crystal
            elif grid[x, y] == ".":
                # cell
                cells[-1].add(Point(x, y))
            elif grid[x, y] == "@":
                robots[-1].append(Point(x, y))
            elif grid[x, y] == "S":
                targets[-1].add(Point(x, y))
                cells[-1].add(Point(x, y))
            else:
                empty = True
            if not empty:
                all_empty = False
        if all_empty:
            robots.append([])
            targets.append(set())
            cells.append(set())

    ret = 1

    if mode == 1:
        for robot, target, cell in zip(robots, targets, cells):
            total = 0
            for cur in robot:
                used = set([cur])
                todo = [[cur, 0]]
                while len(todo) > 0:
                    cur, count = todo.pop(0)
                    for pt in Grid.get_dirs(2, diagonal=False, as_point=True):
                        pt += cur
                        if pt not in used and pt in cell:
                            used.add(pt)
                            if pt in target:
                                total += count + 1
                                todo.clear()
                                break
                            else:
                                todo.append((pt, count + 1))
            ret *= total
    else:
        dirs = list(Grid.get_dirs(2, diagonal=False, as_point=True))
        solved = []
        for robot, target, cell in zip(robots, targets, cells):
            if robot:
                steps, path = solve_broadcast(robot, target, cell, dirs)
                ret *= steps
                solved.append((robot, target, cell, path))
        if draw is not None:
            draw_regions(solved, dirs, draw)

    return ret

def solve_broadcast(robots, targets, cells, dirs):
    from collections import deque
    from itertools import combinations
    from array import array
    import heapq

    big_number = 1 << 30
    dir_count = len(dirs)
    walkable = cells | set(robots)

    moves, back_moves, goals = [], [], []
    claimed = set()
    for robot in robots:
        area, lookup = [robot], {robot: 0}
        for pos in area:
            for step in dirs:
                nxt = pos + step
                if nxt in walkable and nxt not in lookup:
                    lookup[nxt] = len(area)
                    area.append(nxt)
        claimed.update(area)

        size = len(area)
        area_moves = [[lookup.get(pos + step, idx) for idx, pos in enumerate(area)] for step in dirs]
        area_back = [[[] for _ in range(size)] for _ in range(dir_count)]
        for dir_idx in range(dir_count):
            for src, dest in enumerate(area_moves[dir_idx]):
                area_back[dir_idx][dest].append(src)
        moves.append(area_moves)
        back_moves.append(area_back)
        goals.append([lookup[pos] for pos in area if pos in targets])

    def pair_table(first, second):
        size_a, size_b = len(moves[first][0]), len(moves[second][0])
        dist = array('i', [big_number]) * (size_a * size_b)
        queue = deque()
        for pos_a in goals[first]:
            for pos_b in goals[second]:
                dist[pos_a * size_b + pos_b] = 0
                queue.append((pos_a, pos_b))
        while queue:
            pos_a, pos_b = queue.popleft()
            next_dist = dist[pos_a * size_b + pos_b] + 1
            for dir_idx in range(dir_count):
                for prev_a in back_moves[first][dir_idx][pos_a]:
                    for prev_b in back_moves[second][dir_idx][pos_b]:
                        key = prev_a * size_b + prev_b
                        if dist[key] == big_number:
                            dist[key] = next_dist
                            queue.append((prev_a, prev_b))
        return dist, size_b

    pairs = list(combinations(range(len(robots)), 2)) or [(0, 0)]
    tables = [(first, second) + pair_table(first, second) for first, second in pairs]

    def heuristic(state):
        return max(dist[state[first] * width + state[second]] for first, second, dist, width in tables)

    start = tuple(0 for _ in robots)
    start_h = heuristic(start)
    best = {start: 0}
    parents = {start: None}
    heap = [(start_h, 0, start)]
    while heap:
        est, neg_cost, state = heapq.heappop(heap)
        cost = -neg_cost
        if cost != best[state]:
            continue
        if est == cost:
            path = []
            while parents[state] is not None:
                state, dir_idx = parents[state]
                path.append(dir_idx)
            path.reverse()
            return cost, path
        next_cost = cost + 1
        for dir_idx in range(dir_count):
            next_state = tuple(moves[robot][dir_idx][pos] for robot, pos in enumerate(state))
            if next_state == state or next_cost >= best.get(next_state, big_number):
                continue
            next_h = heuristic(next_state)
            if next_h >= big_number:
                continue
            best[next_state] = next_cost
            parents[next_state] = (state, dir_idx)
            heapq.heappush(heap, (next_cost + next_h, -next_cost, next_state))

def draw_regions(regions, dirs, draw):
    from PIL import ImageDraw, ImageFont
    from grid import Point
    import math
    import os

    helpers = draw.get_helpers()

    frame_width, frame_height, supersample = 1920, 1080, 2
    frames_per_step, start_hold_frames, end_hold_frames = 5, 60, 150
    label_rows, stack_gap, column_gap, footer_rows = 4, 2, 4, 7
    robot_radius, bump_distance, bump_flash, trail_width = 0.38, 0.3, 0.6, 0.2

    background_color = (0, 0, 0)
    line_color = (50, 50, 50)
    crystal_color = (110, 150, 210)
    ice_color = (20, 28, 40)
    shelter_color = (150, 120, 30)
    robot_color = (255, 110, 60)
    safe_color = (90, 230, 110)
    ghost_color = (28, 28, 28)
    text_color = (255, 255, 255)
    flash_color = (255, 255, 255)
    trail_color = (170, 170, 170)

    walkables = [cells | set(robots) for robots, targets, cells, path in regions]
    bounds = [(
        min(point.x for point in walkable) - 1,
        min(point.y for point in walkable) - 1,
        max(point.x for point in walkable) + 1,
        max(point.y for point in walkable) + 1,
    ) for walkable in walkables]
    sizes = [(right - left + 1, bottom - top + 1) for left, top, right, bottom in bounds]
    step_counts = [len(path) for robots, targets, cells, path in regions]
    final_product = math.prod(step_counts)

    anchor = max(range(len(regions)), key=lambda index: sizes[index][0] * sizes[index][1])
    anchor_rows = sizes[anchor][1] + label_rows
    main_column, side_column = [anchor], []
    side_rows = -stack_gap
    for index in sorted(range(len(regions)), key=lambda index: sizes[index][0]):
        if index != anchor:
            stacked_rows = side_rows + stack_gap + sizes[index][1] + label_rows
            if stacked_rows <= anchor_rows:
                side_column.append(index)
                side_rows = stacked_rows
            else:
                main_column.append(index)

    main_width = max(sizes[index][0] for index in main_column)
    side_width = max((sizes[index][0] for index in side_column), default=0)
    placement = {}
    row = 0
    for index in main_column:
        placement[index] = ((main_width - sizes[index][0]) // 2, row)
        row += sizes[index][1] + label_rows + stack_gap
    footer_row = row - stack_gap
    total_rows = footer_row + footer_rows
    total_columns = main_width
    if side_column:
        total_columns += column_gap + side_width
        spacing = stack_gap + (anchor_rows - side_rows) // max(1, len(side_column) - 1)
        row = 0
        for index in side_column:
            placement[index] = (main_width + column_gap + (side_width - sizes[index][0]) // 2, row)
            row += sizes[index][1] + label_rows + spacing

    pitch = int(min(frame_width * 0.95 / total_columns, frame_height * 0.95 / total_rows))
    offset_x = (frame_width - total_columns * pitch) // 2
    offset_y = (frame_height - total_rows * pitch) // 2
    cell_size, line_size = pitch * supersample, supersample

    segment_font_name = os.path.join("Helpers", "Font-DSEG14Classic-Bold.ttf")
    counter_size, footer_size = int(cell_size * 2.4), int(cell_size * 3)
    counter_font = ImageFont.truetype(segment_font_name, counter_size)
    footer_font = ImageFont.truetype(segment_font_name, footer_size)
    symbol_font = helpers["get_font"](footer_size)

    def layout_pixels(column, row):
        return (offset_x + column * pitch) * supersample, (offset_y + row * pitch) * supersample

    def cell_pixels(index, grid_x, grid_y):
        column, row = placement[index]
        left, top = bounds[index][:2]
        return layout_pixels(column + grid_x - left, row + grid_y - top)

    def fill_cell(drawer, index, point, color):
        pixel_x, pixel_y = cell_pixels(index, point.x, point.y)
        drawer.rectangle((pixel_x + line_size, pixel_y + line_size, pixel_x + cell_size - 1, pixel_y + cell_size - 1), color)

    def cell_center(index, point):
        pixel_x, pixel_y = cell_pixels(index, point.x, point.y)
        return pixel_x + (cell_size + line_size) / 2, pixel_y + (cell_size + line_size) / 2

    def draw_trail(drawer, index, start, end):
        start_x, start_y = cell_center(index, start)
        end_x, end_y = cell_center(index, end)
        half_width = cell_size * trail_width / 2
        drawer.rectangle((
            min(start_x, end_x) - half_width,
            min(start_y, end_y) - half_width,
            max(start_x, end_x) + half_width,
            max(start_y, end_y) + half_width,
        ), trail_color)

    def blend(start_color, end_color, amount):
        return tuple(round(start + (end - start) * amount) for start, end in zip(start_color, end_color))

    def direction_at(path, step):
        return dirs[path[step]] if step < len(path) else Point(0, 0)

    def draw_digits(drawer, pixel_x, baseline, text, font, color):
        drawer.text((pixel_x, baseline), "~" * len(text), ghost_color, font=font, anchor="ls")
        drawer.text((pixel_x, baseline), text, color, font=font, anchor="ls")

    def draw_counter(drawer, index, count):
        left, top, right, bottom = bounds[index]
        start_x, label_top = cell_pixels(index, left, bottom + 1)
        end_x, _ = cell_pixels(index, right + 1, bottom + 1)
        text = str(count).rjust(len(str(step_counts[index])), "!")
        pixel_x = (start_x + end_x - counter_font.getlength(text)) / 2
        baseline = label_top + (label_rows * cell_size + counter_size) / 2
        draw_digits(drawer, pixel_x, baseline, text, counter_font, safe_color if count == step_counts[index] else text_color)

    def draw_footer(drawer, counts):
        parts = []
        for index, count in enumerate(counts):
            if index > 0:
                parts.append((" \xd7 ", symbol_font, text_color))
            parts.append((str(count).rjust(len(str(step_counts[index])), "!"), footer_font, safe_color if count == step_counts[index] else text_color))
        parts.append((" = ", symbol_font, text_color))
        parts.append((str(math.prod(counts)).rjust(len(str(final_product)), "!"), footer_font, safe_color if counts == step_counts else text_color))
        _, footer_top = layout_pixels(0, footer_row)
        baseline = footer_top + (footer_rows * cell_size + footer_size) / 2
        pixel_x = (frame_width * supersample - sum(font.getlength(text) for text, font, color in parts)) / 2
        for text, font, color in parts:
            if font is footer_font:
                draw_digits(drawer, pixel_x, baseline, text, font, color)
            else:
                drawer.text((pixel_x, baseline), text, color, font=font, anchor="ls")
            pixel_x += font.getlength(text)

    background, background_drawer = helpers["new_frame"](frame_width * supersample, frame_height * supersample, background_color)
    for index, (robots, targets, cells, path) in enumerate(regions):
        left, top, right, bottom = bounds[index]
        start_x, start_y = cell_pixels(index, left, top)
        end_x, end_y = cell_pixels(index, right + 1, bottom + 1)
        background_drawer.rectangle((start_x, start_y, end_x + line_size - 1, end_y + line_size - 1), line_color)
        for grid_y in range(top, bottom + 1):
            for grid_x in range(left, right + 1):
                point = Point(grid_x, grid_y)
                if point in targets:
                    fill_cell(background_drawer, index, point, shelter_color)
                elif point in walkables[index]:
                    fill_cell(background_drawer, index, point, ice_color)
                else:
                    fill_cell(background_drawer, index, point, crystal_color)

    positions = [list(robots) for robots, targets, cells, path in regions]

    def save_scene(step, sub_frame):
        progress = sub_frame / frames_per_step
        frame = background.copy()
        drawer = ImageDraw.Draw(frame)
        robot_spots = []
        for index, (robots, targets, cells, path) in enumerate(regions):
            direction = direction_at(path, step)
            for robot in positions[index]:
                destination = robot + direction
                if destination in walkables[index]:
                    shift = progress
                else:
                    impact = math.sin(math.pi * progress)
                    fill_cell(drawer, index, destination, blend(crystal_color, flash_color, impact * bump_flash))
                    shift = impact * bump_distance
                    destination = robot
                location = Point(robot.x + direction.x * shift, robot.y + direction.y * shift)
                if destination != robot:
                    draw_trail(drawer, index, robot, location)
                safety = (robot in targets) * (1 - progress) + (destination in targets) * progress
                robot_spots.append((index, location, blend(robot_color, safe_color, safety)))
        for index, location, color in robot_spots:
            center_x, center_y = cell_center(index, location)
            radius = cell_size * robot_radius
            drawer.ellipse((center_x - radius, center_y - radius, center_x + radius, center_y + radius), color, background_color, line_size)
        counts = [min(step_count, step + sub_frame // frames_per_step) for step_count in step_counts]
        for index, count in enumerate(counts):
            draw_counter(drawer, index, count)
        draw_footer(drawer, counts)
        helpers["save_frame"](frame.reduce(supersample), drawer)

    total_steps = max(step_counts)
    total_frames = total_steps * frames_per_step + 1
    save_scene(0, 0)
    helpers["copy_last_frame"](start_hold_frames - 1)
    for step in range(total_steps):
        for sub_frame in range(1, frames_per_step + 1):
            frame_number = step * frames_per_step + sub_frame + 1
            if frame_number % 100 == 0:
                print(f"Working on frame {frame_number} of {total_frames}...")
            save_scene(step, sub_frame)
        for index, (robots, targets, cells, path) in enumerate(regions):
            direction = direction_at(path, step)
            moved = []
            for robot in positions[index]:
                destination = robot + direction
                if destination != robot and destination in walkables[index]:
                    draw_trail(background_drawer, index, robot, destination)
                    robot = destination
                moved.append(robot)
            positions[index] = moved
    helpers["copy_last_frame"](end_hold_frames)

def test(log):
    values = log.decode_values("""
###################
#@#...#@....#@....#
#.#.#.#.###.#.#####
#...#.#.#.#.#.#...#
#.#####.#.#.#.#.#.#
#....S#...#S#...#S#
###################

#########################
#@..#.#@....#@..#.#@....#
#.###.#.#####.#.#.#####.#
#.....#.#...#.#.#.#.#...#
#####.#.#.###.###.#.#.###
#....S#....S#....S#....S#
#########################

#########################
#@..#...#@....#.#@......#
#.#.#.#.#.#####.#.#.#####
#.#...#.#.#.....#.#.....#
#.#######.#.###.#.#####.#
#...#...#.#...#.#.#...#.#
#.#.#.###.###.#.#.###.#.#
#.#....S#.....#S#...#..S#
#########################

    """)

    log.test(calc(log, values, 1), '48384')
    log.test(calc(log, values, 2), '11424')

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
