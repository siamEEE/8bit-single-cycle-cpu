"""Assembler and architectural reference for the 8-bit CPU. Python 3, no dependencies."""
import argparse
import csv
import re
from pathlib import Path

OPS = dict(zip(("ADD", "SUB", "AND", "OR", "ADDI", "BEQ", "J", "HALT"), range(8)))
CONTROL = (0x04, 0x0C, 0x14, 0x1C, 0x24, 0x09, 0x02, 0x03) + (0x03,) * 8


def assemble(source):
    labels, instructions = {}, []
    for line_no, line in enumerate(source.splitlines(), 1):
        line = line.split(";")[0].strip().upper()
        if not line:
            continue
        if ":" in line:
            label, line = (s.strip() for s in line.split(":", 1))
            if not re.fullmatch(r"[A-Z_][A-Z_0-9]*", label) or label in labels:
                raise ValueError(f"line {line_no}: invalid/duplicate label")
            labels[label] = len(instructions)
        if line:
            instructions.append((line_no, re.split(r"[\s,]+", line)))
    if len(instructions) > 64:
        raise ValueError("IMEM holds at most 64 instructions")

    def reg(token):
        if token not in ("R0", "R1", "R2", "R3"):
            raise ValueError(f"invalid register {token}")
        return int(token[1])

    def number(token):
        return int(token, 0)

    def target(token):
        value = labels[token] if token in labels else number(token)
        if not 0 <= value < 64:
            raise ValueError("target must be a 6-bit word address")
        return value

    words = []
    for line_no, fields in instructions:
        try:
            op, *a = fields
            n = OPS[op]
            if len(a) != (3 if n <= 5 else 1 if n == 6 else 0):
                raise ValueError("wrong operand count")
            word = n << 12
            if n <= 3:
                word |= reg(a[0]) << 10 | reg(a[1]) << 8 | reg(a[2]) << 6
            elif n == 4:
                imm = number(a[2])
                if not -128 <= imm <= 255:
                    raise ValueError("immediate must fit 8 bits")
                word |= reg(a[0]) << 10 | reg(a[1]) << 8 | (imm & 255)
            elif n == 5:
                word |= reg(a[0]) << 8 | reg(a[1]) << 6 | target(a[2])
            elif n == 6:
                word |= target(a[0])
            words.append(word)
        except (KeyError, ValueError) as e:
            raise ValueError(f"line {line_no}: {e}") from e
    return words + [0] * (64 - len(words))


def read_hex(path):
    lines = Path(path).read_text().splitlines()
    if not lines or lines[0].strip() != "v2.0 raw":
        raise ValueError("expected v2.0 raw hex image")
    words = [int(s, 16) for s in " ".join(lines[1:]).split()]
    if len(words) > 64 or any(not 0 <= w <= 65535 for w in words):
        raise ValueError("invalid IMEM image")
    return words + [0] * (64 - len(words))


def write_hex(path, words):
    Path(path).write_text("v2.0 raw\n" + "".join(
        " ".join(f"{w:04x}" for w in words[i:i+8]) + "\n"
        for i in range(0, len(words), 8)))


class CPU:
    """Independent opcode-level model (not a Logisim circuit simulator)."""
    def __init__(self, words):
        self.mem = words
        self.pc = 0
        self.r = [0] * 4

    def observe(self):
        w = self.mem[self.pc]
        op, rd, a, b = w >> 12, (w >> 10) & 3, (w >> 8) & 3, (w >> 6) & 3
        x, y = self.r[a], self.r[b]
        nxt, result, write = (self.pc + 1) & 63, 0, False
        if op <= 4:
            result = (x + y, x - y, x & y, x | y, x + (w & 255))[op] & 255
            write = True
        elif op == 5:
            result = (x - y) & 255
            if x == y:
                nxt = w & 63
        elif op == 6:
            nxt = w & 63
        else:
            nxt = self.pc
        # J, HALT and reserved instructions use the ROM's default ADD operation.
        if op >= 6:
            result = (x + y) & 255
        return dict(pc=self.pc, instr=w, cw=CONTROL[op], zero=int(result == 0),
                    result=result, next_pc=nxt, r0=self.r[0], r1=self.r[1],
                    r2=self.r[2], r3=self.r[3], rd=rd, write=write, halt=op >= 7)

    def step(self):
        s = self.observe()
        if s["write"] and s["rd"] != 0:
            self.r[s["rd"]] = s["result"]
        self.pc = s["next_pc"]

    def run(self, limit=10000):
        trace = []
        for edge in range(limit + 1):
            s = self.observe()
            trace.append(dict(edge=edge, **s))
            if s["halt"]:
                return trace
            self.step()
        raise RuntimeError(f"no HALT within {limit} edges")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    a = sub.add_parser("assemble")
    a.add_argument("source", type=Path)
    a.add_argument("output", type=Path)
    r = sub.add_parser("run")
    r.add_argument("image", type=Path)
    r.add_argument("--csv", type=Path)
    args = p.parse_args()
    if args.command == "assemble":
        write_hex(args.output, assemble(args.source.read_text()))
    else:
        trace = CPU(read_hex(args.image)).run()
        if args.csv:
            with args.csv.open("w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=trace[0].keys())
                writer.writeheader()
                writer.writerows(trace)
        end = trace[-1]
        print(f"HALT PC={end['pc']:02X}, edges={end['edge']}, " +
              " ".join(f"R{i}={end[f'r{i}']:02X}" for i in range(4)))


if __name__ == "__main__":
    main()
