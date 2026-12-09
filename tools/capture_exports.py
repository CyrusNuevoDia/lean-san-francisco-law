#!/usr/bin/env python3
"""Adopt local official-browser HTML exports and replay the publisher section index.

This tool never connects to the publisher or automates a website.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

from current_export import AUXILIARY, MAX_BYTES, OUTPUT, ROOT, SHA, canonical_date, capture, index_state, read_html

IGNORE = ".source-captures"
CAPTURE = Path(IGNORE) / "publisher"
FIELDS = {"edition","observedAt","collection","sourceUrl","selection","rawFile",
          "sectionMarkerCount","bytes","sha256"}
SELECTIONS = {"entire_collection","bounded_chapter","auxiliary_export"}


def git(root: Path, *args: str):
    return subprocess.run(["git", "-C", str(root), *args], check=False, capture_output=True,
                          text=True, timeout=10)


def guard(root: Path, relative: Path) -> Path:
    relative = Path(relative)
    if relative.is_absolute() or not relative.parts or relative.parts[0] != IGNORE or ".." in relative.parts:
        raise ValueError("capture path must stay in the repository's ignored source area")
    if git(root, "rev-parse", "--show-toplevel").stdout.strip() != str(root.resolve()):
        raise ValueError("source adoption requires the actual Git checkout")
    tracked = git(root, "ls-files", "--", IGNORE)
    if tracked.returncode or tracked.stdout.strip():
        raise ValueError("raw capture paths are tracked or Git could not verify their absence")
    if git(root, "check-ignore", "--no-index", "--quiet", "--", relative.as_posix()).returncode:
        raise ValueError("capture destination is not ignored by Git")
    path = root
    for part in relative.parts:
        path = path / part
        if path.is_symlink():
            raise ValueError("symlinks are not allowed in the raw capture path")
    return path


def shelf(edition: str) -> Path:
    known_edition, _ = index_state()
    if edition != known_edition:
        raise ValueError("edition must match the audited publisher navigation")
    return CAPTURE / re.sub(r"[^a-z0-9]+", "-", edition.lower()).strip("-")


def validate_receipt(info: dict) -> None:
    _, known = index_state()
    if (set(info) != FIELDS or info["collection"] not in known or
            info["selection"] not in SELECTIONS or not canonical_date(info["observedAt"])):
        raise ValueError("missing or invalid publisher capture receipt fields")
    shelf(info["edition"])
    group = info["collection"]
    if info["selection"] == "auxiliary_export":
        valid_source = (group in AUXILIARY and info["sourceUrl"] == known[group] and
                        info["sectionMarkerCount"] == 0)
    elif info["selection"] == "entire_collection":
        valid_source = group not in AUXILIARY and info["sourceUrl"] == known[group]
    else:
        folder = known[group].rsplit("/",1)[0]
        valid_source = (info["sourceUrl"] != known[group] and
                        re.fullmatch(re.escape(folder) + r"/0-0-0-[0-9]+",info["sourceUrl"]))
    if not valid_source:
        raise ValueError("capture source URL does not match its official collection/scope")
    if (type(info["sectionMarkerCount"]) is not int or info["sectionMarkerCount"] < 0 or
            type(info["bytes"]) is not int or not 0 < info["bytes"] <= MAX_BYTES or
            not SHA.fullmatch(info["sha256"])):
        raise ValueError("bad section count, byte count or source digest")
    expected = (f"{info['observedAt']}-{group}-{info['selection']}-{info['sha256'][:20]}.html")
    if info["rawFile"] != expected:
        raise ValueError("receipt identifies another raw file")


def write_private(path: Path, data: bytes) -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".source-", delete=False) as writer:
        temporary = Path(writer.name)
        writer.write(data)
    try:
        os.chmod(temporary, 0o600)
        # Never overwrite a different capture, even if another process writes it.
        try:
            os.link(temporary, path)
        except FileExistsError:
            if path.is_symlink() or path.read_bytes() != data:
                raise ValueError(f"source slot already holds different bytes: {path.name}")
    finally:
        temporary.unlink()


def adopt(root: Path, *, file: Path, edition: str, observed: str, group: str, source: str,
          selection: str, expected: int, expected_sha: str | None = None) -> dict:
    if (file.is_symlink() or not file.is_file() or file.suffix.lower() not in {".htm",".html"} or
            not 0 < file.stat().st_size <= MAX_BYTES):
        raise ValueError("choose a regular size-bounded local HTML file saved by the official UI")
    raw = file.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if expected_sha and digest != expected_sha:
        raise ValueError("raw download hash does not match the handoff")
    src_name = f"{observed}-{group}-{selection}-{digest[:20]}.html"
    info = {"edition":edition,"observedAt":observed,"collection":group,"sourceUrl":source,
            "selection":selection,"rawFile":src_name,"sectionMarkerCount":expected,
            "bytes":len(raw),"sha256":digest}
    validate_receipt(info)
    parsed = read_html(raw)
    if parsed.styles != {group} or len(parsed.markers) != expected:
        raise ValueError("publisher stylesheet or marker count does not match the observed selection")
    directory = shelf(edition)
    dst = guard(root,directory / src_name)
    note = guard(root,directory / (src_name + ".receipt.json"))
    write_private(dst,raw)
    write_private(note,(json.dumps(info,sort_keys=True,indent=2)+"\n").encode())
    return info


def read_receipts(root: Path, edition: str) -> tuple[Path,list[dict]]:
    directory = shelf(edition)
    work = guard(root,directory / ".source-safety-check").parent
    receipts = []
    for entry in sorted(work.glob("*.html.receipt.json")):
        info = json.loads(guard(root,directory / entry.name).read_text())
        validate_receipt(info)
        if entry.name != info["rawFile"] + ".receipt.json":
            raise ValueError("receipt basename is inconsistent with its raw capture")
        data = guard(root,directory / info["rawFile"])
        if data.stat().st_size != info["bytes"] or hashlib.sha256(data.read_bytes()).hexdigest() != info["sha256"]:
            raise ValueError(f"retained raw export changed: {info['collection']}")
        receipts.append(info)
    return work, receipts


def replay(root: Path, edition: str) -> dict:
    work, receipts = read_receipts(root,edition)
    selected = {}
    for info in receipts:
        if info["selection"] != "entire_collection":
            continue
        group = info["collection"]
        if group not in selected or info["observedAt"] > selected[group]["observedAt"]:
            selected[group] = info
        elif info["observedAt"] == selected[group]["observedAt"]:
            raise ValueError(f"two different same-day whole-collection sources; resolve before replay: {group}")
    if not selected:
        raise ValueError("no verified whole-collection captures; chapter files do not count as entire, nor do auxiliary exports")
    exports = [
        {"collection":x["collection"],"input":x["rawFile"],"selection":x["selection"],
         "expectedSectionMarkers":x["sectionMarkerCount"]} for _, x in sorted(selected.items())
    ]
    return capture(work,{"edition":edition,"observedAt":max(x["observedAt"] for x in selected.values()),
                         "exports":exports})


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    edition, roots = index_state()
    cmds = p.add_subparsers(dest="action",required=True)
    cmds.add_parser("sources")
    cmds.add_parser("guard")
    a = cmds.add_parser("adopt")
    a.add_argument("file",type=Path)
    a.add_argument("--collection",choices=sorted(roots),required=True)
    a.add_argument("--edition",required=True)
    a.add_argument("--observed-at",required=True)
    a.add_argument("--selection",choices=sorted(SELECTIONS),required=True)
    a.add_argument("--source-url",required=True)
    a.add_argument("--expected-section-markers",type=int,required=True)
    a.add_argument("--expected-sha256")
    q = cmds.add_parser("replay")
    q.add_argument("--output",required=True,type=Path)
    cmds.add_parser("verify")
    args = p.parse_args()
    try:
        if args.action == "sources":
            print(edition)
            for group, url in sorted(roots.items()):
                print(group,url,sep="\t")
        elif args.action == "guard":
            guard(ROOT,shelf(edition) / ".source-safety-check")
            print("Raw capture directory is ignored by Git and has no tracked paths.")
        elif args.action == "adopt":
            info = adopt(ROOT,file=args.file,edition=args.edition,observed=args.observed_at,
                group=args.collection,source=args.source_url,selection=args.selection,
                expected=args.expected_section_markers,expected_sha=args.expected_sha256)
            location = shelf(info["edition"]) / info["rawFile"]
            print(f"Retained {info['collection']} ({info['selection']}): {location}; SHA-256 {info['sha256']}")
        else:
            regenerated = (json.dumps(replay(ROOT,edition),sort_keys=True,indent=2)+"\n").encode()
            if args.action == "replay":
                args.output.write_bytes(regenerated)
            elif OUTPUT.read_bytes() != regenerated:
                raise ValueError("local source receipts do not replay to the committed projection")
            else:
                print("Ignored raw publisher captures replay byte-for-byte to the committed projection.")
    except (OSError,ValueError) as err:
        p.exit(2,f"Capture not accepted: {err}\n")


if __name__ == "__main__":
    main()
