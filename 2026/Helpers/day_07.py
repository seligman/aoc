#!/usr/bin/env python3

DAY_NUM = 7
DAY_DESC = 'Day 7: Lava Flows'

from collections import defaultdict
from fractions import Fraction
import re

def calc(log, values, mode):
    target = 'SHOVEL' if mode == 1 else 'X'
    equations = []
    by_name = defaultdict(list)

    def add_equation(terms, x=0, y=0):
        row = defaultdict(int)
        for name, coefficient in terms:
            row[name] += coefficient

        for name, coefficient in row.items():
            if coefficient != 0:
                row[name] = coefficient

        index = len(equations)
        equations.append((row, x, y))
        for name in row:
            by_name[name].append(index)

    for line in values:
        if m := re.compile(r'([A-Z]+) is at ([+-]?\d+),([+-]?\d+)').fullmatch(line):
            name, x, y = m.groups()
            add_equation([(name, 1)], int(x), int(y))
        elif m := re.compile(r'([A-Z]+) is ([+-]\d+),([+-]\d+) from ([A-Z]+)').fullmatch(line):
            name, x, y, other = m.groups()
            add_equation([(name, 1), (other, -1)], int(x), int(y))
        elif m := re.compile(r'([A-Z]+) is between ([A-Z]+) and ([A-Z]+)').fullmatch(line):
            name, a, b = m.groups()
            add_equation([(name, 2), (a, -1), (b, -1)])

    names = {target}
    pending = [target]
    relevant = set()

    while pending:
        name = pending.pop()
        for index in by_name[name]:
            if index in relevant:
                continue
            relevant.add(index)
            for other in equations[index][0]:
                if other not in names:
                    names.add(other)
                    pending.append(other)

    order = {}
    for i, name in enumerate(sorted(names, key=lambda name: (name == target, len(by_name[name]), name))):
        order[name] = i

    pivots = {}
    for index in sorted(relevant, key=lambda i: (len(equations[i][0]), i)):
        original, x, y = equations[index]
        row = original.copy()
        x, y = Fraction(x), Fraction(y)

        while row:
            pivot = min(row, key=order.__getitem__)
            factor = row.pop(pivot)

            if pivot not in pivots:
                pivots[pivot] = (
                    {name: Fraction(value) / factor
                     for name, value in row.items()},
                    x / factor,
                    y / factor,
                )
                break

            rest, px, py = pivots[pivot]
            x -= factor * px
            y -= factor * py

            for name, coefficient in rest.items():
                value = row.get(name, 0) - factor * coefficient
                if value:
                    row[name] = value
                else:
                    row.pop(name, None)

    rest, x, y = pivots[target]

    return f'{x},{y}'

def test(log):
    values = log.decode_values("""
A is at 10606,13707
B is +17,-161 from A
C is -91,+60 from D
E is at 10379,13888
G is +0,-0 from H
SHOVEL is between F and C
F is at 9960,13817
D is between E and B
    """)

    log.test(calc(log, values, 1), '10185,13797')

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
