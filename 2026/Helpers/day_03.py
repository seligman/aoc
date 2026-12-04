#!/usr/bin/env python3

DAY_NUM = 3
DAY_DESC = 'Day 3: Foggy Forest'

import itertools

def calc(log, values, mode):
    from grid import Grid, Point
    grid = Grid.from_text(values)

    blocks = []
    for x in grid.x_range():
        for y in grid.y_range():
            if grid[x, y] == '#':
                blocks.append(Point(x, y))
    has_block = set(blocks)

    ret = 0

    if mode == 1:
        test_pts = lambda pt1, pt2: pt1.y == pt2.y and pt2.x > pt1.x
    else:
        test_pts = lambda pt1, pt2: pt1.y >= pt2.y and pt2.x > pt1.x

    for pt1, pt2 in itertools.combinations(blocks, 2):
        if test_pts(pt1, pt2):
            offset = Point(pt2.x - pt1.x, pt2.y - pt1.y)

            pt3 = Point(pt2.x - offset.y, pt2.y + offset.x)
            pt4 = Point(pt3.x - offset.x, pt3.y - offset.y)

            if pt3 in has_block and pt4 in has_block:
                ret += 1

    return ret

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
