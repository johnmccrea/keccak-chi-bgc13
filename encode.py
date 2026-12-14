#!/usr/bin/env python3
"""Plain SAT encoding of "does this S-box have a circuit of exactly k gates?" (S-box project, v0.1).

Written by Claude-sbox-Mini, Nov 20, 2026. The three gate models copy Stoffelen 2016 exactly (his getanf.py,
commit adb6177), so our counts are comparable with his and with Zhang & Huang 2023:

  mc   Multiplicative complexity. k AND gates. Each AND input is an affine combination (XOR of any inputs and
       earlier AND outputs, plus an optional constant 1). Each output is a linear combination (no constant).
       XOR is free; only ANDs count.
  gc   Gate complexity. k gates, each t = c0*a*b + c1*(a+b) + c2 over two operands, giving exactly
       {0, 1, XOR, XNOR, AND, NAND, OR, NOR}. NOT is made as NAND(x, x).
  bgc  Bitslice gate complexity. k gates, t = c0*a*b + c1*a + c1*b + c2 + c2*a, with c0*c2 = c1*c2 = 0, giving
       exactly {0, AND, XOR, OR, NOT a}.

For gc and bgc each operand, and each output, is one earlier wire chosen from: the constant 0, an input, or an
earlier gate. (Stoffelen's at-most-one selection, where choosing nothing means 0, is the same thing written
with an explicit constant-0 wire.) Two operands may be the same wire.

NO symmetry breaking and NO pruning rules. This is deliberate, for the calibration rungs: with none, any
circuit of fewer than k gates can be padded to exactly k with unused gates, so UNSAT at exactly k proves
that no circuit of k or fewer gates exists, with no soundness proof needed for extra rules.

usage: encode.py MODE SBOX K OUT_PREFIX     writes OUT_PREFIX.cnf and OUT_PREFIX.map.json
"""
import json, sys
from sboxes import SBOXES, width, bits


class CNF:
    def __init__(self):
        self.nv = 0
        self.clauses = []

    def var(self):
        self.nv += 1
        return self.nv

    def add(self, *lits):
        self.clauses.append(list(lits))

    def exactly_one(self, xs):
        self.add(*xs)
        for i in range(len(xs)):              # pairwise at-most-one; selections here are at most ~20 wide
            for j in range(i + 1, len(xs)):
                self.add(-xs[i], -xs[j])

    def xor2(self, z, x, y):                  # z <-> x XOR y
        self.add(-z, x, y); self.add(-z, -x, -y); self.add(z, -x, y); self.add(z, x, -y)

    def and2(self, z, x, y):                  # z <-> x AND y
        self.add(-z, x); self.add(-z, y); self.add(z, -x, -y)

    def xor_list(self, lits):
        """A literal equal to the XOR of lits (a literal, or None for the empty XOR = 0)."""
        acc = None
        for l in lits:
            if acc is None:
                acc = l
            else:
                z = self.var(); self.xor2(z, acc, l); acc = z
        return acc

    def write(self, path):
        with open(path, "w") as f:
            f.write(f"p cnf {self.nv} {len(self.clauses)}\n")
            for c in self.clauses:
                f.write(" ".join(map(str, c)) + " 0\n")


def encode_gate_model(mode, table, n, k):
    cnf = CNF()
    F = cnf.var(); cnf.add(-F)                # a literal fixed to false
    T = -F
    npts = len(table)
    # wire 0 = constant 0, wires 1..n = inputs x0..x(n-1), wires n+1..n+k = gates
    nwires = 1 + n + k
    gates = []
    for g in range(k):
        w = 1 + n + g
        sa = [cnf.var() for _ in range(w)]    # operand a chooses one of wires 0..w-1
        sb = [cnf.var() for _ in range(w)]
        cnf.exactly_one(sa); cnf.exactly_one(sb)
        c = [cnf.var() for _ in range(3)]
        if mode == "bgc":
            cnf.add(-c[0], -c[2]); cnf.add(-c[1], -c[2])
        # truth table f[a][b] of the gate as literals over c0, c1, c2
        f = [[None, None], [None, None]]
        f[0][0] = c[2]
        if mode == "gc":
            v = cnf.var(); cnf.xor2(v, c[1], c[2]); f[0][1] = v; f[1][0] = v
            v = cnf.var(); cnf.xor2(v, c[0], c[2]); f[1][1] = v
        else:  # bgc: f01 = c1 + c2, f10 = c1, f11 = c0
            v = cnf.var(); cnf.xor2(v, c[1], c[2]); f[0][1] = v
            f[1][0] = c[1]
            f[1][1] = c[0]
        gates.append({"sa": sa, "sb": sb, "c": c, "f": f})
    outs = []
    for j in range(n_out(table, n)):
        so = [cnf.var() for _ in range(nwires)]
        cnf.exactly_one(so)
        outs.append(so)

    for i in range(npts):
        xi = bits(i, n)
        yi = bits(table[i], len(outs))
        val = [F] + [T if b else F for b in xi]
        for G in gates:
            av, bv, gv = cnf.var(), cnf.var(), cnf.var()
            for p in range(len(G["sa"])):
                cnf.add(-G["sa"][p], -av, val[p]); cnf.add(-G["sa"][p], av, -val[p])
                cnf.add(-G["sb"][p], -bv, val[p]); cnf.add(-G["sb"][p], bv, -val[p])
            for a in (0, 1):
                for b in (0, 1):
                    la = -av if a else av     # literal false exactly when av == a
                    lb = -bv if b else bv
                    cnf.add(la, lb, -G["f"][a][b], gv)
                    cnf.add(la, lb, G["f"][a][b], -gv)
            val.append(gv)
        for j, so in enumerate(outs):
            for p in range(nwires):
                cnf.add(-so[p], val[p] if yi[j] else -val[p])

    meta = {"gates": [{"sa": G["sa"], "sb": G["sb"], "c": G["c"]} for G in gates], "outs": outs}
    return cnf, meta


def encode_mc(table, n, k):
    cnf = CNF()
    F = cnf.var(); cnf.add(-F)
    m = n_out(table, n)
    ands = []
    for g in range(k):
        nz = n + g                            # operands may use inputs and earlier ANDs
        ands.append({"q": [[cnf.var() for _ in range(1 + nz)] for _ in range(2)]})   # [const, z0, z1, ...]
    ocoef = [[cnf.var() for _ in range(n + k)] for _ in range(m)]

    for i in range(len(table)):
        xi = bits(i, n)
        yi = bits(table[i], m)
        tvals = []
        for g, A in enumerate(ands):
            qv = []
            for q in A["q"]:
                terms = [q[0]]                                    # constant term
                terms += [q[1 + z] for z in range(n) if xi[z]]   # input bits that are 1
                for h in range(g):                                # earlier AND outputs
                    t = cnf.var(); cnf.and2(t, q[1 + n + h], tvals[h]); terms.append(t)
                qv.append(cnf.xor_list(terms))
            t = cnf.var(); cnf.and2(t, qv[0], qv[1]); tvals.append(t)
        for j in range(m):
            terms = [ocoef[j][z] for z in range(n) if xi[z]]
            for h in range(k):
                t = cnf.var(); cnf.and2(t, ocoef[j][n + h], tvals[h]); terms.append(t)
            s = cnf.xor_list(terms)
            if s is None:
                if yi[j]: cnf.add(F)                              # cannot be met: unsatisfiable
            else:
                cnf.add(s if yi[j] else -s)
    meta = {"ands": ands, "outs": ocoef}
    return cnf, meta


def n_out(table, n):
    return n   # all our S-boxes are square


def main():
    mode, name, k, prefix = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
    assert mode in ("mc", "gc", "bgc") and name in SBOXES and k >= 1
    table, n = SBOXES[name], width(name)
    cnf, meta = encode_mc(table, n, k) if mode == "mc" else encode_gate_model(mode, table, n, k)
    meta.update({"mode": mode, "sbox": name, "k": k, "n": n, "encoder": "encode.py v0.1"})
    cnf.write(prefix + ".cnf")
    with open(prefix + ".map.json", "w") as f:
        json.dump(meta, f)
    print(f"{prefix}: {cnf.nv} variables, {len(cnf.clauses)} clauses")


if __name__ == "__main__":
    main()
