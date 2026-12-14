#!/usr/bin/env python3
"""Check that a circuit obeys the soundness proof's rules (S-box project v0.2 DRAFT, Claude-sbox-Mini).

usage: check_rules.py CIRCUIT_FILE
Independent of encode2.py: it reads the circuit text and tests rules D, U, K, Z, O and (for keccak) R, in the
proof's section 3 form, by evaluating every node on every input. It does not check that the circuit computes
the S-box; check_circuit.py does that. Prints "RULES PASS" or "RULES FAIL: <rule>: <detail>".

Used on every circuit v0.2 finds: if the encoding of a rule were wrong in the permissive direction, a
rule-breaking circuit would show up here.
"""
import sys

APPLY = {"NOT": lambda a: 1 - a, "AND": lambda a, b: a & b, "OR": lambda a, b: a | b,
         "XOR": lambda a, b: a ^ b, "NAND": lambda a, b: 1 - (a & b), "NOR": lambda a, b: 1 - (a | b),
         "XNOR": lambda a, b: 1 - (a ^ b), "ZERO": lambda: 0, "ONE": lambda: 1}
SIZE = {"keccak": 5, "ascon": 5, "joltik": 4, "rectangle": 4}


def fail(rule, msg):
    print(f"RULES FAIL: {rule}: {msg}")
    sys.exit(1)


def main():
    lines = [l.strip() for l in open(sys.argv[1]) if l.strip()]
    mode, sbox = lines[0].split()[1], lines[1].split()[1]
    n = SIZE[sbox]
    gates = [l for l in lines[2:] if l.startswith("g")]
    outs = [l for l in lines[2:] if l.startswith("y")]
    index = {f"x{j}": j for j in range(n)}
    funcs = {f"x{j}": tuple((i >> (n - 1 - j)) & 1 for i in range(1 << n)) for j in range(n)}
    seen = {funcs[f"x{j}"]: f"x{j}" for j in range(n)}
    used = set()
    for t, l in enumerate(gates):
        name, rhs = [s.strip() for s in l.split("=")]
        op, *args = rhs.split()
        if len(args) == 2 and args[0] == args[1]:
            if not (mode == "gc" and op == "NAND"):
                fail("Z", f"tied {op} not allowed in {mode}: {l}")
        if len(args) == 2 and index[args[0]] > index[args[1]]:
            fail("O", f"operands out of order: {l}")
        f = tuple(APPLY[op](*[funcs[a][i] for a in args]) for i in range(1 << n))
        if len(set(f)) == 1:
            fail("K", f"constant gate: {l}")
        if f in seen:
            fail("U", f"{name} computes the same function as {seen[f]}")
        seen[f] = name
        funcs[name] = f
        index[name] = n + t
        used.update(args)
    out_nodes = [l.split("=")[1].strip() for l in outs]
    for l in gates:
        name = l.split("=")[0].strip()
        if name not in used and name not in out_nodes:
            fail("D", f"{name} is used by no later gate and no output")
    if sbox == "keccak":
        last = gates[-1].split("=")[0].strip()
        if out_nodes[0] != last:
            fail("R", f"the last gate {last} is not chosen by y0 (y0 = {out_nodes[0]})")
    print(f"RULES PASS ({mode} {sbox}, {len(gates)} gates)")


if __name__ == "__main__":
    main()
