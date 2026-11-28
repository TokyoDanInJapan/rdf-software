"""Module F9 solution 1: a Markdown report of the teams."""

import sys

from rdflib import Graph

QUERY = """
PREFIX ex:   <https://shop.example/ns#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT ?team (COUNT(?service) AS ?services) (SUM(?count) AS ?replicas)
WHERE {
    ?service a ex:Service ;
        ex:ownedBy/rdfs:label ?team ;
        ex:replicas ?count .
}
GROUP BY ?team
ORDER BY ?team
"""


def main() -> int:
    graph = Graph()
    for path in sys.argv[1:]:
        graph.parse(path)

    print("| Team | Services | Replicas |")
    print("| --- | ---: | ---: |")
    for row in graph.query(QUERY):
        print(f"| {row.team} | {row.services} | {row.replicas} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
