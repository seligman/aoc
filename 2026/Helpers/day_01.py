#!/usr/bin/env python3

DAY_NUM = 1
DAY_DESC = 'Day 1: Dusty Shed'

def calc(log, values, mode):
    from collections import defaultdict
    counts = defaultdict(int)
    for x in values:
        counts[int(x)] += 1
    counts = [(k, v) for k, v in counts.items()]
    counts.sort(key=lambda x: x[1])

    if mode == 1:
        x = [x[0] for x in counts[-3:]]
    else:
        x = [x[0] for x in counts[:3]]
    return x[0] * x[1] * x[2]
    return ", ".join([f"{x[0]}" for x in counts[-3:]])
    # TODO: Delete or use these
    # from parsers import get_ints, get_floats
    # from grid import Grid, Point
    # grid = Grid.from_text(values)
    # from program import Program
    # program = Program(values)

    # TODO
    return 0

def test(log):
    values = log.decode_values("""
57
57
55
57
76
78
57
45
43
78
43
76
43
78
57
45
57
76
43
43
76

    """)

    log.test(calc(log, values, 1), '186276')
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
