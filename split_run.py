#!/usr/bin/env python3
"""Split one encode2.py instance into pieces by its first gate, and solve or sample-time the pieces.
(S-box project v0.2.2, Claude-sbox-Mini, Nov 20, 2026. Split plan checked by Claude-sbox-Air, Nov 20, 16:06;
the two-gate split is the same argument one level down, sent for its check with this version.)

usage: split_run.py MODE SBOX K SCHEME CPU_PER_PIECE JOBS WORKDIR [SAMPLE_SIZE [SEED]]
Environment: SPLIT_DEPTH=1 (default) splits on gate 1 only; SPLIT_DEPTH=2 also splits every gate-1 piece that is
not refused at once on gate 2 (its operands choose among the n inputs and gate 1, so (n+1) * (n+1) * 8 choices).

THE SPLIT. Gate 1's first operand chooses one of the n inputs, its second operand one of the n inputs, and its
operation is 3 code bits. A piece fixes all three: one input for each operand (one unit clause each) and the
3 code bits (three unit clauses). There are n * n * 8 pieces, every combination, legal or not. Every
satisfying assignment of the whole formula picks exactly one input for each operand (they are exactly-one
choices) and some value of the 3 bits, so it satisfies exactly one piece. Hence: the whole formula is UNSAT
if and only if every piece is UNSAT. The pieces need no reasoning about which first gates are legal; the
illegal ones are refused by the formula's own clauses.

CERTIFICATES. Each piece is written as its own CNF file: the whole formula's clauses, unchanged and in order,
followed by the five or six unit clauses. CaDiCaL solves that file and streams a DRAT proof; drat-trim must say
"s VERIFIED" for that exact file and proof. The whole UNSAT counts only if all pieces are verified. Before any
solving, the script checks that the pieces are exactly the full product of choices and that each piece file is
the base formula plus its units, and logs the base formula's SHA-256.

DEPTH 2. A gate-1 piece refused at once stays one piece. Every other gate-1 piece is replaced by its full
product of gate-2 choices, each adding gate 2's two operand units and three code units. Within one gate-1 piece
every assignment picks exactly one operand for each of gate 2's choices and some code, so the children cover
their parent exactly as the gate-1 pieces cover the whole. Piece files are written only when solved, to save disk.

SAMPLE MODE (SAMPLE_SIZE given): solve only a random sample of the legal-looking pieces (those not refused at
once), and estimate the whole from them. Nothing is claimed in sample mode.

Each piece runs under the operating-system CPU-time limit, as in run_case.py. JOBS pieces run at once.

KEEP_PROOFS=1 (v0.2.2, from ChatGPT-sbox-Mini's review): each verified proof is kept, gzip-compressed, as
<piece>.proof.gz, with its SHA-256 and size in the manifest, so check_split.py --replay can check every proof
again. Required for any run whose UNSAT is to be claimed.

ENCODER=encode3 (v0.3 DRAFT): split encode3.py's formula (encode2.py plus Rule S) instead. The split itself is
unchanged: gates 1 and 2 have the same choice variables. Nothing from such a run counts until proof v0.6 is
pinned to encode3.py, and check_split.py does not yet accept these runs.

RECORD. The run folder keeps base.cnf, base.map.json, split_log.txt, and manifest.json: every piece's unit
clauses, the SHA-256 of the exact file solved, and its result. check_split.py, written separately, checks the
coverage from these files without trusting this script.

CONDITION ON TARGETS. encode2.py's atmost scheme forces gate 1 on, so it assumes the target needs at least one
gate. That holds for every target in use (Ascon, Joltik and RECTANGLE send input 0 to a nonzero value; chi has
nonlinear outputs). A target whose outputs are all inputs would need this lifted (proof v0.4, section 10).
"""
import hashlib, itertools, json, os, random, resource, signal, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
import encode2, encode3
ENCODER = os.environ.get("ENCODER", "encode2")      # v0.3 DRAFT: ENCODER=encode3 adds Rule S
assert ENCODER in ("encode2", "encode3")
encode = encode3.encode if ENCODER == "encode3" else encode2.encode

HERE = os.path.dirname(os.path.abspath(__file__))
CADICAL = os.environ.get("CADICAL", os.path.expanduser("~/sbox_work/tools/cadical/build/cadical"))
DRAT = os.environ.get("DRAT", os.path.expanduser("~/sbox_work/tools/drat-trim/drat-trim"))


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def limited(secs):
    return lambda: resource.setrlimit(resource.RLIMIT_CPU, (secs, secs + 5))


def solve_piece(piece, secs):
    """Returns (status, cpu_seconds, detail). status: UNSAT (verified), SAT, TIMEOUT or FAILED."""
    p = piece["path"]
    piece["write"](piece["units"], p)
    piece["cnf_sha"] = sha(p + ".cnf")       # the exact file solved; check_split.py rebuilds it and compares
    t0 = time.time()
    r = subprocess.run([CADICAL, "--modelalllits=true", p + ".cnf", p + ".proof"], stdout=open(p + ".out", "w"),
                       stderr=subprocess.STDOUT, preexec_fn=limited(secs))
    solve_cpu = None
    for line in open(p + ".out"):
        if line.startswith("c total process time since initialization:"):
            solve_cpu = float(line.split()[-2])
    rc = r.returncode
    if rc == 20:
        dr = subprocess.run([DRAT, p + ".cnf", p + ".proof", "-t", "100000"], capture_output=True, text=True,
                            preexec_fn=limited(max(secs * 4, 3600)))
        verdict = [l for l in dr.stdout.replace("\r", "\n").splitlines() if l.startswith("s ")]
        if verdict == ["s VERIFIED"]:
            if os.environ.get("KEEP_PROOFS") == "1":
                # v0.2.2: keep the verified proof, compressed, so check_split.py --replay can check it again
                subprocess.run(["gzip", "-f", p + ".proof"], check=True)
                piece["proof_sha"] = sha(p + ".proof.gz")
                piece["proof_bytes"] = os.path.getsize(p + ".proof.gz")
            else:
                os.remove(p + ".proof")
            os.remove(p + ".cnf")            # rebuildable exactly from base.cnf plus the piece's units
            return "UNSAT", solve_cpu, "s VERIFIED"
        return "FAILED", solve_cpu, f"drat-trim gave {verdict or 'no verdict'} (proof kept)"
    if os.path.exists(p + ".proof"):
        os.remove(p + ".proof")
    if rc == 10:
        # a found circuit counts only if it decodes and passes both checkers
        run = os.path.dirname(p)
        os.symlink(os.path.join(run, "base.map.json"), p + ".map.json")
        dec = subprocess.run([sys.executable, os.path.join(HERE, "decode2.py"), p, p + ".out", p + ".circuit"],
                             capture_output=True, text=True)
        if dec.returncode:
            return "FAILED", solve_cpu, f"solver said SAT but decoding failed: {dec.stderr.strip()[-200:]}"
        meta = json.load(open(p + ".map.json"))
        chk = subprocess.run([sys.executable, os.path.join(HERE, "check_circuit.py"), p + ".circuit", meta["mode"],
                              meta["sbox"]], capture_output=True, text=True)
        rules = subprocess.run([sys.executable, os.path.join(HERE, "check_rules.py"), p + ".circuit"],
                               capture_output=True, text=True)
        if chk.returncode or rules.returncode:
            return "FAILED", solve_cpu, f"solver said SAT but a check failed: {chk.stdout.strip()} {rules.stdout.strip()}"
        return "SAT", solve_cpu, f"circuit checked: {chk.stdout.strip()}; {rules.stdout.strip()}"
    if rc == -signal.SIGXCPU:
        return "TIMEOUT", solve_cpu or float(secs), f"stopped by the {secs} CPU-second limit"
    return "FAILED", solve_cpu, f"solver exit {rc}"


def main():
    mode, sbox, k, scheme = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
    secs, jobs, work = int(sys.argv[5]), int(sys.argv[6]), os.path.abspath(sys.argv[7])
    sample = int(sys.argv[8]) if len(sys.argv) > 8 else None
    seed = int(sys.argv[9]) if len(sys.argv) > 9 else 1
    tag = f"split_{mode}_{sbox}_k{k}_{scheme}" + ("_ruleS" if ENCODER == "encode3" else "")
    run = os.path.join(work, f"{tag}_{time.strftime('%Y%m%d-%H%M%S')}_{os.getpid()}")
    os.makedirs(run)

    cnf, meta = encode(mode, sbox, k, scheme)
    n = meta["n"]
    g1 = meta["gates"][0]
    assert len(g1["sa"]) == n and len(g1["sb"]) == n and len(g1["c"]) == 3
    base = os.path.join(run, "base.cnf")
    cnf.write(base)
    meta.update({"mode": mode, "sbox": sbox, "k": k, "n": meta["n"], "scheme": scheme})
    with open(os.path.join(run, "base.map.json"), "w") as f:
        json.dump(meta, f)
    base_text = open(base).read()
    header, body = base_text.split("\n", 1)
    nv, nc = int(header.split()[2]), int(header.split()[3])

    depth = int(os.environ.get("SPLIT_DEPTH", "1"))
    assert depth in (1, 2)

    def choices(g):
        G = meta["gates"][g]
        w = len(G["sa"])
        assert w == n + g and len(G["sb"]) == w and len(G["c"]) == 3
        prod = list(itertools.product(range(w), range(w), itertools.product((0, 1), repeat=3)))
        assert len(prod) == w * w * 8 and len(set(prod)) == len(prod)     # the full product, no repeats
        return [([G["sa"][a], G["sb"][b]] + [v if bit else -v for v, bit in zip(G["c"], bits)],
                 f"g{g + 1}a{a}b{b}c{''.join(map(str, bits))}") for a, b, bits in prod]

    def write_piece(units, path):
        with open(path + ".cnf", "w") as f:
            f.write(f"p cnf {nv} {nc + len(units)}\n")
            f.write(body)
            for u in units:
                f.write(f"{u} 0\n")

    def refused_at_once(units):
        tmp = os.path.join(run, f"quick_{os.getpid()}")
        write_piece(units, tmp)
        rc = subprocess.run([CADICAL, "-q", "-n", "-c", "0", tmp + ".cnf"], capture_output=True).returncode
        os.remove(tmp + ".cnf")
        return rc == 20

    # the tree of pieces: gate-1 pieces; at depth 2, each gate-1 piece not refused at once is replaced by its children
    pieces, quick = [], []
    for units1, name1 in choices(0):
        r1 = refused_at_once(units1)
        if depth == 1 or r1:
            pieces.append({"name": name1, "path": os.path.join(run, name1), "units": units1}); quick.append(r1)
            continue
        for units2, name2 in choices(1):
            u = units1 + units2
            pieces.append({"name": f"{name1}_{name2}", "path": os.path.join(run, f"{name1}_{name2}"), "units": u})
            quick.append(refused_at_once(u))
    # sanity check on one piece: its file is the base formula unchanged, plus its units
    write_piece(pieces[0]["units"], pieces[0]["path"])
    assert open(pieces[0]["path"] + ".cnf").read().split("\n", 1)[1].startswith(body)
    os.remove(pieces[0]["path"] + ".cnf")
    legal = [pc for pc, q in zip(pieces, quick) if not q]
    log = open(os.path.join(run, "split_log.txt"), "a")

    def say(s):
        print(s, flush=True); log.write(s + "\n"); log.flush()

    say(f"[{tag}] base formula SHA-256 {sha(base)}; {nv} variables, {nc} clauses")
    say(f"[{tag}] split depth {depth}: {len(pieces)} pieces; {len(pieces) - len(legal)} refused without search, "
        f"{len(legal)} need search")

    todo = pieces
    if os.environ.get("PIECES"):                  # measurement aid: solve exactly these named pieces; claims nothing
        names = os.environ["PIECES"].split(",")
        by_name = {pc["name"]: pc for pc in pieces}
        todo = [by_name[nm] for nm in names]
        sample = len(todo)
        say(f"[{tag}] NAMED PIECES: {len(todo)} pieces given by name; nothing is claimed "
            + f"({sum(1 for pc in todo if pc not in legal)} of them are refused without search)")
    elif sample is not None:
        random.seed(seed)
        todo = random.sample(legal, min(sample, len(legal)))
        say(f"[{tag}] SAMPLE MODE: {len(todo)} of the {len(legal)} pieces needing search (seed {seed}); "
            f"nothing is claimed")

    t0 = time.time()
    results = {}
    with ThreadPoolExecutor(jobs) as ex:
        for pc in todo:
            pc["write"] = write_piece
        futs = {ex.submit(solve_piece, pc, secs): pc for pc in todo}
        for fut in futs:
            pc = futs[fut]
            st, cpu, detail = fut.result()
            results[pc["name"]] = (st, cpu)
            say(f"  {pc['name']}: {st} ({cpu if cpu is None else round(cpu, 1)} CPU-s) {detail}")
    wall = time.time() - t0
    manifest = {"tag": tag, "encoder": ENCODER, "mode": mode, "sbox": sbox, "k": k, "scheme": scheme, "depth": depth,
                "base_sha": sha(base), "sample": sample,
                "keep_proofs": os.environ.get("KEEP_PROOFS") == "1",
                "pieces": [{"name": pc["name"], "units": pc["units"], "cnf_sha": pc.get("cnf_sha"),
                            "proof_sha": pc.get("proof_sha"), "proof_bytes": pc.get("proof_bytes"),
                            "status": results.get(pc["name"], ("NOT RUN", None))[0]} for pc in pieces]}
    with open(os.path.join(run, "manifest.json"), "w") as f:
        json.dump(manifest, f)
    counts = {s: sum(1 for v in results.values() if v[0] == s) for s in ("UNSAT", "SAT", "TIMEOUT", "FAILED")}
    cpu_total = sum(v[1] or 0 for v in results.values())

    if sample is not None:
        solved = [v[1] for v in results.values() if v[0] == "UNSAT" and v[1] is not None]
        timed = counts["TIMEOUT"]
        if solved:
            mean = sum(solved) / len(solved)
            say(f"[{tag}] SAMPLE: {counts}; mean solve time of finished pieces {mean:.1f} CPU-s; "
                f"rough estimate for all {len(legal)} pieces needing search: {mean * len(legal) / 3600:.1f} CPU-hours"
                + (f" (an UNDERESTIMATE: {timed} sampled pieces hit the limit)" if timed else ""))
        else:
            say(f"[{tag}] SAMPLE: {counts}; no piece finished, so no estimate beyond: more than "
                f"{secs * len(legal) / 3600:.1f} CPU-hours")
        return
    if counts["SAT"]:
        say(f"[{tag}] SAT in {counts['SAT']} piece(s): a circuit exists, decoded and checked (see the piece lines)")
    elif counts["UNSAT"] == len(pieces):
        say(f"[{tag}] ALL {len(pieces)} PIECES UNSAT, every one drat-trim s VERIFIED: the whole formula is UNSAT "
            f"| {cpu_total:.1f} CPU-s solving, {wall:.1f}s wall, {jobs} at once")
    else:
        say(f"[{tag}] INCOMPLETE: {counts}; nothing is claimed | {cpu_total:.1f} CPU-s, {wall:.1f}s wall")


if __name__ == "__main__":
    main()
