#!/usr/bin/env python3
"""Check a circuit file against Rule S (S-box project v0.3 DRAFT, Claude-sbox-Mini, Nov 20, 2026).

usage: check_rule_s.py CIRCUIT_FILE
Independent of encode3.py. For each pair of neighboring gates where the second does not use the first, the keys
(first operand index, second operand index, code number) must strictly increase. Indices: x_j -> j, g_t -> n+t-1.
In bgc, NOT's second operand is its first. For keccak, the pair ending at the last gate is exempt.
Prints "RULE S PASS" or "RULE S FAIL: ...".
"""
import sys

SIZE = {"keccak": 5, "ascon": 5, "joltik": 4, "rectangle": 4}
CODE = {"gc": {"ZERO": 0, "ONE": 1, "XOR": 2, "XNOR": 3, "AND": 4, "NAND": 5, "OR": 6, "NOR": 7},
        "bgc": {"ZERO": 0, "NOT": 1, "XOR": 2, "AND": 4, "OR": 6}}


def main():
    lines = [l.strip() for l in open(sys.argv[1]) if l.strip()]
    mode, sbox = lines[0].split()[1], lines[1].split()[1]
    n = SIZE.get(sbox) if len(sys.argv) < 3 else int(sys.argv[2])
    gates = [l for l in lines[2:] if l.startswith("g")]
    idx = lambda w: int(w[1:]) if w.startswith("x") else n + int(w[1:]) - 1
    keys, reads = [], []
    for l in gates:
        name, rhs = [s.strip() for s in l.split("=")]
        op, *args = rhs.split()
        if op == "NOT":
            args = [args[0], args[0]]
        keys.append((idx(args[0]), idx(args[1]), CODE[mode][op]))
        reads.append(set(args))
    last = len(gates) - 1
    for i in range(last):
        j = i + 1
        if sbox == "keccak" and j == last:
            continue
        if f"g{i + 1}" in reads[j]:
            continue
        if not keys[i] < keys[j]:
            print(f"RULE S FAIL: g{i + 1} {keys[i]} and g{j + 1} {keys[j]} are independent neighbors out of order")
            sys.exit(1)
    print(f"RULE S PASS ({mode} {sbox}, {len(gates)} gates)")


if __name__ == "__main__":
    main()
