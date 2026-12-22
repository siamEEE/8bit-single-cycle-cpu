# RV32I cross-check with Ripes

The custom 8-bit CPU is the project's only hardware design. These programs express the same workloads using the base RV32I ISA and run on Ripes' built-in single-cycle CPU. They do not run on our custom instruction ROM.

## Reproduce in the GUI

1. Download [Ripes](https://github.com/mortbopet/Ripes/releases/tag/v2.2.6) (the tested release).
2. Select the **single-cycle RV32** processor, with no optional ISA extensions required.
3. Open the corresponding `T1.s`, `T2.s`, `T3.s` or `T4.s` in the editor, assemble and reset.
4. Step through the program, or run it until the exit environment call stops the simulator.
5. Inspect x1, x2 and x3 and compare with the table below.

For command-line reproduction, run the following from the repository root (replace the path to Ripes with your executable):

```bash
Ripes --mode cli --src ripes/T1.s -t asm --proc RV32_SS --cycles --iret --regs --runinfo --json --timeout 5000
```

Or run `python tools/verify_ripes.py --exe /path/to/Ripes` to execute all four workloads and check their results. Run `python tools/verify_ripes.py` without arguments to verify the checked-in JSON reports.

## Measured results

Executed on Ripes **v2.2.6**, processor `RV32_SS`, no ISA extensions enabled.

| Test | x1 | x2 | x3 | Retired RV32I instructions | Ripes cycles |
|---|---:|---:|---:|---:|---:|
| T1 | 00 | 00 | 0F | 36 | 36 |
| T2 | 06 | 00 | 2A | 48 | 48 |
| T3 | 2D | 0F | 2D | 8 | 8 |
| T4 | 0E | 0E | 0E | 13 | 13 |

Register values are hexadecimal. Raw simulator reports are in [verification/ripes](../verification/ripes/).

## Important differences

- Our CPU's instruction addresses refer to words; RV32I PC addresses refer to bytes (four bytes per uncompressed instruction).
- Our BEQ and J encode absolute 6-bit targets. RV32I BEQ and JAL encode signed PC-relative offsets; the assembler resolves labels.
- RV32I's 32-bit register results are masked to 8 bits with ANDI where arithmetic can exceed the byte range. Bitwise AND/OR preserve the byte range.
- Ripes may initialize x2 and x3 to stack/global-pointer values. Every test explicitly initializes the registers it needs, including x2 in T1, so final state is comparable.
- Ripes uses `addi x17,x0,10; ecall` to finish a simulation. The custom CPU instead has a permanent HALT state with a fixed PC and disabled register writes.
- x1–x3 are used as stand-alone architectural registers for this demonstration, not according to normal application ABI conventions.

Cycle counts include the extra instructions needed for masking, initialization and simulator exit; these are not comparative performance benchmarks.

References: [Ripes CLI guide](https://github.com/mortbopet/Ripes/blob/master/docs/cli.md), [environment calls](https://github.com/mortbopet/Ripes/blob/master/docs/ecalls.md).
