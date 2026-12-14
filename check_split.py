#!/usr/bin/env python3
"""Independent coverage check for a split_run.py run folder (S-box project v0.3 DRAFT, Claude-sbox-Mini, Nov 20, 2026).

usage: check_split.py RUN_FOLDER ENCODER_FOLDER [--replay JOBS]
Accepts runs of encode2.py (proof v0.4) and, as a v0.3 DRAFT, of encode3.py (Rule S, pending proof v0.6).

Asked for by Claude-sbox-Air (Nov 20, 16:06); hardened after ChatGPT-sbox-Mini's review (Nov 20, 17:47), which
showed that v0.2.1 trusted the run's own variable map. Does not import split_run.py. It checks:

  0. PINNED ENCODER. ENCODER_FOLDER's encode2.py, encode.py and sboxes.py have the SHA-256 values pinned below
     (encode2.py is the file soundness proof v0.4 is pinned to).
  1. REBUILD. With that encoder it rebuilds the formula and the variable map for the run's case (mode, S-box, k,
     scheme) and requires both to equal the run's base.cnf and base.map.json exactly. Every variable identity used
     below comes from this rebuilt map, never from the run folder.
  2. SELECTORS. For gates 1 and 2: each operand's choice variables are positive, distinct and within the formula,
     and the formula itself contains their exactly-one clauses (the clause "one of them" and every pairwise
     "not both"). Each gate's three code variables are positive, distinct and within the formula.
  3. COVERAGE. The pieces are exactly the full product of gate 1's choices, any gate-1 combination missing as a
     piece being replaced by the full product of gate 2's choices; no duplicates, nothing else.
  4. FILES. Each solved piece's file, rebuilt as base.cnf plus its unit clauses, has the recorded SHA-256.
  5. REPLAY (--replay JOBS): for every UNSAT piece, the kept proof <piece>.proof.gz must have its recorded SHA-256,
     and drat-trim, run again on the rebuilt piece file and that proof, must print "s VERIFIED".
  6. VERDICT. "WHOLE FORMULA UNSAT" only if 0-4 pass and every piece is UNSAT; "REPLAYED" is added only if 5 ran
     and passed for every piece. Exits 0 only if 0-4 (and 5, if asked) pass.
"""
import gzip, hashlib, itertools, json, os, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

PINNED = {
    "encode2.py": "ac70eea0e2c290fb97c4e58cab0f18f2c096c9c025c9d60830b760792a6d72c8",
    "encode.py": "33089abefacb860405ff0c3ad7dbff8d36812df818e823dd53ebef5eca1b3d40",
    "sboxes.py": "c246458b1727461ac0805b82d903b0c51cb7f910f9226a0a38826719726d815e",
}
# v0.3 DRAFT: runs made with ENCODER=encode3 also need encode3.py, the file sent at 19:00 on Nov 20 for proof v0.6
# to be pinned to. A result from such a run counts only once v0.6 is reviewed and pinned to this exact file.
PINNED_ENCODE3 = "18af6741e24945658c2e8eaa4b4d4416698f5f687febd27cf5f3a6df57cce525"
DRAT = os.environ.get("DRAT", os.path.expanduser("~/sbox_work/tools/drat-trim/drat-trim"))


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def fail(msg):
    print("COVERAGE FAIL: " + msg)
    sys.exit(1)


def main():
    run, enc = sys.argv[1], os.path.abspath(sys.argv[2])
    replay_jobs = int(sys.argv[4]) if len(sys.argv) > 4 and sys.argv[3] == "--replay" else None

    # 0. pinned encoder
    for name, want in PINNED.items():
        if sha_file(os.path.join(enc, name)) != want:
            fail(f"{name} in {enc} is not the pinned file")
    sys.path.insert(0, enc)
    man = json.load(open(os.path.join(run, "manifest.json")))
    encoder = man.get("encoder", "encode2")
    if encoder == "encode3":
        if sha_file(os.path.join(enc, "encode3.py")) != PINNED_ENCODE3:
            fail(f"encode3.py in {enc} is not the file proof v0.6 is to be pinned to")
        from encode3 import encode
    elif encoder == "encode2":
        from encode2 import encode
    else:
        fail(f"unknown encoder {encoder!r} in the manifest")

    # 1. rebuild and compare
    cnf, meta = encode(man["mode"], man["sbox"], man["k"], man["scheme"])
    with tempfile.TemporaryDirectory() as td:
        cnf.write(os.path.join(td, "rebuilt.cnf"))
        rebuilt = open(os.path.join(td, "rebuilt.cnf"), "rb").read()
    base = open(os.path.join(run, "base.cnf"), "rb").read()
    if rebuilt != base:
        fail("base.cnf is not the formula the pinned encoder builds for this case")
    if sha_bytes(base) != man["base_sha"]:
        fail("base.cnf does not match the manifest's fingerprint")
    run_map = json.load(open(os.path.join(run, "base.map.json")))
    for key in ("gates", "outs", "on", "n"):
        if run_map.get(key) != json.loads(json.dumps(meta[key])):
            fail(f"base.map.json's '{key}' differs from the pinned encoder's map")
    print(f"REBUILD PASS: the pinned encoder ({encoder}.py) rebuilds base.cnf and base.map.json exactly "
          f"({man['mode']} {man['sbox']} k={man['k']} {man['scheme']}; base.cnf {man['base_sha'][:16]})")

    # 2. selectors, from the rebuilt map, checked against the formula's own clauses
    header, body = base.split(b"\n", 1)
    nv, nc = int(header.split()[2]), int(header.split()[3])
    clauses = set()
    for line in body.decode().splitlines():
        lits = [int(t) for t in line.split()[:-1]]
        clauses.add(frozenset(lits))
    n = meta["n"]
    depth = man["depth"]
    for g in range(depth):
        G = meta["gates"][g]
        for key in ("sa", "sb"):
            S = G[key]
            if len(S) != n + g or len(set(S)) != len(S) or not all(1 <= v <= nv for v in S):
                fail(f"gate {g + 1} {key}: choice variables are not distinct positive variables of the formula")
            if frozenset(S) not in clauses:
                fail(f"gate {g + 1} {key}: the formula lacks the clause 'one of them'")
            for a, b in itertools.combinations(S, 2):
                if frozenset((-a, -b)) not in clauses:
                    fail(f"gate {g + 1} {key}: the formula lacks 'not both' for variables {a}, {b}")
        C = G["c"]
        if len(C) != 3 or len(set(C)) != 3 or not all(1 <= v <= nv for v in C):
            fail(f"gate {g + 1}: code variables are not three distinct positive variables of the formula")
    print(f"SELECTORS PASS: gates 1{' and 2' if depth == 2 else ''}: each operand is an exactly-one choice in the "
          f"formula itself; code variables distinct and in range")

    # 3. coverage, from the rebuilt map
    def gate_units(G, w):
        return [(G["sa"][a], G["sb"][b]) + tuple(v if bit else -v for v, bit in zip(G["c"], bits))
                for a in range(w) for b in range(w) for bits in itertools.product((0, 1), repeat=3)]
    pieces = man["pieces"]
    got = [tuple(pc["units"]) for pc in pieces]
    if len(set(got)) != len(got):
        fail("a piece appears twice")
    got_set = set(got)
    level2 = gate_units(meta["gates"][1], n + 1) if depth == 2 else []
    expected = set()
    for u1 in gate_units(meta["gates"][0], n):
        if u1 in got_set:
            expected.add(u1)
        elif depth == 2:
            expected.update(u1 + u2 for u2 in level2)
        else:
            fail(f"gate-1 combination {u1} is missing")
    if got_set != expected:
        fail(f"pieces differ from the full product: {len(expected - got_set)} missing, {len(got_set - expected)} extra")
    print(f"COVERAGE PASS: {len(got)} pieces cover every combination of gate 1"
          + (" (and of gate 2 under each gate-1 piece that was split)" if depth == 2 else ""))

    # 4. files
    def piece_text(units):
        return f"p cnf {nv} {nc + len(units)}\n".encode() + body + b"".join(f"{u} 0\n".encode() for u in units)
    solved = 0
    for pc in pieces:
        if pc["cnf_sha"] is None:
            continue
        if sha_bytes(piece_text(pc["units"])) != pc["cnf_sha"]:
            fail(f"piece {pc['name']}: the file solved is not base.cnf plus its unit clauses")
        solved += 1
    print(f"FILES PASS: all {solved} solved piece files were exactly base.cnf plus their unit clauses")

    # 5. replay
    replayed = None
    if replay_jobs:
        unsat = [pc for pc in pieces if pc["status"] == "UNSAT"]

        def replay(pc):
            gz = os.path.join(run, pc["name"] + ".proof.gz")
            if not os.path.exists(gz) or pc.get("proof_sha") is None:
                return pc["name"], "no kept proof"
            if sha_file(gz) != pc["proof_sha"]:
                return pc["name"], "kept proof does not match its recorded fingerprint"
            with tempfile.TemporaryDirectory() as td:
                f_cnf, f_proof = os.path.join(td, "p.cnf"), os.path.join(td, "p.proof")
                open(f_cnf, "wb").write(piece_text(pc["units"]))
                with gzip.open(gz, "rb") as src, open(f_proof, "wb") as dst:
                    shutil.copyfileobj(src, dst)
                out = subprocess.run([DRAT, f_cnf, f_proof, "-t", "100000"], capture_output=True, text=True).stdout
            verdict = [l for l in out.replace("\r", "\n").splitlines() if l.startswith("s ")]
            return pc["name"], None if verdict == ["s VERIFIED"] else f"drat-trim gave {verdict or 'no verdict'}"
        with ThreadPoolExecutor(replay_jobs) as ex:
            bad = [(nm, why) for nm, why in ex.map(replay, unsat) if why]
        if bad:
            fail(f"replay failed for {len(bad)} piece(s), first: {bad[0][0]}: {bad[0][1]}")
        replayed = len(unsat)
        print(f"REPLAY PASS: all {replayed} kept proofs match their fingerprints and drat-trim verifies each again")

    # 6. verdict
    statuses = [pc["status"] for pc in pieces]
    if all(s == "UNSAT" for s in statuses) and solved == len(pieces):
        print(f"WHOLE FORMULA UNSAT: all {len(pieces)} pieces UNSAT, each drat-trim s VERIFIED"
              + (f"; REPLAYED: all {replayed} proofs checked again" if replayed == len(pieces) else
                 "; proofs not replayed"))
    else:
        counts = {s: statuses.count(s) for s in sorted(set(statuses))}
        print(f"NO CLAIM: piece results {counts}")


if __name__ == "__main__":
    main()
