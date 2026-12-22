# 8-bit Single-Cycle CPU

![Logisim-evolution](https://img.shields.io/badge/Logisim--evolution-3.8%2B-2563eb) ![Ripes](https://img.shields.io/badge/Ripes-2.2.6-7c3aed) ![Python](https://img.shields.io/badge/Python-3-3776ab) ![Tests](https://img.shields.io/badge/Workloads-4%2F4%20matched-15803d)

A small stored-program processor built in Logisim-evolution, extending the AIUB Computer System Architecture lab's supplied datapath with ROM-based instruction control and next-PC logic. The project emphasizes understanding ISA encoding, control signals, register write-back, branching, and cycle-by-cycle verification.

There is **one CPU implementation**. Ripes is used only for an architectural comparison with RV32I.

## Architecture

```mermaid
flowchart LR
    PC[6-bit PC] --> IMEM[64 × 16 IMEM]
    IMEM --> Decode[Instruction fields]
    Decode -->|Opcode| CTRL[Control ROM 16 × 6]
    Decode -->|rs1, rs2, rd| RF[Register file R0–R3]
    RF -->|A| ALU[8-bit ALU]
    RF -->|B| MUX[ALU source MUX]
    Decode -->|IMM| MUX
    MUX --> ALU
    CTRL -->|ALUSrc| MUX
    CTRL -->|ALUOp| ALU
    CTRL -->|RegWrite| RF
    ALU -->|Write-back| RF
    ALU -->|ZERO| NEXT[Next-PC selection]
    Decode -->|TGT| NEXT
    CTRL -->|PCMode| NEXT
    PC -->|PC and PC+1| NEXT
    NEXT --> PC
```


| Component | Design |
|---|---|
| Datapath | 8 bits, arithmetic wraps modulo 256 |
| Instructions | 16-bit fixed-length words |
| Instruction memory | 64 words × 16 bits |
| Program counter | 6-bit word address |
| Register file | Four architectural registers; R0 is hardwired zero |
| ALU | ADD, SUB, AND, OR |
| Controller | 16 × 6-bit control ROM |
| Execution | One instruction commits per rising edge |
| Data memory | Not implemented |

![ROM controller and next-PC logic](docs/control-and-next-pc.png)

### Instruction encoding

Bits 15:12 select the opcode, bits 11:10 the destination (rd), bits 9:8 rs1, and bits 7:6 rs2. The lower eight bits are reused as IMM for ADDI; the lower six bits are reused as TGT for control-flow instructions.

| Opcode (hex) | Instruction | Encoding below opcode | Operation |
|---|---|---|---|
| 0 | ADD | rd rs1 rs2 000000 | rd = rs1 + rs2 |
| 1 | SUB | rd rs1 rs2 000000 | rd = rs1 − rs2 |
| 2 | AND | rd rs1 rs2 000000 | rd = rs1 & rs2 |
| 3 | OR | rd rs1 rs2 000000 | rd = rs1 OR rs2 |
| 4 | ADDI | rd rs1 imm8 | rd = rs1 + imm8 |
| 5 | BEQ | 00 rs1 rs2 tgt6 | Branch to TGT if equal |
| 6 | J | 00 00 00 tgt6 | Unconditional jump |
| 7 | HALT | 000000000000 | Hold architectural state |
| 8–F | Reserved | — | Safe hold |

### Controller

The opcode addresses a control ROM containing one six-bit control word per opcode. This is ROM-based combinational decoding, not a multicycle microinstruction sequencer.

| Instruction | ALUSrc | ALUOp | RegWrite | PCMode | ROM word |
|---|---:|---:|---:|---:|---:|
| ADD | 0 | 00 | 1 | 00 | 04 |
| SUB | 0 | 01 | 1 | 00 | 0C |
| AND | 0 | 10 | 1 | 00 | 14 |
| OR | 0 | 11 | 1 | 00 | 1C |
| ADDI | 1 | 00 | 1 | 00 | 24 |
| BEQ | 0 | 01 | 0 | 01 | 09 |
| J | 0 | 00 | 0 | 10 | 02 |
| HALT / reserved | 0 | 00 | 0 | 11 | 03 |

Control word layout: `[5] ALUSrc | [4:3] ALUOp | [2] RegWrite | [1:0] PCMode`.

### Next PC and write-back

The incrementer calculates INC = (PC + 1) mod 64. BEQ subtracts its two operands; ZERO is true when the 8-bit subtraction equals zero. A 2:1 multiplexer selects INC or the absolute target TGT based on ZERO. A 4:1 multiplexer then selects:

- 00: INC (sequential execution)
- 01: ZERO ? TGT : INC (conditional branch)
- 10: TGT (unconditional jump)
- 11: PC (HALT / reserved opcode)

The ROM never depends on ZERO, avoiding a combinational loop from ALU result back into the ALU control. The PC register stores the selected address on the rising edge. Register write-enable is RegWrite AND the decoded destination; writes to R0 are ignored. Thus ALU activity alone cannot modify registers. HALT holds PC and suppresses register writes while the clock can continue.

## Run the CPU

1. Open `hardware/cpu.circ` in Logisim-evolution 3.8 or later. T1 is preloaded.
2. To change programs, right-click the large **IMEM** ROM, open **Edit Contents**, and load the corresponding `programs/T*.hex` image. Do not change **CTRL**.
3. Reset the simulation (Ctrl+R). Check PC=00 and registers R1–R3=00. Use the poke tool to set the CLK input to 0 if required.
4. Toggle the actual CLK input pin from 0 to 1 to commit an instruction, then back to 0 before the next rising edge.
5. Count rising edges only. Stop counting when INSTR=7000 appears and NEXT_PC equals PC. Verify R1–R3 using the register displays or trace probes.
6. Pulse CLK again: PC and all registers should remain unchanged. Reset before loading or running another test.

### Recorded results

Register and PC values below are hexadecimal. Edges count until HALT is first fetched, not an additional HALT edge.

| Test | Workload | R1 | R2 | R3 | HALT PC | Rising edges |
|---|---|---:|---:|---:|---:|---:|
| T1 | Sum 5 to 1 | 00 | 00 | 0F | 06 | 23 |
| T2 | 6 × 7 by repeated addition | 06 | 00 | 2A | 07 | 32 |
| T3 | Logic and subtraction | 2D | 0F | 2D | 05 | 5 |
| T4 | Full ISA, taken/not-taken branches | 0E | 0E | 0E | 0B | 9 |

![T1 at HALT](docs/t1-halt.png)

The stored Logisim traces in `verification/` originate from the existing lab project. The current packaging step independently checks them against the Python reference model; it does not rerun Logisim.

## Assemble and verify

Python 3 is sufficient; no third-party packages are required. Run from the project root:

```sh
python tools/cpu.py assemble programs/T1.asm programs/T1.hex
python tools/cpu.py run programs/T1.hex --csv trace.csv
python tools/verify.py
```

The assembler supports labels, register operands and decimal/hex immediates. It emits a 64-word Logisim raw ROM image. The model executes the custom ISA and generates cycle-by-cycle state. Verification checks all four assembly/hex pairs, the packaged circuit ROM, historical traces, and architectural corner cases (zero register, arithmetic wraparound, PC wrap and reserved opcodes). This is reference-model verification, not gate-level proof.

## RV32I cross-check in Ripes

All four equivalent programs were executed in **Ripes 2.2.6**, using its RV32I single-cycle processor (RV32_SS). Final register values match the custom CPU reference and recorded Logisim traces.

| Test | Custom CPU edges to HALT | Ripes cycles through exit | Register match |
|---|---:|---:|---|
| T1 | 23 | 36 | PASS |
| T2 | 32 | 48 | PASS |
| T3 | 5 | 8 | PASS |
| T4 | 9 | 13 | PASS |

The custom ISA needs fewer dynamic instructions for these specific workloads because RV32I uses explicit byte masking and simulator exit instructions. This is an instruction-count observation, not a processor speed or energy comparison.

| Architectural feature | Custom CPU | RV32I |
|---|---|---|
| Register width | 8 bits | 32 bits |
| Register count | 4 | 32 |
| Sequential PC | +1 word | +4 bytes |
| Branch/jump encoding | Absolute 6-bit address | PC-relative displacement |
| Halt | Hardware state hold | Simulator exit ECALL |

See [Ripes reproduction instructions](ripes/README.md) and [raw Ripes reports](verification/ripes/). To verify the cross-check:

```sh
python tools/verify_ripes.py
```

## Project layout

```text
hardware/      Single Logisim circuit + control ROM
programs/      Four assembly sources and machine-code images
ripes/         Equivalent RV32I sources and run guide
tools/         Custom assembler, reference model and checks
verification/  Recorded traces, Ripes JSON reports and test output
docs/          Circuit and execution screenshots
```

## Scope and attribution

The register file and ALU build on the supplied AIUB COE4103 computer architecture lab starter circuit; the project adds fetch/control integration and verification tooling. No pipelining, cache, load/store, interrupts or memory-mapped I/O are implemented. The goal is a minimal, understandable processor, not a production ISA. The original lab starter is credited as the datapath basis; this repository focuses on the control design, integration, assembly and validation.
