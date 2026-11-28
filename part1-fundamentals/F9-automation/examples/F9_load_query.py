"""Module F9 example: load a graph, query it and write it out with rdflib.

Run it from the repository root:

    python part1-fundamentals/F9-automation/examples/F9_load_query.py part1-fundamentals/F9-automation/examples/F9_shop.ttl
"""

import sys

from rdflib import Graph

QUERY = """
PREFIX ex:   <https://shop.example/ns#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT ?label ?replicas
WHERE {
    ?service a ex:Service ;
        rdfs:label ?label ;
        ex:replicas ?replicas .
}
ORDER BY DESC(?replicas) ?label
"""


def main() -> int:
    # 1. Load: parse every file that the command line names into one graph.
    graph = Graph()
    for path in sys.argv[1:]:
        graph.parse(path)
    print(f"Loaded {len(graph)} triples")

    # 2. Query: each row holds rdflib terms. str() gives the text of a literal,
    #    and .toPython() gives a Python value, such as an int.
    for row in graph.query(QUERY):
        print(f"{str(row.label):<16} {row.replicas.toPython()}")

    # 3. Write: serialise the graph in another format.
    ntriples = graph.serialize(format="nt")
    print(f"As N-Triples: {len(ntriples.splitlines())} lines")
    return 0


if __name__ == "__main__":
    sys.exit(main())
