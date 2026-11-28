"""Module F9 exercise 1: a Markdown report of the teams.

The checker runs it like this, from the repository root:

    python part1-fundamentals/F9-automation/exercise/team_report.py part1-fundamentals/F9-automation/examples/F9_shop.ttl

Print a Markdown table with one row for each team: the team's label, the
number of services that it owns, and the total number of replicas of those
services. Sort the rows by the team's label. The first two lines are given.
"""

import sys

from rdflib import Graph

QUERY = """
PREFIX ex:   <https://shop.example/ns#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

# TODO: select ?team (the team's label), ?services and ?replicas
SELECT ?team ?services ?replicas
WHERE {
}
"""


def main() -> int:
    graph = Graph()
    for path in sys.argv[1:]:
        graph.parse(path)

    print("| Team | Services | Replicas |")
    print("| --- | ---: | ---: |")
    # TODO: run the query and print one row for each team
    return 0


if __name__ == "__main__":
    sys.exit(main())
