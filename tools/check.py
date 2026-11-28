"""Check the RDF files of one course module, or of the whole course.

Usage, from the repository root:

    python tools/check.py F0                  Check your exercise in module F0
    python tools/check.py F0 --target solution
    python tools/check.py --changed origin/main
                                              Check every module whose exercise
                                              files changed since a Git ref
    python tools/check.py --course            Check the course itself (CI)

A check has two stages:

1. Parse. Every RDF file (.ttl, .trig, .nt, .jsonld) and every SPARQL file
   (.rq, .ru) in the module must parse. A syntax error is reported with the
   file and the line.
2. Validate. The files in the target folder (by default `exercise/`) are loaded
   into one graph and checked against everything in `checks/`:
   - SHACL shapes, which pySHACL runs against the graph
   - expected graphs, named like `F2_catalogue.expected.nt`, which the graph
     must equal exactly, apart from the names of blank nodes. With `.hidden`
     in the name, as in `F4_inferred.hidden.expected.ttl`, the checker counts
     the missing triples instead of listing them.
   - `style.txt`, with rules about how the Turtle text is written
   - expected query results, such as `q1_services.expected.tsv` for the
     query `q1_services.rq`. The checker runs the query against the module's
     `examples/` graph and compares the rows. `.ordered` in the name makes the
     order count, and `.expected.txt` holds the answer to an ASK query.
     `NAME.construct.expected.ttl` holds the graph that a CONSTRUCT query
     makes, and `NAME.update.expected.ttl` holds the examples graph after the
     update `NAME.ru` has run.
   - shape cases in `checks/cases/`, for an exercise in which the learner
     writes SHACL shapes. Every `good_*.ttl` must pass the shapes in the
     target folder, and every `bad_*.ttl` must fail them where its
     `# expect:` lines say.
   - `include.txt`, which names case-study data and shapes to add, so that
     an exercise that extends the case study follows its rules too
   - `scripts.txt`, for an exercise in which the learner writes Python. Each
     line runs one script from the target folder and states its expected
     exit status and output.

A violation fails the check. A warning or an informational result is printed,
but does not fail it.

In course mode, every module must parse, every solution must pass its checks,
and every exercise must fail them, so that no exercise starts out solved.

The exit status is 0 if every check passes and 1 otherwise.
"""

from __future__ import annotations

import argparse
import pathlib
import re
import subprocess
import sys
from dataclasses import dataclass, field

import pyshacl
import query as sparql  # tools/query.py
from rdflib import Graph, Namespace
from rdflib.compare import graph_diff, to_isomorphic
from rdflib.plugins.sparql import prepareQuery
from rdflib.plugins.sparql.parser import parseUpdate
from rdfio import (  # tools/rdfio.py
    SPDX_SHAPES, bind_known_prefixes, node_name, ontology_of, parse_into, read_configurations, shacl_path,
    short_message, top_level_results, with_graph,
)

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
PART_DIRS = ("part1-fundamentals", "part2-software-design")

RDF_FORMATS = {".ttl": "turtle", ".trig": "trig", ".nt": "nt", ".nq": "nquads", ".jsonld": "json-ld"}
SPARQL_SUFFIXES = {".rq", ".ru"}
TARGETS = ("exercise", "solution", "examples")

SH = Namespace("http://www.w3.org/ns/shacl#")


@dataclass
class Result:
    """The outcome of checking one target folder against its shapes."""

    parse_errors: list[str] = field(default_factory=list)
    violations: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return not self.parse_errors and not self.violations


# ----------------------------------------------------------------------------
# Finding modules and files
# ----------------------------------------------------------------------------
def all_modules() -> list[pathlib.Path]:
    """Every module folder, such as part1-fundamentals/F0-setup, in order."""
    modules = []
    for part in PART_DIRS:
        part_dir = REPO_ROOT / part
        if part_dir.is_dir():
            modules += sorted(p for p in part_dir.iterdir() if p.is_dir() and p.name[:1] in "FS")
    return modules


def find_module(name: str) -> pathlib.Path:
    """Resolve a module name such as "F0" or "s4" to its folder."""
    prefix = name.upper() + "-"
    matches = [m for m in all_modules() if m.name.upper().startswith(prefix)]
    if not matches:
        known = ", ".join(m.name.split("-")[0] for m in all_modules())
        sys.exit(f"No module named {name}. Known modules: {known}")
    return matches[0]


def files_in(folder: pathlib.Path, suffixes) -> list[pathlib.Path]:
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.rglob("*") if p.is_file() and p.suffix in suffixes)


def relative(path: pathlib.Path) -> str:
    return str(path.relative_to(REPO_ROOT))


# ----------------------------------------------------------------------------
# Stage 1: parse
# ----------------------------------------------------------------------------
def parse_rdf(path: pathlib.Path, graph: Graph) -> str | None:
    """Parse one RDF file into `graph`. Return an error message, or None."""
    try:
        parse_into(graph, path, RDF_FORMATS[path.suffix])
    except Exception as error:  # rdflib raises several exception types
        why = getattr(error, "_why", None)
        line = getattr(error, "lines", None)
        if why is not None and line is not None:
            return f"{relative(path)}:{line + 1}: syntax error: {why}"
        return f"{relative(path)}: syntax error: {error}"
    return None


def parse_sparql(path: pathlib.Path) -> str | None:
    """Parse one SPARQL query (.rq) or update (.ru). Return an error, or None."""
    text = path.read_text(encoding="utf-8")
    try:
        if path.suffix == ".rq":
            prepareQuery(text)
        else:
            parseUpdate(text)
    except Exception as error:
        return f"{relative(path)}: SPARQL syntax error: {error}"
    return None


def parse_module(module: pathlib.Path) -> list[str]:
    """Parse every RDF and SPARQL file in a module. Return the errors."""
    errors = []
    for path in files_in(module, RDF_FORMATS):
        error = parse_rdf(path, Graph())
        if error:
            errors.append(error)
    for path in files_in(module, SPARQL_SUFFIXES):
        error = parse_sparql(path)
        if error:
            errors.append(error)
    return errors


# ----------------------------------------------------------------------------
# Stage 2: validate
# ----------------------------------------------------------------------------
def is_expected(path: pathlib.Path) -> bool:
    """An expected graph is named like F2_catalogue.expected.nt.

    F4_inferred.hidden.expected.ttl is an expected graph whose missing triples
    the checker counts but does not list.
    """
    return ".expected" in path.suffixes


def load(paths: list[pathlib.Path]) -> tuple[Graph, list[str]]:
    graph = Graph()
    errors = []
    for path in paths:
        error = parse_rdf(path, graph)
        if error:
            errors.append(error)
    return graph, errors


def describe(report: Graph, result, data: Graph | None = None) -> str:
    """One line for one SHACL validation result."""
    focus = report.value(result, SH.focusNode)
    path = report.value(result, SH.resultPath)
    messages = sorted(short_message(str(m)) for m in report.objects(result, SH.resultMessage))
    if focus is None:
        node = "?"
    elif data is not None:
        node = node_name(data, focus)
    else:
        node = report.namespace_manager.normalizeUri(focus)
    where = f"{node} {shacl_path(report, path)}" if path is not None else node
    return f"{where}: {'; '.join(messages) or 'constraint not met'}"


def first_line(error: Exception) -> str:
    """The first line of an error message, without the reference URL that pySHACL adds."""
    return str(error).strip().splitlines()[0] if str(error).strip() else type(error).__name__


def run_shapes(data: Graph, shapes: Graph, result: Result) -> None:
    bind_known_prefixes(shapes)
    for prefix, namespace in shapes.namespaces():
        if prefix and not any(p == prefix for p, _ in data.namespaces()):
            data.bind(prefix, namespace, override=False)
    # Share the data graph's prefixes with the report, so that results print
    # as ex:greeter rather than as full IRIs.
    for prefix, namespace in data.namespaces():
        shapes.bind(prefix, namespace, override=False)
    try:
        _, report, text = pyshacl.validate(
            data,
            shacl_graph=shapes,
            ont_graph=ontology_of(shapes),
            inference="none",
            allow_warnings=True,
            advanced=True,
        )
    except Exception as error:  # a shape that pySHACL cannot load, such as a bad sh:closed
        report = first_line(error)
    if not isinstance(report, Graph):  # pySHACL could not use the shapes at all
        result.parse_errors.append(f"pySHACL cannot use the shapes: {report}")
        return
    for prefix, namespace in data.namespaces():
        report.bind(prefix, namespace, override=False)
    for item in top_level_results(report, SH.Violation):
        result.violations.append(describe(report, item, data))
    for severity in (SH.Warning, SH.Info):
        for item in top_level_results(report, severity):
            result.warnings.append(describe(report, item, data))


MAX_DIFF_LINES = 8


def compare_graphs(data: Graph, expected: Graph, result: Result, hide_missing: bool, place: str = "your file") -> None:
    """The target must hold exactly the expected triples.

    With hide_missing, the checker counts the missing triples instead of
    listing them, so that a prediction exercise does not give away its answer.
    """
    iso_data, iso_expected = to_isomorphic(data), to_isomorphic(expected)
    if iso_data == iso_expected:
        return
    # Print the differences with the expected graph's prefixes too, in case
    # the learner's file does not declare them yet.
    for prefix, namespace in expected.namespaces():
        if prefix:
            data.bind(prefix, namespace, override=True, replace=True)
    _, only_data, only_expected = graph_diff(iso_data, iso_expected)
    if hide_missing and len(only_expected):
        count = len(only_expected)
        result.violations.append(f"missing: {count} expected triple{'s are' if count != 1 else ' is'} not in {place} yet")
        only_expected = Graph()
    for label, graph in (("missing triple", only_expected), ("extra triple", only_data)):
        lines = sorted(" ".join(sparql.short(term, data) for term in triple) for triple in graph)
        for line in lines[:MAX_DIFF_LINES]:
            result.violations.append(f"{label}: {line} .")
        if len(lines) > MAX_DIFF_LINES:
            result.violations.append(f"{label}: ... and {len(lines) - MAX_DIFF_LINES} more")


def load_style_rules(path: pathlib.Path) -> list[tuple[str, str, str]]:
    """Read style.txt: one rule per line, written as `rule | argument | message`."""
    rules = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.lstrip().startswith("#"):
            rule, argument, message = (part.strip() for part in line.split("|", 2))
            rules.append((rule, argument, message))
    return rules


DECLARATION = re.compile(r"\s*(@prefix|@base|prefix|base)\b", re.IGNORECASE)


def natural_key(text: str) -> list:
    """Sort "file:9" before "file:10", and "... and 5 more" after the lines it follows."""
    text = text.replace("... and ", "\uffff")
    return [int(part) if part.isdigit() else part for part in re.split(r"(\d+)", text)]


def statement_subject(line: str) -> str | None:
    """The subject of a line that starts a Turtle statement, or None."""
    if not line or line[0].isspace() or line.startswith("#") or DECLARATION.match(line):
        return None
    token = line.split()[0]
    return None if token in {".", "]", ")", "[", "("} else token


def check_style(paths: list[pathlib.Path], rules, result: Result) -> None:
    for path in paths:
        if path.suffix != ".ttl":
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        for rule, argument, message in rules:
            if rule == "forbid":
                for number, line in enumerate(lines, start=1):
                    if DECLARATION.match(line):
                        continue  # a prefix declaration holds the full IRI by design
                    # A # starts a comment at the start of a line or after a space.
                    # Elsewhere it is part of an IRI, such as ns#catalogue.
                    code = re.split(r"(?:^|\s)#", line, maxsplit=1)[0]
                    if argument in code:
                        result.violations.append(f"{relative(path)}:{number}: {message}")
                        break
            elif rule == "one-statement-per-subject":
                starts: dict[str, list[int]] = {}
                for number, line in enumerate(lines, start=1):
                    subject = statement_subject(line)
                    if subject is not None:
                        starts.setdefault(subject, []).append(number)
                for subject, numbers in starts.items():
                    if len(numbers) > 1:
                        shown = ", ".join(str(n) for n in numbers[:6]) + (", ..." if len(numbers) > 6 else "")
                        result.violations.append(
                            f"{relative(path)}:{numbers[0]}: {subject} starts {len(numbers)} statements "
                            f"(lines {shown}). {message}"
                        )
            else:
                result.parse_errors.append(f"style.txt: unknown rule {rule!r}")


QUERY_RESULT_SUFFIXES = {".tsv", ".txt"}


def is_graph_result(path: pathlib.Path) -> bool:
    """NAME.construct.expected.ttl or NAME.update.expected.ttl: the graph that a query makes."""
    return is_expected(path) and (".construct" in path.suffixes or ".update" in path.suffixes)


def query_result_files(checks: pathlib.Path) -> list[pathlib.Path]:
    """Expected results of the queries and updates in the target folder.

    - NAME.expected.tsv: the rows of the SELECT query NAME.rq
    - NAME.expected.txt: the answer (true or false) of the ASK query NAME.rq
    - NAME.construct.expected.ttl: the graph that the CONSTRUCT query NAME.rq makes
    - NAME.update.expected.ttl: the examples graph after the update NAME.ru
    """
    if not checks.is_dir():
        return []
    return sorted(
        p for p in checks.iterdir()
        if is_expected(p) and (p.suffix in QUERY_RESULT_SUFFIXES or is_graph_result(p))
    )


def copy_graph(source: Graph) -> Graph:
    graph = Graph()
    for triple in source:
        graph.add(triple)
    for prefix, namespace in source.namespaces():
        graph.bind(prefix, namespace)
    return graph


def compare_result_graph(where: str, made: Graph, expected_path: pathlib.Path, result: Result) -> None:
    expected, errors = load([expected_path])
    if errors:
        result.parse_errors += errors
        return
    found = Result()
    compare_graphs(made, expected, found, hide_missing=True, place="the result")
    result.violations += [f"{where}: {line}" for line in found.violations]


def show_row(row, graph: Graph) -> str:
    return "  ".join(sparql.short(term, graph) or "(unbound)" for term in row)


def check_queries(module: pathlib.Path, target: str, result: Result) -> None:
    """Run each query in the target folder against the module's examples graph.

    checks/q1_services.expected.tsv holds the expected results of
    q1_services.rq. With .ordered in the name, the order of the rows counts.
    """
    data, errors = load(files_in(module / "examples", RDF_FORMATS))
    if errors:
        result.parse_errors += errors
        return
    for expected_path in query_result_files(module / "checks"):
        name = expected_path.name.split(".")[0]
        is_update = ".update" in expected_path.suffixes
        query_path = module / target / f"{name}{'.ru' if is_update else '.rq'}"
        where = relative(query_path)
        if not query_path.is_file():
            result.violations.append(f"{where}: write this {'update' if is_update else 'query'}")
            continue
        text = query_path.read_text(encoding="utf-8")
        graph = copy_graph(data)
        sparql.bind_query_prefixes(graph, text)

        if is_update:
            try:
                graph.update(text)
            except Exception as error:
                result.violations.append(f"{where}: the update does not run: {error}")
                continue
            compare_result_graph(where, graph, expected_path, result)
            continue

        try:
            answer = sparql.run(text, graph)
        except Exception as error:
            result.violations.append(f"{where}: the query does not run: {error}")
            continue

        if is_graph_result(expected_path):
            if answer.kind != "GRAPH":
                result.violations.append(f"{where}: write a CONSTRUCT query, which makes a graph")
            else:
                for prefix, namespace in graph.namespaces():
                    answer.graph.bind(prefix, namespace, override=False)
                compare_result_graph(where, answer.graph, expected_path, result)
            continue

        if expected_path.suffix == ".txt":
            expected = expected_path.read_text(encoding="utf-8").strip() == "true"
            if answer.kind != "ASK":
                result.violations.append(f"{where}: write an ASK query, which answers true or false")
            elif answer.boolean != expected:
                result.violations.append(f"{where}: the answer is {str(answer.boolean).lower()}, but it should be "
                                         f"{str(expected).lower()}")
            continue

        expected = sparql.from_tsv(expected_path.read_text(encoding="utf-8"))
        if answer.kind != "SELECT":
            result.violations.append(f"{where}: write a SELECT query")
            continue
        if set(answer.variables) != set(expected.variables):
            want = " ".join(f"?{v}" for v in expected.variables)
            got = " ".join(f"?{v}" for v in answer.variables) or "nothing"
            result.violations.append(f"{where}: select the variables {want} (the query selects {got})")
            continue
        order = [answer.variables.index(v) for v in expected.variables]
        rows = [tuple(row[i] for i in order) for row in answer.rows]

        if sorted(map(repr, rows)) != sorted(map(repr, expected.rows)):
            missing, extra = list(expected.rows), []
            for row in rows:
                if row in missing:
                    missing.remove(row)
                else:
                    extra.append(row)
            summary = f"{where}: {len(rows)} row{'s' if len(rows) != 1 else ''}, but there should be {len(expected.rows)}"
            if len(set(rows)) < len(rows):
                summary += ". Some rows repeat, so try DISTINCT"
            result.violations.append(summary if len(rows) != len(expected.rows) else f"{where}: the rows are not right")
            # Count the missing rows instead of listing them, which would give
            # away the answer. The extra rows show what the query gets wrong.
            if missing and rows:
                result.violations.append(f"{where}: {len(missing)} expected row{'s are' if len(missing) != 1 else ' is'} missing")
            for row in extra[:5]:
                result.violations.append(f"{where}: extra row: {show_row(row, graph)}")
        elif ".ordered" in expected_path.suffixes and rows != expected.rows:
            result.violations.append(f"{where}: the rows are right, but in the wrong order. Check ORDER BY")


EXPECT_LINE = re.compile(r"^#\s*expect:\s*(\S+)(?:\s+(\S+))?\s*$", re.MULTILINE)
WHY_LINE = re.compile(r"^#\s*why:\s*(.+?)\s*$", re.MULTILINE)


def violations_of(data: Graph, shapes: Graph) -> list[tuple]:
    """Run shapes on data. Return (focus, path, description) for each violation."""
    shapes = copy_graph(shapes)
    for prefix, namespace in data.namespaces():
        shapes.bind(prefix, namespace, override=False)
    try:
        _, report, _ = pyshacl.validate(data, shacl_graph=shapes, inference="none", allow_warnings=True, advanced=True)
    except Exception as error:  # a shape that pySHACL cannot load, such as a bad sh:closed
        raise ValueError(first_line(error)) from error
    if not isinstance(report, Graph):  # pySHACL could not use the shapes at all
        raise ValueError(str(report))
    for prefix, namespace in data.namespaces():
        report.bind(prefix, namespace, override=False)
    return [
        (report.value(item, SH.focusNode), report.value(item, SH.resultPath), describe(report, item, data))
        for item in top_level_results(report, SH.Violation)
    ]


def check_shape_cases(cases: pathlib.Path, shapes: Graph, result: Result) -> None:
    """Test the learner's shapes against small graphs in checks/cases/.

    Every good_*.ttl must pass the shapes. Every bad_*.ttl must fail them. A bad
    case says where with one or more lines such as `# expect: ex:search ex:ownedBy`
    (a focus node and, if the rule is about one property, its path), and says
    what is wrong with a line such as `# why: the search service has no owner`.
    """
    if len(shapes) == 0:
        result.violations.append("write your shapes: the target folder has no triples yet")
        return
    for case in files_in(cases, RDF_FORMATS):
        graph, errors = load([case])
        if errors:
            result.parse_errors += errors
            continue
        try:
            found = violations_of(graph, shapes)
        except ValueError as error:
            result.parse_errors.append(f"pySHACL cannot use your shapes: {error}")
            return
        if case.name.startswith("good"):
            for _, _, text in found[:3]:
                result.violations.append(f"{case.name}: your shapes reject good data: {text}")
            continue
        source = case.read_text(encoding="utf-8")
        why = WHY_LINE.search(source)
        reason = why.group(1) if why else "this graph has a mistake"
        expects = EXPECT_LINE.findall(source)
        if not expects:
            result.parse_errors.append(f"{relative(case)}: a bad case needs an `# expect:` line")
            continue
        for focus_name, path_name in expects:
            focus = graph.namespace_manager.expand_curie(focus_name)
            path = graph.namespace_manager.expand_curie(path_name) if path_name else None
            if not any(f == focus and (path is None or p == path) for f, p, _ in found):
                where = f"{focus_name} {path_name}".strip()
                result.violations.append(f"{case.name}: your shapes accept a mistake at {where}: {reason}")


SCRIPT_TIMEOUT = 60  # seconds


def load_script_runs(path: pathlib.Path) -> list[tuple[str, list[str], list[str], str]]:
    """Read scripts.txt: one run per line, written as `script | arguments | expectations | why`.

    The arguments are paths relative to the module folder. The expectations are
    separated by semicolons: `exit N`, `stdout FILE` (the exact output) and
    `contains TEXT` (text that the output must include).
    """
    runs = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        parts = [part.strip() for part in line.split("|")]
        script, arguments, expectations = parts[0], parts[1].split(), [e.strip() for e in parts[2].split(";")]
        why = parts[3] if len(parts) > 3 else ""
        runs.append((script, arguments, [e for e in expectations if e], why))
    return runs


def check_scripts(module: pathlib.Path, target: str, result: Result) -> None:
    """Run the learner's scripts as checks/scripts.txt says, and compare the results."""
    for script, arguments, expectations, why in load_script_runs(module / "checks" / "scripts.txt"):
        script_path = module / target / script
        where = relative(script_path)
        if not script_path.is_file():
            result.violations.append(f"{where}: write this script")
            continue
        label = f"{where} {' '.join(pathlib.Path(a).name for a in arguments)}".rstrip()
        try:
            run = subprocess.run(
                [sys.executable, str(script_path), *(str(module / a) for a in arguments)],
                cwd=REPO_ROOT, capture_output=True, text=True, timeout=SCRIPT_TIMEOUT,
            )
        except subprocess.TimeoutExpired:
            result.violations.append(f"{label}: the script did not finish within {SCRIPT_TIMEOUT} seconds")
            continue
        reason = f" ({why})" if why else ""
        # An uncaught exception also exits with status 1, so look for the
        # traceback whatever the status is.
        if "Traceback (most recent call last)" in run.stderr:
            last = run.stderr.strip().splitlines()[-1]
            result.violations.append(f"{label}: the script stopped with an error: {last}")
            continue
        for expectation in expectations:
            kind, _, value = expectation.partition(" ")
            if kind == "exit" and run.returncode != int(value):
                result.violations.append(f"{label}: exit status {run.returncode}, but it should be {value}{reason}")
            elif kind == "contains" and value not in run.stdout + run.stderr:
                result.violations.append(f"{label}: the output should mention {value}{reason}")
            elif kind == "stdout":
                want = (module / value).read_text(encoding="utf-8").rstrip().splitlines()
                got = run.stdout.rstrip().splitlines()
                if got != want:
                    for number, (a, b) in enumerate(zip(got + [""] * len(want), want + [""] * len(got)), start=1):
                        if a != b:
                            result.violations.append(
                                f"{label}: output line {number} is {a!r}, but it should be {b!r}{reason}")
                            break
            elif kind not in ("exit", "contains", "stdout"):
                result.parse_errors.append(f"scripts.txt: unknown expectation {expectation!r}")


def load_includes(checks: pathlib.Path) -> tuple[list[pathlib.Path], list[pathlib.Path], list[pathlib.Path]]:
    """Read checks/include.txt: the case-study data and shapes that an exercise builds on.

    Each line is `data: PATH`, `shapes: PATH` or `variants: PATH`, with a path
    from the repository root to a file or a folder. The data joins the exercise
    graph, and the shapes join the module's shapes, so an exercise that extends
    the case study must also follow the case study's rules.

    A `variants:` file holds named graphs, one for each configuration. With a
    `variants:` line, the checker applies the included shapes to each
    configuration on its own: every triple outside a named graph, plus one
    named graph. The named graphs in the exercise count as configurations too.
    The module's own shapes apply to everything at once.
    """
    data, shapes, variants = [], [], []
    path = checks / "include.txt"
    if not path.is_file():
        return data, shapes, variants
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        kind, _, name = (part.strip() for part in line.partition(":"))
        target = REPO_ROOT / name
        files = files_in(target, RDF_FORMATS) if target.is_dir() else [target]
        {"data": data, "shapes": shapes, "variants": variants}[kind].extend(files)
    return data, shapes, variants


def run_shapes_on_each_configuration(base: Graph, named: dict, shapes: Graph, result: Result) -> None:
    """Apply the shapes to each configuration on its own.

    A result that every configuration has prints once, as it is. A result
    that only some configurations have names them.
    """
    if not named:
        run_shapes(base, shapes, result)
        return
    found: dict[str, dict[str, list[str]]] = {"violations": {}, "warnings": {}}
    for name in sorted(named):
        data = with_graph(base, named[name])
        part = Result()
        run_shapes(data, shapes, part)
        where = data.namespace_manager.normalizeUri(name)
        result.parse_errors += part.parse_errors
        for kind in found:
            for line in set(getattr(part, kind)):
                found[kind].setdefault(line, []).append(where)
    for kind, lines in found.items():
        for line, places in lines.items():
            prefix = "" if len(places) == len(named) else f"in {', '.join(places)}: "
            getattr(result, kind).append(prefix + line)


def check_configurations(data_files, include_data, include_variants, own_shapes, include_shapes,
                         result: Result) -> None:
    """The checks of an exercise that adds to a case study with configurations."""
    files = include_data + include_variants + data_files
    everything, errors = load(files)
    own, own_errors = load(own_shapes)
    case, case_errors = load(include_shapes)
    result.parse_errors += errors + own_errors + case_errors
    if result.parse_errors:
        return
    if len(own):
        run_shapes(everything, own, result)
    if len(case):
        base, named = read_configurations(files)
        run_shapes_on_each_configuration(base, named, case, result)


def validate(module: pathlib.Path, target: str) -> Result:
    """Validate the target folder against everything in checks/.

    checks/ can hold SHACL shapes, expected graphs (*.expected.*) and style
    rules (style.txt). Each kind is optional, but there must be at least one.
    """
    result = Result()
    checks = module / "checks"
    data_files = files_in(module / target, RDF_FORMATS)
    cases = checks / "cases"
    # Only the files directly in checks/ are shapes or expected graphs. The
    # folders below it hold test data, such as the shape cases of F7 and the
    # script runs of F9.
    check_files = [p for p in files_in(checks, RDF_FORMATS) if p.parent == checks]
    data, errors = load(data_files)
    expected_files = [p for p in check_files if is_expected(p) and not is_graph_result(p)]
    include_data, include_shapes, include_variants = load_includes(checks)
    shapes, shape_errors = load([p for p in check_files if not is_expected(p)] + include_shapes)
    expected, expected_errors = load(expected_files)
    result.parse_errors = errors + shape_errors + expected_errors
    if result.parse_errors:
        return result

    style_file = checks / "style.txt"
    has_expected = bool(expected_files)
    has_queries = bool(query_result_files(checks))
    has_cases = cases.is_dir()
    has_scripts = (checks / "scripts.txt").is_file()
    if not (len(shapes) or has_expected or style_file.is_file() or has_queries or has_cases or has_scripts):
        result.parse_errors.append(f"{relative(module)}: nothing to check in checks/")
        return result

    if include_variants:
        check_configurations(data_files, include_data, include_variants,
                             [p for p in check_files if not is_expected(p)], include_shapes, result)
    elif len(shapes):
        if include_data:
            context, context_errors = load(include_data)
            result.parse_errors += context_errors
            for triple in data:
                context.add(triple)
            for prefix, namespace in data.namespaces():
                context.bind(prefix, namespace, override=True)
            run_shapes(context, shapes, result)
        else:
            run_shapes(data, shapes, result)
    if has_expected:
        hide = any(".hidden" in p.suffixes for p in expected_files)
        compare_graphs(data, expected, result, hide_missing=hide)
    if style_file.is_file():
        check_style(data_files, load_style_rules(style_file), result)
    if has_queries:
        check_queries(module, target, result)
    if has_cases:
        check_shape_cases(cases, data, result)
    if has_scripts:
        check_scripts(module, target, result)

    # Two constraints in one property shape can fail with the same message.
    result.violations = sorted(set(result.violations), key=natural_key)
    result.warnings = sorted(set(result.warnings), key=natural_key)
    return result


# ----------------------------------------------------------------------------
# Reporting
# ----------------------------------------------------------------------------
def print_result(module: pathlib.Path, target: str, result: Result) -> None:
    label = f"{module.name}, {target}"
    for line in result.parse_errors:
        print(f"  error    {line}")
    for line in result.violations:
        print(f"  fail     {line}")
    for line in result.warnings:
        print(f"  warning  {line}")
    if result.passed:
        print(f"PASS  {label}")
    else:
        count = len(result.parse_errors) + len(result.violations)
        print(f"FAIL  {label}: {count} problem{'s' if count != 1 else ''}")


def check_one(module: pathlib.Path, target: str) -> bool:
    errors = parse_module(module)
    if errors:
        print_result(module, target, Result(parse_errors=errors))
        return False
    result = validate(module, target)
    print_result(module, target, result)
    return result.passed


CASE_STUDY = REPO_ROOT / "part2-software-design" / "parcelhub"


def check_case_study() -> bool:
    """The ParcelHub graph parses, and its data conforms to its shapes."""
    errors = parse_module(CASE_STUDY)
    result = Result(parse_errors=errors)
    sboms = files_in(CASE_STUDY / "sbom", RDF_FORMATS) if (CASE_STUDY / "sbom").is_dir() else []
    variants = files_in(CASE_STUDY / "variants", RDF_FORMATS) if (CASE_STUDY / "variants").is_dir() else []
    if not errors:
        files = files_in(CASE_STUDY / "data", RDF_FORMATS) + sboms + variants
        _, data_errors = load(files)
        shapes, shape_errors = load(files_in(CASE_STUDY / "shapes", RDF_FORMATS))
        result.parse_errors += data_errors + shape_errors
        if not result.parse_errors and len(shapes):
            base, named = read_configurations(files)
            run_shapes_on_each_configuration(base, named, shapes, result)
    ok = report_case_study(result, "the case study conforms to its shapes")

    # The SBOM follows the shapes that SPDX publishes with its model.
    if sboms and not errors:
        spdx = Result()
        sbom, spdx.parse_errors = load(sboms)
        shapes, shape_errors = load([SPDX_SHAPES])
        spdx.parse_errors += shape_errors
        if not spdx.parse_errors:
            run_shapes(sbom, shapes, spdx)
        ok &= report_case_study(spdx, "the SBOM conforms to the SPDX 3.0.1 shapes")
    return ok


def report_case_study(result: Result, claim: str) -> bool:
    for line in result.parse_errors:
        print(f"  error    {line}")
    for line in sorted(set(result.violations), key=natural_key):
        print(f"  fail     {line}")
    for line in sorted(set(result.warnings), key=natural_key):
        print(f"  warning  {line}")
    print(f"{'PASS' if result.passed else 'FAIL'}  parcelhub, {claim}")
    return result.passed


def check_course() -> bool:
    """Every module parses, every solution passes, every exercise fails."""
    ok = True
    if CASE_STUDY.is_dir():
        ok &= check_case_study()
    for module in all_modules():
        errors = parse_module(module)
        if errors:
            print_result(module, "parse", Result(parse_errors=errors))
            ok = False
            continue
        if not (module / "checks").is_dir():
            print(f"PASS  {module.name}, parse (no checks)")
            continue

        solution = validate(module, "solution")
        print_result(module, "solution", solution)
        ok &= solution.passed

        exercise = validate(module, "exercise")
        if exercise.parse_errors:
            print_result(module, "exercise", exercise)
            ok = False
        elif exercise.passed:
            print(f"FAIL  {module.name}, exercise: passes already, so there is nothing to do")
            ok = False
        else:
            print(f"PASS  {module.name}, exercise fails as it should ({len(exercise.violations)} to fix)")
    return ok


def changed_modules(base: str) -> list[pathlib.Path]:
    """Modules with exercise files that changed between `base` and HEAD."""
    output = subprocess.run(
        ["git", "diff", "--name-only", f"{base}...HEAD"],
        cwd=REPO_ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    changed = {REPO_ROOT / line for line in output.splitlines()}
    return [m for m in all_modules() if any(m / "exercise" in p.parents for p in changed)]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("module", nargs="?", help="a module name, such as F0 or S4")
    parser.add_argument("--target", choices=TARGETS, default="exercise", help="the folder to validate")
    parser.add_argument("--course", action="store_true", help="check the whole course (for CI)")
    parser.add_argument("--changed", metavar="REF", help="check the modules whose exercises changed since REF")
    args = parser.parse_args()

    if args.course:
        return 0 if check_course() else 1
    if args.changed:
        modules = changed_modules(args.changed)
        if not modules:
            print("No exercise files changed.")
            return 0
        return 0 if all([check_one(m, "exercise") for m in modules]) else 1
    if not args.module:
        parser.error("give a module name, --changed or --course")
    return 0 if check_one(find_module(args.module), args.target) else 1


if __name__ == "__main__":
    sys.exit(main())
