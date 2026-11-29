"""Test the course tools against the course's own examples.

Usage, from the repository root:

    python tools/selftest.py

The course CI runs this after `check.py --course`. It catches a change in a
library, such as a new version of owlrl that infers something different,
before the change reaches a learner as a wrong answer.
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import shlex
import shutil
import subprocess
import sys
import tempfile

from rdflib import Graph
from rdflib.compare import isomorphic

ROOT = pathlib.Path(__file__).resolve().parent.parent
F2 = ROOT / "part1-fundamentals/F2-turtle"
F4 = ROOT / "part1-fundamentals/F4-open-world"
F5 = ROOT / "part1-fundamentals/F5-sparql-queries"
F6 = ROOT / "part1-fundamentals/F6-sparql-construct-update"
F7 = ROOT / "part1-fundamentals/F7-shacl"
F8 = ROOT / "part1-fundamentals/F8-json-ld-and-graphs"
F9 = ROOT / "part1-fundamentals/F9-automation"
S2 = ROOT / "part2-software-design/S2-context-and-use-cases"
S5 = ROOT / "part2-software-design/S5-interfaces-and-data"
S7 = ROOT / "part2-software-design/S7-deployment-and-variants"
S9 = ROOT / "part2-software-design/S9-capstone"
CASE = ROOT / "part2-software-design/parcelhub"

sys.path.insert(0, str(ROOT / "tools"))
import check  # noqa: E402  (tools/check.py)


def run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, *args], cwd=ROOT, capture_output=True, text=True)


def test_f2_examples_hold_the_same_graph() -> None:
    result = run("tools/triples.py", "--same", str(F2 / "examples/F2_service.ttl"), str(F2 / "examples/F2_service.nt"))
    assert result.returncode == 0, result.stdout


def test_f4_expected_inferences_match_the_reasoner() -> None:
    result = run("tools/infer.py", "--owl", str(F4 / "examples/F4_shop.ttl"))
    assert result.returncode == 0, result.stdout
    prefixes = "@prefix ex: <https://shop.example/ns#> .\n@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .\n"
    triples = "\n".join(line for line in result.stdout.splitlines() if line.endswith(" ."))
    inferred = Graph().parse(data=prefixes + triples, format="turtle")
    expected = Graph().parse(F4 / "checks/F4_inferred.hidden.expected.ttl")
    assert isomorphic(inferred, expected), "tools/infer.py no longer matches checks/F4_inferred.hidden.expected.ttl"


def test_f4_disjoint_example_is_a_contradiction() -> None:
    result = run("tools/infer.py", "--owl", str(F4 / "examples/F4_disjoint.ttl"))
    assert result.returncode == 1 and "contradiction" in result.stdout, result.stdout


def test_f5_expected_results_match_the_solutions() -> None:
    """query.py writes the expected results in checks/ again, from the solutions."""
    data = str(F5 / "examples/F5_shop.ttl")
    for expected_path in sorted((F5 / "checks").glob("*.expected.*")):
        name = expected_path.name.split(".")[0]
        query = str(F5 / "solution" / f"{name}.rq")
        if expected_path.suffix == ".tsv":
            result = run("tools/query.py", "--tsv", query, data)
            got, want = result.stdout.splitlines(), expected_path.read_text(encoding="utf-8").splitlines()
            if ".ordered" not in expected_path.suffixes:
                got, want = got[:1] + sorted(got[1:]), want[:1] + sorted(want[1:])
        else:
            result = run("tools/query.py", query, data)
            got, want = result.stdout.strip(), expected_path.read_text(encoding="utf-8").strip()
        assert result.returncode == 0, result.stderr
        assert got == want, f"tools/query.py no longer gives the results in {expected_path.name}"


def regenerate_command(expected_path: pathlib.Path) -> list[str]:
    """The `python tools/query.py ...` command in the comment at the top of an expected graph."""
    for line in expected_path.read_text(encoding="utf-8").splitlines():
        text = line.lstrip("#").strip()
        if text.startswith("python tools/query.py "):
            return shlex.split(text)[1:]
    raise AssertionError(f"{expected_path.name} does not say how to regenerate it")


def test_f6_expected_graphs_match_their_regenerate_commands() -> None:
    """Each command in the expected graphs of F6 still makes that graph."""
    expected_paths = sorted((F6 / "checks").glob("*.expected.ttl"))
    assert expected_paths, "F6 has no expected graphs"
    for expected_path in expected_paths:
        result = run(*regenerate_command(expected_path))
        assert result.returncode == 0, result.stderr
        try:
            made = Graph().parse(data=result.stdout, format="turtle")
        except Exception as error:
            raise AssertionError(f"the command in {expected_path.name} prints Turtle that does not parse: {error}")
        expected = Graph().parse(expected_path)
        assert isomorphic(made, expected), f"the command in {expected_path.name} no longer makes that graph"


def test_f6_update_prints_what_changed() -> None:
    """The output that the F6 README shows for F6_scale_up.ru."""
    result = run("tools/query.py", str(F6 / "examples/F6_scale_up.ru"), str(F6 / "examples/F6_shop.ttl"))
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [
        "Removed 2 triples:",
        "  ex:catalogue ex:replicas 3 .",
        "  ex:search ex:replicas 2 .",
        "Added 2 triples:",
        "  ex:catalogue ex:replicas 4 .",
        "  ex:search ex:replicas 3 .",
    ], result.stdout


def test_f6_update_does_not_change_the_files() -> None:
    data = F6 / "examples/F6_shop.ttl"
    before = hashlib.sha256(data.read_bytes()).hexdigest()
    for args in ([], ["--graph"]):
        result = run("tools/query.py", *args, str(F6 / "examples/F6_delete_where.ru"), str(data))
        assert result.returncode == 0, result.stderr
    assert hashlib.sha256(data.read_bytes()).hexdigest() == before, "tools/query.py changed the data file"


def test_check_reports_problems_with_constructs_and_updates() -> None:
    """Wrong exercise files in a temporary target folder give the right messages."""
    folder = pathlib.Path(tempfile.mkdtemp(prefix="selftest-", dir=F6))
    prefix = "PREFIX ex: <https://shop.example/ns#>\n"
    try:
        # A SELECT query where the check expects a CONSTRUCT query
        (folder / "e2_team_dependencies.rq").write_text(prefix + "SELECT * WHERE { ?s ?p ?o }\n", encoding="utf-8")
        # An update with a triple that has no object
        (folder / "e1_owner.ru").write_text(prefix + "INSERT DATA { ex:recommendations ex:ownedBy }\n",
                                            encoding="utf-8")
        # e3_migrate.ru is missing
        result = check.validate(F6, folder.name)
        where = check.relative(folder)
        assert f"{where}/e2_team_dependencies.rq: write a CONSTRUCT query, which makes a graph" in result.violations, \
            result.violations
        assert any(v.startswith(f"{where}/e1_owner.ru: the update does not run") for v in result.violations), \
            result.violations
        assert f"{where}/e3_migrate.ru: write this update" in result.violations, result.violations

        # A CONSTRUCT query without the filter: the payments team depends on itself
        (folder / "e2_team_dependencies.rq").write_text(prefix + (
            "CONSTRUCT { ?teamA ex:teamDependsOn ?teamB }\n"
            "WHERE { ?a ex:ownedBy ?teamA ; ex:dependsOn ?b . ?b ex:ownedBy ?teamB }\n"), encoding="utf-8")
        result = check.validate(F6, folder.name)
        assert (f"{where}/e2_team_dependencies.rq: extra triple: ex:paymentsTeam ex:teamDependsOn ex:paymentsTeam ."
                in result.violations), result.violations
        assert not any(v.startswith(f"{where}/e2_team_dependencies.rq: missing") for v in result.violations), \
            result.violations
    finally:
        shutil.rmtree(folder)


def test_f7_example_shapes_find_each_planted_mistake() -> None:
    result = run("tools/validate.py", "--shapes", str(F7 / "examples/F7_shapes.ttl"), str(F7 / "examples/F7_shop.ttl"))
    assert result.returncode == 1, result.stdout
    found = {tuple(line.split(": ", 1)[0].split()) for line in result.stdout.splitlines() if ": " in line}
    for expected in [
        ("info", "ex:oldReports"),
        ("violation", "ex:orderDatabase", "ex:ownedBy"),
        ("violation", "ex:paymentsTeam", "ex:lable"),
        ("violation", "ex:paymentsTeam", "rdfs:label"),
        ("warning", "ex:sessionCache", "ex:backupPolicy"),
    ]:
        assert expected in found, f"{expected} not in {sorted(found)}"


def test_check_tests_shapes_against_the_cases() -> None:
    """Wrong shapes in a temporary target folder give the right messages."""
    folder = pathlib.Path(tempfile.mkdtemp(prefix="selftest-", dir=F7))
    solution = (F7 / "solution/F7_shapes.ttl").read_text(encoding="utf-8")
    try:
        # The SPARQL rule without its production filter rejects the good case.
        no_filter = solution.replace(
            "                $this ex:lifecycle ex:production ;\n                    ex:dependsOn ?component .",
            "                $this ex:dependsOn ?component .")
        assert no_filter != solution, "the F7 solution no longer has the expected SPARQL rule"
        (folder / "F7_shapes.ttl").write_text(no_filter, encoding="utf-8")
        result = check.validate(F7, folder.name)
        assert any(v.startswith("good_shop.ttl: your shapes reject good data: ex:recommendations")
                   for v in result.violations), result.violations

        # A variable named ?service makes pySHACL reject the whole shapes graph.
        (folder / "F7_shapes.ttl").write_text(solution.replace("?component", "?service"), encoding="utf-8")
        result = check.validate(F7, folder.name)
        assert any("pySHACL cannot use your shapes" in e for e in result.parse_errors), result.parse_errors

        # No shapes at all: every bad case is accepted.
        (folder / "F7_shapes.ttl").write_text("", encoding="utf-8")
        result = check.validate(F7, folder.name)
        assert result.violations == ["write your shapes: the target folder has no triples yet"], result.violations
    finally:
        shutil.rmtree(folder)


def test_f8_json_ld_and_turtle_examples_hold_the_same_graph() -> None:
    result = run("tools/triples.py", "--same", str(F8 / "examples/F8_service.jsonld"), str(F8 / "examples/F8_service.ttl"))
    assert result.returncode == 0, result.stdout


def test_tools_read_the_named_graphs_of_a_trig_file() -> None:
    """rdflib keeps only the default graph when it reads TriG into a plain Graph."""
    trig = str(F8 / "examples/F8_sources.trig")
    result = run("tools/triples.py", trig)
    assert result.stdout.rstrip().endswith("20 triples"), result.stdout
    graph = Graph()
    check.parse_into(graph, pathlib.Path(trig), "trig")
    assert len(graph) == 20, len(graph)
    result = run("tools/query.py", str(F8 / "examples/F8_who_said.rq"), trig)
    assert result.returncode == 0 and result.stdout.rstrip().endswith("6 rows"), result.stdout


def test_f9_example_scripts_run() -> None:
    data, shapes = str(F9 / "examples/F9_shop.ttl"), str(F9 / "examples/F9_shapes.ttl")
    result = run(str(F9 / "examples/F9_load_query.py"), data)
    assert result.returncode == 0 and result.stdout.startswith("Loaded 42 triples"), result.stdout + result.stderr
    result = run(str(F9 / "examples/F9_validate.py"), shapes, data)
    assert result.returncode == 1, result.stdout + result.stderr
    assert result.stdout.splitlines()[:2] == [
        "ex:legacyBilling: A service needs exactly one owner, and the owner must be an ex:Team.",
        "ex:recommendations: A service needs exactly one owner, and the owner must be an ex:Team.",
    ], result.stdout
    result = run(str(F9 / "examples/F9_report.py"), data)
    assert result.returncode == 0 and "| Recommendations | **none** | 1 |" in result.stdout, result.stdout


def test_check_runs_scripts_and_reports_crashes() -> None:
    """A gate that crashes exits with 1 too. The checker must not count that as a pass."""
    folder = pathlib.Path(tempfile.mkdtemp(prefix="selftest-", dir=F9))
    try:
        shutil.copy(F9 / "solution/team_report.py", folder / "team_report.py")
        (folder / "gate.py").write_text("raise RuntimeError('not written yet')\n", encoding="utf-8")
        result = check.validate(F9, folder.name)
        where = check.relative(folder)
        crashes = [v for v in result.violations if "the script stopped with an error: RuntimeError" in v]
        assert len(crashes) == 4 and all(v.startswith(f"{where}/gate.py") for v in crashes), result.violations
        assert not any("team_report.py" in v for v in result.violations), result.violations

        # A gate that reads only the first file misses the second file's service.
        gate = (F9 / "solution/gate.py").read_text(encoding="utf-8")
        first_only = gate.replace("for path in sys.argv[1:]:", "for path in sys.argv[1:2]:")
        assert first_only != gate, "the F9 gate solution no longer reads sys.argv[1:]"
        (folder / "gate.py").write_text(first_only, encoding="utf-8")
        result = check.validate(F9, folder.name)
        assert result.violations == [
            f"{where}/gate.py F9_shop.ttl bad_one_owner_missing.ttl: the output should mention wishlist "
            "(read every file on the command line)"], result.violations
    finally:
        shutil.rmtree(folder)


def test_s2_exercise_follows_the_case_study_shapes() -> None:
    """include.txt adds the ParcelHub data and shapes. Paths print in SHACL path form."""
    folder = pathlib.Path(tempfile.mkdtemp(prefix="selftest-", dir=S2))
    solution = (S2 / "solution/S2_context.ttl").read_text(encoding="utf-8")
    try:
        partial = solution.replace("hub:parcelHub ph:hasInterface hub:buildingPortal .\n", "")
        assert partial != solution, "the S2 solution no longer attaches the building portal"
        (folder / "S2_context.ttl").write_text(partial, encoding="utf-8")
        result = check.validate(S2, folder.name)
        assert result.violations == [
            "hub:buildingPortal ^ph:hasInterface: An external interface belongs to a system: "
            "some ph:System must have it as ph:hasInterface."], result.violations
    finally:
        shutil.rmtree(folder)


def test_s5_sample_messages_and_contracts() -> None:
    """The sample JSON-LD messages read through their contexts, and the contracts judge them."""
    shapes = str(CASE / "shapes/PH04_Messages.shapes.ttl")
    for name in ("booking-request", "booking-response", "parcel-info"):
        result = run("tools/validate.py", "--shapes", shapes, str(CASE / f"examples/{name}.jsonld"))
        assert result.returncode == 0, name + ": " + result.stdout + result.stderr
    result = run("tools/validate.py", "--shapes", shapes, str(CASE / "examples/parcel-info-broken.jsonld"))
    assert result.returncode == 1, result.stdout
    assert result.stdout.splitlines()[:3] == [
        "violation [a api:ParcelInfo] api:lockerId: Parcel information needs one lockerId.",
        "violation [a api:ParcelInfo] api:parcelState: The state is announced, inLocker, collected, expired or returned.",
        "violation [a api:ParcelInfo] api:recipientName: Parcel information has only bookingId, lockerId and parcelState.",
    ], result.stdout


def test_check_reports_shapes_that_pyshacl_cannot_load() -> None:
    """pySHACL raises an exception for some bad shapes, such as sh:ignoredProperties without sh:closed."""
    folder = pathlib.Path(tempfile.mkdtemp(prefix="selftest-", dir=S5))
    solution = (S5 / "solution/S5_cancellation.ttl").read_text(encoding="utf-8")
    try:
        broken = solution.replace("    sh:closed true ;\n", "")
        assert broken != solution, "the S5 solution no longer has closed shapes"
        (folder / "S5_cancellation.ttl").write_text(broken, encoding="utf-8")
        result = check.validate(S5, folder.name)
        assert any("pySHACL cannot use your shapes: ClosedConstraintComponent" in e for e in result.parse_errors), \
            result.parse_errors
    finally:
        shutil.rmtree(folder)


S6_BROKEN = """\
@prefix ph:   <https://parcelhub.example/ns#> .
@prefix hub:  <https://parcelhub.example/id/> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
hub:compartmentLifecycle ph:hasState hub:compartmentLost, hub:compartmentStuck .
hub:compartmentLost a ph:State ; rdfs:label "Lost"@en ;
    ph:transition [ ph:trigger hub:doorClosed ; ph:after 2 ; ph:to hub:compartmentAvailable ] .
hub:compartmentStuck a ph:State ; rdfs:label "Stuck"@en .
hub:compartmentOccupied ph:transition [ ph:after 4 ; ph:to hub:compartmentStuck ] , [ ph:after 8 ; ph:to hub:compartmentAvailable ] .
hub:doorJammed a ph:Event ; rdfs:label "Door jammed"@en ; ph:raisedBy hub:doorDriver ;
    ph:receivedBy hub:bookingService ; ph:canOccurIn hub:compartmentDepositing .
"""


def test_s6_behaviour_rules_find_each_gap() -> None:
    """The behaviour shapes find each planted gap. A transition, a blank node with no type, is named by its state."""
    folder = pathlib.Path(tempfile.mkdtemp(prefix="selftest-"))
    try:
        (folder / "broken.ttl").write_text(S6_BROKEN, encoding="utf-8")
        data = sorted(str(f) for f in (CASE / "data").glob("*.ttl"))
        result = run("tools/validate.py", "--shapes", str(CASE / "shapes/PH05_Behaviour.shapes.ttl"),
                     *data, str(folder / "broken.ttl"))
        assert result.returncode == 1, result.stdout + result.stderr
        assert result.stdout.splitlines()[:-2] == [
            "violation [ph:transition of hub:compartmentLost]: "
            "A transition needs a ph:trigger or a ph:after, but not both.",
            "violation hub:compartmentLost: Nothing reaches this state from the initial state of Compartment lifecycle.",
            "violation hub:compartmentStuck: No transition leaves this state, and it is not a final state.",
            "violation hub:doorJammed: Door driver sends this event to Booking service, but in the architecture "
            "Door driver neither calls Booking service nor sends events to it.",
            "violation hub:doorJammed: The state 'Depositing' has no transition for this event, "
            "which can occur in that state.",
            "warning   hub:compartmentOccupied: This state has a 4 h timeout, so its 8 h timeout never fires.",
        ], result.stdout
    finally:
        shutil.rmtree(folder)

# Mistakes that a review found, which the first version of the rules let through: the file, the old text,
# the new text, the shapes, and what the report must say. None means that the change is right.
EXPIRY = "[ ph:after 72 ; ph:timeoutSetBy hub:accessCodeService ; ph:to hub:parcelExpired ]"
MISTAKES = [
    ("PH05_Behaviour", "ph:after 72", "ph:after 720", "PH05_Behaviour", "add up to 720 h, but its code expiry is 72 h"),
    ("PH05_Behaviour", EXPIRY, "[ ph:after 720 ; ph:to hub:parcelExpired ]", "PH05_Behaviour", "does not set it"),
    ("PH05_Behaviour", EXPIRY + " .", "[ ph:after 720 ; ph:to hub:parcelExpired ] .\n"
     "hub:elsewhere ph:after 72 ; ph:timeoutSetBy hub:accessCodeService .", "PH05_Behaviour",
     "Only a transition of a state can have a ph:timeoutSetBy."),
    ("PH05_Behaviour", "ph:timeoutSetBy hub:accessCodeService", "ph:timeoutSetBy hub:bookingService", "PH05_Behaviour",
     "needs a ph:codeExpiry"),
    ("PH05_Behaviour", "    ph:expiryOf hub:accessCodeService ;\n", "", "PH05_Behaviour", "A code expiry leads to a state"),
    # Another wait in the same lifecycle adds to the total, and a bound timeout elsewhere hides a shorter one.
    ("PH05_Behaviour", EXPIRY + " .", "[ ph:after 720 ; ph:to hub:parcelWaiting ] .\n"
     "hub:parcelLifecycle ph:hasState hub:parcelWaiting .\nhub:parcelWaiting a ph:State ; rdfs:label \"Waiting\"@en ;\n"
     "    ph:transition " + EXPIRY + " .", "PH05_Behaviour", "has a timeout that Access code service does not set"),
    ("PH05_Behaviour", "[ ph:after 24 ; ph:to hub:compartmentAvailable ]",
     "[ ph:after 24 ; ph:timeoutSetBy hub:accessCodeService ; ph:to hub:compartmentAvailable ]", "PH05_Behaviour",
     "it is in another state machine"),
    # A reminder splits the 72 hours in two.
    ("PH05_Behaviour", EXPIRY + " .", "[ ph:after 48 ; ph:timeoutSetBy hub:accessCodeService ; ph:to hub:parcelReminded ] .\n"
     "hub:parcelLifecycle ph:hasState hub:parcelReminded .\nhub:parcelReminded a ph:State ; rdfs:label \"Reminded\"@en ;\n"
     "    ph:transition [ ph:trigger hub:collectionReported ; ph:to hub:parcelCollected ] ,\n"
     "        [ ph:after 24 ; ph:timeoutSetBy hub:accessCodeService ; ph:to hub:parcelExpired ] .", "PH05_Behaviour", None),
    ("PH05_Behaviour", "ph:receivedBy hub:notificationService ;\n    ph:carriesClearTextCode true",
     "ph:receivedBy hub:lockerFleetService ;\n    ph:carriesClearTextCode true", "PH05_Behaviour",
     "it can go only to a component that sends notifications"),
    ("PH05_Behaviour", "ph:carriesClearTextCode true", "ph:carriesClearTextCode false", "PH05_Behaviour",
     "no event brings a code to Notification service"),
    ("PH03_Architecture", "ph:sendsEventsTo hub:notificationService, hub:lockerFleetService",
     "ph:sendsEventsTo hub:lockerFleetService", "PH05_Behaviour", "sends this event to Notification service"),
    ("PH03_Architecture", "    ph:processingTime 0.8 ;\n", "", "PH03_Architecture", "Door driver is a stage of this chain"),
    ("PH03_Architecture", "    ph:retention 72 ;\n    ph:storesHashesOnly true ;", "    ph:retention 72 ;", "PH03_Architecture",
     "says whether it stores hashes only"),
    ("PH07_Verification", "ph:measuredValue 1.12", "ph:measuredValue 2.0", "PH07_Verification", "2.0 misses the limit of SWR-02"),
]


def test_rules_find_the_mistakes_of_the_review() -> None:
    """Each mistake is reported, and the right change passes."""
    for name, old, new, shapes, expected in MISTAKES:
        text = (CASE / f"data/{name}.ttl").read_text(encoding="utf-8")
        assert old in text, f"{name} has no {old!r}"
        others = sorted(str(f) for f in (CASE / "data").glob("*.ttl") if f.stem != name)
        folder = pathlib.Path(tempfile.mkdtemp(prefix="selftest-"))
        try:
            (folder / f"{name}.ttl").write_text(text.replace(old, new, 1), encoding="utf-8")
            result = run("tools/validate.py", "--shapes", str(CASE / f"shapes/{shapes}.shapes.ttl"),
                         *others, str(folder / f"{name}.ttl"))
            if expected is None:
                assert result.returncode == 0, new + ": " + result.stdout
            else:
                assert result.returncode == 1 and expected in result.stdout, f"{expected}: {result.stdout}"
        finally:
            shutil.rmtree(folder)


def test_a_smaller_board_cannot_keep_its_budget() -> None:
    text = (CASE / "data/PH06_Deployment.ttl").read_text(encoding="utf-8")
    others = sorted(str(f) for f in (CASE / "data").glob("*.ttl") if f.name != "PH06_Deployment.ttl")
    folder = pathlib.Path(tempfile.mkdtemp(prefix="selftest-"))
    try:
        (folder / "PH06_Deployment.ttl").write_text(text.replace("ph:memory 512", "ph:memory 256", 1), encoding="utf-8")
        result = run("tools/validate.py", "--each-graph", "--shapes", str(CASE / "shapes/PH06_Deployment.shapes.ttl"),
                     *others, str(folder / "PH06_Deployment.ttl"), *(str(f) for f in sorted((CASE / "variants").glob("*.trig"))),
                     *(str(f) for f in sorted((CASE / "sbom").glob("*.jsonld"))))
        assert result.returncode == 1 and "more than half of the 256 MiB" in result.stdout, result.stdout
    finally:
        shutil.rmtree(folder)


def test_messages_need_text_identifiers() -> None:
    text = (CASE / "examples/parcel-info.jsonld").read_text(encoding="utf-8")
    path = CASE / "examples/selftest-numeric.jsonld"
    try:
        path.write_text(text.replace('"B-48213"', "48213"), encoding="utf-8")
        result = run("tools/validate.py", "--shapes", str(CASE / "shapes/PH04_Messages.shapes.ttl"), str(path))
        assert result.returncode == 1 and "needs one bookingId" in result.stdout, result.stdout
    finally:
        path.unlink(missing_ok=True)


def test_s7_sbom_is_the_output_of_its_generator() -> None:
    """The SBOM in parcelhub/sbom/ is exactly what generate_sbom.py writes, with the arguments in its docstring."""
    sbom = CASE / "sbom"
    data = sorted(str(f) for f in (CASE / "data").glob("*.ttl"))
    result = run(str(sbom / "generate_sbom.py"), "--version", "2.4.0", "--created", "2026-11-20T09:00:00Z",
                 str(sbom / "firmware-dependencies.csv"), *data)
    assert result.returncode == 0, result.stderr
    assert result.stdout == (sbom / "locker-firmware.spdx.jsonld").read_text(encoding="utf-8"), \
        "the SBOM differs from the generator's output: run the command in generate_sbom.py again"


def test_s7_spdx_shapes_find_sbom_mistakes() -> None:
    """The SBOM reads offline through the local SPDX context, and the SPDX shapes judge it."""
    sbom = json.loads((CASE / "sbom/locker-firmware.spdx.jsonld").read_text(encoding="utf-8"))
    for element in sbom["@graph"]:
        if element.get("spdxId", "").endswith("#qt"):
            del element["creationInfo"]
        if element.get("spdxId", "").endswith("#openssl-licence"):
            element["relationshipType"] = "likes"
    folder = pathlib.Path(tempfile.mkdtemp(prefix="selftest-"))
    try:
        (folder / "bad.spdx.jsonld").write_text(json.dumps(sbom), encoding="utf-8")
        result = run("tools/validate.py", "--shapes", "tools/spdx/spdx-model.ttl", str(folder / "bad.spdx.jsonld"))
        assert result.returncode == 1, result.stdout + result.stderr
        lines = result.stdout.splitlines()
        assert any("#qt> spdx:creationInfo: Less than 1 values" in line for line in lines), result.stdout
        assert any("#openssl-licence> spdx:relationshipType: Value <https://spdx.org/rdf/3.0.1/terms/Core/"
                   "RelationshipType/likes> is not one of the allowed values" in line for line in lines), result.stdout
    finally:
        shutil.rmtree(folder)


def test_s7_each_configuration_is_checked_on_its_own() -> None:
    """validate.py --each-graph checks the base with one named graph at a time."""
    solution = (S7 / "solution/S7_rural.trig").read_text(encoding="utf-8")
    partial = solution.replace("ph:selects hub:largeBoard,", "ph:selects hub:standardBoard,")
    assert partial != solution, "the S7 solution no longer selects the large board"
    folder = pathlib.Path(tempfile.mkdtemp(prefix="selftest-"))
    try:
        (folder / "rural.trig").write_text(partial, encoding="utf-8")
        shapes = sorted(str(f) for f in (CASE / "shapes").glob("*.ttl"))
        files = sorted(str(f) for f in (CASE / "data").glob("*.ttl")) + [
            str(CASE / "sbom/locker-firmware.spdx.jsonld"), str(CASE / "variants/PH06_Configurations.trig"),
            str(folder / "rural.trig")]
        result = run("tools/validate.py", "--each-graph", *[a for s in shapes for a in ("--shapes", s)], *files)
        assert result.returncode == 1, result.stdout + result.stderr
        assert result.stdout.split("== ")[1:] == [
            "hub:campusNetwork\nThe data conforms to the shapes.\n\n",
            "hub:cityNetwork\nThe data conforms to the shapes.\n\n",
            "hub:ruralNetwork\n"
            "violation hub:ruralNetwork: The software on 'Standard locker board' needs 260 MiB, "
            "but its memory budget is 256 MiB.\n"
            "warning   hub:satelliteDriver: This component runs in the locker, but the SBOM has no package "
            "for it with a version.\n\n1 violation, 1 other result\n\n",
        ], result.stdout
    finally:
        shutil.rmtree(folder)

def test_s8_verification_script_checks_every_claim() -> None:
    """The design meets every limit, with the SysML v2 values. A door that takes 1.9 s breaks SR-04 and SWR-02."""
    script = str(CASE / "scripts/verify_design.py")
    data = sorted((CASE / "data").glob("*.ttl"))
    folder = pathlib.Path(tempfile.mkdtemp(prefix="selftest-"))
    try:
        report = folder / "report.md"
        result = run(script, "--report", str(report), *map(str, data))
        assert result.returncode == 0, result.stdout + result.stderr
        lines = result.stdout.splitlines()
        for expected in ("holds    SR-03   ParcelHub: 20.6, at most 60",
                         "holds    SR-04   ParcelHub: 1.02, at most 2",
                         "holds    SR-06   ParcelHub: 0.9984, at least 0.995",
                         "holds    SWR-02  Locker firmware: 1.02, at most 1.5",
                         "9 claims, 4 test cases, 0 failed"):
            assert expected in lines, f"{expected!r} not in:\n{result.stdout}"
        assert "| SR-06 | ParcelHub | 0.9984 | at least 0.995 | holds |" in report.read_text(encoding="utf-8")

        for path in data:
            shutil.copy(path, folder)
        architecture = folder / "PH03_Architecture.ttl"
        text = architecture.read_text(encoding="utf-8")
        slower = text.replace("ph:partOf hub:lockerFirmware ;\n    ph:processingTime 0.8 ;",
                              "ph:partOf hub:lockerFirmware ;\n    ph:processingTime 1.9 ;")
        assert slower != text, "the door driver no longer takes 0.8 s"
        architecture.write_text(slower, encoding="utf-8")
        result = run(script, *sorted(str(f) for f in folder.glob("*.ttl")))
        assert result.returncode == 1, result.stdout
        failures = [line for line in result.stdout.splitlines() if line.startswith("FAILS")]
        assert failures == ["FAILS    SR-04   ParcelHub: 2.12, at most 2",
                            "FAILS    SWR-02  Locker firmware: 2.12, at most 1.5"], result.stdout
    finally:
        shutil.rmtree(folder)

def test_s9_reference_design_passes_the_verification_script() -> None:
    """A new chain gives the capstone's SR-12 a value, and the claims without one say so."""
    files = sorted(str(f) for f in (CASE / "data").glob("*.ttl"))
    files += sorted(str(f) for f in (S9 / "solution").iterdir() if f.suffix in (".ttl", ".trig"))
    result = run(str(CASE / "scripts/verify_design.py"), *files)
    assert result.returncode == 0, result.stdout + result.stderr
    lines = result.stdout.splitlines()
    for expected in ("holds    SR-12   ParcelHub: 2.25, at most 300",
                     "no value SR-09   ParcelHub: ?, at least 2",
                     "holds    SWR-05  Temperature monitor: 30, at most 60",
                     "not run  TC-11   verifies SR-11"):
        assert expected in lines, f"{expected!r} not in:\n{result.stdout}"

def main() -> int:
    tests = [value for name, value in globals().items() if name.startswith("test_")]
    failed = 0
    for test in tests:
        try:
            test()
            print(f"PASS  {test.__name__}")
        except AssertionError as error:
            failed += 1
            print(f"FAIL  {test.__name__}: {error}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
