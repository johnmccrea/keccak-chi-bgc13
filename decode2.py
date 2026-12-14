#!/usr/bin/env python3
"""Turn a solver's model of an encode2.py formula into a circuit file (S-box project v0.2 DRAFT, Claude-sbox-Mini).

usage: decode2.py PREFIX SOLVER_OUTPUT CIRCUIT_OUT
Writes only the gates that are on, in the same format check_circuit.py reads.
"""
import json, sys

GC_OPS = {(0, 0, 0): "ZERO", (0, 0, 1): "ONE", (0, 1, 0): "XOR", (0, 1, 1): "XNOR",
          (1, 0, 0): "AND", (1, 0, 1): "NAND", (1, 1, 0): "OR", (1, 1, 1): "NOR"}
BGC_OPS = {(0, 0, 0): "ZERO", (1, 0, 0): "AND", (0, 1, 0): "XOR", (1, 1, 0): "OR", (0, 0, 1): "NOT"}


def main():
    prefix, solver_out, out = sys.argv[1:4]
    meta = json.load(open(prefix + ".map.json"))
    T = set()
    for line in open(solver_out):
        if line.startswith("v "):
            T.update(int(t) for t in line.split()[1:] if int(t) > 0)
    on = lambda v: v in T
    n, mode = meta["n"], meta["mode"]
    m = sum(1 for v in meta["on"] if on(v))
    assert all(on(v) for v in meta["on"][:m]), "on gates are not a prefix"

    def wire(p):
        assert p < n + m, "a wire chooses a gate that is off"
        return f"x{p}" if p < n else f"g{p - n + 1}"

    def chosen(sel):
        ps = [p for p, v in enumerate(sel) if on(v)]
        assert len(ps) == 1, "selection is not exactly one"
        return ps[0]

    ops = GC_OPS if mode == "gc" else BGC_OPS
    lines = [f"mode {mode}", f"sbox {meta['sbox']}"]
    for g in range(m):
        G = meta["gates"][g]
        op = ops[tuple(int(on(v)) for v in G["c"])]
        a, b = wire(chosen(G["sa"])), wire(chosen(G["sb"]))
        lines.append(f"g{g + 1} = {op} {a}" if op == "NOT" else
                     f"g{g + 1} = {op}" if op in ("ZERO", "ONE") else f"g{g + 1} = {op} {a} {b}")
    for j, so in enumerate(meta["outs"]):
        lines.append(f"y{j} = {wire(chosen(so))}")
    open(out, "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
