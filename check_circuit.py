#!/usr/bin/env python3
"""Independent check of a circuit file (S-box project, v0.1.1, Claude-sbox-Mini, Nov 20, 2026).

Shares no code with encode.py or decode.py. It keeps its own copy of the S-box tables (copied separately from
Stoffelen's getanf.py, commit adb6177), parses the circuit text, refuses any gate the mode does not allow,
evaluates the circuit on every input with plain Python operators, and counts its cost. In gc and bgc the only
constant wire is 0, as in the encoder (v0.1.1: a literal 1 is rejected there, from ChatGPT-sbox-Mini's review).

usage: check_circuit.py CIRCUIT_FILE MODE SBOX [EXPECTED_COST]
MODE and SBOX are the case that was asked for; the circuit's own header must name the same case
(v0.1.1, from ChatGPT-sbox-Mini's review: otherwise a valid circuit for another case could pass).
Prints "CHECK PASS <mode> <sbox> cost <c>" and exits 0, or prints "CHECK FAIL: <reason>" and exits 1.
A SAT result counts only with CHECK PASS.
"""
import re, sys

TABLES = {
    "keccak":    [0, 5, 10, 11, 20, 17, 22, 23, 9, 12, 3, 2, 13, 8, 15, 14,
                  18, 21, 24, 27, 6, 1, 4, 7, 26, 29, 16, 19, 30, 25, 28, 31],
    "ascon":     [4, 11, 31, 20, 26, 21, 9, 2, 27, 5, 8, 18, 29, 3, 6, 28,
                  30, 19, 7, 14, 0, 13, 17, 24, 16, 12, 1, 25, 22, 10, 15, 23],
    "joltik":    [14, 4, 11, 2, 3, 8, 0, 9, 1, 10, 7, 15, 6, 12, 5, 13],
    "rectangle": [6, 5, 12, 10, 1, 14, 7, 9, 11, 0, 3, 13, 8, 15, 4, 2],
}
ALLOWED = {
    "gc":  {"ZERO": 0, "ONE": 0, "XOR": 2, "XNOR": 2, "AND": 2, "NAND": 2, "OR": 2, "NOR": 2},
    "bgc": {"ZERO": 0, "AND": 2, "XOR": 2, "OR": 2, "NOT": 1},
}
APPLY = {
    "ZERO": lambda: 0, "ONE": lambda: 1, "NOT": lambda a: 1 - a,
    "AND": lambda a, b: a & b, "OR": lambda a, b: a | b, "XOR": lambda a, b: a ^ b,
    "NAND": lambda a, b: 1 - (a & b), "NOR": lambda a, b: 1 - (a | b), "XNOR": lambda a, b: 1 - (a ^ b),
}


def fail(msg):
    print("CHECK FAIL: " + msg)
    sys.exit(1)


def main():
    lines = [l.strip() for l in open(sys.argv[1]) if l.strip()]
    want_mode, want_sbox = sys.argv[2], sys.argv[3]
    expected = int(sys.argv[4]) if len(sys.argv) > 4 else None
    head = dict(l.split(None, 1) for l in lines[:2])
    mode, sbox = head.get("mode"), head.get("sbox")
    if mode not in ("gc", "bgc", "mc") or sbox not in TABLES:
        fail("bad header")
    if (mode, sbox) != (want_mode, want_sbox):
        fail(f"circuit is for {mode} {sbox}, but {want_mode} {want_sbox} was asked for")
    table = TABLES[sbox]
    n = len(table).bit_length() - 1
    body = lines[2:]
    gate_lines = [l for l in body if not l.startswith("y")]
    out_lines = [l for l in body if l.startswith("y")]
    if [l.split()[0] for l in out_lines] != [f"y{j}" for j in range(n)]:
        fail("outputs must be y0..y%d, once each, in order" % (n - 1))

    cost = 0
    for i in range(len(table)):
        env = {"0": 0, "1": 1} if mode == "mc" else {"0": 0}   # a literal 1 wire exists only in mc
        for j in range(n):
            env[f"x{j}"] = (i >> (n - 1 - j)) & 1
        for l in gate_lines:
            lhs, rhs = [s.strip() for s in l.split("=", 1)]
            if lhs in env:
                fail("wire defined twice: " + lhs)
            if mode == "mc":
                m = re.fullmatch(r"AND \(([^()]*)\) \(([^()]*)\)", rhs)
                if not m or not re.fullmatch(r"t\d+", lhs):
                    fail("bad mc line: " + l)
                vals = []
                for side in m.groups():
                    acc = 0
                    for term in [t.strip() for t in side.split("+")]:
                        if term not in env:
                            fail(f"unknown or later wire '{term}' in: {l}")
                        acc ^= env[term]
                    vals.append(acc)
                env[lhs] = vals[0] & vals[1]
            else:
                parts = rhs.split()
                op, args = parts[0], parts[1:]
                if op not in ALLOWED[mode] or len(args) != ALLOWED[mode][op] or not re.fullmatch(r"g\d+", lhs):
                    fail(f"gate not allowed in {mode}: {l}")
                if any(a not in env for a in args):
                    fail("unknown or later wire in: " + l)
                env[lhs] = APPLY[op](*[env[a] for a in args])
        y = 0
        for j, l in enumerate(out_lines):
            rhs = l.split("=", 1)[1].strip()
            if mode == "mc":
                acc = 0
                for term in [t.strip() for t in rhs.split("+")]:
                    if term == "1" or term not in env:   # outputs are linear: no constant term
                        fail("bad output term in: " + l)
                    acc ^= env[term]
            else:
                if rhs not in env:
                    fail("bad output wire in: " + l)
                acc = env[rhs]
            y |= acc << (n - 1 - j)
        if y != table[i]:
            fail(f"wrong output at input {i}: got {y}, table says {table[i]}")
    cost = len(gate_lines)   # mc: every gate line is an AND; gc/bgc: every gate counts, ZERO/ONE included
    if expected is not None and cost != expected:
        fail(f"cost {cost}, expected {expected}")
    print(f"CHECK PASS {mode} {sbox} cost {cost} (all {len(table)} inputs)")


if __name__ == "__main__":
    main()
