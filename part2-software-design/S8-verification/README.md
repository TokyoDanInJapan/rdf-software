# S8: Traceability, verification and automation

A design earns its keep when someone checks its claims. This module closes the loop. It breaks system requirements
down into software requirements for single components, and records which element claims to satisfy each requirement.
It adds the test cases that verify the claims, with the results of their runs. A short script then checks every claim
against the design values, on every push, and writes a report that CI keeps.

## Learning objectives

After this module, you can:

- Break a system requirement down into a software requirement for one component, with a budget and a margin.
- Record satisfaction claims, test cases and test runs, with PROV-O for the runs.
- Check the whole trace chain with shapes, from each need to a claim and a way to verify it.
- Compute a design value that SPARQL cannot compute, and say why a script is the right tool for it.
- Run the verification in CI, keep the report, and watch a design change fail a requirement.

## Concepts

### The trace chain

Each link in the chain is a triple, so a query can follow it in either direction:

```text
Stakeholder need       hub:SN-01   Quick collection
      ^ ph:derivedFrom
System requirement     hub:SR-04   Door open latency, at most 2 s       (applies to ParcelHub)
      ^ ph:decomposes
Software requirement   hub:SWR-02  Unlock path budget, at most 1.5 s    (applies to the locker firmware)
      ^ ph:satisfies                      ^ ph:verifies
Design element         hub:lockerFirmware        Test case   hub:TC-04
                                                       ^ prov:used
                                                 Test run    hub:run-TC-04-r1, pass
```

[`PH07_Verification.ttl`](../parcelhub/data/PH07_Verification.ttl) holds the new links.
[`queries/trace-chain.rq`](../parcelhub/queries/trace-chain.rq) prints the whole chain as a table, and answers
questions such as "which tests must run again if SR-04 changes?".

### Software requirements

A software requirement gives one component its share of a system requirement, and often keeps a margin. SR-04 allows
2 seconds. SWR-02 gives the locker firmware 1.5 seconds, which leaves 0.5 seconds for the hardware and for growth:

```turtle
hub:SWR-02 a ph:SoftwareRequirement ;
    dcterms:identifier "SWR-02" ;
    rdfs:label "Unlock path budget"@en ;
    ph:statement "The locker firmware shall unlock a door within 1.5 seconds of a valid code."@en ;
    ph:appliesTo hub:lockerFirmware ;
    ph:decomposes hub:SR-04 ;
    ph:constrains ph:doorOpenLatency ;
    ph:maximum 1.5 .
```

`ph:SoftwareRequirement` is a subclass of `ph:Requirement`, so the rules of module S3 still apply: one identifier, one
statement, one subject and one limit. The rules that are about the black box apply only to needs and system
requirements, because a software requirement applies to a component.

SWR-02 constrains a property that a chain determines. Its value is then the part of the chain inside the subject: the
stages of `hub:unlockChain` that are parts of the firmware. Here every stage is in the firmware, so the value is the
whole 1.02 s. SWR-01 constrains `ph:retention`, a property that the code cache has itself.

### Claims, tests and runs

A claim says that a design element meets a requirement. It can be wrong, and the checks find out:

```turtle
hub:parcelHub ph:satisfies hub:SR-01, hub:SR-02, hub:SR-03, hub:SR-04, hub:SR-05, hub:SR-06, hub:SR-07 .
hub:lockerFirmware ph:satisfies hub:SWR-02 .
```

A claim with a limit can be checked against the design. A claim without one, such as SR-01, "open the correct
compartment", needs a test case:

```turtle
hub:TC-04 a ph:TestCase ;
    dcterms:identifier "TC-04" ;
    rdfs:label "Door open latency"@en ;
    ph:method ph:test ;
    ph:exercises hub:lockerFirmware ;
    ph:verifies hub:SWR-02 ;
    ph:procedure "On a locker unit in the hardware lab, enter 100 valid codes, and measure the time from the last key press to the release of the lock."@en .
```

A test runner records each run as a [PROV-O](https://www.w3.org/TR/prov-o/) activity. PROV-O is the W3C vocabulary
for where data comes from: who did what, when, and with what.

```turtle
hub:run-TC-04-r1 a prov:Activity ;
    prov:used hub:TC-04 ;
    prov:wasAssociatedWith hub:edgeTeam ;
    prov:endedAtTime "2026-11-17T10:40:00Z"^^xsd:dateTime ;
    ph:measuredValue 1.12 ;
    ph:verdict ph:pass .
```

The verdicts are those of the SysML v2 library: pass, fail, inconclusive and error. The methods are the classic four:
test, inspection, analysis and demonstration.

### Rules for the trace chain

[`shapes/PH07_Verification.shapes.ttl`](../parcelhub/shapes/PH07_Verification.shapes.ttl) checks the chain, not the
numbers:

| Rule                     | Finds                                                                         |
| ------------------------ | ----------------------------------------------------------------------------- |
| Decomposed               | A software requirement that breaks down no system requirement                 |
| Claimed                  | A requirement that nothing claims to satisfy                                  |
| Claimed by its subject   | A claim by an element that the requirement does not apply to                  |
| Checkable                | A requirement with no limit and no test case                                  |
| Same subject             | A test case that exercises something other than what its requirement applies to |
| Test runs                | A run without one test case, one verdict and the time that it ended           |

The SysML v2 course states the same-subject rule in words. TC-04 tests the firmware, so it verifies
SWR-02, which applies to the firmware. SR-04 is covered through `ph:decomposes`.

### Where a query stops and code takes over

Checking a claim needs its design value. Module S4 computed most of them with one `CONSTRUCT` query. The API
availability, SR-06, is a product: 0.9995 × 0.999 × 0.9999. SPARQL 1.1 has seven aggregates, such as `SUM` and
`COUNT`, but no product, and no logarithm that would turn a product into a sum.

[`scripts/verify_design.py`](../parcelhub/scripts/verify_design.py) does the part that SPARQL cannot do, and leaves the
rest to queries:

1. It runs `design-values.rq` and adds the values to the graph.
2. It multiplies the availabilities along each chain with `ph:aggregation ph:product`, in about five lines of Python.
3. It runs [`queries/claims.rq`](../parcelhub/queries/claims.rq), which compares every value with its limit, and
   `test-status.rq`, which finds the latest run of each test case.

```text
holds    SR-04   ParcelHub: 1.02, at most 2
holds    SR-06   ParcelHub: 0.9984, at least 0.995
holds    SWR-02  Locker firmware: 1.02, at most 1.5
pass     TC-04   verifies SWR-02
...
9 claims, 4 test cases, 0 failed
```

The exit status is 1 if a claim fails or the latest run of a test failed. Keep the code this small. The rules stay
in the graph, the questions stay in queries, and the script only connects them.

### Verification in CI

The course workflow, [`.github/workflows/course-check.yml`](../../.github/workflows/course-check.yml), runs the script
on every push and pull request. With `--report`, the script writes a Markdown report with three tables: the claims,
the test cases and the trace chain. The workflow keeps it as an artefact of the run, named `verification-report`, even
when a claim fails.

## Worked example

1. Run the verification from the repository root:

   ```bash
   python part2-software-design/parcelhub/scripts/verify_design.py --report report.md part2-software-design/parcelhub/data/*.ttl
   ```

   Every claim holds, with the values of the SysML v2 course. Open `report.md`.
2. Print the trace chain:

   ```bash
   python tools/query.py part2-software-design/parcelhub/queries/trace-chain.rq part2-software-design/parcelhub/data/*.ttl
   ```

   SR-04 has no test case of its own. SWR-02, which decomposes it, has TC-04.
3. In your fork, make a branch. In `PH03_Architecture.ttl`, raise the processing time of the door driver from 0.8 s
   to 1.9 s, as if a cheaper lock had arrived. Push the branch, and open a pull request. The verification step fails:

   ```text
   FAILS    SR-04   ParcelHub: 2.12, at most 2
   FAILS    SWR-02  Locker firmware: 2.12, at most 1.5
   ```

   The change touches one number in one file. A reviewer of the diff sees a new lock. The check sees that it breaks a
   requirement that recipients care about.
4. Look at TC-04 in the same output. Its last run still says pass, because the run happened before the change. The
   graph records when each run ended, and Git records when the design changed. Rerun the test after a design change.

## Common mistakes

- A claim that nobody checks. A `ph:satisfies` with no limit and no test case is a statement of hope, and a rule
  reports it.
- A test case with no `ph:verifies`. A test with no objective proves nothing.
- A software requirement that decomposes nothing. Add the link, or ask why the requirement exists.
- A test of the whole system that verifies a component's requirement, or the other way round. Verify the requirement
  on the subject that it applies to.
- Business logic in the script. If the script grows a rule, move the rule into a shape or a query.
- A test verdict that is older than the design. Run the tests again after a change.

## Exercise

SR-03 allows 60 seconds for a notification. Open
[`exercise/S8_notification_budget.ttl`](exercise/S8_notification_budget.ttl), which adds to the case study, and
complete the four TODOs, as in the SysML v2 course:

1. Add the software requirement `hub:SWR-04`, which gives the cloud back end 45 of the 60 seconds.
2. Claim that the cloud back end satisfies it.
3. Add the test case `hub:TC-03`, which verifies it.
4. Check your claim with the verification script. Add your file to the data:

   ```bash
   python part2-software-design/parcelhub/scripts/verify_design.py part2-software-design/parcelhub/data/*.ttl part2-software-design/S8-verification/exercise/S8_notification_budget.ttl
   ```

`python tools/check.py S8` applies the case study's rules up to this module, as [`checks/include.txt`](checks/include.txt)
says, and the module's own checks. The starting file has 9 problems. The solution is in
[`solution/S8_notification_budget.ttl`](solution/S8_notification_budget.ttl). With the solution, the script reports
that SWR-04 holds with 20.6 s, and that TC-03 has not run yet.

Extension: give the API gateway an availability budget of its own, as a software requirement on `ph:apiAvailability`.
`claims.rq` adds up the stages of a chain inside a component, but this chain multiplies. Change the script so that it
also computes the product for a component's share of the chain.

## Further reading

- [PROV-O: the PROV ontology](https://www.w3.org/TR/prov-o/)
- [SPARQL 1.1 aggregates](https://www.w3.org/TR/sparql11-query/#aggregates), with the list of aggregate functions
- [actions/upload-artifact](https://github.com/actions/upload-artifact), the action that keeps the report
- Module S8 of the [SysML v2 course](https://github.com/TokyoDanInJapan/sysml-software), where the model
  holds the same claims and a review checks them
