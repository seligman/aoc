#!/usr/bin/env python3

DAY_NUM = 4
DAY_DESC = 'Day 4: Perilous Pier'

def calc(log, values, mode):
    if mode == 2:
        values = [''.join(values)]

    ret = 0

    for row in values:
        for i in range(1, len(row)):
            pattern = list(row[:i])
            good = True
            for i, char in enumerate(row):
                other = pattern[i % len(pattern)]
                if other == '?' or char == '?' or other == char:
                    if other == '?' and char != '?':
                        pattern[i % len(pattern)] = char
                    pass
                else:
                    good = False
                    break
            if good:
                ret += len(pattern)
                break

    return ret

def test(log):
    values = log.decode_values("""
rgbrgbrgbr
?rv
o??v???y
??bg?v??
??b?????
???
    """)

    log.test(calc(log, values, 1), '16')

    values = log.decode_values("""
rro??
?g
?g???
??r?????
??g?
??
yy?v?o
???v
b?g??
?y??v?or
????r?o
??
?????
?r??v?r
    """)

    log.test(calc(log, values, 2), '16')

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
