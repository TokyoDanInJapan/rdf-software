# F9: Automation: Python, rdflib and CI

A rule that someone checks by hand is a rule that someone forgets. This module moves the checks from Part 1 into code:
Python scripts that load the graph, query it, validate it and write reports, and a GitHub Actions workflow that runs
them on every pull request. It ends Part 1 with the tools that Part 2 uses on the ParcelHub graph.

## Learning objectives

After this module, you can:

- Load, query and write a graph with rdflib.
- Validate a graph with pySHACL, from Python and from the command line.
- Write a report in Markdown from a SPARQL query.
- Write a **gate**: a script whose exit status passes or fails a CI step.
- Run the scripts in a GitHub Actions workflow.

## Concepts

### rdflib in three steps

[`examples/F9_load_query.py`](examples/F9_load_query.py) shows the three steps that most scripts follow:

```python
graph = Graph()
for path in sys.argv[1:]:
    graph.parse(path)                    # 1. Load every file into one graph

for row in graph.query(QUERY):           # 2. Query it with SPARQL
    print(f"{str(row.label):<16} {row.replicas.toPython()}")

ntriples = graph.serialize(format="nt")  # 3. Write it out in any format
```

`graph.parse()` picks the format from the file name. Each query row holds rdflib terms, and you read a variable as an
attribute, such as `row.label`. `str()` gives the text of a literal, and `.toPython()` gives a Python value, such as an
`int` or a `datetime`.

Take the file names from the command line. The same script then runs on one file, on a folder of files, or on a test
file in CI.

### Validation from Python and from the command line

pySHACL works in both places. From the command line, it prints a report and exits with status 1 if the data does not
conform:

```bash
pyshacl -s part1-fundamentals/F9-automation/examples/F9_shapes.ttl part1-fundamentals/F9-automation/examples/F9_shop.ttl
```

From Python, `pyshacl.validate()` returns three values: whether the data conforms, the report as a graph, and the report
as text. [`examples/F9_validate.py`](examples/F9_validate.py) reads the report graph and prints one line for each
violation:

```text
ex:legacyBilling: A service needs exactly one owner, and the owner must be an ex:Team.
ex:recommendations: A service needs exactly one owner, and the owner must be an ex:Team.
The data does not conform.
```

The report graph has no order of its own, so sort the lines before you print them. Otherwise two runs on the same data
can print the lines in a different order.

### Reports in Markdown

A query with a fixed set of columns maps directly to a Markdown table.
[`examples/F9_report.py`](examples/F9_report.py) lists every service with its owner:

```text
| Service | Owner | Replicas |
| --- | --- | ---: |
| Basket | Basket team | 3 |
| Legacy billing | **none** | 1 |
```

A report is for people. Put it where they look: in a pull request comment, in a file that the build keeps, or on the
summary page of the workflow run.

### Gates

A **gate** is a script that answers one question, prints what it found, and sets its exit status: 0 for pass, 1 for
fail. A CI step fails when its command exits with a status other than 0, so a gate stops a bad change.

Write each gate so that:

- the exit status alone says pass or fail
- the output names every problem, so that the author can fix it without running the script again
- it reads every file that it is given, so that a problem in the second file is not missed
- it runs on test graphs, one that passes and one that fails, before anyone trusts it

### A workflow for a graph repository

This workflow checks a repository that keeps its graph in `data/`, its shapes in `shapes/` and its scripts in
`scripts/`:

```yaml
name: Graph checks

on:
  pull_request:
  push:
    branches: [main]

permissions:
  contents: read

jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"

      - name: Install the tools
        run: pip install rdflib==7.6.0 pyshacl==0.40.2

      - name: Validate the graph
        run: pyshacl -s shapes/services.ttl data/*.ttl

      - name: Every service has an owner
        run: python scripts/gate.py data/*.ttl

      - name: Team report
        if: always()
        run: python scripts/team_report.py data/*.ttl >> "$GITHUB_STEP_SUMMARY"
```

Each check is a step of its own, so a red step names the rule that broke. `if: always()` runs the report even when a
check before it fails. Text appended to `$GITHUB_STEP_SUMMARY` appears on the summary page of the run. Pin the versions
of the tools, so that a new release cannot change a result without a commit.

This course works the same way. [`.github/workflows/course-check.yml`](../../.github/workflows/course-check.yml) runs
`tools/check.py` on every push. In your fork, it checks the exercises that your branch changes.

## Worked example

Run each example from the repository root, with [`examples/F9_shop.ttl`](examples/F9_shop.ttl):

1. `F9_load_query.py` loads 42 triples and lists the services by replicas.
2. `F9_validate.py`, with `examples/F9_shapes.ttl` first, finds the two services with no owner. Run
   `echo $?` straight after it. The status is 1.
3. `F9_report.py` prints the services table. Paste the output into a Markdown preview to see the table.
4. Run `pyshacl -s` on the same files, and compare its report with the report of `F9_validate.py`.

## Common mistakes

- Reading only `sys.argv[1]`. The gate then passes when the problem is in the second file.
- Printing the problems, but returning 0. The step stays green.
- Letting the script crash. An uncaught exception also exits with status 1, so a broken gate looks like a gate that
  found a problem. Test the gate on a graph that passes.
- Printing results in the order of a Python set. Sort them, so that two runs give the same output.
- Leaving tool versions unpinned in CI.

## Exercise

The [`exercise/`](exercise/) folder holds two scripts with TODOs:

1. **`team_report.py`** prints a Markdown table with one row for each team: the team's label, the number of services
   that it owns, and their total replicas, sorted by label. The first two lines of the table are given.
2. **`gate.py`** prints one line for each service with no owner, such as `ex:recommendations has no owner`, and exits
   with status 1 if there is at least one. Otherwise it exits with 0.

`python tools/check.py F9` runs your scripts as [`checks/scripts.txt`](checks/scripts.txt) says. It compares the report
with [`checks/team_report.expected.md`](checks/team_report.expected.md), line by line. It runs the gate on four inputs:
a graph where every service has an owner, a graph where one does not, the example graph, and two files together. It
also reports a script that crashes, whatever its exit status. The starting scripts have 9 problems. The solutions are
in [`solution/`](solution/).

Extension: add a step to `.github/workflows/course-check.yml` in your fork that runs your gate on
`examples/F9_shop.ttl`. Open a pull request in your fork and watch the step fail. Then give the two services an owner
in a copy of the graph, point the step at the copy, and watch it pass.

## Further reading

- [rdflib documentation](https://rdflib.readthedocs.io/)
- [pySHACL](https://github.com/RDFLib/pySHACL), including its command-line options
- [GitHub Actions documentation](https://docs.github.com/actions)
- [Adding a job summary](https://docs.github.com/actions/using-workflows/workflow-commands-for-github-actions#adding-a-job-summary)
