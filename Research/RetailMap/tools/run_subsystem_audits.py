#!/usr/bin/env python3
"""Build deterministic subsystem evidence queues from validated retail metadata.

This is a triage sidecar, not a correspondence matcher.  Lexical and structural
signals select bounded review queues; they never establish behavior or identity.
"""
from __future__ import annotations
import argparse, hashlib, json
from collections import defaultdict
from pathlib import Path

SCHEMA="cfw.subsystem-audit-queue.v1"
VERSION="1.2.0"

def digest(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest().upper()

def read_jsonl(path):
    with Path(path).open(encoding="utf-8-sig") as f:
        for line in f:
            if line.strip(): yield json.loads(line)

def extraction_modules(root):
    yield "analysis-input.exe",root
    for row in json.loads((root/"Reports/Modules.json").read_text()):
        yield row["module"],root/row["outputPath"]

def text(row, keys):
    values=[]
    for key in keys:
        value=row.get(key)
        if isinstance(value,list): values.extend(map(str,value))
        elif value is not None: values.append(str(value))
    return " ".join(values).lower()

def hits(haystack, terms): return sorted({term for term in terms if term in haystack})

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--extraction",type=Path,required=True)
    p.add_argument("--source-functions",type=Path,required=True)
    p.add_argument("--profiles",type=Path,required=True)
    p.add_argument("--anchors",type=Path)
    p.add_argument("--repo-commit",required=True)
    p.add_argument("--output-dir",type=Path,required=True)
    a=p.parse_args(); profiles=json.loads(a.profiles.read_text())["profiles"]
    anchor_rows=[]
    if a.anchors:
        anchor_data=json.loads(a.anchors.read_text())
        anchor_rows=anchor_data.get("controls",[])
    source=list(read_jsonl(a.source_functions)); retail={}; evidence=defaultdict(lambda:defaultdict(list))
    for module,root in extraction_modules(a.extraction):
        functions={row["functionId"]:row for row in read_jsonl(root/"Metadata/Functions.jsonl")}
        retail[module]=functions
        for row in read_jsonl(root/"Metadata/CallSites.jsonl"):
            evidence[module][row["callerFunctionId"]].append(text(row,["rawSymbolName","displayName","classification"]))
        for filename,owner,keys in [
            ("ResourceReferences.json","containingFunctionId",["apiCall","resourceType","resourceIdOrName"]),
            ("SwitchTables.json","dispatchFunctionId",["note"]),
        ]:
            for row in json.loads((root/"Metadata"/filename).read_text()):
                if row.get(owner): evidence[module][row[owner]].append(text(row,keys))
        for row in json.loads((root/"Metadata/TableCandidates.json").read_text()):
            for slot in row.get("slots",[]):
                if slot.get("targetFunctionId"):
                    evidence[module][slot["targetFunctionId"]].append("table "+row.get("classification","unknown"))
    a.output_dir.mkdir(parents=True,exist_ok=True)
    manifest=[]
    for profile in profiles:
        terms=[x.lower() for x in profile["terms"]]; paths=[x.lower() for x in profile["paths"]]
        source_rows=[]
        for row in source:
            hay=text(row,["path","qualified_name","signature","calls","strings"])
            matched=hits(hay,terms)+hits(hay,paths)
            if matched:
                source_rows.append({"source_id":row["source_id"],"path":row["path"],"qualified_name":row["qualified_name"],
                    "compile_target":row["compile_target"],"worktree_dirty":row["worktree_dirty"],"signals":sorted(set(matched)),
                    "score":len(set(matched))})
        source_rows.sort(key=lambda x:(-x["score"],x["source_id"]))
        retail_rows=[]
        for module in profile["modules"]:
            for fid,row in retail.get(module,{}).items():
                own=text(row,["name","namespace","callingConvention"])
                context=" ".join(evidence[module].get(fid,[]))
                direct=hits(own,terms); contextual=hits(context,terms)
                if direct or contextual:
                    retail_rows.append({"module":module,"function_id":fid,"entry":row["entryAddress"],"name":row["name"],
                        "direct_terms":direct,"context_terms":contextual,"body_sha256":row.get("bodySha256"),
                        "score":3*len(direct)+len(contextual)})
        retail_rows.sort(key=lambda x:(-x["score"],x["module"],x["entry"]))
        anchors=[]
        family_prefixes={
            "01_archetype_data":("object-",),
            "02_flagship_abilities":("flagship-",),
            "08_trim_ui":("ui-",),
        }.get(profile["id"],())
        retail_ids={(x["module"].lower(),x["entry"].lower().removeprefix("0x")) for x in retail_rows}
        retail_index_ids={(module.lower(),row["entryAddress"].lower().removeprefix("0x"))
            for module,functions in retail.items() for row in functions.values()}
        source_ids={x["source_id"] for x in source_rows}
        for row in anchor_rows:
            if not row.get("family","").startswith(family_prefixes): continue
            module="analysis-input.exe" if row["module"]=="Conquest_retail.exe" else row["module"]
            entry=row["va"].lower().removeprefix("0x").zfill(8)
            retail_present=(module.lower(),entry) in retail_ids
            anchors.append({"family":row["family"],"module":module,"entry":row["va"],
                "source_id":row["source_id"],"retail_queue_present":retail_present,
                "retail_index_present":(module.lower(),entry) in retail_index_ids,
                "source_queue_present":row["source_id"] in source_ids,
                "note":"coverage control only; not used to generate or score candidates"})
        output={"schema":SCHEMA,"tool_version":VERSION,"status":"COMPLETE","profile":profile,
            "policy":"review queue only; lexical/structural evidence is not correspondence or behavioral parity",
            "repo_commit":a.repo_commit,"inputs":{"extraction_manifest_sha256":digest(a.extraction/"EvidencePackage/manifest.json"),
            "source_functions_sha256":digest(a.source_functions),"profiles_sha256":digest(a.profiles),
            "anchors_sha256":digest(a.anchors) if a.anchors else None},
            "counts":{"retail_candidates":len(retail_rows),"source_candidates":len(source_rows),
            "dirty_source_candidates":sum(x["worktree_dirty"] for x in source_rows)},
            "retail_review_queue":retail_rows[:250],"source_review_queue":source_rows[:250],"coverage_controls":anchors,
            "limitations":["term selection can miss unnamed/reorganized functions","candidate co-occurrence does not establish identity",
            "current source index is lexical and build membership is stronger than reachability"]}
        path=a.output_dir/(profile["id"]+".json"); path.write_text(json.dumps(output,indent=2,sort_keys=True)+"\n",encoding="utf-8",newline="\n")
        manifest.append({"profile":profile["id"],"path":path.name,"sha256":digest(path),**output["counts"]})
    summary={"schema":"cfw.subsystem-audit-manifest.v1","tool_version":VERSION,"status":"COMPLETE",
        "repo_commit":a.repo_commit,"profiles":manifest}
    path=a.output_dir/"manifest.json"; path.write_text(json.dumps(summary,indent=2,sort_keys=True)+"\n",encoding="utf-8",newline="\n")
    print(json.dumps({"output":str(path),"sha256":digest(path),"profiles":len(manifest)},sort_keys=True))
if __name__=="__main__": main()
