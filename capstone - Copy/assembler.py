"""
Hack Assembler (Part B - Capstone Project)
Student Name: Vaibhav | Roll No: 2501420010 (K = 10, K mod 3 = 1)

Two-pass Hack assembler that translates .asm files into 16-bit binary .hack files.
Extra feature for K mod 3 == 1:
    For any wrong/invalid line, prints a clear error message with the 1-based source
    line number (e.g. "Line 7: invalid instruction ...") instead of crashing.

Usage:
    python assembler.py <input.asm> [output.hack]
"""

import os
import re
import sys
from typing import Dict, List, Tuple


PREDEFINED_SYMBOLS: Dict[str, int] = {
    "SP": 0,
    "LCL": 1,
    "ARG": 2,
    "THIS": 3,
    "THAT": 4,
    "SCREEN": 16384,
    "KBD": 24576,
    **{f"R{i}": i for i in range(16)},
}

COMP_TABLE: Dict[str, str] = {
    # a = 0 (operates on A and/or D)
    "0": "0101010",
    "1": "0111111",
    "-1": "0111010",
    "D": "0001100",
    "A": "0110000",
    "!D": "0001101",
    "!A": "0110001",
    "-D": "0001111",
    "-A": "0110011",
    "D+1": "0011111",
    "A+1": "0110111",
    "D-1": "0001110",
    "A-1": "0110010",
    "D+A": "0000010",
    "D-A": "0010011",
    "A-D": "0000111",
    "D&A": "0000000",
    "D|A": "0010101",
    # a = 1 (operates on M and/or D)
    "M": "1110000",
    "!M": "1110001",
    "-M": "1110011",
    "M+1": "1110111",
    "M-1": "1110010",
    "D+M": "1000010",
    "D-M": "1010011",
    "M-D": "1000111",
    "D&M": "1000000",
    "D|M": "1010101",
}

DEST_TABLE: Dict[str, str] = {
    "": "000",
    "M": "001",
    "D": "010",
    "MD": "011",
    "A": "100",
    "AM": "101",
    "AD": "110",
    "AMD": "111",
}

JUMP_TABLE: Dict[str, str] = {
    "": "000",
    "JGT": "001",
    "JEQ": "010",
    "JGE": "011",
    "JLT": "100",
    "JNE": "101",
    "JLE": "110",
    "JMP": "111",
}

VALID_SYMBOL_RE = re.compile(r"^[A-Za-z_.$:][A-Za-z0-9_.$:]*$")


def strip_comment(raw_line: str) -> str:
    """Remove // comments and surrounding whitespace from a source line."""
    comment_idx = raw_line.find("//")
    if comment_idx != -1:
        raw_line = raw_line[:comment_idx]
    return raw_line.strip()


def first_pass(
    lines: List[str],
) -> Tuple[Dict[str, int], List[Tuple[int, str]], List[str]]:
    """
    Pass 1: strip comments/blank lines, record label ROM addresses,
    and return (symbol_table, cleaned_instructions, errors).
    """
    symbols: Dict[str, int] = dict(PREDEFINED_SYMBOLS)
    instructions: List[Tuple[int, str]] = []
    errors: List[str] = []
    rom_address = 0

    for line_num, raw_line in enumerate(lines, start=1):
        cleaned = strip_comment(raw_line)
        if not cleaned:
            continue

        if cleaned.startswith("(") or cleaned.endswith(")"):
            if not (cleaned.startswith("(") and cleaned.endswith(")")):
                errors.append(f"Line {line_num}: invalid label syntax '{cleaned}'")
                continue
            label = cleaned[1:-1].strip()
            if not label or not VALID_SYMBOL_RE.match(label):
                errors.append(f"Line {line_num}: invalid label name '{cleaned}'")
                continue
            if label in symbols:
                errors.append(f"Line {line_num}: duplicate label '{label}'")
                continue
            symbols[label] = rom_address
        else:
            instructions.append((line_num, cleaned))
            rom_address += 1

    return symbols, instructions, errors


def encode_a_instruction(
    line_num: int,
    expr: str,
    symbols: Dict[str, int],
    next_var_addr: int,
) -> Tuple[str, int, str]:
    """
    Encode an A-instruction (@value or @symbol) into a 16-bit binary string.
    Returns (binary_code_or_empty, updated_next_var_addr, error_message_or_empty).
    """
    target = expr[1:]
    if not target:
        return "", next_var_addr, f"Line {line_num}: invalid A-instruction '@' (missing address or symbol)"

    if target.isdigit():
        value = int(target)
        if value > 32767:
            return "", next_var_addr, f"Line {line_num}: invalid A-instruction '@{target}' (value exceeds 32767)"
        return f"0{value:015b}", next_var_addr, ""

    if target.startswith("-") and target[1:].isdigit():
        return "", next_var_addr, f"Line {line_num}: invalid A-instruction '@{target}' (negative address)"

    if not VALID_SYMBOL_RE.match(target):
        return "", next_var_addr, f"Line {line_num}: invalid A-instruction '@{target}' (bad symbol name)"

    if target not in symbols:
        symbols[target] = next_var_addr
        next_var_addr += 1

    value = symbols[target]
    return f"0{value:015b}", next_var_addr, ""


def encode_c_instruction(line_num: int, expr: str) -> Tuple[str, str]:
    """
    Encode a C-instruction (dest=comp;jump) into a 16-bit binary string.
    Returns (binary_code_or_empty, error_message_or_empty).
    """
    if expr.count("=") > 1 or expr.count(";") > 1:
        return "", f"Line {line_num}: invalid instruction '{expr}'"

    dest_str = ""
    jump_str = ""
    rest = expr

    if "=" in rest:
        dest_str, rest = rest.split("=", 1)
        dest_str = dest_str.strip()
        rest = rest.strip()
        if not dest_str:
            return "", f"Line {line_num}: invalid instruction '{expr}' (missing destination before '=')"

    if ";" in rest:
        comp_str, jump_str = rest.split(";", 1)
        comp_str = comp_str.strip()
        jump_str = jump_str.strip()
        if not jump_str:
            return "", f"Line {line_num}: invalid instruction '{expr}' (missing jump condition after ';')"
    else:
        comp_str = rest.strip()

    if dest_str not in DEST_TABLE:
        return "", f"Line {line_num}: invalid destination '{dest_str}' in '{expr}'"

    if comp_str not in COMP_TABLE:
        return "", f"Line {line_num}: invalid instruction '{expr}'"

    if jump_str not in JUMP_TABLE:
        return "", f"Line {line_num}: invalid jump '{jump_str}' in '{expr}'"

    binary = "111" + COMP_TABLE[comp_str] + DEST_TABLE[dest_str] + JUMP_TABLE[jump_str]
    return binary, ""


def assemble_lines(lines: List[str]) -> Tuple[List[str], List[str]]:
    """
    Assemble Hack source lines into binary machine code lines.
    Returns (machine_code_lines, error_messages).
    """
    symbols, instructions, errors = first_pass(lines)
    machine_code: List[str] = []
    next_var_addr = 16

    for line_num, expr in instructions:
        if expr.startswith("@"):
            code, next_var_addr, err = encode_a_instruction(
                line_num, expr, symbols, next_var_addr
            )
        else:
            code, err = encode_c_instruction(line_num, expr)

        if err:
            errors.append(err)
        else:
            machine_code.append(code)

    return machine_code, errors


def assemble_file(input_path: str, output_path: str | None = None) -> int:
    """Assemble an .asm file to a .hack file. Returns 0 on success, 1 on failure."""
    if not os.path.isfile(input_path):
        print(f"Error: input file not found: '{input_path}'")
        return 1

    if output_path is None:
        base, _ = os.path.splitext(input_path)
        output_path = f"{base}.hack"

    try:
        with open(input_path, "r", encoding="utf-8-sig") as f:
            lines = f.read().splitlines()
    except OSError as exc:
        print(f"Error: could not read '{input_path}': {exc}")
        return 1

    machine_code, errors = assemble_lines(lines)
    if errors:
        for err in errors:
            print(err)
        return 1

    try:
        with open(output_path, "w", encoding="utf-8", newline="\n") as f:
            if machine_code:
                f.write("\n".join(machine_code) + "\n")
    except OSError as exc:
        print(f"Error: could not write '{output_path}': {exc}")
        return 1

    return 0


def main(argv: List[str]) -> int:
    if len(argv) < 2 or len(argv) > 3:
        print("Usage: python assembler.py <input.asm> [output.hack]")
        return 1

    input_path = argv[1]
    output_path = argv[2] if len(argv) == 3 else None
    return assemble_file(input_path, output_path)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
