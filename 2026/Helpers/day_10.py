#!/usr/bin/env python3

DAY_NUM = 10
DAY_DESC = 'Day 10: Icy Expanse'

def calc(log, values, mode):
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
        for robot, target, cell in zip(robots, targets, cells):
            if robot:
                ret *= solve_broadcast(robot, target, cell, dirs)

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
    heap = [(start_h, 0, start)]
    while heap:
        est, neg_cost, state = heapq.heappop(heap)
        cost = -neg_cost
        if cost != best[state]:
            continue
        if est == cost:
            return cost
        next_cost = cost + 1
        for dir_idx in range(dir_count):
            next_state = tuple(moves[robot][dir_idx][pos] for robot, pos in enumerate(state))
            if next_state == state or next_cost >= best.get(next_state, big_number):
                continue
            next_h = heuristic(next_state)
            if next_h >= big_number:
                continue
            best[next_state] = next_cost
            heapq.heappush(heap, (next_cost + next_h, -next_cost, next_state))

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
