#!/usr/bin/env python3
"""Audit PDF evidence behind every 2026 Board register row. No ordinance text is stored."""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
import threading
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[1]
REGISTER = ROOT / "data/snapshots/ordinances-2026.json"
OUT = ROOT / "data/coverage/signed-2026.json"
VISUAL_REVIEW = ROOT / "data/coverage/visual-header-review.json"
HOSTS = {"media.api.sf.gov", "www.sf.gov", "sfbos.org", "sfbos.archive.sf.gov"}
MAX_BYTES = 25 * 1024 * 1024
LOCK = threading.Lock()
LAST = 0.0
STOP_HOSTS: set[str] = set()
FILE_MARK = re.compile(r"\bFILE\s*NO\.?\s*([0-9]{6})",re.I)
ORD_MARK = re.compile(r"\bORDINANCE\s*NO\.?\s*",re.I)
ORD_TOKEN = re.compile(r"^[_ ]*([0-9]{1,4})\s*[-–—_ ]\s*([0-9]{2})(?!\d)")
STANDALONE_ORD = re.compile(r"^([0-9]{1,4})\s*[-–—_]\s*([0-9]{2})$")
CODES = {re.compile(p, re.I): k for k,p in {
    "sf_admin": r"\bAdministrative Code\b", "sf_business": r"\bBusiness and Tax Regulations Code\b",
    "sf_campaign": r"\bCampaign and Governmental Conduct Code\b", "sf_environment": r"\bEnvironment Code\b",
    "sf_fire": r"\bFire Code\b", "sf_health": r"\bHealth Code\b",
    "sf_housing": r"\bHousing Code\b", "sf_elections": r"\bMunicipal Elections Code\b",
    "sf_laboremployment": r"\bLabor and Employment Code\b", "sf_park": r"\bPark Code\b",
    "sf_planning": r"\bPlanning Code\b", "sf_police": r"\bPolice Code\b",
    "sf_publicworks": r"\bPublic Works Code\b", "sf_subdivision": r"\bSubdivision Code\b",
    "sf_transportation": r"\bTransportation Code\b", "sf_building": r"\bBuilding Code\b",
    "sf_electrical": r"\bElectrical Code\b", "sf_mechanical": r"\bMechanical Code\b",
    "sf_plumbing": r"\bPlumbing Code\b", "sf_existingbuilding": r"\bExisting Building Code\b",
    "sf_greenbuilding": r"\bGreen Building Code\b", "sf_buildinginspection": r"\bBuilding Inspection Commission Code\b",
    "sf_charter": r"\b(?:amending the |San Francisco )Charter\b",
}.items()}

def official(url: str) -> bool:
    u = urlsplit(url)
    return u.scheme == "https" and u.hostname in HOSTS and u.port in (None,443) and not u.username and not u.password

class CityOnly(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, hdrs, newurl):
        if not official(newurl):
            raise ValueError("non-city redirect")
        return super().redirect_request(req, fp, code, msg, hdrs, newurl)

def entries() -> list[dict]:
    return json.loads(REGISTER.read_text())["entries"]

def fetch_one(entry: dict, dest: Path) -> tuple[str, str]:
    global LAST
    url = entry["document"]
    key = entry["enactment"]
    path = dest / f"{key}.pdf"
    if path.is_file() and path.stat().st_size:
        return key,"saved"
    if not official(url):
        return key,"non_city_url"
    host = urlsplit(url).hostname
    with LOCK:
        if host in STOP_HOSTS:
            return key,"rate_limited_host"
        time.sleep(max(0, LAST + 0.25 - time.monotonic()))
        LAST = time.monotonic()
    try:
        with build_opener(CityOnly).open(Request(url, headers={"User-Agent":"SF Municipal Citation Research/1.0 (public Board publication audit)"}), timeout=18) as response:
            raw = response.read(MAX_BYTES + 1)
        if len(raw)>MAX_BYTES:
            return key,"size_limit"
        if not raw.startswith(b"%PDF"):
            return key,"not_pdf"
        path.write_bytes(raw)
        return key,"saved"
    except HTTPError as e:
        if e.code == 429:
            with LOCK:
                STOP_HOSTS.add(host)
        return key,f"http_{e.code}"
    except (OSError, URLError, ValueError):
        return key,"transfer_failed"

def fetch(dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        states = dict(executor.map(lambda row: fetch_one(row, dest), entries()))
    (dest / "fetch-status.json").write_text(json.dumps(states, indent=2, sort_keys=True)+"\n")
    print(f"Fetched {sum(v=='saved' for v in states.values())}/{len(states)} Board PDFs; no text persisted.")

def classify_first_page(page: str) -> tuple[str|None,str|None,list[str]]:
    # Some official scans place the ordinance number above the two column
    # headers. Require both literal labels, and a uniquely evidenced number.
    # Do not turn uncertain OCR alphabetics into the expected digits.
    title=re.search(r"(?m)^\s*(?:\d{1,2}\s+)?\[",page)
    top=page[:title.start()] if title else "\n".join(page.splitlines()[:18])
    f=FILE_MARK.search(top)
    o=ORD_MARK.search(top)
    if not f or not o:
        return None,None,[]
    token=ORD_TOKEN.match(top[o.end():])
    if token is None:
        alternatives={m.groups() for line in top.splitlines() if (m:=STANDALONE_ORD.fullmatch(line.strip()))}
        if len(alternatives)!=1:
            return None,None,[]
        number,year=alternatives.pop()
    else:
        number,year=token.groups()
    front=page[title.start():] if title else page[max(f.end(),o.end()):]
    front = re.split(r"\bNOTE\s*:|Be it ordained",front,flags=re.I,maxsplit=1)[0]
    front = re.sub(r"(?m)^\s*\d{1,2}\s+", " ",front)
    front = " ".join(front.split())
    signals=[]
    for pattern,k in CODES.items():
        for hit in pattern.finditer(front):signals.append((hit.start(),hit.end(),k))
    mentioned=sorted({k for a,b,k in signals if not any(c<=a and b<=d and d-c>b-a for c,d,_ in signals)})
    return f[1], f"{int(number):04d}-{year}", mentioned

def ocr_opening(path: Path) -> list[str]:
    """OCR only three lead pages of documents missing a text-layer header."""
    with tempfile.TemporaryDirectory() as w:
        prefix=str(Path(w)/"page")
        subprocess.run(["pdftoppm","-f","1","-l","3","-r","240","-gray","-png",str(path),prefix],
                       check=True,timeout=25,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        output=[]
        for img in sorted(Path(w).glob("page-*.png")):
            run=subprocess.run(["tesseract",str(img),"stdout","--psm","6","-l","eng"],
                               capture_output=True,encoding="utf-8",errors="replace",timeout=20)
            output.append(run.stdout if run.returncode==0 else "")
        if not output:return []
        if classify_first_page(output[0])[0] is None:
            first=next(iter(sorted(Path(w).glob("page-*.png"))))
            run=subprocess.run(["tesseract",str(first),"stdout","--psm","11","-l","eng"],
                               capture_output=True,encoding="utf-8",errors="replace",timeout=20)
            if run.returncode==0 and classify_first_page(run.stdout)[0] is not None:output[0]=run.stdout
        return output

SECTION_ID = r"(?:[A-Z]{0,3})?[0-9][A-Z0-9]*(?:[.\-][A-Z0-9]+)*(?:\([A-Z0-9]+\))*"
SECTION_LIST = "(" + SECTION_ID + r"(?:\s*(?:,|and|,)\s*(?:and\s+)?" + SECTION_ID + r")*)"
CODE_PATTERN = "|".join(f"(?P<c{k}>{pattern.pattern})" for k,pattern in enumerate(CODES))
AMEND_BY = re.compile(r"(?:" + CODE_PATTERN + r")\s+(?:is|are)\s+hereby\s+(?:further\s+)?amended\s+by\s+"+
    r"(?P<action>adding|revising|repealing|deleting|renumbering|amending)\s+(?:the\s+)?(?:Sections?|Secs\.)\s+"+
    SECTION_LIST,re.I)
ACTS = {"adding":"add","revising":"revise","repealing":"repeal","deleting":"delete",
        "renumbering":"renumber","amending":"amend"}

def body_candidates(pages: list[str]) -> list[dict]:
    out=[]
    for number,page in enumerate(pages,1):
        # Line numbers are layout ornaments, not legal identifiers.
        cleaned=" ".join(re.sub(r"(?m)^\s*\d{1,2}\s+", " ",page).split())
        for m in AMEND_BY.finditer(cleaned):
            code_group=next((dest for k,dest in enumerate(CODES.values()) if m.group("c"+str(k))),None)
            ids=re.split(r"\s*(?:,\s*(?:and\s+)?|\band\b)\s*",m.group(m.lastindex),flags=re.I)
            for section in ids:
                out.append({"code":code_group,"action":ACTS[m.group("action").lower()],
                            "section":section.upper(),"page":number,"offset":m.start()+1})
    return out

def capture(dest: Path, use_ocr:bool=True) -> dict:
    ocr_available=use_ocr and bool(shutil.which("tesseract")) and bool(shutil.which("pdftoppm"))
    retries:list[tuple[Path,dict,list[str]]]=[]
    statuses = dest / "fetch-status.json"
    fetch_status = json.loads(statuses.read_text()) if statuses.exists() else {}
    rows = []
    for entry in entries():
        name = entry["enactment"]
        path = dest / f"{name}.pdf"
        row = {k:entry[k] for k in ("enactment", "file", "effectiveDate","document")}
        row.update({"evidenceStatus":"not_fetched","sha256":None,"firstPageHeader":None,"codeMentions":[],
                    "bodyAmendmentCandidates":[],"textCoverage":None})
        if not path.is_file():
            state = fetch_status.get(name,"not_fetched")
            row["evidenceStatus"] = "not_fetched" if state == "saved" else state
        else:
            raw = path.read_bytes()
            row["sha256"] = hashlib.sha256(raw).hexdigest()
            try:
                result = subprocess.run(["pdftotext","-layout",str(path),"-"],timeout=30,
                                        capture_output=True,encoding="utf-8",errors="replace")
            except subprocess.TimeoutExpired:
                row["evidenceStatus"]="pdf_extraction_timeout"
                rows.append(row)
                continue
            pages=result.stdout.split("\f")
            file,num,codes = classify_first_page(pages[0])
            if result.returncode != 0:
                row["evidenceStatus"] = "pdf_extraction_failed"
            elif file is None:
                row["evidenceStatus"] = "header_not_readable_from_text_layer"
                if ocr_available:retries.append((path,row,pages))
            else:
                row["firstPageHeader"] = {"file":file,"enactment":num,"page":1,"method":"text"}
                row["textCoverage"]="all_pages_text_layer"
                row["evidenceStatus"] = "verified_pair" if (file,num)==(entry["file"],name) else "review_pair_conflict"
                row["codeMentions"] = codes
                row["bodyAmendmentCandidates"] = body_candidates(pages)
        rows.append(row)
    def recognize(job):
        path,row,raw_pages=job
        try:
            pages=ocr_opening(path)
        except (OSError,subprocess.SubprocessError):
            row["evidenceStatus"]="ocr_failed"
            return
        if not pages:return
        file,num,codes=classify_first_page(pages[0])
        if file is None:
            row["evidenceStatus"]="header_not_readable_from_text_or_ocr"
            return
        row["firstPageHeader"]={"file":file,"enactment":num,"page":1,"method":"ocr"}
        row["evidenceStatus"]="verified_pair" if (file,num)==(row["file"],row["enactment"]) else "review_pair_conflict"
        row["codeMentions"]=codes
        row["textCoverage"]="text_layer_plus_up_to_three_ocr_pages"
        raw=body_candidates(raw_pages)
        ocr=body_candidates(pages)
        seen={(x["page"],x["code"],x["action"],x["section"]) for x in raw}
        row["bodyAmendmentCandidates"]=raw+[x for x in ocr if (x["page"],x["code"],x["action"],x["section"]) not in seen]
    if retries:
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
            list(pool.map(recognize,retries))
    apply_visual_reviews(rows)
    return {"scope":"All PDFs linked by the 2026 Board signed-ordinance register frozen 2026-12-09; identifiers from first pages, code names from preambles, and narrow numbered amendment formulas from the remaining text layer. Candidate signals, not a complete or consolidated section inventory.",
            "inputManifestSha256":hashlib.sha256(REGISTER.read_bytes()).hexdigest(),"entries":rows}

def visual_reviews() -> dict:
    return json.loads(VISUAL_REVIEW.read_text())

def apply_visual_reviews(rows:list[dict]) -> None:
    reviews=visual_reviews()
    for row in rows:
        review=reviews.get(row["enactment"])
        if not review or row["sha256"]!=review["sha256"] or row["firstPageHeader"]!=review["machine"]:
            continue
        row["machineFirstPageHeader"]=row["firstPageHeader"]
        row["firstPageHeader"]=review["verified"]
        row["evidenceStatus"]="verified_pair"

def validate(data:dict) -> None:
    assert data["inputManifestSha256"] == hashlib.sha256(REGISTER.read_bytes()).hexdigest(), "wrong register"
    assert len(data["entries"]) == len(entries()), "denominator mismatch"
    seen = set()
    reviews=visual_reviews()
    for row,official_row in zip(data["entries"],entries(),strict=True):
        assert row["enactment"] not in seen, "duplicate ordinance"
        seen.add(row["enactment"])
        assert all(row[k]==official_row[k] for k in ("enactment","file","effectiveDate","document")), "wrong provenance"
        h=row["firstPageHeader"]
        if h:
            assert h["page"] == 1 and h["method"] in ("text","ocr","visual_readback") and row["sha256"], "missing first-page evidence"
            if h["method"]=="visual_readback":
                review=reviews.get(row["enactment"])
                assert review and row["sha256"]==review["sha256"] and h==review["verified"], "unbound visual decision"
                assert row.get("machineFirstPageHeader")==review["machine"], "original machine readback lost"
                assert review["source"]==row["document"]+"#page=1", "visual locator changed"
            elif "machineFirstPageHeader" in row:
                raise AssertionError("machine evidence attached without reviewed result")
            match = (h["enactment"],h["file"]) == (row["enactment"],row["file"])
            assert row["evidenceStatus"] == ("verified_pair" if match else "review_pair_conflict"), "mislabeled pair"
        else:
            assert row["evidenceStatus"] not in ("verified_pair","review_pair_conflict") and not row["codeMentions"] and not row["bodyAmendmentCandidates"]
        for m in row["bodyAmendmentCandidates"]:
            assert m["code"] in CODES.values() and m["action"] in ACTS.values(), "unknown amendment classification"
            assert re.fullmatch(SECTION_ID,m["section"]) and m["page"]>=1 and m["offset"]>=1, "invalid amendment locator"
        assert row["sha256"] is None or re.fullmatch(r"[a-f0-9]{64}",row["sha256"])
        assert row["codeMentions"] == sorted(set(row["codeMentions"])) and set(row["codeMentions"])<=set(CODES.values())

def main() -> None:
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest="cmd",required=True)
    sub.add_parser("check")
    f=sub.add_parser("fetch");f.add_argument("directory",type=Path)
    c=sub.add_parser("capture");c.add_argument("directory",type=Path);c.add_argument("--output",type=Path,default=OUT)
    c.add_argument("--no-ocr",action="store_true")
    a=p.parse_args()
    if a.cmd == "fetch":
        return fetch(a.directory)
    d = capture(a.directory,not a.no_ocr) if a.cmd == "capture" else json.loads(OUT.read_text())
    validate(d)
    if a.cmd == "capture":
        a.output.parent.mkdir(parents=True,exist_ok=True)
        a.output.write_text(json.dumps(d,indent=2,sort_keys=True)+"\n")
    from collections import Counter
    print(f"Board signed PDFs: {dict(sorted(Counter(r['evidenceStatus'] for r in d['entries']).items()))}; "
          f"methods: {dict(sorted(Counter(r['firstPageHeader']['method'] for r in d['entries'] if r['firstPageHeader']).items()))}; "
          f"body candidates: {sum(len(r['bodyAmendmentCandidates']) for r in d['entries'])}")

if __name__ == "__main__":
    main()
