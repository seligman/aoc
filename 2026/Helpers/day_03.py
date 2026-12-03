#!/usr/bin/env python3

DAY_NUM = 3
DAY_DESC = 'Day 3: Foggy Forest'

def calc(log, values, mode):
    from grid import Grid, Point
    grid = Grid.from_text(values)

    ret = 0

    if mode == 1:
        for x in grid.x_range():
            for y in grid.y_range():
                if grid[x, y] == "#":
                    off = 1
                    while x + off < grid.width() and y + off < grid.height():
                        if grid[x, y+off] == '#' and grid[x+off, y] == '#' and grid[x+off, y+off] == '#':
                            ret += 1
                        off += 1
    else:
        for x in grid.x_range():
            for y in grid.y_range():
                if grid[x, y] == "#":
                    for off_x in range(1, grid.width() - x):
                        for off_y in range(0, grid.height() - y):
                            if off_x + off_y >= 1:
                                ptx1, pty1 = x + off_x, y + off_y
                                ptx2, pty2 = ptx1 - off_y, pty1 + off_x
                                ptx3, pty3 = ptx2 - off_x, pty2 - off_y
                                if grid[ptx1, pty1] == '#' and grid[ptx2, pty2] == '#' and grid[ptx3, pty3] == '#':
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
