"""Run a SPARQL query or update against RDF files.

Usage, from the repository root:

    python tools/query.py QUERY.rq FILE [FILE ...]     Print the results as a table
    python tools/query.py UPDATE.ru FILE [FILE ...]    Apply the update, print what changed
    python tools/query.py --graph UPDATE.ru FILE [...] Apply the update, print the whole graph
    python tools/query.py --tsv QUERY.rq FILE [...]    Print SELECT results as SPARQL TSV
    python tools/query.py --each-graph QUERY.rq FILE [...]
                                                       Run the query once for each named graph

The files are read into one graph. A SELECT query prints a table, an ASK query
prints true or false, and a CONSTRUCT or DESCRIBE query prints the new graph as
Turtle. An update (.ru) changes the graph in memory and prints the triples that
it removed and added. The files on disk never change.

--each-graph treats every named graph as a configuration. It runs the query
once for each named graph, against every triple outside a named graph plus
the triples of that one graph, and prints a heading before each result.

--tsv writes the SPARQL 1.1 TSV results format, with full IRIs. The course
stores expected query results in this format, in a module's checks/ folder.
"""

from __future__ import annotations

import argparse
import pathlib
import re
import sys

from rdflib import XSD, Dataset, Graph, Literal
from rdflib.plugins.sparql import prepareQuery
from rdflib.util import from_n3
import rdfio  # tools/rdfio.py, which also reads known JSON-LD contexts from local copies

FORMATS = {".ttl": "turtle", ".trig": "trig", ".nt": "nt", ".nq": "nquads", ".jsonld": "json-ld"}
PREFIX_LINE = re.compile(r"^\s*PREFIX\s+(\w*):\s*<([^>]*)>", re.IGNORECASE | re.MULTILINE)


def load(paths: list[pathlib.Path]) -> Graph:
    """Read the files into one graph.

    If a file has named graphs (TriG or N-Quads), read everything into a
    dataset, so that GRAPH patterns work. A pattern outside GRAPH then matches
    the triples of every graph, as if they were one graph.
    """
    for path in paths:
        if path.suffix not in FORMATS:
            raise ValueError(f"{path}: unknown file type. Use one of {', '.join(FORMATS)}")
    named = any(FORMATS[path.suffix] in ("trig", "nquads") for path in paths)
    graph = Dataset(default_union=True) if named else Graph()
    for path in paths:
        graph.parse(path, format=FORMATS[path.suffix])
    return graph


def bind_query_prefixes(graph: Graph, text: str) -> None:
    """Use the query's prefixes when the results print."""
    for prefix, namespace in PREFIX_LINE.findall(text):
        graph.bind(prefix, namespace, override=True, replace=True)


class Answer:
    """The result of a query, in a form that is easy to print and compare."""

    def __init__(self, kind: str, variables=(), rows=(), boolean=None, graph=None):
        self.kind = kind  # "SELECT", "ASK" or "GRAPH"
        self.variables = list(variables)
        self.rows = [tuple(row) for row in rows]
        self.boolean = boolean
        self.graph = graph


def run(text: str, graph: Graph) -> Answer:
    """Run a query and return an Answer. Raises an exception on a syntax error."""
    result = graph.query(prepareQuery(text))
    if result.type == "SELECT":
        variables = [str(v) for v in result.vars]
        return Answer("SELECT", variables, [tuple(row) for row in result])
    if result.type == "ASK":
        return Answer("ASK", boolean=bool(result.askAnswer))
    new = Graph(namespace_manager=graph.namespace_manager)
    for triple in result:
        new.add(triple)
    return Answer("GRAPH", graph=new)


SHORT_DATATYPES = {XSD.integer, XSD.decimal, XSD.boolean}


def short(term, graph: Graph) -> str:
    """A term as Turtle, with prefixes, and numbers and booleans in short form."""
    if term is None:
        return ""
    if isinstance(term, Literal) and term.datatype in SHORT_DATATYPES:
        return str(term)
    return term.n3(graph.namespace_manager)


def table(answer: Answer, graph: Graph) -> str:
    headers = [f"?{v}" for v in answer.variables]
    cells = [[short(term, graph) for term in row] for row in answer.rows]
    widths = [max([len(h)] + [len(r[i]) for r in cells]) for i, h in enumerate(headers)]
    line = lambda values: "  ".join(v.ljust(w) for v, w in zip(values, widths)).rstrip()
    out = [line(headers), line(["-" * w for w in widths])] + [line(r) for r in cells]
    count = len(answer.rows)
    out.append(f"\n{count} row{'s' if count != 1 else ''}")
    return "\n".join(out)


def to_tsv(answer: Answer) -> str:
    """SPARQL 1.1 TSV: a header of variables, then one row per solution."""
    lines = ["\t".join(f"?{v}" for v in answer.variables)]
    for row in answer.rows:
        lines.append("\t".join("" if term is None else term.n3() for term in row))
    return "\n".join(lines) + "\n"


def from_tsv(text: str) -> Answer:
    lines = text.rstrip("\n").split("\n")
    variables = [v.lstrip("?") for v in lines[0].split("\t")]
    rows = []
    for line in lines[1:]:
        rows.append(tuple(from_n3(value) if value else None for value in line.split("\t")))
    return Answer("SELECT", variables, rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("query", help="a SPARQL query (.rq) or update (.ru)")
    parser.add_argument("files", nargs="+", help="RDF files to query")
    parser.add_argument("--tsv", action="store_true", help="print SELECT results as SPARQL TSV")
    parser.add_argument("--graph", action="store_true", help="after an update, print the whole graph")
    parser.add_argument("--each-graph", action="store_true",
                        help="run the query once for each named graph, with the triples outside named graphs")
    args = parser.parse_args()

    query_path = pathlib.Path(args.query)
    text = query_path.read_text(encoding="utf-8")
    if args.each_graph:
        return each_graph(query_path, text, args.files)
    try:
        graph = load([pathlib.Path(f) for f in args.files])
    except Exception as error:
        sys.exit(f"Cannot read the data: {getattr(error, '_why', error)}")
    bind_query_prefixes(graph, text)

    if query_path.suffix == ".ru":
        before = set(graph)
        try:
            graph.update(text)
        except Exception as error:
            sys.exit(f"{query_path}: {error}")
        if args.graph:
            print(graph.serialize(format="turtle"))
            return 0
        after = set(graph)
        for label, triples in (("Removed", before - after), ("Added", after - before)):
            print(f"{label} {len(triples)} triple{'s' if len(triples) != 1 else ''}:")
            for line in sorted(" ".join(short(term, graph) for term in triple) + " ." for triple in triples):
                print(f"  {line}")
        return 0

    try:
        answer = run(text, graph)
    except Exception as error:
        sys.exit(f"{query_path}: {error}")
    if args.tsv:
        if answer.kind != "SELECT":
            sys.exit("--tsv works only for SELECT queries")
        sys.stdout.write(to_tsv(answer))
    elif answer.kind == "SELECT":
        print(table(answer, graph))
    elif answer.kind == "ASK":
        print("true" if answer.boolean else "false")
    else:
        print(answer.graph.serialize(format="turtle"))
    return 0


def each_graph(query_path: pathlib.Path, text: str, files: list[str]) -> int:
    """Run a SELECT or ASK query once for each named graph, with the base graph."""
    try:
        load([pathlib.Path(f) for f in files])  # report a syntax error
        base, named = rdfio.read_configurations(files)
    except Exception as error:
        sys.exit(f"Cannot read the data: {getattr(error, '_why', error)}")
    if not named:
        sys.exit("--each-graph: the data files have no named graphs")
    for name in sorted(named):
        graph = rdfio.with_graph(base, named[name])
        bind_query_prefixes(graph, text)
        try:
            answer = run(text, graph)
        except Exception as error:
            sys.exit(f"{query_path}: {error}")
        print(f"== {graph.namespace_manager.normalizeUri(name)}")
        if answer.kind == "SELECT":
            print(table(answer, graph))
        elif answer.kind == "ASK":
            print("true" if answer.boolean else "false")
        else:
            print(answer.graph.serialize(format="turtle"))
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
