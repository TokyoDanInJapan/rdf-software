"""Module F9 exercise 2: a CI gate for services without an owner.

The checker runs it like this, from the repository root:

    python part1-fundamentals/F9-automation/exercise/gate.py part1-fundamentals/F9-automation/checks/runs/good_shop.ttl

Read every file on the command line into one graph. For each service with no
ex:ownedBy, print one line that names the service, such as
"ex:recommendations has no owner". Exit with status 1 if there is at least one
such service, and with status 0 if there is none.
"""

import sys

from rdflib import Graph


def main() -> int:
    graph = Graph()
    for path in sys.argv[1:]:
        graph.parse(path)

    # TODO: find the services with no owner, print one line for each, and
    #       return 1 if there are any.
    return 0


if __name__ == "__main__":
    sys.exit(main())
