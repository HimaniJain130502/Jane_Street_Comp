#!/usr/bin/env python3
"""Assembler for the move-only core (ISA v0.2, docs/isa.md).

    python tools/asm.py examples/uart_tx.asm                 # listing
    python tools/asm.py examples/uart_tx.asm -o uart.hex     # one word per line
    python tools/asm.py examples/uart_tx.asm --frames -o u.txt   # loader frames

Syntax:  [label:] [if GUARD] mov DST, SRC      SRC = port, ~port or #expr
Aliases: jmp X = mov PC, #X    wait = mov TMR_WAIT, #0    nop = mov NULL, ZERO
Directives: .equ NAME, expr    .org expr    .word expr       Comment: ;
#values up to 63 use format M. Larger ones use format L, which has no guard.
"""
import argparse
import ast
import operator
import re
import sys
from pathlib import Path

from isa import DST, GUARDS, NOT_BUILT_DST, NOT_BUILT_SRC, SRC, program_frames

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.FloorDiv: operator.floordiv, ast.Div: operator.floordiv,
       ast.LShift: operator.lshift, ast.RShift: operator.rshift,
       ast.BitOr: operator.or_, ast.BitAnd: operator.and_}


class AsmError(Exception):
    pass


def evaluate(text, names):
    def walk(n):
        if isinstance(n, ast.Constant) and type(n.value) is int:
            return n.value
        if isinstance(n, ast.Name):
            if n.id in names:
                return names[n.id]
            raise AsmError(f"unknown name '{n.id}'")
        if isinstance(n, ast.BinOp) and type(n.op) in OPS:
            return OPS[type(n.op)](walk(n.left), walk(n.right))
        raise AsmError(f"cannot evaluate '{text}'")
    try:
        return walk(ast.parse(text.strip(), mode="eval").body)
    except (SyntaxError, ZeroDivisionError, ValueError) as e:
        raise AsmError(f"bad expression '{text}'") from e


def encode(line, names):
    m = re.fullmatch(r"(?:if\s+(\w+)\s+)?(\w+)\s*(.*)", line, re.I)
    if not m:
        raise AsmError(f"cannot parse '{line}'")
    guard, op, args = (m[1] or "always").lower(), m[2].lower(), m[3].strip()
    if guard not in GUARDS:
        raise AsmError(f"unknown guard '{guard}'")
    if op == "jmp" and args:
        op, args = "mov", f"PC, #{args}"
    elif op == "wait" and not args:
        op, args = "mov", "TMR_WAIT, #0"
    elif op == "nop" and not args:
        op, args = "mov", "NULL, ZERO"
    if op != "mov" or args.count(",") != 1:
        raise AsmError(f"cannot parse '{line}'")
    dname, src = (s.strip() for s in args.split(","))
    dname = dname.upper()
    if dname not in DST:
        raise AsmError(f"unknown destination '{dname}'")
    if dname in NOT_BUILT_DST:
        raise AsmError(f"destination '{dname}' has no hardware yet")
    d, g = DST[dname], GUARDS[guard]

    if src.startswith("#"):
        v = evaluate(src[1:], names)
        if 0 <= v <= 63:
            return g << 12 | d << 7 | 1 << 6 | v
        limit = 1023 if dname in ("TMR_DIV", "PC") else 255
        if not 0 <= v <= limit:
            raise AsmError(f"immediate {v} out of range 0..{limit}")
        if g:
            raise AsmError(f"immediate {v} needs format L, which cannot be "
                           "guarded (guarded immediates stop at 63)")
        return 1 << 15 | d << 10 | v

    inv = src.startswith("~")
    sname = src.lstrip("~").strip().upper()
    if sname not in SRC:
        raise AsmError(f"unknown source '{src}'")
    if sname in NOT_BUILT_SRC:
        raise AsmError(f"source '{sname}' has no hardware yet")
    return g << 12 | d << 7 | inv << 5 | SRC[sname]


def assemble(text, depth=64):
    """Return the program as a list of 16-bit words."""
    names, lines, pc = {}, [], 0

    def define(name, value):
        if name in names:
            raise AsmError(f"'{name}' defined twice")
        names[name] = value

    def each(seq, fn):
        for no, item in seq:
            try:
                fn(no, item)
            except AsmError as e:
                raise AsmError(f"line {no}: {e}") from None

    def first(no, raw):
        nonlocal pc
        line = raw.split(";")[0].strip()
        while m := re.match(r"(\w+)\s*:\s*", line):
            define(m[1], pc)
            line = line[m.end():]
        if not line:
            return
        word = line.split()[0].lower()
        rest = line[len(word):].strip()
        if word == ".equ":
            name, _, expr = rest.partition(",")
            define(name.strip(), evaluate(expr, names))
        elif word == ".org":
            new = evaluate(rest, names)
            if new < pc:
                raise AsmError(".org cannot move backwards")
            pc = new
        else:
            if pc >= depth:
                raise AsmError(f"program does not fit in {depth} words")
            lines.append((no, (pc, line)))
            pc += 1

    words = {}

    def second(no, item):
        addr, line = item
        if line.lower().startswith(".word"):
            v = evaluate(line[5:], names)
            if not 0 <= v <= 0xFFFF:
                raise AsmError(f".word {v} out of range")
            words[addr] = v
        else:
            words[addr] = encode(line, names)

    each(enumerate(text.splitlines(), 1), first)
    each(lines, second)
    return [words.get(a, 0) for a in range(max(words, default=-1) + 1)]


def main():
    p = argparse.ArgumentParser(description="Move-only core assembler")
    p.add_argument("source", type=Path)
    p.add_argument("-o", "--output", type=Path)
    p.add_argument("--frames", action="store_true",
                   help="write 32-bit loader frames instead of program words")
    p.add_argument("--depth", type=int, default=64)
    a = p.parse_args()
    try:
        words = assemble(a.source.read_text(encoding="utf-8"), a.depth)
    except AsmError as e:
        sys.exit(f"{a.source}: {e}")
    if a.frames:
        out = "\n".join(f"{f:08x}" for f in program_frames(words, a.depth))
    elif a.output:
        out = "\n".join(f"{w:04x}" for w in words)
    else:
        out = "\n".join(f"{i:02d}: {w:04x}" for i, w in enumerate(words))
    if a.output:
        a.output.write_text(out + "\n")
    else:
        print(out)
    print(f"{len(words)} of {a.depth} words used", file=sys.stderr)


if __name__ == "__main__":
    main()
