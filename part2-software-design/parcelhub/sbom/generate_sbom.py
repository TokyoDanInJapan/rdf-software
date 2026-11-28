"""Write the SBOM of the locker firmware, in SPDX 3.0.1 JSON-LD.

Usage, from the repository root:

    python part2-software-design/parcelhub/sbom/generate_sbom.py \
        --version 2.4.0 --created 2026-11-20T09:00:00Z \
        part2-software-design/parcelhub/sbom/firmware-dependencies.csv \
        part2-software-design/parcelhub/data/*.ttl > locker-firmware.spdx.jsonld

A real build reads its lock files and package lists. This script reads a CSV
file with one row for each package that a component uses, and the ParcelHub
graph for the names of the components. Each component keeps its IRI from the
design, so the SBOM and the design join without a mapping. A component in the
CSV file that the design does not have stops the script.
"""

from __future__ import annotations

import argparse
import csv
import datetime
import json
import pathlib
import re
import sys

from rdflib import RDFS, Dataset, Graph, Namespace

HUB = "https://parcelhub.example/id/"
PH = Namespace("https://parcelhub.example/ns#")
CONTEXT = "https://spdx.org/rdf/3.0.1/spdx-context.jsonld"
PROFILES = ["core", "software", "simpleLicensing"]
FIRMWARE = "lockerFirmware"


def read_design(paths: list[str]) -> Graph:
    """Read the design. A TriG file adds the triples of all its graphs."""
    design = Graph()
    for path in map(pathlib.Path, paths):
        if path.suffix == ".trig":
            dataset = Dataset()
            dataset.parse(path, format="trig")
            for s, p, o, _ in dataset.quads((None, None, None, None)):
                design.add((s, p, o))
        else:
            design.parse(path, format="turtle")
    return design


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def build(rows: list[dict], design: Graph, version: str, created: str) -> dict:
    base = f"https://parcelhub.example/sbom/locker-firmware-{version}"
    info = "_:creationInfo"

    def label(name: str) -> str:
        value = design.value(Namespace(HUB)[name], RDFS.label)
        if value is None:
            sys.exit(f"The design has no component hub:{name}, which the dependency list names.")
        return str(value)

    def element(kind: str, spdx_id: str, **fields) -> dict:
        return {"type": kind, "spdxId": spdx_id, "creationInfo": info, **fields}

    # The parts of the firmware, from the design, and the packages, from the CSV file.
    parts = sorted(str(s)[len(HUB):] for s in design.subjects(PH.partOf, Namespace(HUB)[FIRMWARE]))
    packages = {}
    for row in rows:
        packages.setdefault(row["purl"], row)
    package_id = {purl: f"{base}#{slug(row['purl'].split('/')[-1].split('@')[0])}" for purl, row in packages.items()}
    licences = sorted({row["licence"] for row in packages.values()})
    licence_id = {text: f"{base}#licence-{slug(text)}" for text in licences}

    elements = [element("software_Package", HUB + FIRMWARE, name=label(FIRMWARE),
                        software_packageVersion=version, software_primaryPurpose="firmware")]
    for name in parts:
        elements.append(element("software_Package", HUB + name, name=label(name),
                                software_packageVersion=version, software_primaryPurpose="application"))
    for purl, row in packages.items():
        elements.append(element("software_Package", package_id[purl], name=row["package"],
                                software_packageVersion=row["version"], software_packageUrl=purl,
                                software_primaryPurpose="library"))
    for text in licences:
        elements.append(element("simplelicensing_LicenseExpression", licence_id[text],
                                simplelicensing_licenseExpression=text))

    def relationship(key: str, source: str, kind: str, targets: list[str]) -> dict:
        return element("Relationship", f"{base}#{key}", **{"from": source, "relationshipType": kind, "to": targets})

    uses: dict[str, list[str]] = {}
    for row in rows:
        label(row["component"])
        uses.setdefault(row["component"], []).append(package_id[row["purl"]])
    contained = [HUB + name for name in parts] + uses.pop(FIRMWARE, [])
    elements.append(relationship("firmware-contains", HUB + FIRMWARE, "contains", contained))
    for name in sorted(uses):
        elements.append(relationship(f"{name}-depends-on", HUB + name, "dependsOn", uses[name]))
    for purl, row in packages.items():
        elements.append(relationship(f"{package_id[purl].split('#')[1]}-licence", package_id[purl],
                                     "hasDeclaredLicense", [licence_id[row["licence"]]]))

    ids = [e["spdxId"] for e in elements]
    sbom = element("software_Sbom", f"{base}#sbom", name=f"Locker firmware {version}",
                   software_sbomType=["build"], profileConformance=PROFILES,
                   rootElement=[HUB + FIRMWARE], element=ids)
    document = element("SpdxDocument", base, name=f"SBOM of the ParcelHub locker firmware {version}",
                       profileConformance=PROFILES, rootElement=[sbom["spdxId"]])
    creation = {"type": "CreationInfo", "@id": info, "specVersion": "3.0.1", "created": created,
                "createdBy": [HUB + "edgeTeam"]}
    team = element("Organization", HUB + "edgeTeam", name="ParcelHub edge team")
    return {"@context": CONTEXT, "@graph": [creation, team, document, sbom, *elements]}


def dumps(document: dict) -> str:
    """JSON with one element on each few lines: short lists stay on one line."""
    text = json.dumps(document, indent=2)
    return re.sub(r"\[\s+([^\[\]{}]*?)\s+\]",
                  lambda m: "[" + ", ".join(x.strip() for x in m.group(1).split(",")) + "]"
                  if len(m.group(0)) < 400 and "\n" in m.group(0) and m.group(1).count(",") < 3 else m.group(0),
                  text) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("dependencies", help="the CSV file of packages")
    parser.add_argument("design", nargs="+", help="the ParcelHub graph: Turtle and TriG files")
    parser.add_argument("--version", required=True, help="the version of the firmware")
    parser.add_argument("--created", help="the time of the build, such as 2026-11-20T09:00:00Z. Default: now")
    args = parser.parse_args()

    with open(args.dependencies, newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    created = args.created or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    sys.stdout.write(dumps(build(rows, read_design(args.design), args.version, created)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
