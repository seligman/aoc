#!/usr/bin/env python3

DAY_NUM = 7
DAY_DESC = 'Day 7: Lava Flows'

class HashableDict(dict):
    def __init__(self, value):
        self.values = tuple(value.items()) + tuple(value.values())
    def __hash__(self):
        return self.values.__hash__()

def calc(log, values, mode):
    import re
    from collections import defaultdict
    from math import gcd

    target = "SHOVEL" if mode == 1 else "X"
    equations = {}
    name_to_equations = defaultdict(set)

    _last_id = 0
    def add(equation, x=0, y=0):
        nonlocal _last_id
        _last_id += 1
        equation = {key: value for key, value in equation.items() if value}
        if "x" not in equation:
            equation["x"] = int(x)
            equation["y"] = int(y)

        equations[_last_id] = equation
        for key in equation:
            name_to_equations[key].add(_last_id)

    def remove(rule_id):
        equation = equations.pop(rule_id)
        for key in equation:
            name_to_equations[key].remove(rule_id)
        return equation

    def show(log, equation):
        keys = sorted(equation)
        temp = []
        for key in keys:
            if key not in {"x", "y"}:
                temp.append(f"{equation[key]} * {key}")
        temp = " + ".join(temp) + f" = ({equation['x']}, {equation['y']})"
        log(temp)

    # Create all of the equations
    for line in values:
        if m := re.search(r"^([A-Z]+) is at ([+-]?\d+),([+-]?\d+)$", line):
            name, x, y = m.groups()
            terms = [(name, 1)]
        elif m := re.search(r"^([A-Z]+) is ([+-]\d+),([+-]\d+) from ([A-Z]+)$", line):
            name, x, y, other = m.groups()
            terms = [(name, 1), (other, -1)]
        elif m := re.search(r"^([A-Z]+) is between ([A-Z]+) and ([A-Z]+)$", line):
            name, a, b = m.groups()
            x, y = 0, 0
            terms = [(name, 2), (a, -1), (b, -1)]
        else:
            raise Exception(f"Line issue: {line}")

        equation = defaultdict(int)
        for name, value in terms:
            equation[name] += value
        add(equation, x, y)

    # Keep solving till target is just one equation
    while len(name_to_equations[target]) > 0:
        # Find the simplest equation containing the target
        equation_id = min(name_to_equations[target], key=lambda i: (len(equations[i]), i))

        # If the target equation only contains a value, we're done
        equation = equations[equation_id]
        if len(equation) == 3:
            div = equation[target]
            return f"{equation['x'] // div},{equation['y'] // div}"

        # Pick a variable to eliminate, trying simpler ones first
        name = min((key for key in equation if key != target), key=lambda key: (len(name_to_equations[key]), key))

        # Find the smallest equation to eliminate it with
        j = min(name_to_equations[name], key=lambda j: (j == equation_id, target in equations[j], len(equations[j]), j))
        other = remove(j)

        # Eliminate the variable from all equations referencing it
        for k in list(name_to_equations[name]):
            equation = remove(k)
            a, b = other[name], equation[name]
            # Manage the size of the multipliers
            g = gcd(a, b)
            a, b = a // g, b // g
            equation = {key: a * equation.get(key, 0) - b * other.get(key, 0) for key in equation.keys() | other.keys()}
            # show(log, equation)
            add(equation)

    raise Exception(f"Unable to solve {target}!")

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
