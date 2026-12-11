#!/usr/bin/env python3

DAY_NUM = 11
DAY_DESC = 'Day 11: Sprawling Warehouse'

def calc(log, values, mode):
    import re
    acc = 2026

    from collections import Counter

    big = 10 ** 30
    ranges = Counter({(-big, big): 1})

    for row in values:
        next_ranges = Counter()
        m = re.match("acc = ([ac0-9-]+) ([+-]) (([ac0-9-]+))( if acc ([<>]) ([ac0-9-]+))?", row)
        if m is None:
            raise Exception(row)

        use_row = True
        if m.group(5) is not None:
            if m.group(6) == "<":
                if acc >= int(m.group(7)):
                    use_row = False
            elif m.group(6) == ">":
                if acc <= int(m.group(7)):
                    use_row = False
            else:
                # print(m.group(6))
                raise Exception(row)

        if use_row:
            val1 = m.group(1)
            op = m.group(2)
            val2 = m.group(3)

            val1 = acc if val1 == "acc" else int(val1)
            val2 = acc if val2 == "acc" else int(val2)

            if op == "-": op = lambda x, y: x - y
            elif op == "+": op = lambda x, y: x + y
            else:
                raise Exception(row)

            acc = op(val1, val2)

        for (a, b), n in ranges.items():
            if m.group(5) is None:
                hit, miss = (a, b), None
            else:
                if m.group(6) == "<":
                    y = int(m.group(7)); hit, miss = (a, min(b, y - 1)), (max(a, y), b)
                elif m.group(6) == ">":
                    y = int(m.group(7)); hit, miss = (max(a, y + 1), b), (a, min(b, y))

            if miss and miss[0] <= miss[1]:
                next_ranges[miss] += n
            if hit[0] <= hit[1]:
                if m.group(1) == "acc":
                    x = int(m.group(3)); hit = (hit[0] + x, hit[1] + x)
                else:
                    x = int(m.group(1)); hit = (x - hit[1], x - hit[0])
                next_ranges[hit] += n

        ranges = next_ranges

    if mode == 1:
        return acc
    else:
        return sum(n for (a, b), n in ranges.items() if a <= 2026 <= b)

def test(log):
    values = log.decode_values("""
acc = acc + 48 if acc < 460
acc = 1538 - acc
acc = 2109 - acc if acc > 1055
acc = acc + 513
acc = acc + -8 if acc > 1554
acc = 3937 - acc
acc = 4773 - acc if acc > 2385
acc = acc + 1 if acc > 2380
acc = 4765 - acc if acc < 2382
acc = acc + -1 if acc < 2384
acc = 4769 - acc if acc < 2385
acc = acc + -359

    """)

    log.test(calc(log, values, 1), '3545')
    log.test(calc(log, values, 2), '40')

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
