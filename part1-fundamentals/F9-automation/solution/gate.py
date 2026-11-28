"""Module F9 solution 2: a CI gate for services without an owner."""

import sys

from rdflib import Graph

QUERY = """
PREFIX ex: <https://shop.example/ns#>

SELECT ?service
WHERE {
    ?service a ex:Service .
    FILTER NOT EXISTS { ?service ex:ownedBy ?owner }
}
ORDER BY ?service
"""


def main() -> int:
    graph = Graph()
    for path in sys.argv[1:]:
        graph.parse(path)

    unowned = [graph.namespace_manager.normalizeUri(row.service) for row in graph.query(QUERY)]
    for service in unowned:
        print(f"{service} has no owner")
    return 1 if unowned else 0


if __name__ == "__main__":
    sys.exit(main())
