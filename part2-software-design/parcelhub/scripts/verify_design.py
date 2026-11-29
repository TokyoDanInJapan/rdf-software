"""Check every claim of the ParcelHub design against its limit, and report.

Usage, from the repository root:

    python part2-software-design/parcelhub/scripts/verify_design.py part2-software-design/parcelhub/data/*.ttl
    python part2-software-design/parcelhub/scripts/verify_design.py --report report.md part2-software-design/parcelhub/data/*.ttl

The script does what SPARQL cannot do alone:

1. It runs queries/design-values.rq, a CONSTRUCT query, and adds the values
   that the design gives the system to the graph.
2. It multiplies the availabilities along each chain with the aggregation
   ph:product, such as the API request path. SPARQL 1.1 has sums, but no
   product.
3. It runs queries/claims.rq, which compares each value with its limit, and
   queries/test-status.rq, which finds the latest run of each test case.

It prints one line for each claim and each test case. With --report, it also
writes a Markdown report with the trace chain, for a CI run to keep. The exit
status is 1 if a claim fails, or if the latest run of a test case failed.
"""

from __future__ import annotations

import argparse
import pathlib
import sys
from decimal import Decimal

from rdflib import Dataset, Graph, Literal, Namespace
from rdflib.namespace import RDF

PH = Namespace("https://parcelhub.example/ns#")
QUERIES = pathlib.Path(__file__).resolve().parent.parent / "queries"


def load(paths: list[str]) -> Graph:
    """Read Turtle and TriG files into one graph. TriG adds the triples of all its graphs."""
    graph = Graph()
    for path in map(pathlib.Path, paths):
        if path.suffix == ".trig":
            dataset = Dataset()
            dataset.parse(path, format="trig")
            for s, p, o, _ in dataset.quads((None, None, None, None)):
                graph.add((s, p, o))
        else:
            graph.parse(path, format="turtle")
    return graph


def add_design_values(graph: Graph) -> None:
    """Add the design values: the CONSTRUCT query, then the products that SPARQL cannot compute."""
    for triple in graph.query((QUERIES / "design-values.rq").read_text(encoding="utf-8")):
        graph.add(triple)
    system = next(graph.subjects(RDF.type, PH.System))
    for chain in graph.subjects(PH.aggregation, PH.product):
        value = Decimal(1)
        for stage in graph.objects(chain, PH.stage):
            value *= Decimal(str(graph.value(stage, PH.availability)))
        graph.add((system, graph.value(chain, PH.determines), Literal(value)))


def short(term) -> str:
    """A value as text: a number without a long tail of digits, and a string without quotes."""
    if term is None:
        return ""
    value = term.toPython() if isinstance(term, Literal) else term
    if isinstance(value, bool):
        return str(value).lower()
    if isinstance(value, Decimal) and value.as_tuple().exponent < -4:
        return str(value.quantize(Decimal("0.0001")))
    return str(value)


def rows(graph: Graph, name: str) -> list[dict]:
    result = graph.query((QUERIES / name).read_text(encoding="utf-8"))
    return [{str(v): short(row[v]) for v in result.vars} for row in result]


def table(headers: list[str], lines: list[list[str]]) -> str:
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join(" --- " for _ in headers) + "|"]
    out += ["| " + " | ".join(cell or " " for cell in line) + " |" for line in lines]
    return "\n".join(out)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("files", nargs="+", help="the ParcelHub graph: Turtle and TriG files")
    parser.add_argument("--report", metavar="FILE", help="also write a Markdown report")
    args = parser.parse_args()

    graph = load(args.files)
    add_design_values(graph)
    claims = rows(graph, "claims.rq")
    tests = rows(graph, "test-status.rq")
    trace = rows(graph, "trace-chain.rq")

    def outcome(claim: dict) -> str:
        if not claim["value"]:
            return "no value"
        return "holds" if claim["holds"] == "true" else "FAILS"

    failed = 0
    for claim in claims:
        result = outcome(claim)
        failed += result == "FAILS"
        print(f"{result:<8} {claim['requirement']:<7} {claim['subject']}: {claim['value'] or '?'}, "
              f"{claim['kind']} {claim['limit']}")
    for test in tests:
        verdict = test["verdict"] or "not run"
        failed += verdict in ("fail", "error")
        print(f"{verdict:<8} {test['test']:<7} verifies {test['requirements']}")
    print(f"\n{len(claims)} claims, {len(tests)} test cases, {failed} failed")

    if args.report:
        report = [
            "# ParcelHub verification report",
            "",
            f"{len(claims)} claims checked against the design, {len(tests)} test cases, {failed} failed.",
            "",
            "## Claims against the design",
            "",
            table(["Requirement", "Satisfied by", "Design value", "Limit", "Result"],
                  [[c["requirement"], c["subject"], c["value"], f"{c['kind']} {c['limit']}", outcome(c)]
                   for c in claims]),
            "",
            "## Test cases",
            "",
            table(["Test case", "Verifies", "Latest run", "Verdict", "Measured"],
                  [[t["test"], t["requirements"], t["ended"], t["verdict"] or "not run", t["measured"]]
                   for t in tests]),
            "",
            "## Trace chain",
            "",
            table(["Need", "Requirement", "Decomposes", "Satisfied by", "Test cases"],
                  [[r["need"], r["requirement"], r["parent"], r["satisfiedBy"], r["testCases"]] for r in trace]),
            "",
        ]
        pathlib.Path(args.report).write_text("\n".join(report), encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
