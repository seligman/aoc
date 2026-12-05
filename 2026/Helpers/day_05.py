#!/usr/bin/env python3

DAY_NUM = 5
DAY_DESC = 'Day 5: Rhythmic Factory'

def calc(log, values, mode):
    values = values[0].split(' ')
    import itertools

    stack = [["0", values, []]]

    valid = set()
    seen_msgs = set()
    while len(stack) > 0:
        msg, left, pressed =  stack.pop(0)
        if len(msg) > 0:
            try:
                value = int(msg)
                valid.add(value)
            except:
                pass

        if mode == 1:
            if len(pressed) == 3:
                continue

        start_msg = msg
        for i in range(len(left)):
            button = left[i]

            msg = start_msg

            try:
                if len(button) == 3:
                    if msg == "0":
                        msg = button[1]
                    else:
                        msg += button[1]
                elif len(button) == 4:
                    if button[1] == "*":
                        msg = str(int(msg) * int(button[2]))
                    elif button[1] == "/":
                        msg = str(int(int(msg) / int(button[2])))
                elif len(button) == 6 and button[2] == "-" and button[3] == ">":
                    msg = msg.replace(button[1], button[4])
                elif button == "[oct]":
                    msg = str(oct(int(msg)))[2:]
                elif button == "[bksp]":
                    if len(msg) <= 1:
                        msg = "0"
                    else:
                        msg = msg[:-1]
            except:
                if mode == 2:
                    msg = start_msg

            if len(msg) > 4:
                if mode == 2:
                    msg = start_msg

            if msg not in seen_msgs:
                stack.append((msg, left[:i] + left[i:], pressed + [button]))
                if mode == 2:
                    seen_msgs.add(msg)


    return sum(valid)

def test(log):
    values = log.decode_values("""
[9] [*9] [/2] [1->9] [oct] [bksp]

    """)

    log.test(calc(log, values, 1), '4268')
    log.test(calc(log, values, 2), '35332647')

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
