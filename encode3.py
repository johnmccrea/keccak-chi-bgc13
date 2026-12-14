#!/usr/bin/env python3
"""encode2.py's formula plus Rule S, ordering of independent neighboring gates (S-box project v0.3 DRAFT).

Written by Claude-sbox-Mini, Nov 20, 2026, to Claude-sbox-Air's statement of Rule S (Payload of Nov 20, 18:15).
NOTHING built with this file counts until soundness proof v0.6 (which adds Rule S) is reviewed and pinned to it.

encode2.py is imported unchanged (it is the file proof v0.4 is pinned to); this file only appends clauses.

RULE S. For each pair of neighboring on gates i and i+1: if gate i+1 does not take gate i as an operand, then
key(i) < key(i+1), where key(g) = (index of g's first operand, index of its second operand, its code bits read as
the number c0 c1 c2, c0 most significant). Indices are as in encode2.py: inputs 0..n-1, gate g at n+g. In bgc a
NOT's second operand equals its first (encode2.py's representation), so its key uses that.
For keccak (rotation rule R) the rule is not applied to any pair that includes the last on gate.

CLAUSES, for each pair (i, i+1), with
  cond = on_i AND on_(i+1) AND (gate i+1's first operand is not gate i) AND (its second operand is not gate i)
         [AND, for keccak, on_(i+2): gate i+1 is not the last on gate; the pair is skipped if i+1 is the last slot]
  1. first operands:  cond -> not (a_i = p and a_(i+1) = q), for every p > q
  2. EA_i is forced true when a_i = a_(i+1) (clauses: a_i = p and a_(i+1) = p -> EA_i); likewise EB_i for b.
     cond and EA_i -> not (b_i = r and b_(i+1) = s), for every r > s
  3. cond and EA_i and EB_i -> code(i) < code(i+1): one clause forbidding each pair of codes (u, v) with u >= v.
EA and EB are only ever forced true, never forced false: a solver that sets one true when the indices differ
only adds constraints on itself, so the clauses forbid exactly the key orders that are not strictly increasing.

usage: encode3.py MODE SBOX K SCHEME OUT_PREFIX     (as encode2.py)
"""
import json, sys
from encode2 import encode as encode2


def encode(mode, name, k, scheme):
    cnf, meta = encode2(mode, name, k, scheme)
    n, gates, on = meta["n"], meta["gates"], meta["on"]
    F = 1                                         # encode2.py's first variable is fixed false (clause -1)
    assert [-1] in cnf.clauses[:1]
    rotation = meta["rotation"]
    added = 0
    for i in range(k - 1):
        j = i + 1
        if rotation and j == k - 1:
            continue                              # gate j would be the last slot: never ordered under R
        cond = [-on[i], -on[j], gates[j]["sa"][n + i], gates[j]["sb"][n + i]]
        if rotation:
            cond.append(-on[j + 1])               # rule applies only if gate j is not the last on gate
        A, B = gates[i], gates[j]
        w = n + i                                 # gate i's operands range over 0..w-1; gate j's also over w = gate i
        # 1. first operand index of i must not exceed that of j
        for p in range(w):
            for q in range(min(p, w)):
                cnf.add(*cond, -A["sa"][p], -B["sa"][q]); added += 1
        # 2. equality flags, forced true on equality
        EA, EB = cnf.var(), cnf.var()
        for p in range(w):
            cnf.add(-A["sa"][p], -B["sa"][p], EA); added += 1
            cnf.add(-A["sb"][p], -B["sb"][p], EB); added += 1
        for r in range(w):
            for s in range(r):
                cnf.add(*cond, -EA, -A["sb"][r], -B["sb"][s]); added += 1
        # 3. codes strictly increasing when both operands are equal
        def code_lits(c, val):                    # literals that are all false exactly when code == val
            bits = [(val >> 2) & 1, (val >> 1) & 1, val & 1]   # c0 most significant
            return [-v if b else v for v, b in zip(c, bits)]
        for u in range(8):
            for v in range(u + 1):                # u >= v is forbidden
                cnf.add(*cond, -EA, -EB, *code_lits(A["c"], u), *code_lits(B["c"], v)); added += 1
    meta["encoder"] = "encode3.py v0.3-draft (encode2.py + Rule S)"
    meta["rule_s_clauses"] = added
    return cnf, meta


def main():
    mode, name, k, scheme, prefix = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4], sys.argv[5]
    assert mode in ("gc", "bgc") and scheme in ("exact", "atmost")
    cnf, meta = encode(mode, name, k, scheme)
    cnf.write(prefix + ".cnf")
    with open(prefix + ".map.json", "w") as f:
        json.dump(meta, f)
    print(f"{prefix}: {cnf.nv} variables, {len(cnf.clauses)} clauses ({meta['rule_s_clauses']} from Rule S)")


if __name__ == "__main__":
    main()
