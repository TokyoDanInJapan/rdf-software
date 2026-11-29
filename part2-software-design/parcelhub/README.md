# The ParcelHub graph

ParcelHub is the case study of Part 2. It is a network of smart parcel lockers, with firmware in each locker, cloud
services, an operator portal, and APIs for courier companies and recipient apps. Module [S1](../S1-method/README.md) describes the
system and the method.

The graph has the same design values as the ParcelHub model of the companion course,
[Designing Software-Based Systems with SysML v2](https://github.com/TokyoDanInJapan/sysml-software), so the two courses
reach the same values. Some design choices and the recorded evidence differ, as the
[table in the UML course](https://github.com/TokyoDanInJapan/uml-software/blob/main/part2-software-design/parcelhub/README.md#differences-from-the-companion-courses)
shows. The test runs in the graph are examples.

## Files

| File                          | View                                            | Module | Status  |
| ----------------------------- | ----------------------------------------------- | ------ | ------- |
| `data/PH00_Vocabulary.ttl`    | Every term that the graph uses                  | S1     | Written |
| `data/PH01_Context.ttl`       | The system, actors, external interfaces, use cases | S2  | Written |
| `data/PH02_Requirements.ttl`  | Stakeholder needs and system requirements       | S3     | Written |
| `data/PH03_Architecture.ttl`  | Components, teams, dependencies and chains      | S4     | Written |
| `data/PH04_Interfaces.ttl`    | Providers, messages and specifications of the external interfaces | S5 | Written |
| `data/PH04_ApiVocabulary.ttl` | The published API vocabulary: messages and fields, under `api:` | S5 | Written |
| `data/PH05_Behaviour.ttl`     | Workflows and state machines, as data           | S6     | Written |
| `data/PH06_Deployment.ttl`    | Platforms, variation points, and where each component runs | S7 | Written |
| `variants/PH06_Configurations.trig` | The configurations, one named graph each   | S7     | Written |
| `sbom/locker-firmware.spdx.jsonld` | The SBOM of the locker firmware, in SPDX 3.0.1 JSON-LD | S7 | Written |
| `data/PH07_Verification.ttl`  | Software requirements, claims, test cases and test runs | S8 | Written |

`shapes/` holds the rules for each view, with the same numbers, and `shapes/PH04_Messages.shapes.ttl` holds the message
contracts. `queries/` holds the questions that the team asks often. `api/` holds the published JSON-LD contexts, and
`examples/` holds sample API messages.
`sbom/` holds the SBOM, the dependency list that it is generated from, and the generator, `generate_sbom.py`.
`scripts/verify_design.py` checks every claim against the design, and writes the verification report.

## Namespaces

| Prefix | Namespace                       | Holds                               |
| ------ | ------------------------------- | ----------------------------------- |
| `ph:`  | `https://parcelhub.example/ns#` | Classes, properties and list values |
| `hub:` | `https://parcelhub.example/id/` | The things that the graph describes |
| `api:` | `https://parcelhub.example/api/` | The published API vocabulary: messages and fields |

## Check the graph

The course check validates the graph against every shapes file, once for each configuration in `variants/`. It also
validates the SBOM against the shapes that SPDX publishes:

```bash
python tools/check.py --course
```

The first two lines of its output are for the case study. To validate the graph on its own:

```bash
python tools/validate.py --each-graph \
    --shapes part2-software-design/parcelhub/shapes/PH00_Vocabulary.shapes.ttl \
    --shapes part2-software-design/parcelhub/shapes/PH01_Context.shapes.ttl \
    --shapes part2-software-design/parcelhub/shapes/PH02_Requirements.shapes.ttl \
    --shapes part2-software-design/parcelhub/shapes/PH03_Architecture.shapes.ttl \
    --shapes part2-software-design/parcelhub/shapes/PH04_Interfaces.shapes.ttl \
    --shapes part2-software-design/parcelhub/shapes/PH05_Behaviour.shapes.ttl \
    --shapes part2-software-design/parcelhub/shapes/PH06_Deployment.shapes.ttl \
    --shapes part2-software-design/parcelhub/shapes/PH07_Verification.shapes.ttl \
    part2-software-design/parcelhub/data/*.ttl \
    part2-software-design/parcelhub/sbom/*.jsonld \
    part2-software-design/parcelhub/variants/*.trig
```

Add one `--shapes` option for each shapes file as the views grow.

## Queries

| Query                        | Answers                                          |
| ---------------------------- | ------------------------------------------------ |
| `queries/terms.rq`           | Every class, with its definition                 |
| `queries/units.rq`           | Every quantity property, with its unit           |
| `queries/use-cases.rq`       | Every use case, with its actors and objective    |
| `queries/use-case-steps.rq`  | The steps of the delivery use case, in order     |
| `queries/traceability.rq`    | Every need, with the requirements derived from it |
| `queries/measurable-requirements.rq` | Every measurable requirement, with its limit and unit |
| `queries/design-values.rq`   | The values that the design gives the black-box properties (CONSTRUCT) |
| `queries/components-by-team.rq` | Every team, with the components that it owns    |
| `queries/outage-impact.rq`   | Everything that depends on one component         |
| `queries/requirements-affected.rq` | The requirements that one component's values can change |
| `queries/firmware-memory.rq` | The memory that the locker firmware needs        |
| `queries/interface-catalogue.rq` | Every external interface, with provider, protocol, version and messages |
| `queries/message-fields.rq`  | The fields of every message, read from the contracts (run it on the shapes) |
| `queries/workflow-steps.rq`  | The steps of every workflow, with the component that performs each one |
| `queries/transition-table.rq` | The transition table of every state machine     |
| `queries/events.rq`          | Every event, its source and receiver, and the states that react to it |
| `queries/unreachable-states.rq` | States that no path of transitions reaches     |
| `queries/unhandled-events.rq` | Events that can arrive in a state that has no transition for them |
| `queries/configurations.rq`  | What each configuration selects for each variation point |
| `queries/deployment.rq`      | Where each component runs (run it with `--each-graph`) |
| `queries/platform-memory.rq` | The memory on each board, against its budget (run it with `--each-graph`) |
| `queries/package-users.rq`   | The components that include a package version, with their teams (run it with the SBOM) |
| `queries/licences.rq`        | Every licence in the locker firmware, with its packages (run it on the SBOM) |
| `queries/trace-chain.rq`     | Every requirement, from its need to its claim and test cases |
| `queries/claims.rq`          | Every claim with a limit, against its design value (run it through `scripts/verify_design.py`) |
| `queries/test-status.rq`     | The latest run of every test case, with its verdict |

## Design values

The design gives these values, as in the SysML v2 course:

| Requirement               | Limit          | Design value | Where it comes from                                   |
| ------------------------- | -------------- | ------------ | ----------------------------------------------------- |
| SR-02 Code validity       | at most 72 h   | 72 h         | `ph:codeExpiry` of the access code service, which also sets the timeout of the parcel lifecycle |
| SR-03 Notification delay  | at most 60 s   | 20.6 s       | Sum over `hub:notificationChain`                      |
| SR-04 Door open latency   | at most 2 s    | 1.02 s       | Sum over `hub:unlockChain`                            |
| SR-05 Offline operation   | at least 24 h  | 72 h         | `ph:retention` of the code cache                      |
| SR-06 API availability    | at least 0.995 | about 0.9984 | Product over `hub:apiChain`, by `scripts/verify_design.py` |
| SR-07 No clear-text codes | false          | false        | `ph:storesHashesOnly` of every component that has it  |

## What the model leaves out

The case study stays small enough to teach. A real design needs more:

- Duplicate and reordered reports. The events carry the time at which they happened, but no model says how to handle a report that arrives twice.
- The clock of a locker. A code expires offline by the clock of the locker, and no model limits the drift.
- Transport. The computed delays leave out MQTT, the event bus and retries. SR-03 applies while the locker is online.
- Proof of salted hashes. The design states that the stores keep only hashes. TC-07 inspects the salts.
- The audit log of module S4 delays each event until it is written. The model has the delay, and no acknowledgement message.
