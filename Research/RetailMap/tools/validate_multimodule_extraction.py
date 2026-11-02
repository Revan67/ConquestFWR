#!/usr/bin/env python3
"""Validate a private multi-module retail extraction without importing its payload.

The validator is intentionally metadata-only.  It verifies the extractor evidence
manifest, compares function-entry sets with governed Ghidra exports, classifies
decompilation failures, checks cross-module export correlations, and emits a
bounded subsystem-priority summary.  It never reads pseudocode or assembly bodies.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
from collections import Counter, defaultdict
from pathlib import Path


SCHEMA = "cfw.multimodule-extraction-validation.v1"
TOOL_VERSION = "1.2.0"
CANONICAL = {
    "analysis-input.exe": "ED8741C0CB727A43B7DE7BE0E73566B04FBC1CBD58B54A62D538E3F39DCB3F52",
    "Mission.dll": "06D40AC043B2A2F72E10C4435EAD28B146CAE6409CB58EBE5BB5F952CA7562A8",
    "Trim.dll": "AC13625FEF6DA8D553196C894351E93F842BD8FB5344B97FEBA1FD6835E830F0",
    "DACOM.dll": "D95B9F31B9191F3D78039E7A0F34BE081DE55F14CFCB39A61055064594539E6D",
    "Globals.dll": "6E960FC66F8F047FD280022D2D6CBEA0FD672C94D85844D87E39EC0735CACBD2",
    "ZBatcher.dll": "0FDDABF35152E44B3471BE63592DA68AFCFAF8FC6E8AF42EDE29696C450F4B2A",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def jsonl(path: Path):
    with path.open("r", encoding="utf-8-sig") as stream:
        for number, line in enumerate(stream, 1):
            if line.strip():
                try:
                    yield json.loads(line)
                except json.JSONDecodeError as error:
                    raise ValueError(f"invalid JSON at {path}:{number}") from error


def extraction_modules(root: Path) -> dict[str, dict]:
    result = {}
    main_program = load_json(root / "Metadata" / "Program.json")
    result["analysis-input.exe"] = {
        "root": root,
        "hash": main_program["executableSha256"].upper(),
    }
    for row in load_json(root / "Reports" / "Modules.json"):
        result[row["module"]] = {
            "root": root / Path(row["outputPath"]),
            "hash": row["sha256"].upper(),
            "reported": row,
        }
    return result


def new_entries(module: dict) -> dict[int, dict]:
    rows = {}
    for row in jsonl(module["root"] / "Metadata" / "Functions.jsonl"):
        rows[int(row["entryAddress"], 16)] = row
    return rows


def governed_entries(path: Path) -> tuple[dict | None, dict[int, dict]]:
    header = None
    rows = {}
    for row in jsonl(path):
        if row.get("record") == "header":
            header = row
        elif row.get("record") == "function":
            rows[int(row["entry"], 16)] = row
    return header, rows


def manifest_audit(root: Path) -> dict:
    path = root / "EvidencePackage" / "manifest.json"
    manifest = load_json(path)
    missing, size_mismatch, hash_mismatch = [], [], []
    total_bytes = 0
    for row in manifest["artifacts"]:
        artifact = root / Path(row["path"])
        if not artifact.is_file():
            missing.append(row["path"])
            continue
        actual_size = artifact.stat().st_size
        total_bytes += actual_size
        actual_hash = sha256(artifact)
        if actual_size != row["size"]:
            size_mismatch.append({
                "path": row["path"],
                "expected": row["size"],
                "actual": actual_size,
                "expected_sha256": row["sha256"].upper(),
                "actual_sha256": actual_hash,
            })
        if actual_hash != row["sha256"].upper():
            hash_mismatch.append({"path": row["path"], "expected": row["sha256"], "actual": actual_hash})
    return {
        "manifest_path": str(path),
        "manifest_sha256": sha256(path),
        "schema_version": manifest.get("schemaVersion"),
        "producer": manifest.get("producer"),
        "authority_accepted": manifest.get("analysis", {}).get("authorityAccepted"),
        "artifact_count": len(manifest["artifacts"]),
        "verified_bytes": total_bytes,
        "missing": missing,
        "size_mismatch": size_mismatch,
        "hash_mismatch": hash_mismatch,
        "complete": not (missing or size_mismatch or hash_mismatch),
    }


def compare_entries(module_name: str, module: dict, governed_path: Path | None) -> dict:
    current = new_entries(module)
    result = {
        "module": module_name,
        "image_sha256": module["hash"],
        "canonical_hash_match": module["hash"] == CANONICAL[module_name],
        "extracted_entries": len(current),
        "extent_comparison_supported": bool(current and all("bodyRanges" in row and "bodyByteCount" in row for row in current.values())),
    }
    if governed_path is None:
        result["governed_comparator"] = None
        return result
    header, governed = governed_entries(governed_path)
    left, right = set(current), set(governed)
    result.update({
        "governed_comparator": str(governed_path),
        "governed_sha256": sha256(governed_path),
        "governed_image_sha256": (header or {}).get("image_sha256", "").upper(),
        "governed_entries": len(right),
        "shared_entries": len(left & right),
        "extraction_only_entries": len(left - right),
        "governed_only_entries": len(right - left),
        "extraction_only_sample": [f"0x{x:08X}" for x in sorted(left - right)[:30]],
        "governed_only_sample": [f"0x{x:08X}" for x in sorted(right - left)[:30]],
    })
    fields = {
        "body_ranges": ("bodyRanges", "body_ranges"),
        "body_size": ("bodyByteCount", "body_size"),
        "body_sha256": ("bodySha256", "body_sha256"),
        "instruction_count": ("instructionCount", "instruction_count"),
        "mnemonic_sha256": ("mnemonicSha256", "mnemonic_sha256"),
    }
    comparisons = {}
    for label, (new_key, old_key) in fields.items():
        exact = 0
        mismatches = []
        supported = 0
        for entry in sorted(left & right):
            new_value, old_value = current[entry].get(new_key), governed[entry].get(old_key)
            if new_value is None or old_value is None:
                continue
            supported += 1
            if label == "body_ranges":
                new_value = [(item["start"].lower(), item["end"].lower()) for item in new_value]
                old_value = [(item["start"].lower(), item["end"].lower()) for item in old_value]
            elif label.endswith("sha256"):
                new_value, old_value = str(new_value).upper(), str(old_value).upper()
            if new_value == old_value:
                exact += 1
            elif len(mismatches) < 20:
                mismatches.append({"entry": f"0x{entry:08X}", "extraction": new_value, "governed": old_value})
        comparisons[label] = {"supported": supported, "exact": exact,
                              "mismatch_count": supported - exact, "mismatch_sample": mismatches}
    result["body_metadata_comparison"] = comparisons
    return result


def structured_metadata_coverage(modules: dict[str, dict]) -> dict:
    fields = ["rva", "bodyRanges", "bodyByteCount", "bodySha256", "instructionCount",
              "basicBlockCount", "normalizedInstructionSha256", "mnemonicSha256",
              "controlFlowSha256", "disassemblySha256", "symbolSource"]
    result = {}
    for name, module in modules.items():
        rows = list(new_entries(module).values())
        result[name] = {
            "functions": len(rows),
            "field_counts": {field: sum(row.get(field) is not None for row in rows) for field in fields},
            "call_sites": sum(1 for _ in jsonl(module["root"] / "Metadata" / "CallSites.jsonl")),
            "function_references": sum(1 for _ in jsonl(module["root"] / "Metadata" / "FunctionReferences.jsonl")),
        }
    return result


def semantic_support_coverage(modules: dict[str, dict]) -> dict:
    result = {}
    for name, module in modules.items():
        metadata = module["root"] / "Metadata"
        tables = load_json(metadata / "TableCandidates.json")
        switches = load_json(metadata / "SwitchTables.json")
        resources = load_json(metadata / "ResourceReferences.json")
        lifecycle = load_json(metadata / "RttiLifecycle.json")
        globals_ = list(jsonl(metadata / "GlobalAccessSummaries.jsonl"))
        cross_path = metadata / "CrossModuleCallSites.json"
        cross = load_json(cross_path) if cross_path.is_file() else []
        table_slots = [slot for table in tables for slot in table.get("slots", [])]
        writes = [write for table in tables for write in table.get("constructorWrites", [])]
        result[name] = {
            "table_candidates": len(tables),
            "table_classifications": dict(sorted(Counter(row.get("classification", "UNKNOWN") for row in tables).items())),
            "table_slots": len(table_slots),
            "table_slots_with_function_id": sum(bool(row.get("targetFunctionId")) for row in table_slots),
            "constructor_writes": len(writes),
            "constructor_writes_with_function_id": sum(bool(row.get("containingFunctionId")) for row in writes),
            "switch_sites": len(switches),
            "switches_with_table_address": sum(row.get("tableAddress") is not None for row in switches),
            "switches_with_case_values": sum(row.get("caseValues") is not None for row in switches),
            "switches_with_default_target": sum(row.get("defaultTarget") is not None for row in switches),
            "resource_call_sites": len(resources),
            "resources_with_type": sum(row.get("resourceType") is not None for row in resources),
            "resources_with_id_or_name": sum(row.get("resourceIdOrName") is not None for row in resources),
            "rtti_lifecycle_records": len(lifecycle),
            "global_access_summaries": len(globals_),
            "globals_with_structure_name": sum(row.get("structureName") is not None for row in globals_),
            "globals_with_array_or_table_relationship": sum(row.get("arrayOrTableRelationship") is not None for row in globals_),
            "cross_module_call_sites": len(cross),
            "cross_module_resolved_exports": sum(row.get("resolvedExportRva") is not None for row in cross),
            "cross_module_decorated_looking_symbols": sum(
                str(row.get("decoratedSymbol") or "").startswith(("?", "_")) for row in cross
            ),
        }
    return result


def provenance_coverage(root: Path) -> dict:
    analysis = root / "Analysis"
    environment = load_json(analysis / "Environment.json")
    extractor = load_json(analysis / "ExtractorProvenance.json")
    determinism = load_json(analysis / "Determinism.json")
    return {
        "environment": environment,
        "extractor_provenance_sha256": sha256(analysis / "ExtractorProvenance.json"),
        "extractor_component_count": len(extractor.get("components", [])),
        "ghidra_installation_file_count": len(extractor.get("ghidraInstallation", {}).get("files", [])),
        "ghidra_project_aggregate_sha256": extractor.get("ghidraProjectAggregateSha256"),
        "determinism": determinism,
    }


def failure_audit(modules: dict[str, dict]) -> dict:
    rows = []
    counts = Counter()
    for name, module in modules.items():
        path = module["root"] / "Reports" / "Failures.json"
        for row in load_json(path):
            error = row.get("error", "").strip()
            if row.get("thunk") or error == "Thunk function":
                category = "THUNK"
            elif "beyond end of address space" in error:
                category = "ADDRESS_SPACE_RANGE"
            elif "Overlapping input varnodes" in error:
                category = "OVERLAPPING_VARNODES"
            else:
                category = "OTHER_DECOMPILER_FAILURE"
            counts[(name, category)] += 1
            rows.append({
                "module": name,
                "entry": "0x" + row["entryAddress"].upper(),
                "name": row.get("name"),
                "category": category,
                "error": error,
            })
    return {
        "total": len(rows),
        "by_module_category": [
            {"module": module, "category": category, "count": count}
            for (module, category), count in sorted(counts.items())
        ],
        "records": rows,
    }


class PeNames:
    """Minimal deterministic PE32 import/export-name reader."""

    def __init__(self, path: Path):
        self.data = path.read_bytes()
        pe = struct.unpack_from("<I", self.data, 0x3C)[0]
        if self.data[pe:pe + 4] != b"PE\0\0":
            raise ValueError(f"not a PE image: {path}")
        coff = pe + 4
        section_count = struct.unpack_from("<H", self.data, coff + 2)[0]
        optional_size = struct.unpack_from("<H", self.data, coff + 16)[0]
        optional = coff + 20
        if struct.unpack_from("<H", self.data, optional)[0] != 0x10B:
            raise ValueError(f"not PE32: {path}")
        self.directories = [struct.unpack_from("<II", self.data, optional + 96 + index * 8)
                            for index in range(16)]
        section = optional + optional_size
        self.sections = []
        for index in range(section_count):
            row = section + index * 40
            virtual_size, virtual_address, raw_size, raw_pointer = struct.unpack_from("<IIII", self.data, row + 8)
            self.sections.append((virtual_address, max(virtual_size, raw_size), raw_pointer))

    def offset(self, rva: int) -> int:
        for virtual_address, size, raw_pointer in self.sections:
            if virtual_address <= rva < virtual_address + size:
                return raw_pointer + rva - virtual_address
        return rva

    def cstring(self, rva: int) -> str:
        start = self.offset(rva)
        end = self.data.index(b"\0", start)
        return self.data[start:end].decode("ascii", errors="replace")

    def exports(self) -> set[str]:
        return set(self.export_map())

    def export_map(self) -> dict[str, int]:
        rva, _ = self.directories[0]
        if not rva:
            return {}
        directory = self.offset(rva)
        ordinal_base = struct.unpack_from("<I", self.data, directory + 16)[0]
        number_of_names = struct.unpack_from("<I", self.data, directory + 24)[0]
        functions_rva = struct.unpack_from("<I", self.data, directory + 28)[0]
        names_rva = struct.unpack_from("<I", self.data, directory + 32)[0]
        ordinals_rva = struct.unpack_from("<I", self.data, directory + 36)[0]
        functions = self.offset(functions_rva)
        names = self.offset(names_rva)
        ordinals = self.offset(ordinals_rva)
        result = {}
        for index in range(number_of_names):
            name = self.cstring(struct.unpack_from("<I", self.data, names + index * 4)[0])
            ordinal = struct.unpack_from("<H", self.data, ordinals + index * 2)[0]
            result[name] = struct.unpack_from("<I", self.data, functions + ordinal * 4)[0]
        return result

    def imports(self) -> set[tuple[str, str]]:
        rva, _ = self.directories[1]
        if not rva:
            return set()
        result = set()
        descriptor = self.offset(rva)
        while True:
            original_thunk, _, _, name_rva, first_thunk = struct.unpack_from("<IIIII", self.data, descriptor)
            if not any((original_thunk, name_rva, first_thunk)):
                break
            dll = self.cstring(name_rva).lower()
            thunk = self.offset(original_thunk or first_thunk)
            while True:
                value = struct.unpack_from("<I", self.data, thunk)[0]
                if not value:
                    break
                if value & 0x80000000:
                    result.add((dll, f"<ordinal:{value & 0xFFFF}>"))
                else:
                    result.add((dll, self.cstring(value + 2)))
                thunk += 4
            descriptor += 20
        return result


def pe_exports(path: Path) -> set[str]:
    return PeNames(path).exports()


def pe_imports(path: Path) -> set[tuple[str, str]]:
    return PeNames(path).imports()


def cross_module_audit(root: Path, modules: dict[str, dict]) -> dict:
    graph = load_json(root / "Metadata" / "CrossModuleCallGraph.json")
    library_dir = root / "Input" / "Libraries"
    binaries = {"main": root / "Input" / "analysis-input.exe"}
    binaries.update({name: library_dir / name for name in CANONICAL if name != "analysis-input.exe"})
    pe_export_rvas = {name.lower(): set(PeNames(path).export_map().values())
                      for name, path in binaries.items() if name != "main" and path.is_file()}
    imports = {name: pe_imports(path) for name, path in binaries.items() if path.is_file()}
    metadata_exports = {}
    image_bases = {}
    for name, module in modules.items():
        if name == "analysis-input.exe":
            continue
        program = load_json(module["root"] / "Metadata" / "Program.json")
        image_bases[name.lower()] = int(program["imageBase"], 16)
        by_name = defaultdict(set)
        for item in load_json(module["root"] / "Metadata" / "Exports.json"):
            by_name[str(item["name"])].add(int(item["address"], 16))
        metadata_exports[name.lower()] = by_name
    rows = graph["edges"]
    resolved = [row for row in rows if row.get("resolvedToExtractedExport")]
    unresolved = [row for row in rows if not row.get("resolvedToExtractedExport")]
    invalid = []
    for row in resolved:
        target = str(row.get("targetModule") or "").lower()
        symbol = str(row.get("symbol") or "")
        addresses = metadata_exports.get(target, {}).get(symbol, set())
        base = image_bases.get(target, 0)
        if not addresses or not any(address - base in pe_export_rvas.get(target, set()) for address in addresses):
            invalid.append(row)
    graph_pairs = Counter((str(row.get("sourceModule")),
                           str(row.get("targetLibrary") or row.get("targetModule") or "").split("::", 1)[0].lower())
                          for row in rows)
    pe_pairs = Counter((source, library) for source, values in imports.items() for library, _ in values)
    pair_mismatches = []
    for pair in sorted(set(graph_pairs) | set(pe_pairs)):
        if graph_pairs[pair] != pe_pairs[pair]:
            pair_mismatches.append({"source": pair[0], "library": pair[1],
                                    "graph_count": graph_pairs[pair], "pe_count": pe_pairs[pair]})
    ordered = sorted(resolved, key=lambda r: (str(r.get("sourceModule")), str(r.get("targetModule")), str(r.get("symbol"))))
    sample = ordered[:: max(1, len(ordered) // 25)][:25]
    target_counts = Counter(str(row.get("targetModule") or row.get("targetLibrary")) for row in rows)
    source_counts = Counter(str(row.get("sourceModule")) for row in rows)
    return {
        "total_relationships": len(rows),
        "resolved_relationships": len(resolved),
        "unresolved_relationships": len(unresolved),
        "resolved_export_address_recheck_failures": invalid,
        "pe_import_pair_count_mismatches": pair_mismatches,
        "pe_import_pair_counts": [{"source": source, "library": library, "count": count}
                                  for (source, library), count in sorted(pe_pairs.items())],
        "bounded_resolved_sample": sample,
        "target_counts": dict(sorted(target_counts.items())),
        "source_counts": dict(sorted(source_counts.items())),
    }


def subsystem_priorities(cross: dict, failures: dict) -> list[dict]:
    failure_counts = Counter(row["module"] for row in failures["records"])
    targets = cross["target_counts"]
    return [
        {
            "priority": 1,
            "lane": "Mission.dll <-> Conquest.exe ABI and gameplay boundary",
            "reason": "largest fixed binary consumer boundary and existing FSHIP/SpecialAbilities/save questions",
            "cross_module_relationships": sum(v for k, v in targets.items() if "MISSION" in k.upper()),
            "decompiler_failures": failure_counts["Mission.dll"],
        },
        {
            "priority": 2,
            "lane": "Trim.dll <-> Conquest.exe UI boundary",
            "reason": "largest UI module and existing toolbar/Menu_tb/command-limit questions",
            "cross_module_relationships": sum(v for k, v in targets.items() if "TRIM" in k.upper()),
            "decompiler_failures": failure_counts["Trim.dll"],
        },
        {
            "priority": 3,
            "lane": "ZBatcher.dll/render boundary",
            "reason": "small bounded module directly relevant to renderer state ownership and white-material defects",
            "cross_module_relationships": sum(v for k, v in targets.items() if "ZBATCHER" in k.upper()),
            "decompiler_failures": failure_counts["ZBatcher.dll"],
        },
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extraction", required=True, type=Path)
    parser.add_argument("--exe-metadata", required=True, type=Path)
    parser.add_argument("--mission-metadata", required=True, type=Path)
    parser.add_argument("--trim-metadata", required=True, type=Path)
    parser.add_argument("--repo-commit", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    modules = extraction_modules(args.extraction)
    manifest = manifest_audit(args.extraction)
    comparisons = []
    comparators = {
        "analysis-input.exe": args.exe_metadata,
        "Mission.dll": args.mission_metadata,
        "Trim.dll": args.trim_metadata,
    }
    for name, module in modules.items():
        comparisons.append(compare_entries(name, module, comparators.get(name)))
    failures = failure_audit(modules)
    cross = cross_module_audit(args.extraction, modules)
    result = {
        "schema": SCHEMA,
        "tool_version": TOOL_VERSION,
        "status": "COMPLETE" if manifest["complete"] else "FAILED_MANIFEST_VERIFICATION",
        "policy": "metadata validation only; no pseudocode/assembly payload read or correspondence promoted",
        "repo_commit": args.repo_commit,
        "extraction_root": str(args.extraction),
        "inputs": {
            "job": {"path": str(args.extraction / "job.json"), "sha256": sha256(args.extraction / "job.json")},
            "comparators": {str(path): sha256(path) for path in comparators.values()},
        },
        "manifest": manifest,
        "function_entry_comparisons": comparisons,
        "structured_metadata_coverage": structured_metadata_coverage(modules),
        "semantic_support_coverage": semantic_support_coverage(modules),
        "provenance_coverage": provenance_coverage(args.extraction),
        "failures": failures,
        "cross_module": cross,
        "review_priorities": subsystem_priorities(cross, failures),
        "adjudication": {
            "package_status": "STAGED_SECONDARY_RETAIL_BINARY_EVIDENCE",
            "semantic_authority": False,
            "safe_uses": ["function-entry discovery", "callgraph navigation", "bounded export-boundary review"],
            "unsafe_uses_without_review": ["semantic correspondence promotion", "source reconstruction", "bulk pseudocode publication"],
        },
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({
        "status": result["status"],
        "output": str(args.output),
        "output_sha256": sha256(args.output),
        "manifest_artifacts": manifest["artifact_count"],
        "failures": failures["total"],
        "cross_module_relationships": cross["total_relationships"],
        "cross_module_resolved": cross["resolved_relationships"],
    }, sort_keys=True))
    return 0 if manifest["complete"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
