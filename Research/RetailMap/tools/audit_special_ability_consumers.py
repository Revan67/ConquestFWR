#!/usr/bin/env python3
"""Inventory current SpecialAbilities consumers without inferring retail semantics.

The output is structured review evidence.  Categories identify source boundaries;
they do not establish ABI compatibility or behavioral equivalence.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from collections import Counter
from pathlib import Path

SCHEMA = "cfw.special-ability-consumer-audit.v1"
VERSION = "1.1.0"
TOKENS = re.compile(r"\b(?:UNIT_SPECIAL_ABILITY|USA_[A-Z0-9_]+|SpecialAbilities|SPECIALABILITYINFO|USRSPABILITY|PT_USRSPABILITY|specialAbility|specialID)\b")
ENUM = re.compile(r"enum\s+UNIT_SPECIAL_ABILITY\s*\{(?P<body>.*?)\};", re.S)
PACKET_ASSIGN = re.compile(r"\b(?:packet|spPacket)(?:->|\.)specialID\s*=\s*([^;]+)")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def git_head(root: Path) -> str:
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()


def category(path: str, line: str) -> str:
    p = path.lower()
    if "specialabilitydata.h" in p or "getarchetypedata(\"specialabilities\"" in line.lower():
        return "RAW_TABLE_BOUNDARY"
    if "commpacket.h" in p or "opagent.cpp" in p or "commtrack.cpp" in p:
        return "NETWORK_PACKET"
    if "dbasedata.h" in p or "dmissionenum.h" in p or "docuview" in p or "save" in p:
        return "MISSION_SAVE_ABI"
    if "/scripts/" in p or "mscript" in p:
        return "SCRIPT"
    if "menu_" in p or "cmenu_" in p:
        return "MENU_UI"
    if "launcher" in p or "gunboat" in p or "gunplat" in p or "turret" in p:
        return "RUNTIME_ABILITY"
    return "OTHER_RUNTIME"


def parse_enum(text: str) -> list[dict]:
    match = ENUM.search(text)
    if not match:
        return []
    rows = []
    value = -1
    for raw in match.group("body").split(","):
        item = re.sub(r"//.*", "", raw).strip()
        if not item:
            continue
        name = item.split("=", 1)[0].strip()
        if not name.startswith("USA_"):
            continue
        if "=" in item:
            value = int(item.split("=", 1)[1].strip(), 0)
        else:
            value += 1
        rows.append({"name": name, "value": value})
    return rows


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    scan_roots = [root / "Code" / "App" / "Src", root / "Code" / "App" / "DInclude"]
    findings = []
    files = []
    direct_raw_access = []
    packet_assignments = []
    for scan_root in scan_roots:
        for path in sorted((*scan_root.rglob("*.cpp"), *scan_root.rglob("*.h")), key=lambda p: p.as_posix().lower()):
            data = path.read_bytes()
            text = data.decode("utf-8", errors="replace")
            rel = path.relative_to(root).as_posix()
            file_hits = 0
            for number, line in enumerate(text.splitlines(), 1):
                assignment = PACKET_ASSIGN.search(line)
                if assignment:
                    packet_assignments.append({"path": rel, "line": number, "expression": assignment.group(1).strip()})
                symbols = sorted(set(TOKENS.findall(line)))
                if not symbols:
                    continue
                file_hits += 1
                item = {"path": rel, "line": number, "category": category(rel, line), "symbols": symbols}
                findings.append(item)
                compact = re.sub(r"\s+", "", line.lower())
                if ("specialabilities" in compact or "specialabilityinfo" in compact) and (
                    "getarchetypedata" in compact or re.search(r"\[[^\]]+\]", compact)
                ):
                    direct_raw_access.append(item)
            if file_hits:
                files.append({"path": rel, "sha256": sha256_bytes(data), "matching_lines": file_hits})

    enum_path = root / "Code" / "App" / "DInclude" / "DMissionEnum.h"
    enum_rows = parse_enum(enum_path.read_text(encoding="utf-8", errors="replace"))
    counts = Counter(row["category"] for row in findings)
    output = {
        "schema": SCHEMA,
        "tool_version": VERSION,
        "status": "COMPLETE",
        "policy": "source-boundary inventory only; no ABI, correspondence, or retail-behavior promotion",
        "repo_commit": git_head(root),
        "inputs": {"root": str(root), "enum_sha256": sha256_file(enum_path)},
        "enum": enum_rows,
        "counts": {"files": len(files), "matching_lines": len(findings), "by_category": dict(sorted(counts.items()))},
        "files": files,
        "findings": findings,
        "direct_raw_access_candidates": direct_raw_access,
        "packet_special_id_assignments": packet_assignments,
        "limitations": [
            "lexical inventory does not prove compiled reachability",
            "field names do not establish retail ABI compatibility",
            "indirect aliases and generated code can be missed",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    encoded = (json.dumps(output, indent=2, sort_keys=True) + "\n").encode("utf-8")
    args.output.write_bytes(encoded)
    print(json.dumps({"output": str(args.output), "sha256": sha256_bytes(encoded), **output["counts"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
