#!/usr/bin/env python3

DAY_NUM = 6
DAY_DESC = 'Day 6: Obscured Airfield'

ANCHOR_IDS = ("1", "2", "3")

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

def orient_grid(grid, anchors, wanted_id, tried):
    from grid import Point
    ta, tb, tc = (Point(*anchor) for anchor in anchors)
    for flip_x_pass in range(2):
        for flip_y_pass in range(2):
            for turn in range(4):
                reverse = {key: (x_pos, y_pos) for (x_pos, y_pos), key in grid.grid.items()}
                first, second, third = (Point(reverse[anchor_id]) for anchor_id in ANCHOR_IDS)
                offsets = [ta - first, tb - second, tc - third]
                if tried is not None:
                    tried.append((reverse, offsets))
                if offsets[0] == offsets[1] == offsets[2]:
                    target = Point(reverse[wanted_id])
                    pt = target + offsets[0]
                    return f"{pt.x},{pt.y}"
                grid.rotate()
            grid.flip_y()
        grid.flip_x()
    return 0

def calc(log, values, mode, anchors=((47, 30), (29, 59), (56, 35)), wanted_id='2026', draw=None):
    from grid import Grid
    grid = Grid()

    from collections import defaultdict
    connects = defaultdict(set)

    for row in values:
        a, b = row.split("-")
        for c in b.split(","):
            connects[a].add(c)
            connects[c].add(a)

    corner = None
    for pt, other in connects.items():
        if len(other) == 2:
            corner = pt
            break

    grid[0, 0] = corner
    placed = [(corner, 0, 0, "edge")]
    x_pos, y_pos = 0, 0
    step_x, step_y = 1, 0
    used = set([corner])
    top = list()
    while True:
        old_point = grid[x_pos, y_pos]
        x_pos += step_x
        y_pos += step_y
        if (x_pos, y_pos) == (0, 0):
            break
        for pt, other in connects.items():
            if pt not in used:
                if len(other) in {2, 3}:
                    if old_point in other:
                        used.add(pt)
                        grid[x_pos, y_pos] = pt
                        placed.append((pt, x_pos, y_pos, "edge"))
                        if step_x == 1:
                            top.append((pt, x_pos, y_pos))
                        if len(other) == 2:
                            if step_x == 1:
                                step_x = 0
                                step_y = 1
                            elif step_y == 1:
                                step_x = -1
                                step_y = 0
                            elif step_x == -1:
                                step_x = 0
                                step_y = -1
                        break

    while len(top) > 0:
        top_pt, top_x, top_y = top.pop(0)
        for pt, other in connects.items():
            if pt not in used:
                if top_pt in other:
                    grid[top_x, top_y + 1] = pt
                    used.add(pt)
                    top.append((pt, top_x, top_y + 1))
                    placed.append((pt, top_x, top_y + 1, "fill"))

    center = grid[grid.width() // 2, grid.height() // 2]
    tried = [] if draw is not None else None
    ret = 0
    if mode == 1:
        ret = center
    elif mode == 2:
        ret = orient_grid(grid, anchors, wanted_id, tried)

    if draw is not None:
        draw_airfield(connects, placed, center, tried if mode == 2 else [], anchors, wanted_id, ret, draw)
    return ret

def draw_airfield(connects, placed, center, tried, anchors, wanted_id, answer, draw):
    from PIL import Image, ImageDraw, ImageFont
    import colorsys
    import math
    import os
    import random

    helpers = draw.get_helpers()

    frame_width, frame_height, supersample = 1920, 1080, 2
    view_left, view_top, view_size = 40, 40, 1000
    panel_left, row_height = 1100, 62
    start_hold_frames, seek_frames, end_hold_frames = 60, 50, 150
    edge_frames, fill_frames, flight_frames, landing_frames = 240, 840, 18, 15
    flash_frames, flash_hold_frames, zoom_frames = 75, 30, 60
    turn_frames, check_frames, verdict_frames, miss_hold_frames, fade_frames = 36, 30, 20, 15, 12
    fit_hold_frames, slide_frames, marker_frames = 20, 50, 40
    light_radius, loose_radius, wire_width, ring_radius = 0.2, 0.13, 0.08, 1.1
    thumb_size, thumb_gap, thumb_columns, thumb_slots = 124, 16, 4, 8

    background_color = (0, 0, 0)
    loose_color = (120, 120, 150)
    loose_wire_color = (38, 38, 52)
    taut_wire_color = (110, 110, 135)
    active_color = (255, 110, 60)
    highlight_color = (255, 255, 255)
    target_color = (192, 192, 255)
    done_color = (90, 230, 110)
    miss_color = (230, 80, 70)
    text_color = (255, 255, 255)
    dim_color = (100, 100, 100)
    ghost_color = (28, 28, 28)
    box_color = (14, 14, 18)

    def blend(start_color, end_color, amount):
        return tuple(round(start + (end - start) * amount) for start, end in zip(start_color, end_color))

    def fade(value, start, end):
        return max(0, min(1, (value - start) / (end - start)))

    def hsv_color(hue):
        return tuple(round(value * 255) for value in colorsys.hsv_to_rgb(hue, 0.55, 0.7))

    stage_colors = {"edge": hsv_color(0.58), "fill": hsv_color(0.13)}
    stage_wire_colors = {stage: blend(color, background_color, 0.5) for stage, color in stage_colors.items()}

    lights = [light for light, x_pos, y_pos, stage in placed]
    homes = {light: (x_pos, y_pos) for light, x_pos, y_pos, stage in placed}
    stages = {light: stage for light, x_pos, y_pos, stage in placed}
    at_spot = {spot: light for light, spot in homes.items()}
    wires = sorted({tuple(sorted((light, other))) for light in connects for other in connects[light]}, key=lambda wire: (homes[wire[0]], homes[wire[1]]))
    grid_last = max(max(spot) for spot in homes.values())
    edge_lights = [light for light in lights if stages[light] == "edge"]
    fill_lights = [light for light in lights if stages[light] == "fill"]
    row_length = max(1, len({homes[light][0] for light in fill_lights}))

    randomizer = random.Random(6)
    loose = {light: (randomizer.random(), randomizer.random()) for light in lights}
    for smoothing in range(3):
        loose = {light: (
            (loose[light][0] + sum(loose[other][0] for other in connects[light]) / len(connects[light])) / 2,
            (loose[light][1] + sum(loose[other][1] for other in connects[light]) / len(connects[light])) / 2,
        ) for light in lights}
    ranks = [{light: rank for rank, light in enumerate(sorted(lights, key=lambda light: loose[light][axis]))} for axis in range(2)]
    loose = {light: ((ranks[0][light] + 0.5) / len(lights), (ranks[1][light] + 0.5) / len(lights)) for light in lights}

    fill_start = edge_frames + flight_frames
    launches = {}
    for index, light in enumerate(edge_lights):
        launches[light] = index * edge_frames / len(edge_lights)
    for index, light in enumerate(fill_lights):
        launches[light] = fill_start + fill_frames * math.sqrt(index / len(fill_lights))
    part_one_end = max(launches.values()) + flight_frames + landing_frames

    def fill_launched(clock):
        return len(fill_lights) * fade(clock, fill_start, fill_start + fill_frames) ** 2

    def tangle_box(clock):
        shrink = draw.ease(fade(clock, 0, edge_frames))
        inner_top = 1 + min(grid_last - 3, fill_launched(clock) / row_length)
        return (shrink, shrink + (inner_top - 1), grid_last - shrink, grid_last - shrink)

    def light_position(light, clock, box):
        left, top, right, bottom = box
        loose_x, loose_y = left + (right - left) * loose[light][0], top + (bottom - top) * loose[light][1]
        progress = fade(clock, launches[light], launches[light] + flight_frames)
        if progress <= 0:
            return loose_x, loose_y
        travel = draw.ease(progress)
        home_x, home_y = homes[light]
        return loose_x + (home_x - loose_x) * travel, loose_y + (home_y - loose_y) * travel

    def matrix_multiply(first, second):
        return ((first[0][0] * second[0][0] + first[0][1] * second[1][0], first[0][0] * second[0][1] + first[0][1] * second[1][1]),
                (first[1][0] * second[0][0] + first[1][1] * second[1][0], first[1][0] * second[0][1] + first[1][1] * second[1][1]))

    def matrix_apply(matrix, point):
        return (matrix[0][0] * point[0] + matrix[0][1] * point[1], matrix[1][0] * point[0] + matrix[1][1] * point[1])

    def matrix_inverse(matrix):
        determinant = matrix[0][0] * matrix[1][1] - matrix[0][1] * matrix[1][0]
        return ((matrix[1][1] / determinant, -matrix[0][1] / determinant), (-matrix[1][0] / determinant, matrix[0][0] / determinant))

    origin_light, right_light, down_light = at_spot[(0, 0)], at_spot[(1, 0)], at_spot[(0, 1)]
    orientations = []
    for reverse, offsets in tried:
        origin_x, origin_y = reverse[origin_light]
        matrix = (
            (reverse[right_light][0] - origin_x, reverse[down_light][0] - origin_x),
            (reverse[right_light][1] - origin_y, reverse[down_light][1] - origin_y),
        )
        orientations.append((matrix, (origin_x, origin_y)))

    def orientation_name(matrix):
        flipped = matrix[0][0] * matrix[1][1] - matrix[0][1] * matrix[1][0] < 0
        angle = round(math.degrees(math.atan2(-matrix[1][0], matrix[0][0]))) % 360
        return ("flip " if flipped else "turn ") + f"{angle}\xb0"

    def partial_turn(change, amount):
        eased = draw.ease(amount)
        if change[0][0] * change[1][1] - change[0][1] * change[1][0] > 0:
            angle = math.atan2(change[1][0], change[0][0]) * eased
            return ((math.cos(angle), -math.sin(angle)), (math.sin(angle), math.cos(angle)))
        axis = math.atan2(change[1][0], change[0][0]) / 2
        normal_x, normal_y = -math.sin(axis), math.cos(axis)
        squash = -2 * eased
        return ((1 + squash * normal_x * normal_x, squash * normal_x * normal_y), (squash * normal_x * normal_y, 1 + squash * normal_y * normal_y))

    middle = (grid_last / 2, grid_last / 2)
    anchor_spots = [tuple(anchor) for anchor in anchors]
    fit_index = len(tried) - 1
    final_offset = tried[fit_index][1][0].tuple if tried else (0, 0)

    def placement(state):
        if not orientations:
            return ((1, 0), (0, 1)), (0, 0)
        matrix, shift = orientations[state["orientation"]]
        if state["turn"] > 0:
            next_matrix, next_shift = orientations[state["orientation"] + 1]
            change = matrix_multiply(next_matrix, matrix_inverse(matrix))
            motion = partial_turn(change, state["turn"])
            matrix = matrix_multiply(motion, matrix)
            moved = matrix_apply(motion, (shift[0] - middle[0], shift[1] - middle[1]))
            shift = (middle[0] + moved[0], middle[1] + moved[1])
        slide = draw.ease(state["shift"])
        return matrix, (shift[0] + final_offset[0] * slide, shift[1] + final_offset[1] * slide)

    def locate(light, matrix, shift):
        moved = matrix_apply(matrix, homes[light])
        return moved[0] + shift[0], moved[1] + shift[1]

    def ghost_spots(index):
        matrix, shift = orientations[index]
        offset = tried[index][1][0].tuple
        spots = []
        for anchor_id in ANCHOR_IDS:
            spot_x, spot_y = locate(anchor_id, matrix, shift)
            spots.append((spot_x + offset[0], spot_y + offset[1]))
        return spots

    def anchor_hits(index):
        offsets = tried[index][1]
        return [offset == offsets[0] for offset in offsets]

    part_one_view = (grid_last / 2, grid_last / 2, grid_last + 2)
    if tried:
        extent = [(0, 0), (grid_last, grid_last), (final_offset[0], final_offset[1]), (grid_last + final_offset[0], grid_last + final_offset[1])] + anchor_spots
        swing = grid_last / math.sqrt(2)
        extent += [(middle[0] - swing, middle[1] - swing), (middle[0] + swing, middle[1] + swing)]
        for index in range(len(tried)):
            extent += ghost_spots(index)
        low_x, low_y = min(spot[0] for spot in extent), min(spot[1] for spot in extent)
        high_x, high_y = max(spot[0] for spot in extent), max(spot[1] for spot in extent)
        part_two_view = ((low_x + high_x) / 2, (low_y + high_y) / 2, max(high_x - low_x, high_y - low_y) + 4)
        thumb_points = anchor_spots + [spot for index in range(len(tried)) for spot in ghost_spots(index)]
        thumb_low_x, thumb_low_y = min(spot[0] for spot in thumb_points), min(spot[1] for spot in thumb_points)
        thumb_span = max(max(spot[0] for spot in thumb_points) - thumb_low_x, max(spot[1] for spot in thumb_points) - thumb_low_y) + 8
        final_view = (middle[0] + final_offset[0], middle[1] + final_offset[1], grid_last + 10)
    else:
        part_two_view = part_one_view
        final_view = part_one_view

    plan = []
    state = {
        "stage": 1, "clock": 0, "seek": 0, "glow": 0, "found": False, "zoom": 0, "orientation": 0, "turn": 0,
        "try": -1, "ghost": 0, "verdict": 0, "ghost_alpha": 0, "checked": 0, "shift": 0, "marker": 0,
    }

    def hold(frames, **changes):
        state.update(changes)
        for frame in range(frames):
            plan.append(dict(state))

    def sweep(frames, key, start, end, **changes):
        state.update(changes)
        for frame in range(1, frames + 1):
            state[key] = start + (end - start) * frame / frames
            plan.append(dict(state))

    hold(start_hold_frames)
    sweep(seek_frames, "seek", 0, 1)
    sweep(int(math.ceil(part_one_end)), "clock", 0, math.ceil(part_one_end), seek=0)
    sweep(flash_frames, "glow", 0, 1)
    hold(flash_hold_frames, found=True)
    if tried:
        sweep(zoom_frames, "zoom", 0, 1, stage=2)
        for index in range(len(tried)):
            if index > 0:
                sweep(turn_frames, "turn", 0, 1)
                state.update(orientation=index, turn=0)
            sweep(check_frames, "ghost", 0, 1, **{"try": index, "verdict": 0, "ghost_alpha": 1})
            sweep(verdict_frames, "verdict", 0, 1)
            state.update(checked=index + 1)
            if index != fit_index:
                hold(miss_hold_frames)
                sweep(fade_frames, "ghost_alpha", 1, 0)
        hold(fit_hold_frames)
        sweep(slide_frames, "shift", 0, 1)
        sweep(marker_frames, "marker", 0, 1)
    hold(end_hold_frames)

    canvas_size = view_size * supersample
    segment_font_name = os.path.join("Helpers", "Font-DSEG14Classic-Bold.ttf")
    counter_size = 86 * supersample
    counter_font = ImageFont.truetype(segment_font_name, counter_size)
    title_font = helpers["get_font"](44 * supersample / 1.5)
    subtitle_font = helpers["get_font"](24 * supersample / 1.5)
    row_font = helpers["get_font"](row_height * 0.3 * supersample / 1.5)
    label_font = helpers["get_font"](row_height * 0.45 * supersample / 1.5)
    tag_font = helpers["get_font"](18 * supersample / 1.5)
    thumb_tag_font = helpers["get_font"](12 * supersample / 1.5)
    caption_font = helpers["get_font"](15 * supersample / 1.5)
    marker_font = helpers["get_font"](24 * supersample / 1.5)

    def view_scale(view):
        return canvas_size / view[2]

    def to_pixels(view, x_pos, y_pos):
        scale = view_scale(view)
        return (x_pos - view[0]) * scale + canvas_size / 2, (y_pos - view[1]) * scale + canvas_size / 2

    def dot(drawer, center, radius, color):
        center_x, center_y = center
        drawer.ellipse((center_x - radius, center_y - radius, center_x + radius, center_y + radius), color)

    def ring(drawer, center, radius, color, width, dashes=0):
        center_x, center_y = center
        box = (center_x - radius, center_y - radius, center_x + radius, center_y + radius)
        if dashes == 0:
            drawer.ellipse(box, outline=color, width=width)
        else:
            for dash in range(dashes):
                drawer.arc(box, dash * 360 / dashes, (dash + 0.6) * 360 / dashes, color, width)

    part_one_scale = view_scale(part_one_view)
    pixel_wire = max(1, round(wire_width * part_one_scale))
    pixel_light = light_radius * part_one_scale
    pixel_loose = loose_radius * part_one_scale

    settled = Image.new("RGB", (canvas_size, canvas_size), background_color)
    settled_drawer = ImageDraw.Draw(settled)
    committed = set()

    def commit(light):
        home = to_pixels(part_one_view, *homes[light])
        for other in connects[light]:
            if other in committed:
                stage = "fill" if "fill" in (stages[light], stages[other]) else "edge"
                settled_drawer.line([home, to_pixels(part_one_view, *homes[other])], stage_wire_colors[stage], pixel_wire)
                dot(settled_drawer, to_pixels(part_one_view, *homes[other]), pixel_light, stage_colors[stages[other]])
        dot(settled_drawer, home, pixel_light, stage_colors[stages[light]])
        committed.add(light)

    def landed_count(clock):
        return sum(1 for light in lights if launches[light] + flight_frames <= clock)

    def render_part_one(state):
        clock = state["clock"]
        for light in lights:
            if light not in committed and launches[light] + flight_frames + landing_frames <= clock:
                commit(light)
        canvas = settled.copy()
        drawer = ImageDraw.Draw(canvas)
        box = tangle_box(clock)
        positions = {light: to_pixels(part_one_view, *light_position(light, clock, box)) for light in lights if light not in committed}
        launched = {light for light in positions if launches[light] <= clock}
        for light, other in wires:
            if light in positions or other in positions:
                start = positions.get(light) or to_pixels(part_one_view, *homes[light])
                end = positions.get(other) or to_pixels(part_one_view, *homes[other])
                loose_ends = sum(1 for end_light in (light, other) if end_light in positions and end_light not in launched)
                if loose_ends == 2:
                    color, width = loose_wire_color, max(1, pixel_wire // 2)
                elif loose_ends == 1:
                    color, width = taut_wire_color, max(1, pixel_wire // 2)
                else:
                    color, width = stage_wire_colors["fill" if "fill" in (stages[light], stages[other]) else "edge"], pixel_wire
                drawer.line([start, end], color, width)
        for light, position in positions.items():
            if light not in launched:
                dot(drawer, position, pixel_loose, loose_color)
        for light, position in positions.items():
            if light in launched:
                landing = fade(clock, launches[light] + flight_frames, launches[light] + flight_frames + landing_frames)
                if landing <= 0:
                    dot(drawer, position, pixel_light * 1.25, active_color)
                else:
                    dot(drawer, position, pixel_light * (1 + 0.5 * (1 - landing)), blend(highlight_color, stage_colors[stages[light]], landing))
        if state["seek"] > 0:
            corner = positions.get(lights[0], to_pixels(part_one_view, *homes[lights[0]]))
            pulse = state["seek"]
            ring(drawer, corner, pixel_light * (2 + 6 * (1 - pulse)), blend(background_color, active_color, min(1, pulse * 3)), supersample * 2)
            dot(drawer, corner, pixel_light * 1.25, active_color)
        return canvas

    def overlay_center(drawer, view, matrix, shift, state):
        center_spot = to_pixels(view, *locate(center, matrix, shift))
        scale = view_scale(view)
        if state["found"]:
            dot(drawer, center_spot, light_radius * scale * 1.3, done_color)
            ring(drawer, center_spot, light_radius * scale * 3, done_color, supersample * 2)
        elif state["glow"] > 0:
            glow = state["glow"]
            pulse = abs(math.sin(glow * math.pi * 3))
            dot(drawer, center_spot, light_radius * scale * (1.3 + pulse), blend(highlight_color, done_color, glow))
            ring(drawer, center_spot, light_radius * scale * (3 + 10 * (1 - glow)), blend(background_color, done_color, min(1, glow * 2)), supersample * 2)

    def render_part_two(state):
        zoom = draw.ease(state["zoom"])
        view = tuple(start + (end - start) * zoom for start, end in zip(part_one_view, part_two_view))
        settle = draw.ease(state["shift"])
        view = tuple(start + (end - start) * settle for start, end in zip(view, final_view))
        matrix, shift = placement(state)
        inverse = matrix_inverse(matrix)
        scale, source_scale = view_scale(view), part_one_scale
        ratio = source_scale / scale
        corner_x, corner_y = view[0] - view[2] / 2, view[1] - view[2] / 2
        source_x, source_y = part_one_view[0] - part_one_view[2] / 2, part_one_view[1] - part_one_view[2] / 2
        back_x, back_y = matrix_apply(inverse, (corner_x - shift[0], corner_y - shift[1]))
        coefficients = (
            ratio * inverse[0][0], ratio * inverse[0][1], source_scale * (back_x - source_x),
            ratio * inverse[1][0], ratio * inverse[1][1], source_scale * (back_y - source_y),
        )
        canvas = settled.transform((canvas_size, canvas_size), Image.Transform.AFFINE, coefficients, Image.Resampling.BICUBIC, fillcolor=background_color)
        drawer = ImageDraw.Draw(canvas)
        hits = anchor_hits(state["try"]) if state["try"] >= 0 else [False] * 3
        verdict = state["verdict"]
        fit_found = bool(tried) and state["checked"] > fit_index
        for anchor_index, spot in enumerate(anchor_spots):
            color = target_color
            if fit_found:
                color = done_color
            elif hits[anchor_index] and state["try"] >= 0:
                color = blend(target_color, done_color, verdict * state["ghost_alpha"])
            ring(drawer, to_pixels(view, *spot), ring_radius * scale, blend(background_color, color, zoom), supersample * 3, dashes=10)
        overlay_center(drawer, view, matrix, shift, state)
        alpha = state["ghost_alpha"] * (1 - draw.ease(state["shift"]))
        if state["try"] >= 0 and alpha > 0:
            overlay = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
            overlay_drawer = ImageDraw.Draw(overlay)
            opacity = round(255 * alpha)
            slide = draw.ease(state["ghost"])
            offset = tried[state["try"]][1][0].tuple
            starts = [locate(anchor_id, *orientations[state["try"]]) for anchor_id in ANCHOR_IDS]
            spots = [to_pixels(view, start_x + offset[0] * slide, start_y + offset[1] * slide) for start_x, start_y in starts]
            overlay_drawer.line(spots + [spots[0]], highlight_color + (round(opacity * 0.6),), supersample)
            for anchor_index, (anchor_id, spot) in enumerate(zip(ANCHOR_IDS, spots)):
                color = blend(highlight_color, done_color if hits[anchor_index] else miss_color, verdict) + (opacity,)
                dot(overlay_drawer, spot, light_radius * scale * 1.6, color)
                overlay_drawer.text((spot[0] + ring_radius * scale, spot[1] - ring_radius * scale), anchor_id, color, font=tag_font, anchor="ld")
            canvas = Image.alpha_composite(canvas.convert("RGBA"), overlay).convert("RGB")
            drawer = ImageDraw.Draw(canvas)
        for anchor_id in ANCHOR_IDS:
            spot = to_pixels(view, *locate(anchor_id, matrix, shift))
            color = blend(highlight_color, done_color, draw.ease(state["shift"]))
            dot(drawer, spot, light_radius * scale * 1.4, blend(stage_colors[stages[anchor_id]], color, zoom))
            drawer.text((spot[0] + ring_radius * scale, spot[1] - ring_radius * scale), anchor_id, blend(background_color, color, zoom), font=tag_font, anchor="ld")
        if state["marker"] > 0:
            marker = state["marker"]
            spot = to_pixels(view, *locate(wanted_id, matrix, shift))
            ring(drawer, spot, light_radius * scale * (3 + 12 * (1 - draw.ease(marker))), blend(background_color, active_color, min(1, marker * 2)), supersample * 3)
            dot(drawer, spot, light_radius * scale * 1.6, active_color)
            label = f"{wanted_id} at {answer}"
            label_box = drawer.textbbox((spot[0] + light_radius * scale * 4, spot[1] - light_radius * scale * 4), label, font=marker_font, anchor="ld")
            drawer.rectangle((label_box[0] - 6 * supersample, label_box[1] - 4 * supersample, label_box[2] + 6 * supersample, label_box[3] + 4 * supersample), background_color, blend(background_color, active_color, marker), supersample)
            drawer.text((spot[0] + light_radius * scale * 4, spot[1] - light_radius * scale * 4), label, blend(background_color, active_color, marker), font=marker_font, anchor="ld")
        return canvas

    rows = [
        ("Walk the edge", "", stage_colors["edge"]),
        ("Fill row by row", "", stage_colors["fill"]),
        ("Center light", "", done_color),
        ("Turn the grid", "", target_color),
    ]

    def current_row(state):
        if state["stage"] == 2:
            return 3
        if state["glow"] > 0:
            return 2
        return 1 if state["clock"] >= fill_start else 0

    def draw_counter(drawer, pixel_x, baseline, label, text, digits, finished):
        drawer.text((pixel_x, baseline - counter_size - 16 * supersample), label, text_color, font=label_font, anchor="ls")
        drawer.text((pixel_x, baseline), "~" * digits, ghost_color, font=counter_font, anchor="ls")
        drawer.text((pixel_x, baseline), text.rjust(digits, "!"), done_color if finished else text_color, font=counter_font, anchor="ls")

    def draw_thumbnail(drawer, slot, state):
        column, row = slot % thumb_columns, slot // thumb_columns
        left = (panel_left + column * (thumb_size + thumb_gap)) * supersample
        top = (thumb_top + row * (thumb_size + thumb_gap)) * supersample
        size = thumb_size * supersample
        current = state["stage"] == 2 and slot == state["try"]
        shown = slot < state["checked"] or current
        if not tried or slot >= len(tried) or not shown:
            drawer.rectangle((left, top, left + size, top + size), box_color, (30, 30, 30), supersample)
            if tried and slot >= len(tried) and state["checked"] > fit_index:
                drawer.text((left + size / 2, top + size / 2), "not needed", (60, 60, 60), font=caption_font, anchor="mm")
            return
        border = (50, 50, 50)
        if current:
            border = highlight_color
        if slot == fit_index and slot < state["checked"]:
            border = done_color
        drawer.rectangle((left, top, left + size, top + size), box_color, border, supersample * 2)
        drawer.text((left + size / 2, top + size - 6 * supersample), orientation_name(orientations[slot][0]), text_color, font=caption_font, anchor="md")
        inner = size - 30 * supersample

        def thumb_pixels(spot):
            return (left + 12 * supersample + (spot[0] - thumb_low_x + 4) / thumb_span * inner,
                    top + 6 * supersample + (spot[1] - thumb_low_y + 4) / thumb_span * inner)

        verdict = 1 if slot < state["checked"] else (state["verdict"] if current else 0)
        hits = anchor_hits(slot)
        for anchor_index, spot in enumerate(anchor_spots):
            ring(drawer, thumb_pixels(spot), 7 * supersample, done_color if hits[anchor_index] and verdict >= 1 else target_color, supersample, dashes=8)
        if verdict > 0:
            for anchor_index, (anchor_id, spot) in enumerate(zip(ANCHOR_IDS, ghost_spots(slot))):
                color = blend(highlight_color, done_color if hits[anchor_index] else miss_color, verdict)
                pixel = thumb_pixels(spot)
                dot(drawer, pixel, 7 * supersample, color)
                drawer.text(pixel, anchor_id, background_color, font=thumb_tag_font, anchor="mm")

    thumb_top = 512
    swatch = row_height * supersample
    found_total = len(lights)

    def save_scene(state):
        canvas = render_part_one(state) if state["stage"] == 1 else render_part_two(state)
        if state["stage"] == 1:
            overlay_center(ImageDraw.Draw(canvas), part_one_view, ((1, 0), (0, 1)), (0, 0), state)
        frame, frame_drawer = helpers["new_frame"](frame_width * supersample, frame_height * supersample, background_color)
        frame.paste(canvas, (view_left * supersample, view_top * supersample))

        frame_drawer.text((panel_left * supersample, view_top * supersample), DAY_DESC, text_color, font=title_font, anchor="la")
        frame_drawer.text((panel_left * supersample, (view_top + 62) * supersample), "Untangling the runway lights", dim_color, font=subtitle_font, anchor="la")
        active_row = current_row(state)
        for row, (title, detail, color) in enumerate(rows):
            row_top = (150 + row * (row_height + 14)) * supersample
            row_left = (panel_left + 30) * supersample
            active = row == active_row
            if active:
                middle_y = row_top + swatch / 2
                frame_drawer.polygon([(panel_left * supersample, middle_y - 8 * supersample), (panel_left * supersample, middle_y + 8 * supersample), ((panel_left + 14) * supersample, middle_y)], text_color)
            frame_drawer.rectangle((row_left, row_top, row_left + swatch, row_top + swatch), color if active else blend(color, background_color, 0.6))
            frame_drawer.text((row_left + swatch + 20 * supersample, row_top), title, text_color if active else dim_color, font=label_font, anchor="la")
            frame_drawer.text((row_left + swatch + 20 * supersample, row_top + swatch), detail, text_color if active else dim_color, font=row_font, anchor="ld")

        frame_drawer.text((panel_left * supersample, (thumb_top - 14) * supersample), "Part 2: Try each way round", text_color if state["stage"] == 2 else dim_color, font=label_font, anchor="ls")
        for slot in range(thumb_slots):
            draw_thumbnail(frame_drawer, slot, state)

        placed_count = landed_count(state["clock"]) if state["stage"] == 1 else found_total
        counter_left = panel_left * supersample
        counter_right = (panel_left + 400) * supersample
        first_baseline = 912 * supersample
        draw_counter(frame_drawer, counter_left, first_baseline, "Lights placed", str(placed_count), len(str(found_total)), placed_count == found_total)
        draw_counter(frame_drawer, counter_right, first_baseline, "center light", str(center) if state["found"] else "", len(str(center)), True)
        if tried:
            second_baseline = (frame_height - view_top) * supersample
            draw_counter(frame_drawer, counter_left, second_baseline, f"Light {wanted_id} at", answer if state["marker"] >= 1 else "", len(answer), True)

        helpers["save_frame"](frame.reduce(supersample), frame_drawer)

    previous = None
    for frame_number, frame_state in enumerate(plan):
        if frame_number % 100 == 0:
            print(f"Working on frame {frame_number} of {len(plan)}...")
        if frame_state == previous:
            helpers["copy_last_frame"](1)
        else:
            save_scene(frame_state)
        previous = frame_state

def test(log):
    values = log.decode_values("""
7-8
6-9,8
1-4,6
5-7,6,2
9-2,4
3-1
8-3

    """)

    log.test(calc(log, values, 1), '6')
    log.test(calc(log, values, 2, anchors=((11, 20), (10, 22), (12, 20)), wanted_id='7'), '12,22')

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
