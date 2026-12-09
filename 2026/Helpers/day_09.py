#!/usr/bin/env python3

DAY_NUM = 9
DAY_DESC = 'Day 9: Peaceful Parlor'

def calc(log, values, mode):
    from grid import Grid, Point
    grid = Grid.from_text(values)

    def compare(other, pattern):
        for a, b in zip(other, pattern):
            if b == "#" and a != "#": return False
            elif b == "t" and a not in "|F7": return False
            elif b == "b" and a not in "|LJ": return False
            elif b == "l" and a not in "-LF": return False
            elif b == "r" and a not in "-J7": return False
        return True

    def to_str(cell):
        if cell == 0:
            return "#"
        else:
            return cell

    shapes = {
        frozenset("TB"): "|",
        frozenset("LR"): "-",
        frozenset("TL"): "J",
        frozenset("TR"): "L",
        frozenset("BR"): "F",
        frozenset("BL"): "7",
    }

    neighbors = [
        ("T",  0, -1, "|F7"),
        ("B",  0,  1, "|LJ"),
        ("L", -1,  0, "-FL"),
        ("R",  1,  0, "-J7"),
    ]

    directions = frozenset("TBLR")

    possible = []
    for x in grid.x_range():
        for y in grid.y_range():
            if grid[x, y] == ".":
                possible.append((x, y))


    while True:
        next_possible = []

        for x, y in possible:
            required = set()
            blocked = set()

            for d, dx, dy, connects in neighbors:
                c = to_str(grid[x + dx, y + dy])
                if c in connects:
                    required.add(d)
                elif c != ".":
                    blocked.add(d)

            temp = False

            if len(required) == 2:
                grid[x, y] = shapes[frozenset(required)]
            elif len(blocked) == 2:
                grid[x, y] = shapes[directions - blocked]
            else:
                temp = True

            if temp:
                next_possible.append((x, y))

        if len(next_possible) == len(possible):
            break
        possible = next_possible

    if mode == 2:
        from collections import deque
        from math import comb

        shapes = {
            "|": ((0, -1), (0, 1)),
            "-": ((-1, 0), (1, 0)),
            "F": ((0, 1), (1, 0)),
            "7": ((0, 1), (-1, 0)),
            "L": ((0, -1), (1, 0)),
            "J": ((0, -1), (-1, 0)),
        }

        cells = {
            (x, y)
            for x in grid.x_range()
            for y in grid.y_range()
            if grid[x, y] != "#"
        }

        n = len(cells)

        # Possible connections for each cell
        allowed = {}
        for x, y in cells:
            allowed[x, y] = {
                (x + dx, y + dy)
                for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0))
                if (x + dx, y + dy) in cells
            }

        # Required connections for each cell
        forced = {p: set() for p in cells}

        # Each path tracks its opposite endpoint and length.
        # Initially, every tile is a path of length one.
        end = {p: p for p in cells}
        size = {p: 1 for p in cells}

        todo = deque(cells)
        trail = []

        def forbid(p, q):
            if q in allowed[p]:
                allowed[p].remove(q)
                allowed[q].remove(p)

                trail.append(("off", p, q))
                todo.extend((p, q))

        def force(p, q):
            if q in forced[p]:
                return

            a, b = end[p], end[q]

            if a != q:
                # Merge the two paths.
                s, t = size[p], size[q]

                trail.append(("merge", a, b, p, q, s, t))

                end[a], end[b] = b, a
                size[a] = size[b] = s + t

            forced[p].add(q)
            forced[q].add(p)

            trail.append(("on", p, q))
            todo.extend((p, q))

            if a != q and size[a] < n:
                if b in allowed[a] and b not in forced[a]:
                    forbid(a, b)

        def propagate():
            while todo:
                p = todo.popleft()

                if len(forced[p]) == 2:
                    for q in allowed[p] - forced[p]:
                        forbid(p, q)

                elif len(allowed[p]) == 2:
                    for q in allowed[p] - forced[p]:
                        force(p, q)

        def rollback(mark):
            todo.clear()

            while len(trail) > mark:
                action, *args = trail.pop()

                if action == "on":
                    p, q = args
                    forced[p].remove(q)
                    forced[q].remove(p)

                elif action == "off":
                    p, q = args
                    allowed[p].add(q)
                    allowed[q].add(p)

                elif action == "merge":
                    a, b, p, q, s, t = args
                    end[a], end[b] = p, q
                    size[a], size[b] = s, t

        for x, y in cells:
            c = grid[x, y]

            if c in shapes:
                p = (x, y)
                wanted = {
                    (x + dx, y + dy)
                    for dx, dy in shapes[c]
                }

                for q in wanted:
                    force(p, q)

                for q in allowed[p] - wanted:
                    forbid(p, q)

        propagate()

        # If deduction alone isn't sufficient, try connections and
        # backtrack whenever a contradiction is discovered.
        stack = []

        while True:
            # Pick the tile with the fewest possible remaining shapes.
            p = min(
                (p for p in cells if len(forced[p]) < 2),
                key=lambda p: comb(
                    len(allowed[p]) - len(forced[p]),
                    2 - len(forced[p]),
                ),
                default=None,
            )

            if p is None:
                break

            q = min(allowed[p] - forced[p])

            stack.append((len(trail), p, q, False))

            while stack:
                mark, p, q, tried_on = stack.pop()

                rollback(mark)

                if not tried_on:
                    stack.append((mark, p, q, True))
                    force(p, q)
                else:
                    forbid(p, q)

                propagate()
                break

            else:
                raise ValueError("No single loop exists")

        # Convert the required connections back into trace characters.
        reverse = {
            frozenset(dirs): c
            for c, dirs in shapes.items()
        }

        for x, y in cells:
            grid[x, y] = reverse[frozenset(
                (qx - x, qy - y)
                for qx, qy in forced[x, y]
            )]

    total = 0
    for x in grid.x_range():
        for y in grid.y_range():
            cost = {
                "|": 2,
                "-": 3,
                "F": 5,
                "7": 7,
                "L": 11,
                "J": 13, 
            }
            cost = cost.get(grid[x, y], 0)
            total += cost * (1 + x * 1000 + y)

    return total

def test(log):
    values = log.decode_values("""
..........
.|.F..|...
..|....-..
...L.F-..J
L...#...-.
.....-...|
..7#L..|..
|.........
..||..-.-.
..........
    """)

    log.test(calc(log, values, 1), '1853455')
    log.test(calc(log, values, 2), '2663193')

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
