#!/usr/bin/env python3
"""Historical 2014 City Open Law structural index. No legal prose is emitted."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / "data/historical-provisions"
LOCK = ROOT / "data/openlaw-source-lock.json"
COMMIT = "5ee8e116836a4b302b4159d8f8fe1d84afae81ab"
SOURCE = "https://github.com/SFMOCI/openlaw"
DISCLAIMER = (
    "This is not an official copy of the Municipal Codes of San Francisco and should not be relied "
    "upon for legal or other official purposes. Please refer to the Official Codes hosted by American "
    "Legal Publishing for the verified and official codes."
)
CODIFIER = "https://codelibrary.amlegal.com/codes/san_francisco/latest/overview"
FILES = dict(
    Administrative="sf_admin", Business="sf_business", Campaign="sf_campaign", Charter_sf="sf_charter",
    Elections="sf_elections", Environment="sf_environment", Fire="sf_fire", Health="sf_health",
    OrdTable="sf_ordtable", Park="sf_park", Planning="sf_planning", Police="sf_police", Port="sf_port",
    PublicWorks="sf_publicworks", SFBuilding="sf_bic", Subdivision="sf_subdivision",
    Transportation="sf_transportation", ZoningMaps="sf_zoningmaps",
)
BIC = {
    "BUILDING CODE": "sf_building", "ELECTRICAL CODE": "sf_electrical",
    "GREEN BUILDING CODE": "sf_greenbuilding", "HOUSING CODE": "sf_housing",
    "MECHANICAL CODE": "sf_mechanical", "PLUMBING CODE": "sf_plumbing",
}
AUX = {"sf_ordtable", "sf_zoningmaps"}
# Digits with internal dots/hyphens, optional prefix and a literal parenthesized
# suffix (some e.g. Police 35(a) are printed at top level). No trailing punctuation.
ID = r"(?:[A-Za-z]{1,3})?[0-9][A-Za-z0-9]*(?:[.\-][A-Za-z0-9]+)*(?:\([A-Za-z0-9]+\))*"
PREFIX = re.compile(r"^\s*(?:\[\s*)?(SEC\.|Sec\.|SECTION\s+|§\s*)\s*(" + ID +
                    r")(?:\s*\.?\*{1,2})?(?:\.\s+(?:[-–—]\s+)?|\s+[–—:-]\s*|\s{2,}|\.$|$)")
TOC_ID = r"(?:[A-Z]{1,3})?[0-9][0-9A-Z]*(?:[.\-](?:[A-Z]{0,3}[0-9][0-9A-Z]*|[A-Z]))*(?:\([A-Za-z0-9]+\))*"
TOC = re.compile(r"Sec\.\s+(" + TOC_ID + r")\.(?=\s|[A-Z])")
APPENDIX = re.compile(r"^APPENDIX\s+([A-Z][0-9]*)[.:]?$")
NUMBER_HEADING = re.compile(r"^(" + ID + r")(?:\.\s+|\s{2,})(?=[A-Z\[\"(])")
SCOPE = re.compile(r"^(CHAPTER|ARTICLE|DIVISION|PART)\s+([A-Z0-9]+(?:[.-][A-Z0-9]+)*)(?:[.:]\s*|\s+|$)")
ADDITION_INSTRUCTION = re.compile(r"^(?:Add|Revise|Modify|Delete|Replace|Renumber|Amend|Insert|Supplement)\b", re.I)
REF = re.compile(r"(?i)(?<![A-Za-z0-9])(?:sections?\s+|secs?\.\s+|§{1,2}\s*)(" + ID + r")")
# Right-hand code qualifiers only, to avoid linking a California code reference
# to a seemingly similar City code ID by accident.
RIGHT = re.compile(r"^\s*(?:\([^)]*\)\s*)*(?:of|in|under)\s+(?:(?:the)\s+)?", re.I)
ALIASES = {
    "administrative code":"sf_admin", "business and tax regulations code":"sf_business",
    "campaign and governmental conduct code":"sf_campaign", "charter":"sf_charter",
    "municipal elections code":"sf_elections", "environment code":"sf_environment",
    "fire code":"sf_fire", "health code":"sf_health", "park code":"sf_park",
    "planning code":"sf_planning", "police code":"sf_police", "port code":"sf_port",
    "public works code":"sf_publicworks", "subdivision code":"sf_subdivision",
    "transportation code":"sf_transportation", "building code":"sf_building",
    "electrical code":"sf_electrical", "green building code":"sf_greenbuilding",
    "housing code":"sf_housing", "mechanical code":"sf_mechanical", "plumbing code":"sf_plumbing",
    "labor and employment code":"sf_laboremployment", "existing building code":"sf_existingbuilding",
}
OTHER = re.compile(
    r"^(?:california\b|state\b|federal\b|united states\b|u\.?s\.?\s+(?:code|c\.f\.r\.)|city of [a-z]+\b|"
    r"vehicle code\b|government code\b|penal code\b|civil code\b|elections code\b|"
    r"health and safety code\b|public resources code\b|revenue and taxation code\b|"
    r"code of civil procedure\b|public utilities code\b|business and professions code\b|"
    r"labor code\b|code of federal regulations\b|water code\b|welfare and institutions code\b)"
)
WATCH = ("PUBLISHER'S NOTE", "EDITOR'S NOTE", "NEW ORDINANCES", "NEW LEGISLATION")
OUTCOMES = {"resolved", "not_found_in_parsed_snapshot", "ambiguous_in_snapshot", "ambiguous_unqualified",
            "source_scope_not_indexed", "external_jurisdiction", "unclassified_qualifier"}

def canonical(s: str) -> str:
    return s.upper().replace("–","-").replace("—","-")

def dump_line(row: dict) -> str:
    return json.dumps(row,sort_keys=True,ensure_ascii=True,separators=(",",":"))

def source_url(file: str, line: int|None=None) -> str:
    return f"{SOURCE}/blob/{COMMIT}/{file}" + (f"#L{line}" if line else "")

def sha(raw:bytes)->str:
    return hashlib.sha256(raw).hexdigest()

def markup_heading(text: str, group: str, appendix: str|None) -> tuple[str,str]|None:
    # City TXT tables of contents use mixed-case "Sec." and often concatenate
    # dozens of entries on one line; operative-form heading detection is
    # intentionally case-sensitive and excludes those TOC lines.
    m=PREFIX.match(text)
    if m:
        rest=text[m.end():].strip()
        if rest and not rest[0].isupper() and not rest.startswith(("[","\"","'","(")):
            return None
        if m[1]=="Sec." and rest!=rest.upper():
            return None
        return canonical(m[2]),"numbered-heading"
    if group == "sf_charter" and appendix:
        m=NUMBER_HEADING.match(text)
        if m and m[1][0].isalpha():
            return canonical(m[1]),"charter-appendix-heading"
    if group in set(BIC.values())|{"sf_fire"}:
        m=NUMBER_HEADING.match(text)
        if m:
            ident=canonical(m[1])
            # Minor list items (2., 2.1.) are not local amendment locators.
            if not re.match(r"^(?:[A-Z]{1,2})?[0-9]{2,}",ident) and not (
                ident.count(".")>=2 and group in {"sf_fire","sf_greenbuilding"}
            ):
                return None
            kind="amendment-instruction" if ADDITION_INSTRUCTION.match(text[m.end():]) else "local-code-heading-candidate"
            return ident,kind
    return None

def start_stop(lines: list[str], stem: str) -> tuple[int,int]:
    left=0
    if stem=="Fire":
        left=next(i for i,x in enumerate(lines) if x.strip()=="CHAPTER 1")
    if stem=="SFBuilding":
        left=next(i for i,x in enumerate(lines) if x.strip()=="BUILDING CODE")
    right=len(lines)
    for i,x in enumerate(lines):
        if i<left+50: continue
        t=x.strip().upper()
        if (stem=="Planning" and t=="PLANNING CODE - INTERPRETATIONS") or (
            t in {"REFERENCES TO ORDINANCES","NEW ORDINANCES","NEW LEGISLATION"}
            and any(re.match(r"(?i)\s*publisher.s note",y) for y in lines[i+1:i+7])
        ):
            right=i;break
    return left,right

def preceding_code(raw_before: str, origin: str) -> tuple[str|None,str]:
    # "San Francisco Housing Code Section 503" and "California Health and
    # Safety Code Section 17958". Require the source-name suffix to abut the
    # section; do not use guesses from arbitrary earlier context.
    pre=raw_before[-160:].lower().strip()
    for phrase,g in sorted(ALIASES.items(),key=lambda t:-len(t[0])):
        m=re.search(r"(?<![a-z])"+re.escape(phrase)+r"[, :]?$",pre)
        if m:
            prefix=pre[:m.start()].strip()
            if re.search(r"(?:california|federal|international|state|model)(?: [a-z]+){0,2}$",prefix):
                return None,"external"
            qualified=bool(re.search(r"(?:san francisco|city and county of san francisco)$",prefix))
            if not qualified and origin in set(BIC.values())|{"sf_fire"} and g in set(BIC.values())|{"sf_fire"}:
                return None,"unknown_qualifier"
            return g,"municipal_explicit"
    if re.search(r"\b(?:california (?:[a-z]+ ){0,6}(?:code|act)|health and safety code|"
                 r"pub(?:lic)?\.? resources code|vehicle code|civil code|penal code|government code|"
                 r"revenue and taxation code|code of federal regulations|united states code)[, :]?$",pre):
        return None,"external"
    return None,"unqualified"

def classify_target(raw_after: str, origin: str, raw_before: str="") -> tuple[str|None,str]:
    tail=raw_after.lstrip().lower()
    if tail.startswith((" of this code","of this code","of this chapter","of this article","of this division","of this charter",
                        "in this code","in this chapter","in this article","in this division","in this charter")):
        return origin,"same_explicit"
    m=RIGHT.match(tail)
    if not m:
        return preceding_code(raw_before,origin)
    qualifier=tail[m.end():]
    if OTHER.match(qualifier):
        return None,"external"
    city=re.sub(r"^(?:san francisco|city and county of san francisco)\s+","",qualifier)
    for alias,dest in sorted(ALIASES.items(),key=lambda t:-len(t[0])):
        if re.match(re.escape(alias)+r"(?![a-z])",city):
            if city==qualifier and origin in set(BIC.values())|{"sf_fire"} and dest in set(BIC.values())|{"sf_fire"}:
                return None,"unknown_qualifier"
            return dest,"municipal_explicit"
    if re.match(r"(?:[a-z]+\s+){0,6}(?:code|act|statutes|constitution)\b",qualifier):
        return None,"unknown_qualifier"
    return preceding_code(raw_before,origin)

def id_base(s:str)->str:
    return s.split("(",1)[0]

def body_resolve(target:str, group:str|None, role:str, index:dict) -> tuple[str,list[str]]:
    if role=="external": return "external_jurisdiction",[]
    if role=="unknown_qualifier": return "unclassified_qualifier",[]
    if role=="unqualified": return "ambiguous_unqualified",[]
    if group not in index: return "source_scope_not_indexed",[]
    matches=index[group].get(target,[]) or index[group].get(id_base(target),[])
    if not matches:return "not_found_in_parsed_snapshot",[]
    return ("resolved" if len(matches)==1 else "ambiguous_in_snapshot"),matches

def source_digests() -> dict[str,str]:
    lock=json.loads(LOCK.read_text())
    expected=lock["sha256"]
    if lock["commit"]!=COMMIT or set(expected)!={stem+".txt" for stem in FILES}:
        raise ValueError("source lock does not match pinned denominator")
    if not all(re.fullmatch(r"[a-f0-9]{64}",x) for x in expected.values()):
        raise ValueError("invalid source digest")
    return expected

def build(input_dir:Path)->tuple[dict,list[dict],list[dict]]:
    actual={f.stem for f in input_dir.glob("*.txt")}
    if actual!=set(FILES):
        raise ValueError(f"Open Law .txt file set mismatch; absent={sorted(set(FILES)-actual)} extra={sorted(actual-set(FILES))}")
    expected=source_digests()
    sources=[]; provisions=[]; candidates=[]
    toc_sources:dict[str,dict[str,int]]={file:{} for file in (f"{x}.txt" for x in FILES)}
    for stem,group_base in sorted(FILES.items()):
        filename=f"{stem}.txt";raw=(input_dir/filename).read_bytes()
        if sha(raw)!=expected[filename]:raise ValueError(f"source bytes do not match locked commit: {filename}")
        try:text=raw.decode("utf-8-sig");encoding="utf-8-sig"
        except UnicodeDecodeError:text=raw.decode("cp1252");encoding="cp1252"
        lines=text.splitlines()
        left,right=start_stop(lines,stem)
        src={"file":filename,"sha256":sha(raw),"bytes":len(raw),"encoding":encoding,"lines":len(lines),
             "url":source_url(filename),"scanStartLine":left+1,"scanEndLine":right,"excludedTrailingLines":len(lines)-right,
             "group":group_base,"status":"scanned_historical_headings" if group_base not in AUX else "auxiliary_inventory_only"}
        sources.append(src)
        if group_base in AUX: continue
        group=group_base; appendix=None; scope={}; part=None; origin=None
        for row,text in enumerate(lines[left:right],left+1):
            cleaned=text.strip()
            if stem=="SFBuilding" and cleaned in BIC:
                group=BIC[cleaned];scope={};origin=None;appendix=None;part=None
                continue
            if group=="sf_bic":continue
            if (app:=APPENDIX.fullmatch(cleaned)):
                appendix=app[1];scope={};origin=None
                continue
            if (sc:=SCOPE.match(cleaned)) and cleaned==cleaned.upper() and len(cleaned)<160:
                kind,k=sc.groups()
                if kind=="CHAPTER":
                    for t in ("ARTICLE","PART","DIVISION"):scope.pop(t,None)
                if kind=="ARTICLE":
                    for t in ("PART","DIVISION"):scope.pop(t,None)
                scope[kind]=k
                continue
            first_toc=TOC.findall(cleaned) if cleaned.startswith("Sec.") else []
            if len(first_toc)>=2:
                for token in first_toc:
                    toc_sources[filename].setdefault(canonical(token),row)
                continue
            prefix=markup_heading(text,group,appendix)
            if prefix:
                number,kind=prefix
                lineage=(["appendix:"+appendix] if appendix else [])+[f"{k.lower()}:{v}" for k,v in scope.items()]
                key=f"{group}:{number}@{filename}:{row}"
                origin={"key":key,"group":group,"id":number,"file":filename,"line":row,"context":lineage,"kind":kind}
                provisions.append(origin)
                continue
            if not origin or not cleaned or cleaned.startswith(WATCH) or first_toc:continue
            # Extract discrete candidate tokens, never expand an entire range
            # or infer the evidence of codification/current legal effect.
            for hit in REF.finditer(text):
                target=canonical(hit[1]);dest,role=classify_target(text[hit.end():],group,text[:hit.start()])
                candidates.append((origin["key"],filename,row,hit.start()+1,target,dest,role))
    by_group:dict[str,dict[str,list[str]]]=defaultdict(lambda:defaultdict(list))
    for row in provisions:
        if row["kind"] not in {"amendment-instruction"}:
            by_group[row["group"]][row["id"]].append(row["key"])
    refs=[]
    for own,file,line,column,target,group,role in candidates:
        status,matches=body_resolve(target,group,role,by_group)
        refs.append({"from":own,"file":file,"line":line,"column":column,"target":target,"targetGroup":group,
                     "qualification":role,"status":status,"matches":matches,
                     "granularity":("printed_id" if by_group.get(group,{}).get(target) else "base_section") if matches else None})
    groups=dict(sorted(Counter(r["group"] for r in provisions).items()))
    body_ids=defaultdict(set)
    for row in provisions: body_ids[row["file"]].add(row["id"])
    toc_checks=[]
    for file,expected in sorted(toc_sources.items()):
        if not expected:continue
        match=body_ids[file].intersection(expected)
        toc_checks.append({"file":file,"distinctTocCandidates":len(expected),"matchedBodyId":len(match),
            "unmatched":[{"id":id,"tocLine":expected[id]} for id in sorted(expected.keys()-match)]})
    manifest={"publisher":"San Francisco Mayor's Office of Civic Innovation, City Open Law",
              "upstream":SOURCE,"upstreamCommit":COMMIT,"upstreamCommitDate":"2014-04-17",
              "disclaimer":DISCLAIMER,"officialCurrentCodifier":CODIFIER,
              "scope":"All 18 text exports at the pinned commit accounted for; historical section/amendment heading candidate inventory, not current or complete law.",
              "sources":sources,"headingCounts":groups,"headingCount":len(provisions),
              "headingKinds":dict(sorted(Counter(r["kind"] for r in provisions).items())),
              "independentTocCrosscheck":toc_checks,
              "referenceCounts":dict(sorted(Counter(r["status"] for r in refs).items())),"referenceCount":len(refs)}
    return manifest,provisions,refs

def dumps(data:tuple[dict,list[dict],list[dict]])->dict[str,str]:
    manifest,provisions,refs=data
    p="".join(dump_line(row)+"\n" for row in provisions)
    r="".join(dump_line(row)+"\n" for row in refs)
    manifest={**manifest,"derivedSha256":{"provisions.jsonl":sha(p.encode()),"references.jsonl":sha(r.encode())}}
    return {"manifest.json":json.dumps(manifest,indent=2,sort_keys=True)+"\n",
            "provisions.jsonl":p,"references.jsonl":r}

def read(directory:Path)->tuple[dict,list[dict],list[dict]]:
    def take(filename:str):return [json.loads(x) for x in (directory/filename).read_text().splitlines()]
    return json.loads((directory/"manifest.json").read_text()),take("provisions.jsonl"),take("references.jsonl")

def validate(directory:Path)->tuple[dict,list[dict],list[dict]]:
    m,pp,rr=read(directory)
    if m["upstreamCommit"] != COMMIT or m["disclaimer"] != DISCLAIMER:raise ValueError("wrong source edition or attribution")
    if len(m["sources"])!=len(FILES) or {x["file"]:x["sha256"] for x in m["sources"]}!=source_digests():
        raise ValueError("file denominator or source digest drift")
    if Counter(p["kind"] for p in pp)!=m["headingKinds"]:raise ValueError("heading kind count drift")
    for comparison in m["independentTocCrosscheck"]:
        if comparison["matchedBodyId"]+len(comparison["unmatched"])!=comparison["distinctTocCandidates"]:
            raise ValueError("TOC denominator drift")
    if m["headingCount"]!=len(pp) or m["referenceCount"]!=len(rr):raise ValueError("row count drift")
    if Counter(p["group"] for p in pp)!=m["headingCounts"] or Counter(r["status"] for r in rr)!=m["referenceCounts"]:
        raise ValueError("group or outcome count drift")
    src={x["file"]:x for x in m["sources"]}; keys={}
    for p in pp:
        if p["key"] in keys:raise ValueError("duplicate provision provenance key")
        if not (src[p["file"]]["scanStartLine"]<=p["line"]<=src[p["file"]]["scanEndLine"]):raise ValueError("broken section locator")
        if p["key"]!=f"{p['group']}:{p['id']}@{p['file']}:{p['line']}":raise ValueError("broken structural key")
        keys[p["key"]]=p
    by_group=defaultdict(lambda:defaultdict(list))
    for p in pp:
        if p["kind"]!="amendment-instruction":by_group[p["group"]][p["id"]].append(p["key"])
    for x in rr:
        p=keys.get(x["from"])
        if not p or x["file"]!=p["file"] or not p["line"] < x["line"] <= src[p["file"]]["scanEndLine"]:
            raise ValueError("missing reference source anchor")
        if x["status"] not in OUTCOMES:raise ValueError("unknown result stratum")
        expected=body_resolve(x["target"],x["targetGroup"],x["qualification"],by_group)
        if (x["status"],x["matches"])!=expected:raise ValueError("incorrect reference resolution")
        expected_granularity=("printed_id" if by_group.get(x["targetGroup"],{}).get(x["target"]) else "base_section") if x["matches"] else None
        if x["granularity"]!=expected_granularity:raise ValueError("incorrect reference granularity")
    for name in ("provisions.jsonl","references.jsonl"):
        if m["derivedSha256"][name]!=sha((directory/name).read_bytes()):raise ValueError(f"{name} checksum mismatch")
    return m,pp,rr

def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__,epilog=DISCLAIMER+" "+CODIFIER)
    sub=parser.add_subparsers(dest="command",required=True)
    c=sub.add_parser("capture");c.add_argument("input",type=Path);c.add_argument("--output",type=Path,default=STORE)
    sub.add_parser("check")
    q=sub.add_parser("lookup");q.add_argument("group");q.add_argument("section")
    w=sub.add_parser("where-used");w.add_argument("group");w.add_argument("section")
    a=parser.parse_args()
    print(DISCLAIMER+" "+CODIFIER)
    if a.command=="capture":
        d=dumps(build(a.input))
        a.output.mkdir(parents=True,exist_ok=True)
        for k,v in d.items():(a.output/k).write_text(v,encoding="utf-8")
        m,_,_=validate(a.output)
    else:
        m,pp,rr=validate(STORE)
        if a.command in {"lookup","where-used"}:
            section=canonical(a.section)
            found = ([{**x,"sourceUrl":source_url(x["file"],x["line"])} for x in pp if x["group"]==a.group and x["id"]==section]
                     if a.command=="lookup" else
                     [{**x,"sourceUrl":source_url(x["file"],x["line"])} for x in rr if x["targetGroup"]==a.group and x["target"]==section])
            print(json.dumps(found,indent=2))
            if not found:raise SystemExit(2)
            return
    print(f"Historical only: {len(m['sources'])} City TXT exports; {m['headingCount']} headings across "
          f"{len(m['headingCounts'])} historical code groups; {m['referenceCount']} citation candidates.")
    print(json.dumps(m["referenceCounts"],sort_keys=True))
    check=m["independentTocCrosscheck"]
    print(f"Independent TOC cross-check: {sum(x['matchedBodyId'] for x in check)}/"
          f"{sum(x['distinctTocCandidates'] for x in check)} distinct file/ID candidates found in body headings.")

if __name__=="__main__":
    main()
