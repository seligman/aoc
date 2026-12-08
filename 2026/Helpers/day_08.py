#!/usr/bin/env python3

DAY_NUM = 8
DAY_DESC = 'Day 8: Word Pass'

def calc(log, values, mode):
    seed = values[0].split(": ")[1]
    pass_start = int(values[1].split(": ")[1])
    pass_len = int(values[2].split(": ")[1])

    if mode == 2:
        pass_start += 100000000000000

    from math import isqrt

    def get_char(i):
        # Find the inverse of
        # Tn = (n*(n+1))/2
        while i >= len(seed):
            x = i - len(seed)
            n = (isqrt(8 * x + 1) + 1) // 2
            offset = x - n * (n - 1) // 2
            i = 2 * n - 2 - offset
        return seed[i]

    password = ""
    for i in range(pass_start - 1, pass_start + pass_len - 1):
        password += get_char(i)
    return password

def test(log):
    values = log.decode_values("""
Seed: abcde
Password start: 60
Password length: 8
    """)

    log.test(calc(log, values, 1), 'dceacbed')
    log.test(calc(log, values, 2), 'edebcaac')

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
