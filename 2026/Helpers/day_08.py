#!/usr/bin/env python3

DAY_NUM = 8
DAY_DESC = 'Day 8: Word Pass'

from math import isqrt

PART_OFFSETS = {1: 0, 2: 100000000000000}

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

def copy_source(seed_length, position):
    # Find the inverse of
    # Tn = (n*(n+1))/2

    # Building the string is going to be too big in part two, so
    # trace each character requested back to its position in the seed
    # directly.

    # - Each step N appends N characters to the string.
    # - This means the number of characters added to the seed follows
    #   a triangular number pattern (1, 3, 6, 10, 15, ...)
    # - So, use the inverse triangular number formula to determine
    #   which step appended the character we're after
    # - Find the character's offset within the step's block
    # - The block is reversed, calculate the position the character
    #   was in the non reversed string
    # - Rinse and repeat for each character

    past_seed = position - seed_length
    step = (isqrt(8 * past_seed + 1) + 1) // 2
    offset = past_seed - step * (step - 1) // 2
    return step, 2 * step - 2 - offset

def trace_back(seed, position):
    chain = [position]
    while chain[-1] >= len(seed):
        chain.append(copy_source(len(seed), chain[-1])[1])
    return chain

def calc(log, values, mode, draw=None):
    seed = values[0].split(": ")[1]
    pass_start = int(values[1].split(": ")[1])
    pass_len = int(values[2].split(": ")[1])

    def password_chains(part):
        first_position = pass_start + PART_OFFSETS[part] - 1
        return [trace_back(seed, position) for position in range(first_position, first_position + pass_len)]

    password = "".join(seed[chain[-1]] for chain in password_chains(mode))

    if draw is not None:
        last_step = copy_source(len(seed), max(len(seed), pass_start + pass_len - 2))[0]
        tape = [trace_back(seed, position) for position in range(len(seed) + last_step * (last_step + 1) // 2)]
        draw_word_pass(seed, tape, [password_chains(part) for part in sorted(PART_OFFSETS)], draw)

    return password

def draw_word_pass(seed, tape, part_chains, draw):
    from PIL import Image, ImageDraw, ImageFont
    import colorsys
    import math
    import os

    helpers = draw.get_helpers()

    frame_width, frame_height, supersample = 1920, 1080, 2
    view_left, view_top, view_size = 40, 40, 1000
    panel_left, panel_right, row_height = 1100, 1880, 62
    tape_columns = 40
    cell_size = view_size // tape_columns
    start_hold_frames, end_hold_frames = 60, 150
    first_step_frames, last_step_frames, step_speedup = 32, 7, 0.95
    read_share, stagger_share = 0.35, 0.45
    lift_glow_frames, lift_fly_frames, lift_hold_frames = 20, 50, 40
    switch_frames = 90
    jump_frames, lane_stagger_frames, drop_frames = 34, 14, 30
    fresh_steps = 4
    ruler_left, ruler_right, ruler_decades = 90, 990, 14
    lane_top, lane_pitch = 85, 56

    background_color = (0, 0, 0)
    cell_color = (22, 22, 22)
    letter_color = (150, 150, 150)
    seed_cell_color = (25, 62, 36)
    seed_band_color = (14, 40, 22)
    done_color = (90, 230, 110)
    active_color = (255, 110, 60)
    target_color = (192, 192, 255)
    trail_color = (255, 255, 255)
    text_color = (255, 255, 255)
    dim_color = (100, 100, 100)
    ghost_color = (28, 28, 28)
    grid_color = (32, 32, 32)
    box_color = (30, 30, 30)
    read_color = tuple(round(value * 255) for value in colorsys.hsv_to_rgb(0.6, 0.55, 0.7))

    def blend(start_color, end_color, amount):
        return tuple(round(start + (end - start) * amount) for start, end in zip(start_color, end_color))

    def fade(value, start, end):
        return max(0, min(1, (value - start) / (end - start)))

    def scaled(value):
        return value * supersample

    def letter_of(chain):
        return seed[chain[-1]]

    seed_length, pass_len = len(seed), len(part_chains[0])
    tape_letters = [letter_of(chain) for chain in tape]
    step_blocks = {}
    for position in range(seed_length, len(tape)):
        step_blocks.setdefault(copy_source(seed_length, position)[0], []).append(position)
    last_step = max(step_blocks)
    added_on = {position: step for step, positions in step_blocks.items() for position in positions}
    password_positions = [chains[0] for chains in part_chains[0]]
    passwords = ["".join(letter_of(chain) for chain in chains) for chains in part_chains]
    part_two_start = part_chains[1][0][0] + 1

    def step_frames(step):
        return max(last_step_frames, round(first_step_frames * step_speedup ** (step - 1)))

    part_two_lane_ends = [lane * lane_stagger_frames + (len(chain) - 1) * jump_frames for lane, chain in enumerate(part_chains[1])]
    part_two_frames = max(part_two_lane_ends) + drop_frames + 1
    total_jumps = sum(len(chain) - 1 for chain in part_chains[1])
    total_frames = (start_hold_frames + sum(step_frames(step) for step in step_blocks) + lift_glow_frames + lift_fly_frames
        + lift_hold_frames + switch_frames + part_two_frames + end_hold_frames)

    def font_for(pixels):
        return helpers["get_font"](scaled(pixels) / 1.5)

    title_font = font_for(52)
    subtitle_font = font_for(26)
    label_font = font_for(row_height * 0.45)
    row_font = font_for(row_height * 0.3)
    tape_font = font_for(cell_size * 0.7)
    lane_font = font_for(32)
    tick_font = font_for(18)

    segment_font_name = os.path.join("Helpers", "Font-DSEG14Classic-Bold.ttf")
    test_font = ImageFont.truetype(segment_font_name, 100)
    panel_width = panel_right - panel_left

    def counter_font_for(digits):
        size = int(100 * scaled(panel_width) / test_font.getlength("~" * digits))
        return ImageFont.truetype(segment_font_name, size), size

    big_counter = counter_font_for(7)
    long_counter = counter_font_for(len(str(part_two_start)))

    box_pitch = panel_width / pass_len
    box_size = box_pitch - 5
    box_font = font_for(box_size * 0.6)
    password_tops = [480, 590]

    def cell_corner(position):
        return scaled(view_left + (position % tape_columns) * cell_size), scaled(view_top + (position // tape_columns) * cell_size)

    def cell_center(position):
        corner_x, corner_y = cell_corner(position)
        return corner_x + scaled(cell_size) / 2, corner_y + scaled(cell_size) / 2

    def paint_tile(drawer, center_x, center_y, size, fill, letter, ink, outline=None):
        half_size = size / 2 - supersample
        drawer.rounded_rectangle((center_x - half_size, center_y - half_size, center_x + half_size, center_y + half_size), radius=size * 0.12, fill=fill, outline=outline, width=supersample)
        if letter:
            font = tape_font if size <= scaled(cell_size) * 1.05 else box_font
            drawer.text((center_x, center_y), letter, ink, font=font, anchor="mm")

    def paint_cell(drawer, position, fill, ink, outline=None):
        paint_tile(drawer, *cell_center(position), scaled(cell_size), fill, tape_letters[position], ink, outline)

    def settled_style(position, step):
        if position < seed_length:
            return seed_cell_color, done_color
        freshness = 1 - fade(step - added_on[position] - 1, 0, fresh_steps)
        return blend(cell_color, active_color, freshness * 0.85), blend(letter_color, text_color, freshness)

    def target_outline(position):
        return target_color if position in password_positions else None

    def box_center(part, index):
        return scaled(panel_left + index * box_pitch + box_size / 2), scaled(password_tops[part] + box_size / 2)

    def bezier(start, end, bend, amount):
        (start_x, start_y), (end_x, end_y) = start, end
        control_x = (start_x + end_x) / 2 + (end_y - start_y) * bend
        control_y = (start_y + end_y) / 2 - (end_x - start_x) * bend
        inverse = 1 - amount
        return (inverse * inverse * start_x + 2 * inverse * amount * control_x + amount * amount * end_x,
            inverse * inverse * start_y + 2 * inverse * amount * control_y + amount * amount * end_y)

    def draw_digits(drawer, label, value, digits, counter, baseline, finished, pixel_x=scaled(panel_left)):
        font, size = counter
        drawer.text((pixel_x, baseline - size - scaled(20)), label, text_color, font=label_font, anchor="ls")
        drawer.text((pixel_x, baseline), "~" * digits, ghost_color, font=font, anchor="ls")
        drawer.text((pixel_x, baseline), str(value).rjust(digits, "!"), done_color if finished else text_color, font=font, anchor="ls")

    def draw_title(drawer, subtitle):
        drawer.text((scaled(panel_left), scaled(view_top)), DAY_DESC, text_color, font=title_font, anchor="la")
        drawer.text((scaled(panel_left), scaled(view_top + 80)), subtitle, dim_color, font=subtitle_font, anchor="la")

    def draw_rows(drawer, rows, top):
        swatch = scaled(row_height)
        row_left = scaled(panel_left + 30)
        for row, (color, title, detail, active) in enumerate(rows):
            row_top = scaled(top + row * (row_height + 16))
            if active:
                middle = row_top + swatch / 2
                drawer.polygon([(scaled(panel_left), middle - scaled(8)), (scaled(panel_left), middle + scaled(8)), (scaled(panel_left + 14), middle)], text_color)
            drawer.rectangle((row_left, row_top, row_left + swatch, row_top + swatch), color if active else blend(color, background_color, 0.4))
            ink = text_color if active else dim_color
            drawer.text((row_left + swatch + scaled(20), row_top), title, ink, font=label_font, anchor="la")
            drawer.text((row_left + swatch + scaled(20), row_top + swatch), detail, ink, font=row_font, anchor="ld")

    def draw_password(drawer, part, label, letters):
        drawer.text((scaled(panel_left), scaled(password_tops[part] - 12)), label, text_color, font=label_font, anchor="ls")
        for index in range(pass_len):
            center_x, center_y = box_center(part, index)
            letter = letters[index] if index < len(letters) else None
            if letter:
                paint_tile(drawer, center_x, center_y, scaled(box_size), background_color, letter, done_color, done_color)
            else:
                paint_tile(drawer, center_x, center_y, scaled(box_size), box_color, None, None, (60, 60, 60))

    part_one_label = f"Part 1, letters {password_positions[0] + 1:,} to {password_positions[-1] + 1:,}"
    part_two_label = f"Part 2, letters {part_two_start:,} on"

    def landed_letters(part, landed):
        return [passwords[part][index] if index in landed else None for index in range(pass_len)]

    frame_count = [0]

    def save(frame):
        if frame_count[0] % 100 == 0:
            print(f"Working on frame {frame_count[0]} of {total_frames}...")
        frame_count[0] += 1
        helpers["save_frame"](frame.reduce(supersample), None)

    def tape_base(step):
        base, base_drawer = helpers["new_frame"](scaled(frame_width), scaled(frame_height), background_color)
        tape_length = seed_length + (step - 1) * step // 2
        for position in range(len(tape)):
            if position < tape_length:
                fill, ink = settled_style(position, step)
                paint_cell(base_drawer, position, fill, ink, target_outline(position))
            elif position in password_positions:
                paint_tile(base_drawer, *cell_center(position), scaled(cell_size), background_color, None, None, target_color)
        return base

    def part_one_panel(drawer, step, reading, tape_length, password_letters):
        draw_title(drawer, "Part 1: Growing the password tape")
        block = step_blocks[step]
        draw_rows(drawer, [
            (seed_cell_color, f"Seed: {seed}", "", False),
            (read_color, f"Step {step}: read {step} letters", "", reading is True),
            (active_color, "Reversed onto the end", "", reading is False),
        ], 180)
        draw_password(drawer, 0, part_one_label, password_letters)
        baseline = scaled(frame_height - view_top)
        draw_digits(drawer, "Step", step, len(str(last_step)), big_counter, baseline, step == last_step)
        draw_digits(drawer, "Tape length", tape_length, len(str(len(tape))), big_counter, baseline, tape_length == len(tape), scaled(panel_right) - big_counter[0].getlength("~" * len(str(len(tape)))))

    def part_one_frame(step, amount, base):
        frame = base.copy()
        drawer = ImageDraw.Draw(frame)
        block = step_blocks[step]
        reading = fade(amount, 0, read_share)
        for position in block:
            source = tape[position][1]
            paint_cell(drawer, source, blend(settled_style(source, step)[0], read_color, reading), blend(settled_style(source, step)[1], text_color, reading), target_outline(source))
        flight_length = (1 - read_share) * (1 - stagger_share)
        flying, landed = [], 0
        for offset, position in enumerate(block):
            launch = read_share + (1 - read_share) * stagger_share * offset / max(1, len(block) - 1)
            flight = fade(amount, launch, launch + flight_length)
            if flight >= 1:
                landed += 1
                paint_cell(drawer, position, blend(cell_color, active_color, 0.85), text_color, target_outline(position))
            elif flight > 0:
                flying.append((position, flight))
        for position, flight in flying:
            center_x, center_y = bezier(cell_center(tape[position][1]), cell_center(position), 0.2, draw.ease(flight))
            paint_tile(drawer, center_x, center_y, scaled(cell_size) * (1 + 0.4 * math.sin(math.pi * flight)), active_color, tape_letters[position], text_color)
        tape_length = seed_length + (step - 1) * step // 2 + landed
        part_one_panel(drawer, step, amount < read_share, tape_length, [])
        return frame

    def part_one_lift_frame(base, glow, flights):
        frame = base.copy()
        drawer = ImageDraw.Draw(frame)
        for position in password_positions:
            paint_cell(drawer, position, blend(settled_style(position, last_step + 1)[0], target_color, glow), blend(letter_color, background_color, glow), target_color)
        landed = set()
        for index, flight in enumerate(flights):
            if flight >= 1:
                landed.add(index)
        part_one_panel(drawer, last_step, None, len(tape), landed_letters(0, landed))
        for index, flight in enumerate(flights):
            if 0 < flight < 1:
                center_x, center_y = bezier(cell_center(password_positions[index]), box_center(0, index), -0.15, draw.ease(flight))
                size = scaled(cell_size) + (scaled(box_size) - scaled(cell_size)) * draw.ease(flight)
                paint_tile(drawer, center_x, center_y, size, target_color, passwords[0][index], background_color)
        return frame

    def ruler_x(position):
        return scaled(view_left + ruler_left + (ruler_right - ruler_left) * math.log10(position + 1) / ruler_decades)

    def lane_y(lane):
        return scaled(view_top + lane_top + lane * lane_pitch)

    def arc_point(start, end, lane, amount):
        start_x, end_x = ruler_x(start), ruler_x(end)
        height = min(scaled(lane_pitch) * 0.7, abs(start_x - end_x) * 0.4)
        return start_x + (end_x - start_x) * amount, lane_y(lane) - height * math.sin(math.pi * amount)

    def arc_points(start, end, lane, amount):
        pieces = max(2, int(40 * amount))
        return [arc_point(start, end, lane, amount * piece / pieces) for piece in range(pieces + 1)]

    ruler, ruler_drawer = helpers["new_frame"](scaled(frame_width), scaled(frame_height), background_color)
    ruler_drawer.rectangle((scaled(view_left), scaled(view_top), (ruler_x(seed_length - 1) + ruler_x(seed_length)) / 2, scaled(view_top + view_size)), seed_band_color)
    for decade in range(ruler_decades + 1):
        decade_x = ruler_x(10 ** decade - 1)
        ruler_drawer.line((decade_x, scaled(view_top + 30), decade_x, scaled(view_top + view_size - 45)), grid_color, supersample)
        if decade % 2 == 0 and decade > 0:
            ruler_drawer.text((decade_x, scaled(view_top + view_size - 15)), f"10^{decade}", dim_color, font=tick_font, anchor="ms")
    ruler_drawer.text((scaled(view_left + 12), scaled(view_top + view_size - 15)), "Seed", done_color, font=tick_font, anchor="ls")
    for lane in range(pass_len):
        ruler_drawer.line((ruler_x(0), lane_y(lane), ruler_x(part_two_start), lane_y(lane)), (14, 14, 14), supersample)

    def part_two_frame(time):
        frame = ruler.copy()
        drawer = ImageDraw.Draw(frame)
        jumps_done, landed, drops, dots = 0, set(), [], []
        for lane, chain in enumerate(part_chains[1]):
            lane_time = time - lane * lane_stagger_frames
            for jump, (start, end) in enumerate(zip(chain, chain[1:])):
                progress = fade(lane_time, jump * jump_frames, (jump + 1) * jump_frames)
                if progress <= 0:
                    break
                drawer.line(arc_points(start, end, lane, draw.ease(progress)), trail_color, scaled(2), joint="curve")
                dots.append((ruler_x(start), lane_y(lane), trail_color))
                if progress >= 1:
                    jumps_done += 1
            lane_time = max(0, lane_time)
            finished = lane_time >= (len(chain) - 1) * jump_frames
            jump = min(len(chain) - 2, int(lane_time // jump_frames))
            location = arc_point(chain[jump], chain[jump + 1], lane, draw.ease(fade(lane_time, jump * jump_frames, (jump + 1) * jump_frames)))
            dots.append(location + (done_color if finished else active_color,))
            if finished:
                drawer.text((location[0] - scaled(22), location[1]), letter_of(chain), done_color, font=lane_font, anchor="mm")
                drop = fade(lane_time, (len(chain) - 1) * jump_frames, (len(chain) - 1) * jump_frames + drop_frames)
                if drop >= 1:
                    landed.add(lane)
                else:
                    drops.append((lane, location, drop))
        for dot_x, dot_y, color in dots:
            radius = scaled(5) if color != trail_color else scaled(3.5)
            drawer.ellipse((dot_x - radius, dot_y - radius, dot_x + radius, dot_y + radius), color, background_color, supersample)
        draw_title(drawer, "Part 2: Tracing each letter back to the seed")
        drawer.text((scaled(panel_left), scaled(190)), "Each letter jumps back to where it was copied from,", dim_color, font=row_font, anchor="la")
        drawer.text((scaled(panel_left), scaled(222)), "until it lands in the seed. The ruler is logarithmic.", dim_color, font=row_font, anchor="la")
        draw_password(drawer, 0, part_one_label, passwords[0])
        draw_password(drawer, 1, part_two_label, landed_letters(1, landed))
        baseline = scaled(frame_height - view_top)
        draw_digits(drawer, "Starting letter", part_two_start, len(str(part_two_start)), long_counter, baseline, False)
        draw_digits(drawer, "Jumps traced", jumps_done, len(str(total_jumps)), big_counter, baseline - long_counter[1] - scaled(90), jumps_done == total_jumps)
        for lane, location, drop in drops:
            center_x, center_y = bezier(location, box_center(1, lane), -0.2, draw.ease(drop))
            size = scaled(cell_size) + (scaled(box_size) - scaled(cell_size)) * draw.ease(drop)
            paint_tile(drawer, center_x, center_y, size, done_color, letter_of(part_chains[1][lane]), background_color)
        return frame

    base = tape_base(1)
    save(part_one_frame(1, 0, base))
    helpers["copy_last_frame"](start_hold_frames - 1)
    frame_count[0] += start_hold_frames - 1
    for step in sorted(step_blocks):
        base = tape_base(step)
        frames = step_frames(step)
        for frame_index in range(1, frames + 1):
            save(part_one_frame(step, frame_index / frames, base))

    base = tape_base(last_step + 1)
    for frame_index in range(1, lift_glow_frames + 1):
        save(part_one_lift_frame(base, draw.ease(frame_index / lift_glow_frames), [0] * pass_len))
    for frame_index in range(1, lift_fly_frames + 1):
        amount = frame_index / lift_fly_frames
        save(part_one_lift_frame(base, 1, [fade(amount, index * 0.4 / pass_len, index * 0.4 / pass_len + 0.6) for index in range(pass_len)]))
    part_one_final = part_one_lift_frame(base, 1, [1] * pass_len)
    save(part_one_final)
    helpers["copy_last_frame"](lift_hold_frames - 1)
    frame_count[0] += lift_hold_frames - 1

    part_two_first = part_two_frame(0)
    shared, shared_drawer = helpers["new_frame"](scaled(frame_width), scaled(frame_height), background_color)
    draw_title(shared_drawer, "")
    draw_password(shared_drawer, 0, part_one_label, passwords[0])
    for frame_index in range(1, switch_frames + 1):
        amount = frame_index / switch_frames
        if amount <= 0.5:
            save(Image.blend(part_one_final, shared, draw.ease(amount * 2)))
        else:
            save(Image.blend(shared, part_two_first, draw.ease(amount * 2 - 1)))
    for time in range(1, part_two_frames + 1):
        save(part_two_frame(time))
    helpers["copy_last_frame"](end_hold_frames)

def test(log):
    values = log.decode_values("""
Seed: abcde
Password start: 60
Password length: 8
    """)

    log.test(calc(log, values, 1), 'dceacbed')
    log.test(calc(log, values, 2), 'edebcaac')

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
