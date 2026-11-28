"""Validate RDF data against SHACL shapes.

Usage, from the repository root:

    python tools/validate.py --shapes SHAPES.ttl DATA.ttl [DATA.ttl ...]
    python tools/validate.py --each-graph --shapes SHAPES.ttl DATA.ttl CONFIGURATIONS.trig

Repeat --shapes to read more than one shapes file.

With --each-graph, every named graph in the data files is a configuration.
The tool validates each one on its own: every triple outside a named graph,
plus the triples of that one graph. The exit status is 1 if any of them has
a violation.

The data files are read into one graph, and so are the shapes files. Every
result prints on one line, with its severity, focus node, path and message.
The exit status is 1 if there is at least one violation. Warnings and
informational results print, but do not change the exit status.

The tool runs no inference, like tools/check.py. SHACL still follows the
rdfs:subClassOf triples in the data graph when it looks for the targets of
sh:targetClass. If a shapes file also holds a class hierarchy, as the SPDX 3
model does, the tool adds the hierarchy to the data.
"""

from __future__ import annotations

import argparse
import pathlib
import sys

import pyshacl
from rdflib import Graph, Namespace
from rdfio import (  # tools/rdfio.py
    bind_known_prefixes, node_name, ontology_of, parse_into, read_configurations, shacl_path, short_message, top_level_results, with_graph,
)

FORMATS = {".ttl": "turtle", ".trig": "trig", ".nt": "nt", ".nq": "nquads", ".jsonld": "json-ld"}
SH = Namespace("http://www.w3.org/ns/shacl#")
SEVERITIES = ((SH.Violation, "violation"), (SH.Warning, "warning"), (SH.Info, "info"))


def load(paths: list[str]) -> Graph:
    graph = Graph()
    for name in paths:
        path = pathlib.Path(name)
        fmt = FORMATS.get(path.suffix)
        if fmt is None:
            sys.exit(f"{name}: unknown file type. Use one of {', '.join(FORMATS)}")
        try:
            parse_into(graph, path, fmt)
        except Exception as error:
            line = getattr(error, "lines", None)
            where = f"{name}:{line + 1}" if line is not None else name
            sys.exit(f"{where}: syntax error: {getattr(error, '_why', error)}")
    return graph


def results(data: Graph, shapes: Graph) -> list[str]:
    """Validate the data, and return one line for each result."""
    # Print with the shapes' prefixes, so that a JSON-LD message read with
    # @vocab shows api:ParcelInfo and not :ParcelInfo.
    bind_known_prefixes(shapes)
    for prefix, namespace in shapes.namespaces():
        if prefix:
            data.bind(prefix, namespace, override=True, replace=True)
    for prefix, namespace in data.namespaces():
        shapes.bind(prefix, namespace, override=False)
    try:
        _, report, _ = pyshacl.validate(data, shacl_graph=shapes, ont_graph=ontology_of(shapes),
                                        inference="none", allow_warnings=True, advanced=True)
    except Exception as error:  # a shape that pySHACL cannot load, such as a bad sh:closed
        sys.exit(f"pySHACL cannot use the shapes: {str(error).strip().splitlines()[0]}")
    if not isinstance(report, Graph):  # pySHACL could not use the shapes at all
        sys.exit(f"pySHACL cannot use the shapes: {report}")
    for prefix, namespace in data.namespaces():
        report.bind(prefix, namespace, override=False)

    lines = set()
    for severity, label in SEVERITIES:
        for item in top_level_results(report, severity):
            focus = report.value(item, SH.focusNode)
            path = report.value(item, SH.resultPath)
            where = node_name(data, focus) + (f" {shacl_path(report, path)}" if path is not None else "")
            message = "; ".join(sorted(short_message(str(m)) for m in report.objects(item, SH.resultMessage))) or "constraint not met"
            lines.add(f"{label:<9} {where}: {message}")
    return sorted(lines)


def print_results(lines: list[str]) -> int:
    """Print the results and a summary. Return the number of violations."""
    violations = sum(line.startswith("violation") for line in lines)
    for line in lines:
        print(line)
    if not lines:
        print("The data conforms to the shapes.")
    else:
        others = len(lines) - violations
        print(f"\n{violations} violation{'s' if violations != 1 else ''}, {others} other result{'s' if others != 1 else ''}")
    return violations


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--shapes", action="append", required=True, metavar="SHAPES",
                        help="a SHACL shapes file. Repeat --shapes for more than one")
    parser.add_argument("--each-graph", action="store_true",
                        help="validate each named graph on its own, with the triples outside named graphs")
    parser.add_argument("data", nargs="+", help="RDF data files")
    args = parser.parse_args()

    shapes = load(args.shapes)
    if not args.each_graph:
        return 1 if print_results(results(load(args.data), shapes)) else 0

    load(args.data)  # report a syntax error with its file and line
    base, named = read_configurations(args.data)
    if not named:
        sys.exit("--each-graph: the data files have no named graphs")
    violations = 0
    for name in sorted(named):
        data = with_graph(base, named[name])
        print(f"== {data.namespace_manager.normalizeUri(name)}")
        violations += print_results(results(data, shapes))
        print()
    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main())
