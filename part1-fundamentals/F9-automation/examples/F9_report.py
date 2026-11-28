"""Module F9 example: write a Markdown table of services from a SPARQL query.

Run it from the repository root:

    python part1-fundamentals/F9-automation/examples/F9_report.py part1-fundamentals/F9-automation/examples/F9_shop.ttl

In GitHub Actions, append the output to $GITHUB_STEP_SUMMARY, and the table
appears on the summary page of the workflow run.
"""

import sys

from rdflib import Graph

QUERY = """
PREFIX ex:   <https://shop.example/ns#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT ?service ?owner ?replicas
WHERE {
    ?s a ex:Service ;
        rdfs:label ?service ;
        ex:replicas ?replicas .
    OPTIONAL { ?s ex:ownedBy/rdfs:label ?owner }
}
ORDER BY ?service
"""


def main() -> int:
    graph = Graph()
    for path in sys.argv[1:]:
        graph.parse(path)

    print("| Service | Owner | Replicas |")
    print("| --- | --- | ---: |")
    for row in graph.query(QUERY):
        owner = row.owner if row.owner is not None else "**none**"
        print(f"| {row.service} | {owner} | {row.replicas} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
