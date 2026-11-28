"""Module F9 example: validate a graph with pySHACL from Python.

Run it from the repository root:

    python part1-fundamentals/F9-automation/examples/F9_validate.py part1-fundamentals/F9-automation/examples/F9_shapes.ttl part1-fundamentals/F9-automation/examples/F9_shop.ttl

The first argument is the shapes file and the rest are data files. The exit
status is 1 if the data breaks a shape, so a CI step can run the script.
"""

import sys

import pyshacl
from rdflib import Graph, Namespace

SH = Namespace("http://www.w3.org/ns/shacl#")


def main() -> int:
    shapes = Graph().parse(sys.argv[1])
    data = Graph()
    for path in sys.argv[2:]:
        data.parse(path)

    conforms, report, _ = pyshacl.validate(data, shacl_graph=shapes, inference="none")

    # The report is a graph too. Each result is a node with a focus node, a
    # path and a message.
    lines = []
    for result in report.subjects(SH.resultSeverity, SH.Violation):
        focus = data.namespace_manager.normalizeUri(report.value(result, SH.focusNode))
        message = report.value(result, SH.resultMessage)
        lines.append(f"{focus}: {message}")
    for line in sorted(lines):  # the report has no order of its own
        print(line)

    print("The data conforms." if conforms else "The data does not conform.")
    return 0 if conforms else 1


if __name__ == "__main__":
    sys.exit(main())
