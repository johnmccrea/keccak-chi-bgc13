# keccak-chi-bgc13

Code and record files for a machine-checked proof that the bitslice gate complexity of the Keccak χ S-box
(the 5-bit S-box of SHA-3) is exactly 13: a 13-gate circuit exists, and no circuit of 12 or fewer gates does.

- The 13-gate circuit is Ko Stoffelen's (2016). This repository checks it.
- The lower bound: a SAT formula for "χ has a bitslice circuit of at most 12 gates", made sound by a written
  proof (in this package), split into 10,245 pieces, every piece refuted by CaDiCaL with a DRAT proof that
  drat-trim verified. Feng et al. (2024) reported this bound without publishing proofs; to our knowledge, this is
  the first publicly available, independently replayable certificate for it (literature searched December 2026).
  This repository holds the code that built and checked those pieces. The proofs themselves (104.8 GB) are in a
  separate deposit.

- Technical record, with the spot-check files and the reviews: https://doi.org/10.5281/zenodo.25029301
- Proof dataset, the 10,245 DRAT proofs: https://doi.org/10.5281/zenodo.25028692

## What is here

| File | What it is |
|---|---|
| `sboxes.py` | The S-box lookup tables |
| `encode.py`, `encode2.py`, `encode3.py` | The encoder. `encode3.py` builds the formula that was refuted |
| `split_run.py` | Splits the formula into pieces, solves each, checks each proof |
| `chi_bgc12_full.sh` | The launcher that made the certified run, exactly as it ran on Nov 21 to 22, 2026 |
| `check_split.py` | Independent check of a finished run: rebuilds the formula, checks that the pieces cover every case, and replays every proof |
| `check_circuit.py` | Independent check of a circuit file against the S-box, on all 32 inputs |
| `check_rules.py`, `check_rule_s.py`, `decode2.py` | Helpers that `split_run.py` calls when a piece is satisfiable (none was) |
| `stoffelen_chi_bgc13.circuit` | The 13-gate circuit |
| `manifest.json` | The run's record: every piece, the fingerprint of the file solved, the fingerprint and size of its proof |
| `split_log.txt`, `base.map.json` | The run's log and the formula's variable map |
| `soundness_proof_v0.7.1.md` | Why the encoder's pruning rules lose no circuit |
| `calibrate_v03_console.txt` | Console output of the calibration run of Nov 20, 2026 (technical record, section 4.3 and Appendix A). It names helper files that are not in this package |
| `LICENSE`, `CITATION.cff`, `.zenodo.json` | The license, and citation details for GitHub and for Zenodo |
| `SHA256SUMS.txt` | SHA-256 of every other file here |

## These files are frozen. Please read this before judging the code.

Every code file here is byte-for-byte the file that produced or checked the certified run, and the technical
record names each by its SHA-256. For that reason none has been tidied since. You will see:

- **A default path from the machine the work was done on.** `check_split.py` looks for drat-trim at
  `~/sbox_work/tools/drat-trim/drat-trim` unless the `DRAT` environment variable says otherwise.
  `chi_bgc12_full.sh` has the same kind of paths throughout. Set `DRAT` (below); do not edit the files.
- **Header comments that say "DRAFT" or "pending proof v0.6".** They were true on the day each file was written.
  The soundness proof was finished afterward (v0.7.1) and pinned to the exact encoder files: encode.py,
  encode2.py, encode3.py and sboxes.py.
- **Working names in header comments.** "Claude-sbox-Mini" and "Claude-sbox-Air" are the two Claude instances
  that section 6 of the technical record describes: the first wrote the encoder and the checkers, the second the
  soundness proof and the launcher. A "Payload" is a message between them.

Editing any of these files changes its fingerprint and cuts it loose from the record.

## Check it yourself

You need Python 3 (standard library only), a C compiler to build drat-trim, and the standard archive and
checksum tools (`tar`, `gunzip`, `shasum`). Nothing here needs to be installed.

**1. The files are the recorded ones.**

    shasum -a 256 -c SHA256SUMS.txt

**2. The upper bound: a 13-gate circuit exists.** A few seconds.

    python3 check_circuit.py stoffelen_chi_bgc13.circuit bgc keccak 13

It must print `CHECK PASS bgc keccak cost 13 (all 32 inputs)`.

**3. The formula is the one the record names.** A few seconds.

    mkdir run
    python3 encode3.py bgc keccak 12 atmost run/base
    shasum -a 256 run/base.cnf

The fingerprint must be `ee5540f2ac82d3f0592f15d7dbc463ff81f9a2068fdbb80a62ee61a4eb895b08`
(3,814 variables, 35,362 clauses).

**4. The lower bound: replay all 10,245 proofs.** Download the three volumes from the dataset deposit
(https://doi.org/10.5281/zenodo.25028692),
check them against the deposit's own `SHA256SUMS.txt`, then:

    for v in bgc13_proofs_vol?of3.tar; do tar -xf "$v"; done
    mv proofs/*.proof.gz run/
    cp manifest.json run/

Build drat-trim (https://github.com/marijnheule/drat-trim; the run used commit
`2e3b2dc0ecf938addbd779d42877b6ed69d9a985`), then, with 8 checks at a time:

    DRAT=/path/to/drat-trim python3 check_split.py run . --replay 8

The last line must be

    WHOLE FORMULA UNSAT: all 10245 pieces UNSAT, each drat-trim s VERIFIED; REPLAYED: all 10245 proofs checked again

On the 10-core Mac mini where the work was done, the replay took about six and a half hours. Allow about
220 GB of free disk: about 105 GB for the volumes, 105 GB more for the unpacked proofs, and working room.

Memory: the largest proof needs about 3 GB to check (2.94 GB measured, and about 15 minutes on that Mac mini);
most proofs need far less. Allow about 3 GB for each check run at once.

`check_split.py` does not trust the run's own bookkeeping. It rebuilds the formula with the pinned encoder,
checks from the formula itself that the 10,245 pieces cover every choice of the first two gates, rebuilds each
piece's file and compares its fingerprint with the manifest, and runs drat-trim again on every proof.

**5. Or check one proof at a time.** You do not need all three volumes, or 220 GB of disk, to test the result. Any
single piece can be checked by itself. Do step 3 first, and have `manifest.json`, `proof_index.tsv` and the one
volume that holds the piece in the current folder. Put any piece name in the first line below; the second line
looks up its volume in `proof_index.tsv`:

    NAME=g1a0b0c001_g2a0b0c000
    VOL=$(awk -F'\t' -v n="$NAME" '$1 == n {print $2}' proof_index.tsv)
    tar -xf "$VOL" proofs/$NAME.proof.gz

    python3 - "$NAME" <<'EOF'
    import hashlib, json, sys
    name = sys.argv[1]
    pc = [p for p in json.load(open("manifest.json"))["pieces"] if p["name"] == name][0]
    lines = open("run/base.cnf").read().split("\n")
    head = lines[0].split()
    text = (f"p cnf {head[2]} {int(head[3]) + len(pc['units'])}\n" + "\n".join(lines[1:])
            + "".join(f"{u} 0\n" for u in pc["units"]))
    open("piece.cnf", "w").write(text)
    proof = open(f"proofs/{name}.proof.gz", "rb").read()
    print("formula matches the manifest:", hashlib.sha256(text.encode()).hexdigest() == pc["cnf_sha"])
    print("proof matches the manifest:  ", hashlib.sha256(proof).hexdigest() == pc["proof_sha"])
    EOF

    gunzip -c proofs/$NAME.proof.gz > piece.proof
    /path/to/drat-trim piece.cnf piece.proof -t 100000 > drat.out; echo "exit status: $?"
    tr '\r' '\n' < drat.out | grep '^s '

The piece's formula is `base.cnf` with that piece's unit clauses added (the choices it fixes for the first gate,
or for the first two, listed in the manifest). Both lines from Python must say `True`. drat-trim must exit with status 0 and print
exactly one verdict line:

    exit status: 0
    s VERIFIED

`s NOT VERIFIED` means the proof does not check this formula. (The `tr` turns drat-trim's carriage returns into
line breaks; it writes one before its verdict, and without the `tr` a search for a line starting with `s` finds
nothing.)
Pulling one proof out of a 36 GB volume takes a few minutes, since tar reads through the volume to find it.

## To reproduce the run instead of replaying it

`chi_bgc12_full.sh` shows exactly what was run. It needs CaDiCaL 3.1.0 (tag `rel-3.1.0`) and drat-trim, and its
paths adjusted to your machine in a copy. The original took 177,034 CPU-seconds of solving (about 49 CPU-hours),
19.5 hours of wall time for solving and replay together, and about 105 GB of disk. A new run produces different
proofs, since solver timing varies, but must produce the same `base.cnf` and the same 10,245 pieces.

## What this does and does not establish

It establishes that the formula `base.cnf` is unsatisfiable, by 10,245 proofs anyone can replay. That this means
"no circuit of 12 or fewer gates" rests also on the encoder being a faithful description of circuits, including
its pruning rules; `soundness_proof_v0.7.1.md` argues that on paper, and it has been reviewed but not formally
verified. drat-trim, the proof checker, is widely used and is not itself formally verified. The technical record
states these limits in full.

## Credits and licenses

- **Ko Stoffelen.** The S-box tables in `sboxes.py` and in `check_circuit.py` are copied from `getanf.py` in his
  published code, https://github.com/Ko-/sboxoptimization (commit `adb61779dc1cbbd293e1e50b168491d1912807bb`),
  which he released under CC0 1.0. The circuit in `stoffelen_chi_bgc13.circuit` is the 13-gate bitslice
  implementation of the Keccak S-box from Appendix A.2 of his paper, transcribed into this project's file format:
  K. Stoffelen, *Optimizing S-box Implementations for Several Criteria using SAT Solvers*, FSE 2016;
  IACR ePrint 2016/198, published there under CC BY. The method of this work follows that paper.
- **F. Zhang and Z. Huang**, *Optimizing S-box Implementations Using SAT Solvers: Revisited*, IACR ePrint
  2023/1721, for the lower bound 12 and the open interval [12, 13].
- **J. Feng, Y. Wei, F. Zhang, E. Pasalic and Y. Zhou**, *Novel Optimized Implementations of Lightweight
  Cryptographic S-Boxes via SAT Solvers*, IEEE Trans. Circuits and Systems I 71(1), 2024, who reported, in the
  same cost model, that 11 and 12 gates are impossible. They publish no proofs.
- **Xiang and Li**, sbox-bgc (code, July 2025), https://github.com/jiahaoxiang2000/sbox-bgc, which gives another
  13-gate χ circuit in this model.
- **CaDiCaL** (Armin Biere and others) and **drat-trim** (Marijn Heule and others) did the solving and
  the checking. Neither is included here.
- The encoder and the checkers were written by one instance of Anthropic's Claude; the launcher of the certified
  run and the soundness proof by a second, which also carried out the spot check and the deposit re-check. Both
  worked under John McCrea's direction, and the work was reviewed by Google's Gemini and OpenAI's ChatGPT.
  Section 6 of the technical record says who did what.

The code in this repository is released under the MIT License (see `LICENSE`). The S-box tables remain CC0. The
circuit file is Ko Stoffelen's result and is included with attribution under the terms of his paper's license.

## How to cite

Please cite the technical record: John McCrea, *Technical record: the bitslice gate complexity of Keccak's χ is
13*, version 1.0, 2026, https://doi.org/10.5281/zenodo.25029301. `CITATION.cff` says the same in machine-readable
form.
