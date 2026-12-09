#!/usr/bin/env python3
"""Audit the spatial layers referenced by the official San Francisco Zoning Maps pointer."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import date
from pathlib import Path

from current_export import ROOT, index_state

OUTPUT = ROOT / "data/coverage/zoning-map.json"
EXPERIENCE = "573d02b43b7b46e381df04b7f225da95"
WEB_MAP = "bb8b1eed65784b909c2867c11c32f15c"
EXPERIENCE_URL = f"https://experience.arcgis.com/experience/{EXPERIENCE}"
SHARING = "https://www.arcgis.com/sharing/rest/content/items"
PLANNING = "https://sfplanninggis.org/arcgiswa/rest/services/PlanningData/MapServer"
FEATURES = "https://services.arcgis.com/Zs2aNLFN00jrS4gG/arcgis/rest/services"
QUERY = "/query?f=json&where=1%3D1&returnCountOnly=true"
SCOPE = "public zoning map layer inventory, not provision text or parcel determinations"
LAYERS = {
    "zn": ("use", 'Zoning Use Districts ("ZN")', f"{PLANNING}/3"),
    "ht": ("height-bulk", 'Height Districts ("HT")', f"{PLANNING}/5"),
    "su": ("special-use", 'Special Use Districts ("SU")', f"{PLANNING}/4"),
    "cz": ("coastal-zone", 'Coastal Zone Areas ("CZ")', f"{FEATURES}/coastal_zone/FeatureServer/83"),
    "ss-base": ("special-sign", "Special Sign Districts", f"{PLANNING}/1"),
    "ss-scenic": ("special-sign", "Special Sign Districts - Scenic Streets", f"{PLANNING}/2"),
    "pd-10": ("preservation", "Article 10 Historic Districts", f"{PLANNING}/17"),
    "pd-11": ("preservation", "Article 11 Conservation Districts", f"{PLANNING}/16"),
    "sheet-index": ("sheet-index", "Map Sections as referenced in the Planning Code",
                    f"{FEATURES}/Zoning_Maps_City_Sections/FeatureServer/14"),
}
INPUTS = {
    "official-map": f"{SHARING}/{EXPERIENCE}?f=pjson",
    "official-map-config": f"{SHARING}/{EXPERIENCE}/data?f=pjson",
    "webmap": f"{SHARING}/{WEB_MAP}?f=pjson",
    "webmap-data": f"{SHARING}/{WEB_MAP}/data?f=pjson",
    **{key: path + QUERY for key, (_, _, path) in LAYERS.items()},
}
PARENTS = {"special-sign": 'Special Sign Districts ("SS")',
           "preservation": 'Preservation Districts ("PD")'}


def flatten(items, parent=None):
    for x in items:
        if "layers" in x:
            yield from flatten(x["layers"], x["title"])
        elif x.get("url"):
            yield parent, x["title"], x["url"]


def capture(folder: Path, observed: str) -> dict:
    payload, evidence = {}, {}
    for key in INPUTS:
        raw = (folder / f"{key}.json").read_bytes()
        payload[key] = json.loads(raw)
        evidence[key] = hashlib.sha256(raw).hexdigest()
    for key, expected in (("official-map", (EXPERIENCE, "Web Experience")), ("webmap", (WEB_MAP, "Web Map"))):
        x = payload[key]
        if (x.get("id"), x.get("type")) != expected or x.get("access") != "public":
            raise ValueError(f"unexpected public ArcGIS item identity: {key}")
    linked_map = {x.get("itemId") for x in payload["official-map-config"]["dataSources"].values()
                  if x.get("type") == "WEB_MAP"}
    if linked_map != {WEB_MAP}:
        raise ValueError("the official zoning experience points to a different web map")
    live_layers = list(flatten(payload["webmap-data"]["operationalLayers"]))
    rows = []
    for key, (category, title, url) in LAYERS.items():
        if live_layers.count((PARENTS.get(category), title, url)) != 1:
            raise ValueError(f"unverified or duplicate source in official web map: {key}")
        count = payload[key]
        if set(count) != {"count"} or type(count["count"]) is not int or count["count"] < 1:
            raise ValueError(f"count endpoint did not return a positive count: {key}")
        rows.append({"key":key, "category":category, "layerUrl":url, "featureCount":count["count"]})
    edition, groups = index_state()
    result = {"schemaVersion":1, "headingEdition":edition, "observedAt":observed, "scope":SCOPE,
              "publisherPointer":groups["sf_zoningmaps"], "officialExperience":EXPERIENCE_URL,
              "mapItem":WEB_MAP, "layers":rows, "evidenceSha256":evidence}
    validate(result)
    return result


def validate(data: dict) -> None:
    edition, groups = index_state()
    if (set(data) != {"schemaVersion","headingEdition","observedAt","scope","publisherPointer",
                    "officialExperience","mapItem","layers","evidenceSha256"} or
        (data["schemaVersion"], data["headingEdition"], data["scope"], data["publisherPointer"],
         data["officialExperience"], data["mapItem"]) !=
        (1, edition, SCOPE, groups["sf_zoningmaps"], EXPERIENCE_URL, WEB_MAP) or
            date.fromisoformat(data["observedAt"]).isoformat() != data["observedAt"]):
        raise ValueError("official zoning map identity or observation changed")
    if set(data["evidenceSha256"]) != set(INPUTS) or not all(
            re.fullmatch(r"[0-9a-f]{64}", checksum) for checksum in data["evidenceSha256"].values()):
        raise ValueError("source evidence digest coverage changed")
    if [d["key"] for d in data["layers"]] != list(LAYERS):
        raise ValueError("official map layer denominator changed")
    for row in data["layers"]:
        category, _, path = LAYERS[row["key"]]
        if (set(row) != {"key","category","layerUrl","featureCount"} or category != row["category"] or
                path != row["layerUrl"] or type(row["featureCount"]) is not int or row["featureCount"] < 1):
            raise ValueError("misattributed spatial layer, nonpositive count, or extra content")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest="command", required=True)
    commands.add_parser("check")
    commands.add_parser("sources")
    c = commands.add_parser("capture")
    c.add_argument("folder", type=Path)
    c.add_argument("--observed-at", required=True)
    c.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    if a.command == "sources":
        for key, url in INPUTS.items():
            print(key + ".json", url, sep="\t")
        return
    if a.command == "capture":
        data = capture(a.folder, a.observed_at)
        a.output.write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")
    else:
        data = json.loads(OUTPUT.read_text())
        validate(data)
    for layer in data["layers"]:
        print(f"{layer['key']}: {layer['featureCount']:,} spatial records")
    print("Zoning Maps: six categories, eight linked spatial layers, plus the code sheet index.")


if __name__ == "__main__":
    main()
