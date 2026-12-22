"""Check saved Ripes RV32I reports; optionally rerun using a local Ripes binary."""
import argparse
import json
import subprocess
import tempfile
from pathlib import Path

from cpu import CPU, read_hex

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_CYCLES = {"T1": 36, "T2": 48, "T3": 8, "T4": 13}


def check(test, report):
    run = report["runinfo"]
    assert run["processor"] == "RV32_SS", run
    assert not run["ISA extensions"], run
    regs = report["registers"]
    end = CPU(read_hex(ROOT / "programs" / f"{test}.hex")).run()[-1]
    actual = [int(regs[f"x{i}"], 0) for i in range(4)]
    expected = [end[f"r{i}"] for i in range(4)]
    assert actual == expected, (test, actual, expected)
    assert report["cycles"] == report["# instructions retired"] == EXPECTED_CYCLES[test]
    print(f"PASS {test}: " + " ".join(f"x{i}={v:02X}" for i, v in enumerate(actual))
          + f" | RV32I cycles={report['cycles']}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--exe", help="Path to Ripes 2.2.6 executable; omit to check saved reports")
    args = p.parse_args()
    for test in EXPECTED_CYCLES:
        if args.exe:
            with tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp) / "report.json"
                subprocess.run([args.exe, "--mode", "cli", "--src", f"ripes/{test}.s",
                                "-t", "asm", "--proc", "RV32_SS", "--cycles", "--iret",
                                "--regs", "--runinfo", "--json", "--timeout", "5000",
                                "--output", str(out)], cwd=ROOT, check=True, timeout=30)
                check(test, json.loads(out.read_text()))
        else:
            check(test, json.loads((ROOT / "verification" / "ripes" / f"{test}.json").read_text()))


if __name__ == "__main__":
    main()
