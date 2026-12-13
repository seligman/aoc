#!/usr/bin/env python3

DAY_NUM = 4
DAY_DESC = 'Day 4: Perilous Pier'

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

def shortest_pattern(row, attempts):
    for period in range(1, len(row) + 1):
        pattern = list(row[:period])
        clash = None
        for index, char in enumerate(row):
            other = pattern[index % period]
            if other == '?' or char == '?' or other == char:
                if other == '?' and char != '?':
                    pattern[index % period] = char
            else:
                clash = index
                break
        attempts.append((period, clash))
        if clash is None:
            return pattern
    return []

def calc(log, values, mode, draw=None):
    if mode == 2:
        values = [''.join(values)]

    ret = 0

    for row in values:
        attempts = []
        pattern = shortest_pattern(row, attempts)
        ret += len(pattern)

    if draw is not None:
        draw_barcode(values[-1], attempts, pattern, draw)

    return ret

def draw_barcode(barcode, attempts, pattern, draw):
    from PIL import Image, ImageDraw, ImageFont
    import colorsys
    import math
    import os

    helpers = draw.get_helpers()

    frame_width, frame_height, supersample = 1920, 1080, 2
    view_left, view_top, view_size = 40, 40, 1000
    panel_left, row_height = 1100, 62
    window_columns, tile_pitch, tile_gap, header_gap = 40, 25, 3, 10
    tape_width, tape_top, strip_height, strip_gap = 1000, 34, 6, 2
    fold_label_top, header_top = 256, 278
    tick_min_period, glyph_min_pitch = 40, 18
    start_hold_frames, end_hold_frames = 60, 150
    slow_periods, slow_settle_frames, slow_tile_frames, slow_clash_frames = 3, 20, 8, 50
    medium_periods, medium_settle_frames, medium_tile_frames, medium_clash_frames = 9, 6, 1, 20
    fast_start_speed, fast_growth, fast_top_speed, fast_brake, fast_end_speed, fast_clash_frames = 0.25, 1.03, 12, 25, 0.12, 45
    scan_frames, agree_frames, fill_frames, zoom_frames, reprint_frames = 120, 30, 120, 180, 90
    flash_columns, unread_amount, tape_unread_amount = 4, 0.65, 0.5

    background_color = (0, 0, 0)
    unknown_color = (48, 48, 48)
    glyph_color = (110, 110, 110)
    bar_color = (28, 28, 28)
    active_color = (255, 110, 60)
    clash_color = (255, 70, 70)
    done_color = (90, 230, 110)
    text_color = (255, 255, 255)
    dim_color = (100, 100, 100)
    ghost_color = (28, 28, 28)
    flash_color = (255, 255, 255)

    def blend(start_color, end_color, amount):
        return tuple(round(start + (end - start) * amount) for start, end in zip(start_color, end_color))

    def fade(value, start, end):
        return max(0, min(1, (value - start) / (end - start)))

    color_hues = {"r": 0, "o": 28, "y": 55, "g": 125, "b": 212, "v": 275}
    color_names = {"r": "red", "o": "orange", "y": "yellow", "g": "green", "b": "blue", "v": "violet"}
    tile_colors = {name: tuple(round(value * 255) for value in colorsys.hsv_to_rgb(hue / 360, 0.55, 0.7)) for name, hue in color_hues.items()}
    tile_colors["?"] = unknown_color

    tape_length = len(barcode)
    answer = len(pattern)
    last_failed = answer - 1
    clash_at = dict(attempts)
    fold_rows = math.ceil(tape_length / answer)
    final_row_pitch = (view_size - header_top - header_gap) / (fold_rows + 1)
    unread_columns = pattern.count("?")
    reprinted = "".join(pattern[index % answer] if char == "?" else char for index, char in enumerate(barcode))

    base_scene = {"period": 1, "read": 0, "clash": None, "state": "reading", "thrown": 0, "fill": 0, "zoom": 0, "reprint": 0, "focus": 0}
    plan = []
    def add(frames, **changes):
        plan.extend([dict(base_scene, **changes)] * frames)

    def try_period(period, settle_frames, tile_frames, clash_frames):
        clash = clash_at[period]
        details = {"period": period, "thrown": period - 1, "focus": clash % period}
        add(settle_frames, **details)
        for read in range(1, clash + 1):
            add(tile_frames, read=read, **details)
        add(clash_frames, **dict(details, read=clash + 1, clash=clash, state="clash", thrown=period))

    def show_clash(period, frames):
        clash = clash_at[period]
        add(frames, period=period, read=clash + 1, clash=clash, state="clash", thrown=period, focus=clash % period)

    add(start_hold_frames)
    for period in range(1, slow_periods + 1):
        try_period(period, slow_settle_frames, slow_tile_frames, slow_clash_frames)
    for period in range(slow_periods + 1, medium_periods + 1):
        try_period(period, medium_settle_frames, medium_tile_frames, medium_clash_frames)

    position, fast_frame = medium_periods + 1.0, 0
    while int(position) < last_failed:
        show_clash(int(position), 1)
        speed = min(fast_top_speed, fast_start_speed * fast_growth ** fast_frame, max(fast_end_speed, (last_failed - position) / fast_brake))
        position += speed
        fast_frame += 1
    show_clash(last_failed, fast_clash_frames)

    finished = {"period": answer, "read": tape_length, "state": "agree", "thrown": last_failed}
    for frame in range(1, scan_frames + 1):
        add(1, **dict(finished, read=round(tape_length * frame / scan_frames), state="reading"))
    add(agree_frames, **finished)
    for frame in range(1, fill_frames + 1):
        add(1, **dict(finished, fill=window_columns * frame / fill_frames))
    for frame in range(1, zoom_frames + 1):
        amount = draw.ease(frame / zoom_frames)
        fill_amount = draw.ease(fade(frame / zoom_frames, 0.1, 1))
        fill = window_columns * ((answer + flash_columns) / window_columns) ** fill_amount
        add(1, **dict(finished, fill=fill, zoom=amount))
    for frame in range(1, reprint_frames + 1):
        add(1, **dict(finished, fill=answer + flash_columns, zoom=1, reprint=round(tape_length * frame / reprint_frames)))
    add(end_hold_frames, **dict(finished, fill=answer + flash_columns, zoom=1, reprint=tape_length))

    def scaled(value):
        return round(value * supersample)

    strip_count = math.ceil(tape_length / tape_width)
    strip_pitch = strip_height + strip_gap

    def tape_canvas(chars, amount):
        pixels = Image.new("RGB", (tape_width, strip_count), background_color)
        pixels.putdata([blend(tile_colors[char], background_color, amount) for char in chars] + [background_color] * (tape_width * strip_count - len(chars)))
        canvas = Image.new("RGB", (scaled(view_size), scaled(strip_count * strip_pitch)), background_color)
        for strip in range(strip_count):
            stripe = pixels.crop((0, strip, tape_width, strip + 1)).resize((scaled(view_size), scaled(strip_height)), Image.Resampling.NEAREST)
            canvas.paste(stripe, (0, scaled(strip * strip_pitch)))
        return canvas

    bright_tape = tape_canvas(barcode, 0)
    dim_tape = tape_canvas(barcode, tape_unread_amount)
    reprinted_tape = tape_canvas(reprinted, 0)

    def tape_point(index):
        return view_left + (index % tape_width) * view_size / tape_width, view_top + tape_top + (index // tape_width) * strip_pitch

    def paste_tape_prefix(frame, canvas, count):
        full_strips, remainder = divmod(min(count, tape_length), tape_width)
        origin = (scaled(view_left), scaled(view_top + tape_top))
        if full_strips > 0:
            frame.paste(canvas.crop((0, 0, canvas.width, scaled(full_strips * strip_pitch))), origin)
        if remainder > 0:
            strip_top = scaled(full_strips * strip_pitch)
            frame.paste(canvas.crop((0, strip_top, scaled(remainder * view_size / tape_width), strip_top + scaled(strip_height))), (origin[0], origin[1] + strip_top))

    def mark_tape(drawer, index, color, reach):
        point_x, point_y = tape_point(index)
        tile_width = view_size / tape_width
        drawer.rectangle((scaled(point_x - reach), scaled(point_y - reach), scaled(point_x + tile_width + reach), scaled(point_y + strip_height + reach)), outline=color, width=supersample)

    def draw_fold_ticks(drawer, period):
        if period < tick_min_period:
            return
        for index in range(period, tape_length, period):
            point_x, point_y = tape_point(index)
            drawer.rectangle((scaled(point_x), scaled(point_y - 2), scaled(point_x) + supersample - 1, scaled(point_y + strip_height + 2)), text_color)

    segment_font_name = os.path.join("Helpers", "Font-DSEG14Classic-Bold.ttf")
    counter_digits = len(str(answer))
    counter_gap = 40
    counter_width = (frame_width - panel_left - view_left - counter_gap) / 2
    test_font = ImageFont.truetype(segment_font_name, 100)
    counter_size = int(100 * counter_width * supersample / test_font.getlength("~" * counter_digits))
    counter_font = ImageFont.truetype(segment_font_name, counter_size)
    title_font = helpers["get_font"](row_height * 0.7 * supersample / 1.5)
    row_font = helpers["get_font"](row_height * 0.3 * supersample / 1.5)
    label_font = helpers["get_font"](row_height * 0.45 * supersample / 1.5)
    glyph_font = helpers["get_font"](tile_pitch * 0.6 * supersample / 1.5)

    bar_top, bar_height = 215, 30
    bar_right = frame_width - view_left
    list_top, list_spacing = 340, row_height + 24
    counter_baseline = frame_height - view_top
    counter_lefts = [panel_left, panel_left + counter_width + counter_gap]

    background, background_drawer = helpers["new_frame"](frame_width * supersample, frame_height * supersample, background_color)
    background_drawer.text((scaled(view_left), scaled(view_top)), f"The joined barcode: {tape_length:,} colors, {barcode.count('?'):,} unreadable", dim_color, font=row_font, anchor="la")
    background.paste(dim_tape, (scaled(view_left), scaled(view_top + tape_top)))
    background_drawer.text((scaled(panel_left), scaled(view_top)), "Day 4: Perilous Pier", text_color, font=title_font, anchor="la")
    background_drawer.text((scaled(panel_left), scaled(bar_top - 14)), "Periods tried", text_color, font=label_font, anchor="ls")
    background_drawer.rectangle((scaled(panel_left), scaled(bar_top), scaled(bar_right) - 1, scaled(bar_top + bar_height) - 1), bar_color)
    for counter_left, title in zip(counter_lefts, ["Thrown out", "Period"]):
        background_drawer.text((scaled(counter_left), scaled(counter_baseline) - counter_size - scaled(20)), title, text_color, font=label_font, anchor="ls")
        background_drawer.text((scaled(counter_left), scaled(counter_baseline)), "~" * counter_digits, ghost_color, font=counter_font, anchor="ls")

    def known_color(period, column, read):
        if period == answer and read >= tape_length:
            return pattern[column]
        for index in range(column, min(read, tape_length), period):
            if barcode[index] != "?":
                return barcode[index]
        return "?"

    def fold_layout(scene):
        period, zoom = scene["period"], scene["zoom"]
        column_pitch = tile_pitch * (view_size / period / tile_pitch) ** zoom
        row_pitch = tile_pitch + (final_row_pitch - tile_pitch) * zoom
        if period <= window_columns:
            return 0, period, (window_columns - period) * tile_pitch / 2, column_pitch, row_pitch
        first_column = 0 if scene["focus"] < window_columns - 5 else scene["focus"] - (window_columns - 5)
        last_column = min(period, first_column + math.ceil(view_size / column_pitch))
        return first_column, last_column, 0, column_pitch, row_pitch

    def draw_fold(drawer, scene):
        period, read, fill = scene["period"], scene["read"], scene["fill"]
        first_column, last_column, offset, column_pitch, row_pitch = fold_layout(scene)
        gap_x = tile_gap * column_pitch / tile_pitch
        show_glyphs = column_pitch >= glyph_min_pitch
        rows_top = header_top + row_pitch + header_gap
        visible_rows = min(math.ceil(tape_length / period), math.ceil((view_size - rows_top) / row_pitch))

        def tile_box(column, top):
            left = view_left + offset + (column - first_column) * column_pitch
            right = max(scaled(left), scaled(left + column_pitch - gap_x) - 1)
            return (scaled(left), scaled(view_top + top), right, scaled(view_top + top + row_pitch - tile_gap) - 1)

        def paint_tile(box, char, color):
            drawer.rectangle(box, color)
            if char == "?" and show_glyphs:
                drawer.text(((box[0] + box[2]) / 2, (box[1] + box[3]) / 2), "?", blend(glyph_color, background_color, unread_amount if color != unknown_color else 0), font=glyph_font, anchor="mm")

        for column in range(first_column, last_column):
            flash = max(0, 1 - (fill - column) / flash_columns) if column < fill else 0
            header_char = known_color(period, column, read)
            if column < fill and header_char != "?":
                header_color = blend(tile_colors[header_char], flash_color, flash * 0.6)
            else:
                header_color = tile_colors[header_char]
            paint_tile(tile_box(column, header_top), header_char, header_color)
            for row in range(visible_rows):
                index = row * period + column
                if index >= tape_length:
                    break
                char = barcode[index]
                if char == "?" and column < fill and pattern[column] != "?":
                    char, color = pattern[column], blend(tile_colors[pattern[column]], flash_color, flash * 0.6)
                else:
                    color = tile_colors[char]
                if index >= read:
                    color = blend(color, background_color, unread_amount)
                paint_tile(tile_box(column, rows_top + row * row_pitch), char, color)

        def outline_tile(index, color, reach):
            column, row = index % period, index // period
            if first_column <= column < last_column and row < visible_rows:
                left, top, right, bottom = tile_box(column, rows_top + row * row_pitch)
                drawer.rectangle((left - scaled(reach), top - scaled(reach), right + scaled(reach), bottom + scaled(reach)), outline=color, width=scaled(3))

        if scene["clash"] is not None:
            clash_column = scene["clash"] % period
            header_left, header_top_edge, header_right, header_bottom = tile_box(clash_column, header_top)
            clash_bottom = tile_box(clash_column, rows_top + (scene["clash"] // period) * row_pitch)[3]
            drawer.rectangle((header_left - scaled(4), header_top_edge - scaled(4), header_right + scaled(4), clash_bottom + scaled(4)), outline=blend(clash_color, background_color, 0.5), width=supersample)
            drawer.rectangle((header_left - scaled(1), header_top_edge - scaled(1), header_right + scaled(1), header_bottom + scaled(1)), outline=clash_color, width=scaled(3))
            outline_tile(scene["clash"], clash_color, 1)
        elif scene["state"] == "reading" and 0 < read < tape_length:
            outline_tile(read - 1, active_color, 1)

    def fold_label(scene):
        period = scene["period"]
        if scene["zoom"] > 0:
            return f"All {period:,} columns: the pattern to print", done_color
        if scene["state"] == "agree":
            return f"Period {period:,}: columns agrees", done_color
        if scene["state"] == "clash":
            return f"Period {period:,}: column {scene['clash'] % period + 1:,} clashes", clash_color
        if scene["read"] == 0:
            return f"Period {period:,}: cut {period:,}", text_color
        return f"Period {period:,}: reading tile {scene['read']:,}", text_color

    def draw_tape(frame, drawer, scene):
        paste_tape_prefix(frame, bright_tape, scene["read"])
        if scene["reprint"] > 0:
            paste_tape_prefix(frame, reprinted_tape, scene["reprint"])
        if scene["zoom"] == 0:
            draw_fold_ticks(drawer, scene["period"])
        if scene["clash"] is not None:
            mark_tape(drawer, scene["clash"], clash_color, 4)
        elif scene["state"] == "reading" and 0 < scene["read"] < tape_length:
            mark_tape(drawer, scene["read"] - 1, active_color, 4)
        elif 0 < scene["reprint"] < tape_length:
            mark_tape(drawer, scene["reprint"] - 1, done_color, 4)

    def list_rows(scene):
        return [
            ("reading", active_color, "Folding the barcode", ""),
            ("clash", clash_color, "Clash, period thrown out", ""),
            ("agree", done_color, "Every column agrees", ""),
        ]

    def draw_panel(drawer, scene):
        thrown = scene["thrown"]
        bar_width = bar_right - panel_left
        if thrown > 0:
            drawer.rectangle((scaled(panel_left), scaled(bar_top), scaled(panel_left + bar_width * thrown / answer) - 1, scaled(bar_top + bar_height) - 1), clash_color)
        if scene["state"] == "agree":
            drawer.rectangle((scaled(bar_right - max(3, bar_width / answer)), scaled(bar_top), scaled(bar_right) - 1, scaled(bar_top + bar_height) - 1), done_color)
        drawer.text((scaled(panel_left), scaled(bar_top + bar_height + 12)), f"{thrown:,} thrown out", dim_color, font=row_font, anchor="la")

        swatch = scaled(row_height)
        row_left = scaled(panel_left + 30)
        for row, (state, swatch_color, title, detail) in enumerate(list_rows(scene)):
            row_top = scaled(list_top + row * list_spacing)
            current = state == scene["state"]
            color = text_color if current else dim_color
            if current:
                middle = row_top + swatch / 2
                drawer.polygon([(scaled(panel_left), middle - scaled(8)), (scaled(panel_left), middle + scaled(8)), (scaled(panel_left + 14), middle)], text_color)
            drawer.rectangle((row_left, row_top, row_left + swatch, row_top + swatch), swatch_color if current else blend(swatch_color, background_color, 0.6))
            drawer.text((row_left + swatch + scaled(20), row_top), title, color, font=label_font, anchor="la")
            drawer.text((row_left + swatch + scaled(20), row_top + swatch), detail, color, font=row_font, anchor="ls")

        for counter_left, value, counter_color in zip(counter_lefts, [thrown, scene["period"]], [text_color, done_color if scene["state"] == "agree" else text_color]):
            drawer.text((scaled(counter_left), scaled(counter_baseline)), str(value).rjust(counter_digits, "!"), counter_color, font=counter_font, anchor="ls")

    def save_scene(scene):
        frame = background.copy()
        drawer = ImageDraw.Draw(frame)
        draw_tape(frame, drawer, scene)
        label, label_color = fold_label(scene)
        drawer.text((scaled(view_left), scaled(view_top + fold_label_top)), label, label_color, font=label_font, anchor="ls")
        if scene["zoom"] == 0:
            drawer.text((scaled(view_left + view_size), scaled(view_top + fold_label_top)), "Top row: each column's color", dim_color, font=row_font, anchor="rs")
        draw_fold(drawer, scene)
        draw_panel(drawer, scene)
        helpers["save_frame"](frame.reduce(supersample), drawer)

    for frame_number, scene in enumerate(plan):
        if frame_number % 100 == 0:
            print(f"Working on frame {frame_number} of {len(plan)}...")
        save_scene(scene)

def test(log):
    values = log.decode_values("""
rgbrgbrgbr
?rv
o??v???y
??bg?v??
??b?????
???
    """)

    log.test(calc(log, values, 1), '16')

    values = log.decode_values("""
rro??
?g
?g???
??r?????
??g?
??
yy?v?o
???v
b?g??
?y??v?or
????r?o
??
?????
?r??v?r
    """)

    log.test(calc(log, values, 2), '16')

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
