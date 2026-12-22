"""Check the packaged ISA model, ROM contents and recorded Logisim traces."""
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from cpu import assemble, read_hex, CPU, CONTROL

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {"T1": (23, 6, 0, 0, 15), "T2": (32, 7, 6, 0, 42),
            "T3": (5, 5, 45, 15, 45), "T4": (9, 11, 14, 14, 14)}


def check(name):
    words = read_hex(ROOT / "programs" / f"{name}.hex")
    assert assemble((ROOT / "programs" / f"{name}.asm").read_text()) == words
    cpu = CPU(words)
    trace = cpu.run()
    end = trace[-1]
    assert tuple(end[k] for k in ("edge", "pc", "r1", "r2", "r3")) == EXPECTED[name]
    for _ in range(4):
        cpu.step()
    assert cpu.observe() == {k: v for k, v in end.items() if k != "edge"}
    rows = []
    for line in (ROOT / "verification" / f"{name}.txt").read_text().splitlines():
        if re.match(r"^\s*\d+\s+\d+\s+[0-9A-F]{4}\s", line):
            a = line.split()[:10]
            rows.append(tuple(int(v, 10 if i in (0, 1, 4, 6) else 16) for i, v in enumerate(a)))
    keys = ("edge", "pc", "instr", "cw", "zero", "result", "next_pc", "r1", "r2", "r3")
    assert rows == [tuple(s[k] for k in keys) for s in trace], f"{name}: recorded trace mismatch"
    print(f"PASS {name}: assembler, {len(trace)} trace states, final registers, HALT hold")


def main():
    root = ET.parse(ROOT / "hardware" / "cpu.circ")
    roms = {}
    for c in root.findall(".//comp[@name='ROM']"):
        attrs = {a.get("name"): a.get("val") or a.text for a in c.findall("a")}
        roms[attrs["label"]] = [int(s, 16) for s in attrs["contents"].splitlines()[1:] for s in s.split()]
    assert tuple(roms["CTRL"]) == CONTROL
    assert tuple(int(v, 16) for v in (ROOT / "hardware/control.hex").read_text().split()[2:]) == CONTROL
    assert roms["IMEM"] == read_hex(ROOT / "programs/T1.hex")[:7]
    print("PASS circuit ROM contents")
    for name in EXPECTED:
        check(name)
    # Extra architectural corner cases, tested in the reference model.
    cpu = CPU(assemble("ADDI R0,R0,9\nADDI R1,R0,255\nADDI R1,R1,1\nSUB R2,R0,R1\nSUB R3,R0,R0\nHALT"))
    cpu.run()
    assert cpu.r == [0, 0, 0, 0]
    cpu = CPU(assemble("ADDI R1,R0,1\nSUB R2,R0,R1\nHALT"))
    cpu.run()
    assert cpu.r[2] == 255
    cpu = CPU([0] * 64)
    cpu.pc = 63
    cpu.step()
    assert cpu.pc == 0
    for op in range(8, 16):
        cpu = CPU([op << 12] + [0] * 63)
        cpu.step()
        assert cpu.pc == 0 and cpu.r == [0] * 4
    print("PASS model corner cases: R0, wraparound, underflow, PC wrap, reserved opcodes")


if __name__ == "__main__":
    main()
