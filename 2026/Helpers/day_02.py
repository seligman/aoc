#!/usr/bin/env python3

DAY_NUM = 2
DAY_DESC = 'Day 2: Fulminating Farmland'

def calc(log, values, mode):
    path = list('roygbv')
    pos = 0

    if mode == 1:
        for x in values[0]:
            pos += 1
            while path[pos % len(path)] != x:
                pos += 1
    else:
        from collections import defaultdict
        counts = defaultdict(int)
        left = 0
        for x in values[0]:
            counts[x] += 1
            left += 1

        while left >= 0:
            left -= 1
            best = 0
            best_char = ''
            for cur, left in counts.items():
                skip = 0
                if left > 0:
                    skip += 1
                    while path[(pos + skip) % len(path)] != cur:
                        skip += 1
                if skip > best:
                    best = skip
                    best_char = cur
            counts[best_char] -= 1
            pos += best

    return pos

def test(log):
    values = log.decode_values("""
roygbv
    """)

    log.test(calc(log, values, 1), '11')

    values = log.decode_values("""
rybryb
    """)

    log.test(calc(log, values, 2), '32')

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
