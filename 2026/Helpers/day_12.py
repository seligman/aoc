#!/usr/bin/env python3

DAY_NUM = 12
DAY_DESC = 'Day 12: Unfathomable Workshop'

import heapq
from collections import deque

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

def mundane_links(layout):
    last = layout.width() - 1
    doors = {
        "n": (layout.row(0).index("."), 0),
        "e": (last, layout.column(-1).index(".")),
        "s": (layout.row(-1).index("."), last),
        "w": (0, layout.column(0).index(".")),
    }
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
            heapq.heappush(queue, (cost + 1, next_x, next_y, {"n": "s", "e": "w", "s": "n", "w": "e"}[side]))
    return best

def macro_links(template, links):
    last = template.width() - 1
    middle = last // 2
    doors = {
        "n": (middle, 0, "n"),
        "e": (last, middle, "e"),
        "s": (middle, last, "s"),
        "w": (0, middle, "w"),
    }
    result = {}
    for from_side, start in doors.items():
        best = shortest_paths(template, links, [start])
        for to_side, end in doors.items():
            if to_side != from_side and end in best:
                result[(from_side, to_side)] = best[end]
    return result

def calc(log, values, mode):
    templates, layouts = parse_rooms(values)
    links = {name: mundane_links(layout) for name, layout in layouts.items()}
    for level in range(8):
        links = {name: macro_links(template, links) for name, template in templates.items()}
    workshop = templates["T"]
    last = workshop.width() - 1
    best = shortest_paths(workshop, links, [(0, y_pos, "w") for y_pos in workshop.y_range()])
    return min(cost for (x_pos, y_pos, side), cost in best.items() if x_pos == last and side == "e")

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
