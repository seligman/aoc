#!/usr/bin/env python3

DAY_NUM = 6
DAY_DESC = 'Day 6: Obscured Airfield'

def calc(log, values, mode):
    from grid import Grid, Point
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
    x, y = 0, 0
    dx, dy = 1, 0
    used = set([corner])
    top = list()
    while True:
        old_point = grid[x, y]
        x += dx
        y += dy
        if (x, y) == (0, 0):
            break
        for pt, other in connects.items():
            if pt not in used:
                if len(other) in {2, 3}:
                    if old_point in other:
                        used.add(pt)
                        grid[x, y] = pt
                        if dx == 1:
                            top.append((pt, x, y))
                        if len(other) == 2:
                            if dx == 1:
                                dx = 0
                                dy = 1
                            elif dy == 1:
                                dx = -1
                                dy = 0
                            elif dx == -1:
                                dx = 0
                                dy = -1
                        break

    while len(top) > 0:
        top_pt, top_x, top_y = top.pop(0)
        for pt, other in connects.items():
            if pt not in used:
                if top_pt in other:
                    grid[top_x, top_y + 1] = pt
                    used.add(pt)
                    top.append((pt, top_x, top_y + 1))

    if mode == 1:
        return grid[grid.width() // 2, grid.height() // 2]
    elif mode == 2:
        ta, tb, tc = Point(47,30), Point(29,59), Point(56,35)
        for _ in range(2):
            for _ in range(2):
                for _ in range(4):
                    reverse = {key: (x, y) for (x, y), key in grid.grid.items()}
                    a, b, c = Point(reverse['1']), Point(reverse['2']), Point(reverse['3'])
                    if ta - a == tb - b == tc - c:
                        target = Point(reverse['2026'])
                        pt = target + (ta - a)
                        return f"{pt.x},{pt.y}"
                    grid.rotate()
                grid.flip_y()
            grid.flip_x()

    return 0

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
    log.test(calc(log, values, 2), 'TODO')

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
