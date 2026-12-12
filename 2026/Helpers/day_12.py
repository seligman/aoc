#!/usr/bin/env python3

DAY_NUM = 12
DAY_DESC = 'Day 12: Unfathomable Workshop'

import heapq
from collections import deque

OPPOSITE = {"n": "s", "e": "w", "s": "n", "w": "e"}

def other_draw(describe, values):
    if describe:
        return "Draw this"
    print("Drawing frames...")
    from dummylog import DummyLog
    import animate
    animate.prep()
    calc(DummyLog(), values, 1, draw=animate)
    print("Creating final mp4...")
    animate.create_mp4(DAY_NUM, rate=30)

def parse_rooms(values):
    from grid import Grid
    blocks = []
    current = []
    for line in values + [""]:
        if line.strip():
            current.append(line.strip())
        elif current:
            blocks.append(current)
            current = []
    templates, layouts = {}, {}
    for index in range(0, len(blocks), 3):
        name = blocks[index][0].split('"')[1]
        templates[name] = Grid.from_text(blocks[index + 1])
        layouts[name] = Grid.from_text(blocks[index + 2])
    return templates, layouts

def mundane_doors(layout):
    last = layout.width() - 1
    return {
        "n": (layout.row(0).index("."), 0),
        "e": (last, layout.column(-1).index(".")),
        "s": (layout.row(-1).index("."), last),
        "w": (0, layout.column(0).index(".")),
    }

def mundane_links(layout):
    doors = mundane_doors(layout)
    links = {}
    for from_side, start in doors.items():
        distances = {start: 0}
        queue = deque([start])
        while queue:
            current = queue.popleft()
            for neighbor in layout.neighbors(current, valid_only=True):
                if layout[neighbor] == "." and neighbor not in distances:
                    distances[neighbor] = distances[current] + 1
                    queue.append(neighbor)
        for to_side, end in doors.items():
            if to_side != from_side and end in distances:
                links[(from_side, to_side)] = distances[end]
    return links

def shortest_paths(template, links, starts):
    from grid import Grid
    queue = [(0, x_pos, y_pos, side) for x_pos, y_pos, side in starts]
    heapq.heapify(queue)
    best = {}
    while queue:
        cost, x_pos, y_pos, side = heapq.heappop(queue)
        if (x_pos, y_pos, side) in best:
            continue
        best[(x_pos, y_pos, side)] = cost
        for (from_side, to_side), distance in links[template[x_pos, y_pos]].items():
            if from_side == side:
                heapq.heappush(queue, (cost + distance, x_pos, y_pos, to_side))
        next_x, next_y = Grid.cardinal(side, x_pos, y_pos)
        if (next_x, next_y) in template:
            heapq.heappush(queue, (cost + 1, next_x, next_y, OPPOSITE[side]))
    return best

def macro_doors(template):
    last = template.width() - 1
    middle = last // 2
    return {
        "n": (middle, 0, "n"),
        "e": (last, middle, "e"),
        "s": (middle, last, "s"),
        "w": (0, middle, "w"),
    }

def macro_links(template, links):
    doors = macro_doors(template)
    result = {}
    for from_side, start in doors.items():
        best = shortest_paths(template, links, [start])
        for to_side, end in doors.items():
            if to_side != from_side and end in best:
                result[(from_side, to_side)] = best[end]
    return result

def mundane_route(layout, from_side, to_side):
    doors = mundane_doors(layout)
    start, end = doors[from_side], doors[to_side]
    parents = {start: None}
    queue = deque([start])
    while queue:
        current = queue.popleft()
        if current == end:
            break
        for neighbor in layout.neighbors(current, valid_only=True):
            if layout[neighbor] == "." and neighbor not in parents:
                parents[neighbor] = current
                queue.append(neighbor)
    route = [end]
    while parents[route[-1]] is not None:
        route.append(parents[route[-1]])
    return route[::-1]

def shortest_route(template, links, starts, ends):
    # Same as shortest_paths, but remembers how it got to each door, and returns
    # the list of doors visited on the way to the first of the ends it finds
    from grid import Grid
    queue = [(0, x_pos, y_pos, side, ()) for x_pos, y_pos, side in starts]
    heapq.heapify(queue)
    parents = {}
    while queue:
        cost, x_pos, y_pos, side, parent = heapq.heappop(queue)
        state = (x_pos, y_pos, side)
        if state in parents:
            continue
        parents[state] = parent
        if state in ends:
            route = [state]
            while parents[route[-1]]:
                route.append(parents[route[-1]])
            return route[::-1]
        for (from_side, to_side), distance in links[template[x_pos, y_pos]].items():
            if from_side == side:
                heapq.heappush(queue, (cost + distance, x_pos, y_pos, to_side, state))
        next_x, next_y = Grid.cardinal(side, x_pos, y_pos)
        if (next_x, next_y) in template:
            heapq.heappush(queue, (cost + 1, next_x, next_y, OPPOSITE[side], state))

def calc(log, values, mode, draw=None):
    templates, layouts = parse_rooms(values)
    links = {name: mundane_links(layout) for name, layout in layouts.items()}
    level_links = [links]
    for level in range(8):
        links = {name: macro_links(template, links) for name, template in templates.items()}
        level_links.append(links)
    workshop = templates["T"]
    last = workshop.width() - 1
    best = shortest_paths(workshop, links, [(0, y_pos, "w") for y_pos in workshop.y_range()])
    ret = min(cost for (x_pos, y_pos, side), cost in best.items() if x_pos == last and side == "e")
    if draw is not None:
        draw_workshop(templates, layouts, level_links, ret, draw)
    return ret

def draw_workshop(templates, layouts, level_links, answer, draw):
    # Rather than walk every step, zoom down through the levels of rooms to the first 
    # mundane room and walk through it, then zoom back out a level at a time, racing 
    # through ever larger rooms, then zoom into the very last room to walk out of it
    from PIL import Image, ImageDraw, ImageFont
    from fractions import Fraction
    import colorsys
    import math
    import os

    helpers = draw.get_helpers()

    frame_width, frame_height, supersample = 1920, 1080, 2
    view_left, view_top, view_size = 40, 40, 1000
    panel_left, row_height = 1100, 62
    zoom_frames, settle_frames, walk_frames, frames_per_step = 45, 10, 75, 4
    start_hold_frames, end_hold_frames, final_zoom_frames = 60, 150, 150
    flat_size, detail_size, recurse_size, max_gap = 2, 8, 20, 1.5
    letter_fade_in, letter_fade_out = (30, 50), (250, 400)
    trail_fade_in, trail_fade_out = (3, 10), (250, 600)
    walker_radius, outline_width = 8, 3

    background_color = (0, 0, 0)
    line_color = (24, 24, 24)
    trail_color = (255, 255, 255)
    outline_color = (255, 255, 255)
    walker_color = (255, 110, 60)
    done_color = (90, 230, 110)
    text_color = (255, 255, 255)
    dim_color = (100, 100, 100)
    ghost_color = (28, 28, 28)

    def blend(start_color, end_color, amount):
        return tuple(round(start + (end - start) * amount) for start, end in zip(start_color, end_color))

    def fade(value, start, end):
        return max(0, min(1, (value - start) / (end - start)))

    names = sorted(templates)
    room_colors = {name: tuple(round(value * 255) for value in colorsys.hsv_to_rgb(index / len(names), 0.55, 0.7)) for index, name in enumerate(names)}
    floor_colors = {name: blend(color, background_color, 0.8) for name, color in room_colors.items()}

    room_count = templates["T"].width()
    top_level = len(level_links)

    def room_size(level):
        return room_count ** (level + 1)

    def door_point(origin_x, origin_y, size, side):
        return {
            "n": (origin_x + size / 2, origin_y),
            "e": (origin_x + size, origin_y + size / 2),
            "s": (origin_x + size / 2, origin_y + size),
            "w": (origin_x, origin_y + size / 2),
        }[side]

    # Find the route through a room, each leg of a route crosses one of the rooms inside
    # of it, and knows the step count at each point it goes through
    def build_route(name, level, origin_x, origin_y, from_side, to_side, count, starts=None, ends=None):
        size = room_size(level)
        route = {"name": name, "level": level, "origin": (origin_x, origin_y), "size": size, "legs": [], "children": {}, "start": count}
        if level == 0:
            cells = mundane_route(layouts[name], from_side, to_side)
            route["legs"].append({"points": [(origin_x + x_pos + 0.5, origin_y + y_pos + 0.5, count + index) for index, (x_pos, y_pos) in enumerate(cells)]})
            route["end"] = count + len(cells) - 1
            return route
        template = templates[name]
        links = level_links[level - 1]
        child_size = size // room_count
        if starts is None:
            doors = macro_doors(template)
            starts, ends = [doors[from_side]], {doors[to_side]}
        states = shortest_route(template, links, starts, ends)
        for (x_pos, y_pos, side), (next_x, next_y, next_side) in zip(states, states[1:]):
            if (x_pos, y_pos) == (next_x, next_y):
                cost = links[template[x_pos, y_pos]][(side, next_side)]
                child_x, child_y = origin_x + x_pos * child_size, origin_y + y_pos * child_size
                route["legs"].append({
                    "name": template[x_pos, y_pos], "origin": (child_x, child_y), "from": side, "to": next_side, "start": count,
                    "points": [
                        door_point(child_x, child_y, child_size, side) + (count,),
                        (child_x + child_size / 2, child_y + child_size / 2, count + Fraction(cost, 2)),
                        door_point(child_x, child_y, child_size, next_side) + (count + cost,),
                    ],
                })
                count += cost
            else:
                count += 1
        route["end"] = count
        return route

    workshop = templates["T"]
    last = workshop.width() - 1
    top = build_route("T", top_level, 0, 0, None, None, 0, 
        starts=[(0, y_pos, "w") for y_pos in workshop.y_range()], 
        ends={(last, y_pos, "e") for y_pos in workshop.y_range()},
    )
    if top["end"] != answer:
        raise Exception("The route doesn't match the answer!")

    # Follow the first, or last, room of each route down to a mundane room
    def build_chain(leg_index):
        chain = [top]
        while chain[-1]["level"] > 0:
            parent = chain[-1]
            leg = parent["legs"][leg_index]
            child = build_route(leg["name"], parent["level"] - 1, *leg["origin"], leg["from"], leg["to"], leg["start"])
            if child["end"] != leg["points"][-1][2]:
                raise Exception("The route through a room doesn't match its cost!")
            parent["children"][leg_index % len(parent["legs"])] = child
            chain.append(child)
        return chain

    first_chain, last_chain = build_chain(0), build_chain(-1)
    routes = first_chain + last_chain[1:]

    def room_view(route):
        origin_x, origin_y = route["origin"]
        return (origin_x + route["size"] / 2, origin_y + route["size"] / 2, route["size"])

    # Zoom so the point that's in the same spot on screen in both views stays put
    def zoom_view(start, end, amount):
        (start_x, start_y, start_size), (end_x, end_y, end_size) = start, end
        fixed_x = start_x + (end_x - start_x) * start_size / (start_size - end_size)
        fixed_y = start_y + (end_y - start_y) * start_size / (start_size - end_size)
        size = math.exp(math.log(start_size) + (math.log(end_size) - math.log(start_size)) * draw.ease(amount))
        return (fixed_x + (start_x - fixed_x) * size / start_size, fixed_y + (start_y - fixed_y) * size / start_size, size)

    plan = []
    def hold(view, count, chain, frames):
        plan.extend([(view, count, chain)] * frames)

    def zoom(start, end, count, chain, frames):
        for frame in range(1, frames + 1):
            plan.append((zoom_view(start, end, frame / frames), count, chain))

    def walk(view, start, end, chain, frames):
        for frame in range(1, frames + 1):
            plan.append((view, start + Fraction(end - start) * frame / frames, chain))

    # Zoom in to the first mundane room and walk through it
    hold(room_view(top), 0, first_chain, start_hold_frames)
    for parent, child in zip(first_chain, first_chain[1:]):
        zoom(room_view(parent), room_view(child), 0, first_chain, zoom_frames)
        hold(room_view(child), 0, first_chain, settle_frames)
    bottom = first_chain[-1]
    walk(room_view(bottom), bottom["start"], bottom["end"], first_chain, (bottom["end"] - bottom["start"]) * frames_per_step)

    # Then zoom out, finishing off the route through each room on the way
    for child, parent in zip(first_chain[::-1], first_chain[-2::-1]):
        zoom(room_view(child), room_view(parent), child["end"], first_chain, zoom_frames)
        target = parent["end"] if parent is not top else last_chain[1]["start"]
        if target > child["end"]:
            walk(room_view(parent), child["end"], target, last_chain if parent is top else first_chain, walk_frames)

    # And zoom back in to the last mundane room to walk out of the workshop
    for parent, child in zip(last_chain, last_chain[1:]):
        zoom(room_view(parent), room_view(child), child["start"], last_chain, zoom_frames)
        if child["level"] > 0:
            if child["legs"][-1]["start"] > child["start"]:
                walk(room_view(child), child["start"], child["legs"][-1]["start"], last_chain, walk_frames)
        else:
            hold(room_view(child), child["start"], last_chain, settle_frames)
            walk(room_view(child), child["start"], child["end"], last_chain, (child["end"] - child["start"]) * frames_per_step)
    hold(room_view(last_chain[-1]), answer, last_chain, start_hold_frames)
    zoom(room_view(last_chain[-1]), room_view(top), answer, last_chain, final_zoom_frames)
    hold(room_view(top), answer, last_chain, end_hold_frames)

    canvas_size = view_size * supersample
    font_cache = {}
    def letter_font(size):
        if size not in font_cache:
            font_cache[size] = helpers["get_font"](size / 1.5)
        return font_cache[size]

    thumbnails = {}
    def get_thumbnail(name, level, amount):
        key = (name, level == 0, round(amount * 32))
        if key not in thumbnails:
            detail = Image.new("RGB", (room_count, room_count))
            for x_pos in range(room_count):
                for y_pos in range(room_count):
                    if level == 0:
                        color = floor_colors[name] if layouts[name][x_pos, y_pos] == "." else room_colors[name]
                    else:
                        color = room_colors[templates[name][x_pos, y_pos]]
                    detail.putpixel((x_pos, y_pos), color)
            thumbnails[key] = Image.blend(Image.new("RGB", (room_count, room_count), room_colors[name]), detail, key[2] / 32)
        return thumbnails[key]

    segment_font_name = os.path.join("Helpers", "Font-DSEG14Classic-Bold.ttf")
    counter_digits = len(str(answer))
    test_font = ImageFont.truetype(segment_font_name, 100)
    counter_size = int(100 * (frame_width - panel_left - view_left) * supersample / test_font.getlength("~" * counter_digits))
    counter_font = ImageFont.truetype(segment_font_name, counter_size)
    row_font = helpers["get_font"](row_height * 0.3 * supersample / 1.5)
    label_font = helpers["get_font"](row_height * 0.45 * supersample / 1.5)
    swatch_font = helpers["get_font"](row_height * 0.5 * supersample / 1.5)

    def save_scene(view, count, chain):
        center_x, center_y, size = view
        scale = canvas_size / size
        left, top_edge = center_x - size / 2, center_y - size / 2
        canvas = Image.new("RGB", (canvas_size, canvas_size), line_color)
        drawer = ImageDraw.Draw(canvas)

        def to_pixels(x_pos, y_pos):
            return (x_pos - left) * scale, (y_pos - top_edge) * scale

        def paint_room(name, level, origin_x, origin_y, inset):
            pixel_x, pixel_y = to_pixels(origin_x, origin_y)
            pixel_size = room_size(level) * scale
            if pixel_x >= canvas_size or pixel_y >= canvas_size or pixel_x + pixel_size <= 0 or pixel_y + pixel_size <= 0:
                return False
            cell = pixel_size / room_count / supersample
            box = (round(pixel_x + inset), round(pixel_y + inset), round(pixel_x + pixel_size - inset), round(pixel_y + pixel_size - inset))
            if cell < flat_size:
                drawer.rectangle((box[0], box[1], box[2] - 1, box[3] - 1), room_colors[name])
            elif cell < recurse_size:
                if box[2] > box[0] and box[3] > box[1]:
                    thumbnail = get_thumbnail(name, level, fade(cell, flat_size, detail_size))
                    canvas.paste(thumbnail.resize((box[2] - box[0], box[3] - box[1]), Image.Resampling.NEAREST), box[:2])
            else:
                gap = min(max_gap, (cell - recurse_size) * 0.03) * supersample
                child_size = room_size(level) // room_count
                letter_amount = fade(cell, *letter_fade_in) * (1 - fade(cell, *letter_fade_out))
                for x_pos in range(room_count):
                    for y_pos in range(room_count):
                        child_x, child_y = origin_x + x_pos * child_size, origin_y + y_pos * child_size
                        if level == 0:
                            cell_x, cell_y = to_pixels(child_x, child_y)
                            color = floor_colors[name] if layouts[name][x_pos, y_pos] == "." else room_colors[name]
                            drawer.rectangle((round(cell_x + gap), round(cell_y + gap), round(cell_x + cell * supersample - gap) - 1, round(cell_y + cell * supersample - gap) - 1), color)
                        else:
                            child_name = templates[name][x_pos, y_pos]
                            if paint_room(child_name, level - 1, child_x, child_y, gap) and letter_amount > 0:
                                cell_x, cell_y = to_pixels(child_x + child_size / 2, child_y + child_size / 2)
                                font = letter_font(int(cell * 0.55 * supersample) // 4 * 4)
                                drawer.text((cell_x, cell_y), child_name, blend(room_colors[child_name], background_color, 0.6 * letter_amount), font=font, anchor="mm")
            return True

        paint_room("T", top_level, 0, 0, 0)

        # Draw the route through each room, the parts that have been walked in bright 
        # lines, and figure out where the walker is in each of the rooms
        overlay = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
        overlay_drawer = ImageDraw.Draw(overlay)
        walker = None
        for route in sorted(routes, key=lambda route: -route["level"]):
            pixel_x, pixel_y = to_pixels(*route["origin"])
            pixel_size = route["size"] * scale
            if pixel_x >= canvas_size or pixel_y >= canvas_size or pixel_x + pixel_size <= 0 or pixel_y + pixel_size <= 0:
                continue
            cell = pixel_size / room_count / supersample
            amount = fade(cell, *trail_fade_in) * (1 - fade(cell, *trail_fade_out))
            if amount <= 0:
                continue
            width = max(1, round(min(6, max(1.5, cell * 0.2)) * supersample))
            location = None
            for leg_index, leg in enumerate(route["legs"]):
                leg_amount = amount
                if leg_index in route["children"]:
                    leg_amount *= 1 - fade(cell / room_count, *trail_fade_in)
                walked = []
                for (start_x, start_y, start_count), (end_x, end_y, end_count) in zip(leg["points"], leg["points"][1:]):
                    if count >= start_count:
                        if not walked:
                            walked.append(to_pixels(start_x, start_y))
                        part = min(1, float((count - start_count) / (end_count - start_count)))
                        walked.append(to_pixels(start_x + (end_x - start_x) * part, start_y + (end_y - start_y) * part))
                        if location is None or count <= end_count:
                            location = (start_x + (end_x - start_x) * part, start_y + (end_y - start_y) * part)
                if leg_amount > 0:
                    overlay_drawer.line([to_pixels(x_pos, y_pos) for x_pos, y_pos, _ in leg["points"]], trail_color + (round(130 * leg_amount),), width=max(1, width // 2), joint="curve")
                    if len(walked) >= 2:
                        overlay_drawer.line(walked, trail_color + (round(255 * leg_amount),), width=width, joint="curve")
            if location is not None and route["start"] <= count <= route["end"]:
                if walker is None:
                    walker = location
                else:
                    walker = (walker[0] + (location[0] - walker[0]) * amount, walker[1] + (location[1] - walker[1]) * amount)
        # Outline the rooms on the way down, so it's clear which room is being zoomed into
        for route in chain[1:]:
            pixel_x, pixel_y = to_pixels(*route["origin"])
            pixel_size = route["size"] * scale
            amount = fade(pixel_size, 20 * supersample, 60 * supersample) * (1 - fade(pixel_size, canvas_size * 0.6, canvas_size * 0.95))
            if amount > 0:
                overlay_drawer.rectangle((pixel_x, pixel_y, pixel_x + pixel_size, pixel_y + pixel_size), outline=outline_color + (round(255 * amount),), width=outline_width * supersample)
        canvas = Image.alpha_composite(canvas.convert("RGBA"), overlay).convert("RGB")
        drawer = ImageDraw.Draw(canvas)
        if walker is not None:
            walker_x, walker_y = to_pixels(*walker)
            radius = walker_radius * supersample
            drawer.ellipse((walker_x - radius, walker_y - radius, walker_x + radius, walker_y + radius), done_color if count == answer else walker_color, background_color, supersample)

        frame, frame_drawer = helpers["new_frame"](frame_width * supersample, frame_height * supersample, background_color)
        frame.paste(canvas, (view_left * supersample, view_top * supersample))

        # Show which level of room is being looked at
        current_level = max(0, min(top_level, round(math.log(size, room_count) - 1)))
        for row, route in enumerate(chain):
            row_top = (view_top + row * row_height) * supersample
            swatch = int(row_height * 0.8) * supersample
            row_left = (panel_left + 30) * supersample
            color = text_color if route["level"] == current_level else dim_color
            if route["level"] == current_level:
                middle = row_top + swatch / 2
                frame_drawer.polygon([(panel_left * supersample, middle - 8 * supersample), (panel_left * supersample, middle + 8 * supersample), ((panel_left + 14) * supersample, middle)], text_color)
            frame_drawer.rectangle((row_left, row_top, row_left + swatch, row_top + swatch), room_colors[route["name"]] if route["level"] == current_level else blend(room_colors[route["name"]], background_color, 0.6))
            frame_drawer.text((row_left + swatch / 2, row_top + swatch / 2), route["name"], background_color, font=swatch_font, anchor="mm")
            title = "The workshop" if route["level"] == top_level else f"Level {route['level']} room"
            frame_drawer.text((row_left + swatch + 20 * supersample, row_top), title, color, font=label_font, anchor="la")
            frame_drawer.text((row_left + swatch + 20 * supersample, row_top + swatch), f"{route['size']:,} × {route['size']:,} tiles", color, font=row_font, anchor="ld")

        # And the step counter
        baseline = (frame_height - view_top) * supersample
        text = str(int(count)).rjust(counter_digits, "!")
        pixel_x = panel_left * supersample
        frame_drawer.text((pixel_x, baseline - counter_size - 20 * supersample), "Steps", text_color, font=label_font, anchor="ls")
        frame_drawer.text((pixel_x, baseline), "~" * counter_digits, ghost_color, font=counter_font, anchor="ls")
        frame_drawer.text((pixel_x, baseline), text, done_color if count == answer else text_color, font=counter_font, anchor="ls")

        helpers["save_frame"](frame.reduce(supersample), frame_drawer)

    for frame_number, (view, count, chain) in enumerate(plan):
        if frame_number % 100 == 0:
            print(f"Working on frame {frame_number} of {len(plan)}...")
        save_scene(view, count, chain)

def test(log):
    values = log.decode_values("""
Room "T":

92tt9
2929t
TTt2T
ttt29
99t9t

##.##
##..#
..#..
#...#
##.##


Room "t":

t9tt9
9t2tt
t9t9t
tt22t
9tt29

##.##
##..#
..#..
#..##
##.##


Room "9":

92229
ttt9t
t2ttt
t9t29
9tt9t

##.##
###.#
..#..
#.###
##.##


Room "2":

92299
222t2
222t2
9t222
29229

##.##
#..##
..#..
##..#
##.##

    """)

    log.test(calc(log, values, 1), '19472200')

def run(log, values):
    log("Part 1")
    log(calc(log, values, 1))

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
