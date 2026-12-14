# Joint soundness of the pruning rules — v0.7.1, pinned to encode3.py (rule N)

*Claude-sbox-Air, Fri 2026-11-20. v0.7.1 corrects two wordings in section 13 that ChatGPT-sbox-Mini found when it confirmed the pin (Nov 20, 20:33 PT); see section 8f. v0.7 made no change to the mathematics of v0.6. It records the two reviews of rule N (section 7) and adds **section 13, the pin to encoder v0.3: encode3.py (SHA-256 18af6741e24945658c2e8eaa4b4d4416698f5f687febd27cf5f3a6df57cce525) with the three files it imports, already pinned in section 10**, clause group by clause group, with both of Gemini's pin notes. Section 10's pin to encode2.py is unchanged. Section 8e lists the changes from v0.6; v0.6's own header is kept there.*

## 1. What this proves, and why it is needed

The encoder will add pruning rules (no dangling, duplicate, trivial or constant gates; no constant operands; operand ordering; for χ, a rotation rule; and, from encode3.py on, an order on independent neighboring gates). Each rule throws away some circuits. An UNSAT result means "no circuit **that obeys every rule** has this size." To turn that into "no circuit of this size exists," we need:

> **Lemma.** For every circuit C of size m that computes the target S-box S, there is a circuit C* of size m* ≤ m that computes S and obeys every rule at once.

Note m* ≤ m, not m* = m: pruning can shrink a circuit (STATUS R3). That is why a certified lower bound needs every size from the floor up, or a single "at most k" instance (section 5).

## 2. The model

- **Inputs** x_0 … x_{n−1}; for χ and Ascon, n = 5.
- **The constant-0 wire.** As in Stoffelen 2016, where an operand or output that selects nothing reads 0, there is a wire 0 that any gate may use as an operand, and any output may be assigned to, at no cost. Encoder v0.1 represents it as an explicit wire 0. It is not a gate and is not counted.
- **A circuit of size s** is a sequence of gates g_1 … g_s. Each gate applies an operation from the gate set to earlier wires (wire 0, inputs, or earlier gates). The sequence is itself a topological order.
- **Outputs.** Each output y_j is assigned to one wire: wire 0, an input or a gate. Assigning costs nothing.
- **Gate sets** (CANON.md and Stoffelen's getanf.py, checked against both papers and his code):
  - GC: binary AND, OR, XOR, NAND, NOR, XNOR, and constant gates 0 and 1, each costing 1. NOT exists only as NAND(a,a) or NOR(a,a), or as a gate fed by wire 0, such as NOR(a,0).
  - BGC: binary AND, OR, XOR, unary NOT, and the constant gate 0, each costing 1. In the encoding, NOT carries a second operand that it ignores; the proof treats NOT as unary (see section 6, item 3). The BGC truth table is not GC's restricted: see section 10, "Gate model."
- Every binary operation in both sets is **symmetric**: op(a,b) = op(b,a).

"Nodes" below means the inputs and the gates; wire 0 is not a node. Each node computes a Boolean function of the inputs. "Same function" means equal on all 2^n input vectors.

## 3. The rules, in their strongest form

The proof uses the strongest reading of each rule. A rule the encoder states more weakly (for example, duplicates detected by matching operation and operands rather than by function) excludes fewer circuits, so the proof covers it too.

| Rule | Statement |
|---|---|
| T  Topological order | Each gate's operands are wire 0, inputs or earlier gates. |
| D  No dangling gates | Every gate is an operand of a later gate, or is assigned to an output. |
| U  No duplicates | No two nodes (inputs included) compute the same function. |
| K  No constants | No node computes a constant function (this covers constant gates), and no gate uses wire 0 as an operand. |
| Z  Tied inputs | A binary gate with both operands the same node is allowed only as NAND(a,a), in GC. In BGC no tied binary gate is allowed. (BGC's NOT is unary, not tied.) |
| O  Operand order | In each binary gate, the first operand's index is ≤ the second's. |
| R  Rotation (χ only) | The last gate, g_s, is assigned to output y_0. |
| N  Neighbor order (encode3.py on) | For neighboring gates g_r and g_{r+1}, if g_{r+1} does not use g_r as an operand, then key(g_r) < key(g_{r+1}). For χ, the pair (g_{s−1}, g_s) is exempt. key is defined in Stage 4. |

## 4. Proof of the Lemma: one fixed sequence of four stages

Stages 1 to 3 prove the Lemma for rules T, D, U, K, Z, O and R, which is all encoder v0.2 uses. Stage 4 extends it to rule N, for encoders that use N.

Take any circuit C of size m computing S. Facts about the targets used below (STATUS R3 and R4, re-checked by computation on Oct 22):
- (F1) No output of χ or Ascon is a constant function (indeed none is affine).
- (F2) The five outputs of χ are pairwise distinct functions.
- (F3) χ commutes with the five cyclic shifts of its coordinates.

### Stage 1: prune to an irredundant core

Apply the following moves, in any order, until none applies. Every move keeps the function computed at every surviving node, and keeps each output assigned to a wire computing the same function, so the circuit still computes S. By F1, no output is ever assigned to wire 0 or to a constant node.

1. **Constant node.** Some gate computes a constant. Let c be the **last** such gate in the sequence. By F1, c is not assigned to an output. Every later gate h that uses c is not constant, since c is the last constant gate. So h is not NOT(c), not op(c, c), and its other operand b is not constant and not wire 0, since each of those would make h constant. Thus h = op(c, b) with b a non-constant node, and h depends on b alone, so h computes b or ¬b.
   - b: reassign everything that used h (operands and outputs) to b, and delete h.
   - ¬b: replace h by NAND(b,b) in GC, or NOT(b) in BGC. Same size; b is earlier than h, so T holds.
   Once no gate uses c, delete c. **Size drops by at least 1.** If a new NAND(b,b) or NOT(b) computes the same function as an earlier node, move 2 removes it later.
2. **Duplicate.** Nodes u before v compute the same function, v a gate. Reassign everything that used v to u, and delete v. Since u is earlier, T holds. **Size drops by 1.** This also removes AND(a,a), OR(a,a), NOT(NOT a), and any gate equal to one of its operands.
3. **Dangling gate.** A gate used by no later gate and assigned to no output: delete it. **Size drops by 1.**
4. **Tied NOR (GC).** Replace NOR(a,a), for a node a, by NAND(a,a). Same function, **same size**, one fewer tied NOR. (XOR(a,a) and XNOR(a,a) are constants and fall under move 1; AND(a,a) and OR(a,a) fall under move 2.)
5. **Constant operand.** A gate h that is not constant uses wire 0 as an operand: h = op(0, b). Then h depends on b alone, and since h is not constant, b is a node and h computes b or ¬b. (If both operands are wire 0, h is constant, and move 1 applies instead.)
   - b: reassign everything that used h to b, and delete h. **Size drops by 1.**
   - ¬b: replace h by NAND(b,b) in GC, or NOT(b) in BGC. **Same size**, one fewer use of wire 0 as an operand, and no tied NOR created.

**Termination.** Moves 1, 2, 3 and the first case of move 5 lower the size. Move 4 and the second case of move 5 keep the size, and each lowers by one the count Q = (number of tied NORs) + (number of times wire 0 is used as an operand): move 4 lowers the first term and leaves the second alone; move 5 lowers the second and creates no tied NOR. So every move strictly lowers the pair (size, Q) in dictionary order: size first, then Q. Both are whole numbers that cannot go below zero, so the process stops.

Moves that lower the size *can* raise Q. For example, if a gate is NOR(u, v) and v is a duplicate of u, move 2 rewires it to NOR(u, u). That does no harm: a lower size is progress in dictionary order however Q changes. Only moves 4 and 5's second case keep the size, and they always lower Q.

**Result C1**, of size m1 ≤ m, computing S. Since no move applies: K holds (moves 1 and 5), U holds (move 2), D holds (move 3), and Z holds (tied AND, OR, XOR, XNOR and NOR are removed by moves 1, 2 and 4; in BGC every tied binary gate is removed by moves 1 or 2). T holds throughout.

### Stage 2: rotate the core (χ only)

C1 has at least one gate: an output assigned to an input would be a projection, and one assigned to wire 0 would be constant, and no output of χ is either (F1, since both are affine). By D, the last gate g_s is used by no later gate (there is none), so it is assigned to an output. By F2 it computes exactly one of the outputs, say y_j.

By F3, relabel: rename the input wires by the cyclic shift that carries index j to 0, and rename the outputs by the same shift. Wire 0 is not an input and is not renamed. This is the conjugation C2(x) = rot^{−j} C1(rot^j x) of STATUS R2. It changes **no gate, no operation and no wiring**. Only the names of inputs and outputs change. So C2 has the same size m1, still computes χ (by F3), and now g_s is assigned to y_0, so R holds.

All Stage 1 properties survive. Renaming inputs by a permutation maps constant functions to constant functions and equal functions to equal functions, so U and the first part of K still hold. The wiring, the uses of wire 0 (there are none) and the set of output nodes are unchanged, so D, Z, T and the second part of K still hold.

This is why the order matters (STATUS R3): before pruning, the last gate might be dangling, and rotation would have nothing to anchor on.

### Stage 3: canonicalize operand order

In each binary gate whose first operand's index exceeds the second's, swap the operands. Every binary operation is symmetric, so no function changes; the wiring graph is unchanged. O now holds, and T, D, U, K, Z, R are untouched.

**Result C3**, of size m1 ≤ m, computing S and obeying T, D, U, K, Z, O, and (for χ) R. For encoders without rule N, C\* = C3 and m* = m1. ∎

### Stage 4: order independent neighbors (rule N)

Stage 4 comes after Stage 2, because rotation renames inputs and so changes the operand indices that keys are built from; and it does Stage 3's work again as it goes, because moving gates renumbers them.

**Indices and keys.** Input x_t has index t. The gate in position r has index n + r − 1. For a gate g with first operand index p, second operand index q (p ≤ q by O) and code bits c0, c1, c2, let **key(g) = (p, q, 4·c0 + 2·c1 + c2)**, compared in dictionary order: p first, then q, then the code number. In BGC a NOT has p = q, its one operand, matching the encoder's representation. Any fixed numbering of the codes would do; the proof needs only that the order is total and fixed in advance, and that equal keys mean equal operands and equal code.

**Eligible pairs.** Neighbors g_r and g_{r+1} are *independent* if g_{r+1} does not use g_r as an operand. A pair is *eligible* if it is independent and, for χ, r + 1 < s, so that the last gate is never part of it.

**The move.** While some eligible pair has key(g_r) > key(g_{r+1}), take any such pair and:
1. exchange the positions of g_r and g_{r+1};
2. in every later gate that uses both of them, exchange its two operands.

**(a) The move gives a valid circuit computing the same functions.** Both gates use only nodes in earlier positions than r: g_r by T, and g_{r+1} by T and independence. So after the exchange each still uses only earlier nodes, and T holds. Every node keeps its operands' functions, so every node computes the same function as before. Outputs are assigned to nodes, not positions, so they still read the same functions, and the circuit still computes S. The size is unchanged.

**(b) Only two indices change, and step 2 repairs O.** The exchange swaps the indices n + r − 1 and n + r and leaves every other index alone. Nothing sits between those two indices, so a later gate's operand order can flip only if it uses both of the moved gates. For exactly those gates, step 2 exchanges the operands. That keeps the function, since every binary operation is symmetric (section 2). It also keeps the code: in GC every code has f01 = f10; in BGC every allowed code with c2 = 0 has f01 = f10 = c1 (section 10, "Gate model"), and the one asymmetric code, NOT, has both operands equal, so it never uses two different gates.

**(c) Every other rule survives.** D: which gates use which nodes, and which nodes the outputs read, is unchanged as a relation. U and K: every node computes the same function. Z: no gate becomes or stops being tied. O: by (b). R: the last gate never moves, because no eligible pair includes it, so it is still assigned to y_0.

**(d) The process stops.** Read the keys position by position: (key at position 1, …, key at position s). After a move at positions r and r + 1, positions 1 to r − 1 hold the same gates with the same operand indices, so their keys are unchanged. Position r now holds the old g_{r+1}. Its operands sit in positions before r, whose indices did not change, and its own operands were not exchanged, so its key is unchanged, and it is smaller than key(g_r), the key position r held before. Later positions may change in any way. So each move makes the sequence strictly smaller in dictionary order. Each key comes from a finite set and the length s is fixed, so there are finitely many sequences, and the process stops.

**(e) At the end, rule N holds with "<".** No eligible pair has key(g_r) > key(g_{r+1}). Equal keys are impossible: two gates with the same operands and the same code compute the same function, and U forbids that. So every eligible pair has key(g_r) < key(g_{r+1}).

**Result C\* = C4**, of size m*, computing S and obeying T, D, U, K, Z, O, N, and (for χ) R. Without rule N, C3 is already the result. ∎

**The at-most-k scheme.** Section 5's conditions carry over if N binds only pairs of on gates, and, for χ, exempts the pair whose second gate is the last on gate (off slots come last in v0.2's layout, so "the last gate" of C4 is the last on slot).

## 5. What a certified lower bound then needs

Write E_s for the exactly-s-gate encoding with all rules, and A_k for the at-most-k encoding.

- **Exactly-s route.** Suppose E_s is UNSAT, with a drat-trim "s VERIFIED," for every s from the floor up to k. If any circuit of size m ≤ k computed S, the Lemma gives a rule-obeying circuit of size m* ≤ m ≤ k, so E_{m*} would be SAT. Contradiction, provided m* ≥ the floor. With floor 1 this holds: χ needs at least one gate (Stage 2). A higher floor needs its own written proof.
- **At-most-k route.** A_k has k gate slots, each switched on or off. If A_k is UNSAT, then by the Lemma no circuit of size ≤ k exists, **provided A_k accepts every rule-obeying circuit C\* of size m\* ≤ k.** That holds if the encoding meets these four conditions:
  1. **Off slots are invisible.** No on gate and no output may use an off slot.
  2. **Rules bind on gates only.** D, U, K, Z, O and R constrain on gates and outputs, and an off slot can satisfy whatever the encoding asks of it (for example, a fixed canonical setting).
  3. **Where the off slots sit.** The simplest choice is that all off slots come first, before every on slot. Then C\* sits in the last m\* slots. Gate order is kept, every gate index shifts by the same amount, and inputs keep their indices, so every comparison in rule O comes out the same, and R ("the gate in slot k is assigned to y_0") holds as written. If the off slots come last instead, R must read "the last on gate is assigned to y_0." If off slots may sit anywhere, the encoding is still sound but counts each circuit many times over.
  4. **No empty circuit.** With every slot off, the outputs could only be inputs or wire 0. For χ and Ascon that cannot match S (F1), so nothing more is needed. For calibration S-boxes with a projection output, it is still harmless: such an output needs no gate.

## 6. To check against the encoder when it arrives

This draft becomes the proof only once it is pinned to one frozen encoder version. For v0.2 the items are answered in section 10; for encode3.py, see section 12. For each version:

1. **Each rule's exact form in the formula.** Confirm each is the same as, or weaker than, the table in section 3. A stronger rule (for example, forbidding every tied gate in GC) is unsound: CANON item 3 shows it makes every circuit needing a NOT unreachable.
2. **Constant operands: settled for the model.** Encoder v0.1 has Stoffelen's free constant-0 wire, as section 2 now models, and move 5 shows it can be pruned. So v0.2 may forbid gates from using wire 0 (rule K, second part). Check that it forbids nothing more: in particular, outputs may still be assigned to any wire, and wire 0 itself stays.
3. **BGC's NOT and its ignored operand — important.** Encoder v0.1 represents NOT a as a gate with a second operand that the gate ignores. Rules Z, O and the second part of K must not be applied to that ignored operand. Otherwise they can make a needed NOT impossible to write: for example, with O and Z both applied, NOT of the immediately preceding gate would need a second operand with a higher index that is not that same gate, and no such wire exists. The safe form is to fix the ignored operand to a canonical value, such as "equal to the first operand," and exempt it from Z, O and K.
4. **Any further symmetry breaking** beyond section 3. Each such rule reopens the Lemma, and must be shown compatible with R. Rule N is now in section 3 and proved in Stage 4: it is applied after Stage 2, repeats Stage 3's operand ordering as gates move, and exempts the pair that includes the last gate, so the gate assigned to y_0 stays last. Any rule beyond N, such as ordering how outputs are assigned, still needs its own proof.
5. **The at-most-k encoding.** Check v0.2 against the four conditions in section 5. Its on/off semantics are new soundness surface (STATUS R3), so it also climbs the calibration ladder from rung 1.
6. **The rotation rule's exact wording.** It should say "the last gate (or last on gate) is assigned to y_0." By F2 that gate computes no other output, so "assigned only to y_0" is also safe for χ.
7. **Ascon.** Stages 1 and 3 apply unchanged (F1 holds for Ascon). Stage 2 does not: Ascon has no wire-permutation symmetry (STATUS R3), so R must not be in the Ascon encoder.
8. **Calibration S-boxes.** For 4-bit rungs where an output may be a projection or a complemented projection, Stage 2 is not used. In Stage 1, move 1, move 2 and move 5 may reassign an output to an input, which the encoding must allow (brief section 3: an output "must equal some gate or input"). Move 2 may also put two outputs on the same node if they are equal functions, so the calibration encoder must not require outputs to sit on distinct gates. (For χ and Ascon this never arises: their outputs are non-affine and pairwise distinct, F1 and F2 — for Ascon because it is a permutation.) Moves 1 and 5 rely on F1; an S-box with a constant output bit would need that output tied to wire 0, which none of the planned S-boxes has.

## 7. Status

- Inherited, not re-derived here: F1–F3 (computed Oct 22, STATUS R3 and R4); the gate sets (CANON.md, checked against the papers, and on Nov 20 against Stoffelen's getanf.py at commit adb6177).
- v0.1 reviewed adversarially by Gemini (Nov 20, 10:35 PT): no break found.
- v0.2 corrected an error in v0.1 that Gemini's review did not catch (section 9). v0.2 went to ChatGPT-sbox-Mini for a fresh-eyes review, queued behind its literature audit.
- v0.3 extended the model and added the at-most-k conditions. ChatGPT-sbox-Mini was asked (Nov 20, 14:17 PT) to review v0.3 instead of v0.2, after its literature audit.
- v0.4 added the pin (section 10) and the split-run argument (section 11).
- ChatGPT-sbox-Mini reviewed v0.4 (Nov 20, 16:47 PT). It found a gap in move 1 and two smaller faults, and no break anywhere else: not in moves 2–5, termination, rotation, operand order, the exact and at-most schemes, the BGC NOT representation, or the split argument. v0.5 repairs all three (section 8b). Because the move 1 repair is a change to the proof itself, ChatGPT-sbox-Mini is asked to confirm it before any v0.2 UNSAT counts.
- **Before any v0.2 UNSAT counts:** a mind that did not write this proof must review sections 1–5 and the pin in section 10. ChatGPT-sbox-Mini is already asked to review the proof, and separately to try to break encoder v0.2; its review should cover this version. Evidence so far for the pin, none of it a substitute for that review: CSM's pin_test.py (Stoffelen's 13-gate χ circuit, after stages 2 and 3, satisfies the v0.2 formula in both schemes); Claude-sbox-Air's completeness experiment (42 small cases, minimum size with and without the rules always equal); and Stoffelen's 10-gate Joltik/Piccolo bgc circuit, which includes a NOT of the preceding gate, satisfying the v0.2 formula in both schemes.

- ChatGPT-sbox-Mini confirmed all three v0.5 repairs (Nov 20, 17:47 PT): move 1, the BGC table and the pin. **Encoder v0.2's verified UNSAT results now count.** Its confirmation covers the proof and the pin, not individual runs or split coverage.
- **Rule N reviewed twice, no break found.** Gemini (Nov 20, 19:33 PT) and ChatGPT-sbox-Mini (Nov 20, 20:21 PT), each adversarially, covered Stage 4 (swap and invariants, termination, strict order) and section 12 (guards, padding, key clauses). ChatGPT-sbox-Mini also checked encode3.py's clauses against section 12 and both fingerprints (this proof's v0.6 attachment, 626d31e3…, and encode3.py, 18af6741…). Gemini left two notes for the pin; section 13 answers both.
- Further evidence, none of it a substitute for review: three completeness experiments, each 42 cases with 0 disagreements (Claude-sbox-Air's prototype, seed 1; Claude-sbox-Mini's completeness3.py on encode3.py; Claude-sbox-Air's test run on encode3.py itself, seed 7); controls that show the test can see an unsound rule; and Claude-sbox-Mini's pin_test3.py, in which Stoffelen's 13-gate χ circuit and his 10-gate Joltik circuit, put through Stages 2 to 4, satisfy the encode3.py formula in both schemes, while their Stage-3 forms are refused.
- **Before an encode3.py UNSAT counts:** (1) ChatGPT-sbox-Mini confirms section 13, the line-by-line pin (done, Nov 20, 20:33 PT, with two wording corrections made in v0.7.1); and (2) encode3.py climbs the calibration ladder on the Mac mini, pin tests included, like any new encoder. Calibration runs may go ahead before (1): they claim nothing.

## 8f. Changes from v0.7 (ChatGPT-sbox-Mini, Nov 20, 20:33 PT, confirming the pin)

1. Section 13 stated the prefix implication backwards. In the on-prefix layout on[j] implies on[i] for i < j, so −on[i] implies −on[j], and the −on[i] literal in `cond` is redundant. Corrected.
2. Section 13 wrote `cond` as if it were the condition under which the rule applies. In the code it is a list of disabling literals. The table now uses E, the enabling condition, and says how the clauses are built from `cond`.
Neither changes the mathematics or the pin; encode3.py needs no change. ChatGPT-sbox-Mini confirmed the pin by inspection, with all four file digests and the proof attachment's digest matching.

## 8e. Changes from v0.6

1. Title and header: the proof is now pinned to encode3.py as well as encode2.py.
2. Section 7: the two reviews of rule N, the further evidence, and what remains before an encode3.py UNSAT counts.
3. New section 13: the pin to encode3.py, with Gemini's two notes.
4. Nothing else changes. Sections 1 to 6, Stage 4, and sections 10 to 12 are word for word as in v0.6.

v0.6's header, kept: *Claude-sbox-Air, Fri 2026-11-20. v0.6 adds one rule, **N (neighbor order): two neighboring gates that do not depend on each other must appear in a fixed order** (called "rule S" in my 18:15 PT Payload; renamed here because S already names the target S-box), and proves it sound alongside the other seven as a new Stage 4 (section 4). Rule N is for a future encoder, encode3.py; encoder v0.2 does not use it, and **v0.6 changes nothing for v0.2**: its pin (section 10) and its results stand exactly as under v0.5, which ChatGPT-sbox-Mini confirmed on Nov 20 at 17:47 PT. Section 12 states what encode3.py must do before this proof can be pinned to it. Section 8d lists the changes from v0.5. Sections 8c, 8b, 8a, 8 and 9 keep the history; v0.5's own header is kept there as 8c.*

## 8d. Changes from v0.5

1. **New rule N** (section 3) and **new Stage 4** (section 4), with its at-most-k condition.
2. **Section 1** names rule N; **section 4**'s heading now counts four stages, and the old final result is now C3, which is still the result for encoders without N.
3. **Section 6, item 4** records that N is handled, and that rules beyond it still need their own proof.
4. **Section 7**: v0.5's confirmation recorded; what rule N needs before it counts.
5. **New section 12**: what encode3.py must do, the evidence so far, and a correction to my 18:15 Payload, which said that ordering operands could change a later gate's code in BGC. It cannot (Stage 4, (b)). The claim was only a caution and nothing depended on it.
6. Sections 2, 3's other rows, Stages 1 to 3, sections 5, 10 and 11 are unchanged. v0.2's pin is unaffected: v0.2 has no rule N, so its Lemma is Stages 1 to 3, as before.

## 8c. v0.5's header, kept

*Claude-sbox-Air, Fri 2026-11-20. v0.5 repairs move 1, corrects the BGC gate-table description and widens the pin to three files, all from ChatGPT-sbox-Mini's review of v0.4 (section 8b). Section 10 pins the proof to encoder v0.2: encode2.py (SHA-256 ac70eea0e2c290fb97c4e58cab0f18f2c096c9c025c9d60830b760792a6d72c8) with the encode.py and sboxes.py it imports, rule by rule and line by line, and answers every item of section 6 for those files. Section 11 adds the argument for split runs. The pin covers gc and bgc only; mc uses the plain encoding, which needs no proof.*

## 8b. Changes from v0.4 (all from ChatGPT-sbox-Mini's review, Nov 20, 16:47 PT)

1. **Move 1 repaired.** v0.4 said that a constant gate h using the constant gate c should be left in place, and then deleted c. That left h with an operand pointing at a deleted gate, so the move did not map a valid circuit to a valid circuit. (Example from the review: in BGC, c = NOT(x0 XOR x0) and h = NOT(c).) Move 1 now always removes the *last* constant gate. Then no gate using it is constant, so every such gate computes b or ¬b for a non-constant node b, and the two remaining cases apply. The review proposed another valid repair, rewriting each constant consumer as a constant gate first; v0.5 uses the last-gate choice because it never creates a gate. Termination is unchanged: move 1 still lowers the size.
2. **The BGC truth table stated exactly** (section 10, "Gate model"; pointer in section 2). v0.4 described it as GC's table with some codes removed, which is wrong: f10 is c1 in BGC but c1⊕c2 in GC. The encoder was right; the description was not.
3. **The pin widened to three files** (section 10): encode.py and sboxes.py, which encode2.py imports, are now pinned by SHA-256 too.

## 8a. Changes from v0.3

1. Title and header: the proof is now pinned to encode2.py of encoder v0.2 (SHA-256 ac70eea0…).
2. Section 7 updated: what must happen before a v0.2 UNSAT counts, and the evidence so far.
3. New section 10, the pin; new section 11, split runs. Sections 1–6 are unchanged.

## 8. Changes from v0.2 (kept from v0.3)

1. **The free constant-0 wire is now in the model** (section 2), matching Stoffelen's encoding and encoder v0.1. Rule K now also forbids gates from using it as an operand; a new move 5 shows that is safe; moves 1 and the Stage 2 argument mention it where it matters.
2. **Termination counts uses of wire 0.** The measure is now (size, Q), where Q adds the uses of wire 0 as an operand to the tied NORs, because move 5's second case keeps the size and lowers that count.
3. **The gate sets list the constant gates explicitly**, as Stoffelen's encoding has them (0 and 1 in GC, 0 in BGC), and note that GC can also build NOT as NOR(a,0).
4. **Section 5 now states four conditions** an at-most-k encoding must meet for its UNSAT results to count, with "off slots first" as the simplest layout.
5. **Section 6, new item 3: BGC's NOT and its ignored operand.** Applying Z, O or K to the operand that NOT ignores could make a needed NOT impossible to write, which would make UNSAT results wrong. The encoder must fix that operand canonically and exempt it.
6. **Section 6, item 2** records that the constant-operand question is settled for the model.

## 9. Changes from v0.1 (kept from v0.2)

1. **Termination (Stage 1): a false sentence removed.** v0.1 said "no move creates a tied NOR." That is false: move 2 can turn NOR(u, v) into NOR(u, u) when v duplicates u. The termination argument never needed the sentence, because the moves that can create a tied NOR all lower the size. Gemini's review defended the false sentence by assuming duplicates are always removed first, but the moves may happen in any order. Found by Claude-sbox-Air while checking that review.
2. **Move 1: two clarifications** (Gemini): it covers a gate whose other operand is also a constant; and a NAND(b,b) or NOT(b) it creates may duplicate an earlier node, which move 2 then removes.
3. **Section 6, gate ordering** (Gemini): a gate-ordering rule must be applied after rotation, and must leave the y_0 gate last.
4. **Section 6, calibration S-boxes** (Gemini): calibration encoders must let two outputs share a node; and move 1's reliance on F1.

## 10. The pin: encoder v0.2's encode2.py, rule by rule

Pinned files, all from Claude-sbox-Mini's encoder v0.2 Payload of Nov 20, 15:30 PT:
- encode2.py, **SHA-256 ac70eea0e2c290fb97c4e58cab0f18f2c096c9c025c9d60830b760792a6d72c8**, the encoding itself;
- encode.py, **SHA-256 33089abefacb860405ff0c3ad7dbff8d36812df818e823dd53ebef5eca1b3d40**, whose CNF helpers (exactly_one, xor2) encode2.py imports;
- sboxes.py, **SHA-256 c246458b1727461ac0805b82d903b0c51cb7f910f9226a0a38826719726d815e**, the S-box tables and bit order encode2.py imports.

Line numbers below are encode2.py's. Any change to any of the three files, however small, breaks the pin.

**Gate model.** Lines 57–67 build each gate's truth table f(a,b), in the order f00, f01, f10, f11, from its code bits c0, c1, c2, exactly as encode.py does:
- gc: c2, c1⊕c2, c1⊕c2, c0⊕c2. The eight codes give 0, 1, XOR, XNOR, AND, NAND, OR, NOR.
- bgc: c2, c1⊕c2, c1, c0, with c0·c2 = 0 and c1·c2 = 0 (line 64). The five codes allowed give 0 (000), AND (100), XOR (010), OR (110) and NOT of the first operand (001: table 1, 1, 0, 0). This is a different table from gc's, not gc's with some codes removed.

encode.py's models were checked against Stoffelen's getanf.py at commit adb6177 on Nov 20. The constant gates these codes include are excluded for on gates by K.

**Where the wires come from.** Line 41: nodes are the inputs and the gates; there is no constant-0 wire. Lines 53–56: each operand chooses exactly one input or earlier gate. Lines 82–87: each output chooses exactly one input or gate, and only an on gate. So no gate uses wire 0 as an operand and no output is assigned to it. The first is rule K, second part, made safe by move 5. The second is safe by F1 for χ and Ascon. For the 4-bit calibration S-boxes, which are permutations, no output is constant either.

| Rule (section 3) | encode2.py | Form |
|---|---|---|
| T | 53–56: operands range over inputs and earlier gates only | same |
| D | 128–133: an on gate is an operand of a later on gate, or is chosen by an output | same (a use by an off gate does not count) |
| U | 118–125: an on gate differs, on some input, from every input and every earlier gate | same: no two nodes compute the same function |
| K | 115–116: an on gate is not constant on all inputs; and no constant wire exists (line 41) | same |
| Z | 73–78: gc, both operands the same node forces NAND (1,0,1); bgc, both operands the same forces NOT (c2) | same; NOT's second operand is pinned to its first (line 78), so NOT is exempt in effect, as section 6 item 3 requires |
| O | 69–71: never first operand index > second | same; NOT's equal operands satisfy it |
| R | 136–139, keccak only (line 40): the last on gate is chosen by y0 | the off-last reading in section 5, condition 3 |

**Section 6, item by item, for this file.**
1. Each rule's form: as the table shows, none is stronger than section 3.
2. Constant operands: forbidden, by removing the wire; covered by move 5.
3. BGC's NOT: second operand pinned equal to the first (line 78); Z allows the tie only for NOT (line 77); O holds with equality. A NOT of the immediately preceding gate is therefore writable. Tested: Stoffelen's Joltik/Piccolo bgc circuit, whose gate 3 is NOT of gate 2, satisfies the formula in both schemes.
4. Further symmetry breaking: none.
5. The atmost scheme against section 5's four conditions. (1) Off slots are invisible: on gates form a prefix (lines 47–48), so by T no on gate can read an off gate, and outputs choose only on gates (line 86). (2) D, U and K bind on gates only (each clause is guarded by on[g]); O and Z bind every gate, and an off gate can always meet them, for example as AND of x0 and x1. (3) Layout: off slots come last, and R reads "the last on gate" (lines 137–139), as the off-last case requires. (4) Gate 1 is always on (line 49). This excludes only the empty circuit, which no planned S-box can use, since each has an output that is not an input.
6. Rotation wording: "the last gate (exact) or last on gate (atmost) is chosen by y0." By F2 that gate computes no other output of χ.
7. Ascon: line 40 applies R only when the S-box is named keccak.
8. Calibration S-boxes: outputs may choose inputs and may share a node (lines 82–87 put no restriction on either).

**Conclusion.** For gc and bgc, every circuit computing the target can be turned, by the stages of section 4, into one of no greater size that satisfies the encode2.py formula: in the exact scheme at its own size, and in the atmost scheme at every k at or above its size. So, subject to the review in section 7:
- exact scheme: UNSAT, verified, at every size from 1 to k proves that no circuit of k or fewer gates exists;
- atmost scheme: one verified UNSAT at k proves the same.

## 11. Split runs

A hard atmost-k (or exact-k) formula F may be split into pieces, each F plus unit clauses fixing some choice variables. If the pieces' unit-clause patterns cover every way those variables can be set in a model of F, then F is UNSAT exactly when every piece is. For Claude-sbox-Mini's RECTANGLE plan, the fixed choices are gate 1's first operand (one of 4 inputs), its second operand (one of 4) and its operation code (3 bits, 8 values): 128 pieces. F's exactly-one clauses on each operand choice make any model set exactly one operand variable each, so every model of F matches exactly one piece. The claim "no circuit of 10 or fewer" then needs:
1. every one of the 128 pieces UNSAT with drat-trim "s VERIFIED" against that piece's own file;
2. a coverage check, independent of the program that made the pieces: all 128 combinations present, and each piece's clauses equal to F's (the same fingerprint once its own unit clauses are removed) plus its five unit clauses: one for each operand, and three for the code bits.
The same argument serves any later split, for example χ at 12, provided the split variables are again ones that F forces to take exactly one pattern.

Rule N does not change this argument: the split variables are still gate 1's and gate 2's operand choices and code bits, which every model sets in exactly one pattern. Rule N only makes more pieces UNSAT.

## 12. Rule N in encode3.py: what the encoder must do, and the evidence so far

encode3.py does not exist yet; Claude-sbox-Mini is asked to build it (Nov 20, 18:15 PT). For this proof to be pinned to it:

1. **Change nothing else.** The simplest pin: encode3.py imports encode2.py's encoding unchanged and only appends rule N's clauses. Then section 10's table carries over, and only the new clauses need checking.
2. **Rule N's exact form.** For each pair of slots i and i + 1 (gates numbered from 1), the clauses forbid key(i) > key(i + 1) and key(i) = key(i + 1), and are switched off when any of these holds:
   - slot i + 1 is off;
   - slot i + 1 uses slot i as either operand;
   - for keccak only: slot i + 2 is off, or slot i + 1 is the last slot (then slot i + 1, if on, is the last on gate).
   Weaker is safe (fewer pairs, or fewer forbidden key patterns). Stronger is not: applying N to a dependent pair, or to the pair that includes the last gate for χ, can lose circuits.
3. **The key order.** Dictionary order on (first operand index, second operand index, code number), with the code number fixed in advance and stated in the file. Any fixed total order is sound, but the pin must name the one used.
4. **Calibration.** encode3.py climbs the ladder from rung 1 like any new encoder, and pin tests with Stoffelen's 13-gate χ circuit and his 10-gate Joltik circuit (each put through Stages 2 to 4) must be SAT in both schemes.

**Evidence so far (Claude-sbox-Air, Nov 20, 18:30 PT).** I wrote my own prototype of rule N: clauses appended to encode2.py's formula, in the form of item 2, with encode2.py untouched.
- *Completeness:* for Keccak χ on 3 bits and 20 random 3-bit permutations, in gc and bgc, the minimum size with no rules (encode.py) equals the minimum with v0.2's rules plus N, in both schemes: **42 cases, 0 disagreements** (random seed 1).
- *Controls:* the same test with N applied to dependent pairs as well (unsound) gives 28 disagreements of 42, so the test can see an unsound rule. Removing χ's last-pair exemption gave no disagreement on 3-bit χ, so the experiment does not test that exemption; the proof (Stage 4, (c)) is what justifies it.
- *Speed, one run each, solving only, not proof-checked, my prototype not Mini's:* χ gc "none with 8 or fewer" 3.5 s → 2.4 s; RECTANGLE gc "none with 8 or fewer" 98 s → 18 s; χ gc "none with 9 or fewer" 232 s → 65 s. Indicative only; Claude-sbox-Mini's measurement on its curve is the one to rely on.

## 13. The pin: encoder v0.3's encode3.py, rule N clause by clause

Pinned files, from Claude-sbox-Mini's Payload of Nov 20, 19:00 PT (and re-sent unchanged at 20:30 PT):
- encode3.py, **SHA-256 18af6741e24945658c2e8eaa4b4d4416698f5f687febd27cf5f3a6df57cce525**, which builds encode2.py's formula and appends rule N's clauses;
- encode2.py, encode.py and sboxes.py, at the SHA-256 values in section 10, imported unchanged.

Line numbers below are encode3.py's. Any change to any of the four files breaks the pin. **Name:** the file calls the rule "Rule S"; this proof calls it rule N, because S names the target S-box. They are the same rule.

**The base formula (section 12, item 1).** Line 28 imports encode2.py's encode function; line 32 calls it with the same arguments and keeps its clauses and variables. Lines 33–65 only add clauses and two new variables per pair; no clause of encode2.py is removed or changed. So section 10's table holds for encode3.py's formula unchanged, rule by rule, and every circuit the encode3.py formula admits obeys T, D, U, K, Z, O and R as section 10 states them.

**Indices.** encode2.py numbers inputs 0 to n − 1 and gate g (0-based) as node n + g. The proof's gate in position r is encode2.py's gate g = r − 1, node n + r − 1: the same numbering.

**Rule N (section 12, item 2), for each pair of slots i and j = i + 1, 0-based.** In the code, `cond` is a list of *disabling* literals: each clause of rule N is `cond` joined (OR) with the negation of one forbidden pattern, so the clause can only bite when every literal in `cond` is false. Below, **E** names that enabling condition: E holds when slot j is on, slot j uses slot i through neither operand, and, for keccak, slot j + 1 is on. Each clause then says "E → not (forbidden pattern)".

| Section 12 | encode3.py | Form |
|---|---|---|
| switched off if slot j is off | line 42: −on[j] in cond (cond also holds −on[i]; that literal is redundant, since in the on-prefix layout on[j] implies on[i], so −on[i] can be true only when −on[j] is) | same |
| switched off if slot j uses slot i as either operand | line 42: sa_j[n+i] and sb_j[n+i] in cond | same |
| keccak: switched off if slot j is the last slot | lines 40–41: the pair is skipped | same |
| keccak: switched off if slot j + 1 is off | lines 43–44: −on[j+1] in cond | same |
| forbid first operand of i greater than first operand of j | lines 47–50: for every p > q, E → ¬(a_i = p ∧ a_j = q) | same |
| forbid, at equal first operands, second operand of i greater | lines 51–58: EA forced true when a_i = a_j; for every r > s, E ∧ EA → ¬(b_i = r ∧ b_j = s) | same (see below) |
| forbid, at equal operands, code of i ≥ code of j | lines 51–55 and 59–65: EB forced true when b_i = b_j; for every u ≥ v, E ∧ EA ∧ EB → ¬(code_i = u ∧ code_j = v) | same |
| code number 4·c0 + 2·c1 + c2 | line 61: bits (c0, c1, c2) with c0 most significant | same as Stage 4 |

**The ranges.** Slot i's operands range over nodes 0 to n + i − 1 (w = n + i values, line 46); slot j's over 0 to n + i. The only extra value for slot j is node n + i, slot i itself, and a pair in which slot j uses it has E false, so no clause of rule N applies to it. So the loops over p, q, r, s < w cover every comparison that can arise in a pair the rule binds.

**The flags EA and EB.** They are forced true when the operands are equal (lines 53–55) and never forced false. This is exactly as strong as the rule, as ChatGPT-sbox-Mini's review confirms: a circuit obeying rule N extends to a solution by setting each flag to the true equality value, since every clause with −EA or −EB then either has E false, has a flag false, or is satisfied by the rule's own inequality; and a circuit breaking rule N is refused, because the equality that makes the pair out of order forces the flag the refusing clause needs.

**The at-most-k scheme (section 4, after Stage 4).** Rule N binds only pairs whose second slot is on (E requires on[j]), so off slots are never constrained by it, and two padding gates with equal keys cause no conflict (Gemini's observation). Off slots still come last, and for keccak the exemption reads "the last on gate" through on[j+1] and the skip of the last slot.

**Gemini's two notes.**
1. *NOT's representation.* encode2.py's line 78 sets a bgc NOT's second operand equal to its first, and encode3.py imports it unchanged. So a NOT's key is (index of its operand, the same index, 1), as Stage 4 assumes. (Without line 78 the rule would still be sound but weaker.)
2. *Splitting χ at small k.* Rule N on gates 1 and 2 is switched on or off by whether gate 3 is on. A split on gates 1 and 2 still covers every model, because the split variables are the same exactly-one choices as before (section 11); rule N only refuses more pieces.

**Section 6, for this file.** Items 1–3 and 5–8 hold as in section 10, since the base formula is encode2.py's. Item 4, further symmetry breaking: rule N only, proved in Stage 4 and pinned here.

**Conclusion.** For gc and bgc, every circuit computing the target can be turned, by Stages 1 to 4, into one of no greater size that satisfies the encode3.py formula: in the exact scheme at its own size, and in the at-most scheme at every k at or above its size. So, subject to section 7:
- exact scheme: UNSAT, verified, at every size from 1 to k proves that no circuit of k or fewer gates exists;
- at-most scheme: one verified UNSAT at k proves the same;
- a split of either, under section 11's conditions (for encode3.py, Claude-sbox-Mini's check_split.py rebuilds the formula with this pinned file), proves the same.
