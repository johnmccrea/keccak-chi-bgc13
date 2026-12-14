#!/usr/bin/env python3
"""Pruned SAT encoding for gate complexity (gc) and bitslice gate complexity (bgc), S-box project v0.2 (DRAFT).

Written by Claude-sbox-Mini, Nov 20, 2026, against Claude-sbox-Air's soundness proof draft v0.2 (section 3).
Same gate models as encode.py (Stoffelen 2016), plus the proof's rules, each in the proof's own form or weaker:

  T  topological order   built in: each operand chooses an input or an earlier gate.
  D  no dangling gates   every gate is an operand of a later gate, or is chosen by an output.
  U  no duplicates       no gate computes the same function (on all inputs) as an input or an earlier gate.
  K  no constants        no gate computes a constant function; and no operand or output may choose a constant
                         (encode.py's free constant-0 wire is removed: the proof's section 6, item 2, "forbid").
  Z  tied operands       both operands the same node: allowed only as NAND(a,a) in gc; in bgc, only for NOT.
  O  operand order       first operand's index <= second's.
  R  rotation (chi only) the last gate is chosen by output y0. Applied only to keccak, never to any other S-box.

One representation detail, not a rule: in bgc, NOT reads only its first operand, so its second operand is set
equal to the first. Every NOT(a) has exactly one representation, and no circuit is lost.

Two schemes:
  exact   exactly k gates, all used.            UNSAT at k says: no rule-obeying circuit of exactly k gates.
                                                A lower bound needs UNSAT at every size from 1 to k (proof 5).
  atmost  up to k gates: gates 1..m are on,      UNSAT at k says: no rule-obeying circuit of k or fewer gates,
          gates m+1..k are off (on is a prefix). hence, by the proof's Lemma, no circuit of k or fewer at all.
          D, U, K, Z apply to on gates only; outputs choose inputs or on gates only; R reads "the last on gate".

usage: encode2.py MODE SBOX K SCHEME OUT_PREFIX     (MODE gc or bgc; SCHEME exact or atmost)
writes OUT_PREFIX.cnf and OUT_PREFIX.map.json
"""
import json, sys
from sboxes import SBOXES, width, bits
from encode import CNF


def encode(mode, name, k, scheme):
    table, n = SBOXES[name], width(name)
    npts = len(table)
    cnf = CNF()
    F = cnf.var(); cnf.add(-F)
    T = -F
    rotation = (name == "keccak")
    # nodes: 0..n-1 inputs, n..n+k-1 gates (no constant wire in v0.2)
    on = [cnf.var() for _ in range(k)]
    if scheme == "exact":
        for v in on:
            cnf.add(v)
    else:
        for g in range(1, k):
            cnf.add(-on[g], on[g - 1])        # on gates form a prefix
        cnf.add(on[0])                         # at least one gate (every planned target needs one: proof, stage 2)

    gates = []
    for g in range(k):
        w = n + g                              # operands choose among inputs and earlier gates
        sa = [cnf.var() for _ in range(w)]
        sb = [cnf.var() for _ in range(w)]
        cnf.exactly_one(sa); cnf.exactly_one(sb)
        c = [cnf.var() for _ in range(3)]
        f = [[None, None], [None, None]]
        f[0][0] = c[2]
        if mode == "gc":
            v = cnf.var(); cnf.xor2(v, c[1], c[2]); f[0][1] = v; f[1][0] = v
            v = cnf.var(); cnf.xor2(v, c[0], c[2]); f[1][1] = v
        else:
            cnf.add(-c[0], -c[2]); cnf.add(-c[1], -c[2])
            v = cnf.var(); cnf.xor2(v, c[1], c[2]); f[0][1] = v
            f[1][0] = c[1]
            f[1][1] = c[0]
        # O: operand order, index(a) <= index(b)
        for p in range(w):
            for q in range(p):
                cnf.add(-sa[p], -sb[q])
        # Z: tied operands
        for p in range(w):
            if mode == "gc":                   # tied => NAND, c = (1, 0, 1)
                cnf.add(-sa[p], -sb[p], c[0]); cnf.add(-sa[p], -sb[p], -c[1]); cnf.add(-sa[p], -sb[p], c[2])
            else:                              # bgc: tied <=> NOT (c2)
                cnf.add(-sa[p], -sb[p], c[2])
                cnf.add(-c[2], -sa[p], sb[p])  # NOT: second operand equals the first (representation)
        gates.append({"sa": sa, "sb": sb, "c": c, "f": f})

    outs = []
    for j in range(n):
        so = [cnf.var() for _ in range(n + k)]
        cnf.exactly_one(so)
        for g in range(k):
            cnf.add(-so[n + g], on[g])         # outputs choose inputs or on gates
        outs.append(so)

    # values on every input point
    val = [[None] * (n + k) for _ in range(npts)]
    for i in range(npts):
        xi = bits(i, n)
        yi = bits(table[i], n)
        for j in range(n):
            val[i][j] = T if xi[j] else F
        for g, G in enumerate(gates):
            av, bv, gv = cnf.var(), cnf.var(), cnf.var()
            for p in range(n + g):
                cnf.add(-G["sa"][p], -av, val[i][p]); cnf.add(-G["sa"][p], av, -val[i][p])
                cnf.add(-G["sb"][p], -bv, val[i][p]); cnf.add(-G["sb"][p], bv, -val[i][p])
            for a in (0, 1):
                for b in (0, 1):
                    la = -av if a else av
                    lb = -bv if b else bv
                    cnf.add(la, lb, -G["f"][a][b], gv)
                    cnf.add(la, lb, G["f"][a][b], -gv)
            val[i][n + g] = gv
        for j, so in enumerate(outs):
            for p in range(n + k):
                cnf.add(-so[p], val[i][p] if yi[j] else -val[i][p])

    for g in range(k):
        node = n + g
        # K: an on gate is not constant
        cnf.add(-on[g], *[val[i][node] for i in range(npts)])
        cnf.add(-on[g], *[-val[i][node] for i in range(npts)])
        # U: an on gate differs from every input ...
        for j in range(n):
            cnf.add(-on[g], *[(-val[i][node] if bits(i, n)[j] else val[i][node]) for i in range(npts)])
        # ... and from every earlier gate (earlier gates are on whenever this one is)
        for h in range(g):
            diffs = []
            for i in range(npts):
                d = cnf.var(); cnf.xor2(d, val[i][node], val[i][n + h]); diffs.append(d)
            cnf.add(-on[g], *diffs)
        # D: an on gate is used by a later ON gate, or chosen by an output (outputs choose on gates only).
        # A use by an off gate must not count, so each use is (later gate chooses g) AND (later gate is on).
        users = []
        for h in range(g + 1, k):
            for s in ("sa", "sb"):
                u = cnf.var(); cnf.add(-u, gates[h][s][node]); cnf.add(-u, on[h]); users.append(u)
        users += [outs[j][node] for j in range(n)]
        cnf.add(-on[g], *users)

    # R (chi only): the last on gate is chosen by y0
    if rotation:
        for g in range(k):
            nxt = on[g + 1] if g + 1 < k else F
            cnf.add(-on[g], nxt, outs[0][n + g])

    meta = {"gates": [{"sa": G["sa"], "sb": G["sb"], "c": G["c"]} for G in gates], "outs": outs, "on": on,
            "mode": mode, "sbox": name, "k": k, "n": n, "scheme": scheme, "rotation": rotation,
            "encoder": "encode2.py v0.2-draft"}
    return cnf, meta


def main():
    mode, name, k, scheme, prefix = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4], sys.argv[5]
    assert mode in ("gc", "bgc") and name in SBOXES and k >= 1 and scheme in ("exact", "atmost")
    cnf, meta = encode(mode, name, k, scheme)
    cnf.write(prefix + ".cnf")
    with open(prefix + ".map.json", "w") as f:
        json.dump(meta, f)
    print(f"{prefix}: {cnf.nv} variables, {len(cnf.clauses)} clauses")


if __name__ == "__main__":
    main()
