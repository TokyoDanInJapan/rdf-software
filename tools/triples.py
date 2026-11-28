"""Show the triples in RDF files, or compare the graphs in two files.

Usage, from the repository root:

    python tools/triples.py FILE [FILE ...]   Print every triple, then the count
    python tools/triples.py --same A B        Say whether A and B hold the same graph

The triples print as N-Triples, one triple per line with full IRIs, sorted so
that two runs on the same graph give the same output. Blank nodes print with
labels that rdflib chooses, such as _:N1234, and the labels change between runs.

The comparison treats two graphs as the same when they have the same triples,
apart from the names of their blank nodes. It ignores prefixes, the order of
statements, comments and layout.
"""

from __future__ import annotations

import argparse
import pathlib
import sys

from rdflib import Graph
from rdflib.compare import graph_diff, to_isomorphic
from rdfio import parse_into  # tools/rdfio.py

FORMATS = {".ttl": "turtle", ".trig": "trig", ".nt": "nt", ".nq": "nquads", ".jsonld": "json-ld"}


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
            why = getattr(error, "_why", error)
            where = f"{name}:{line + 1}" if line is not None else name
            sys.exit(f"{where}: syntax error: {why}")
    return graph


def ntriples(graph: Graph) -> list[str]:
    text = graph.serialize(format="nt")
    return sorted(line for line in text.splitlines() if line.strip())


def show(paths: list[str]) -> int:
    graph = load(paths)
    for line in ntriples(graph):
        print(line)
    count = len(graph)
    print(f"\n{count} triple{'s' if count != 1 else ''}")
    return 0


def same(first: str, second: str) -> int:
    a, b = load([first]), load([second])
    iso_a, iso_b = to_isomorphic(a), to_isomorphic(b)
    if iso_a == iso_b:
        print(f"Same graph: both files hold the same {len(a)} triples.")
        return 0
    _, only_a, only_b = graph_diff(iso_a, iso_b)
    print(f"Different graphs: {first} has {len(a)} triples and {second} has {len(b)}.")
    for label, graph in ((first, only_a), (second, only_b)):
        if len(graph):
            print(f"\nOnly in {label}:")
            for line in ntriples(graph):
                print(f"  {line}")
    return 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("files", nargs="*", help="RDF files to read")
    parser.add_argument("--same", nargs=2, metavar=("A", "B"), help="compare the graphs in two files")
    args = parser.parse_args()
    if args.same:
        return same(*args.same)
    if not args.files:
        parser.error("give one or more files, or --same A B")
    return show(args.files)


if __name__ == "__main__":
    sys.exit(main())
