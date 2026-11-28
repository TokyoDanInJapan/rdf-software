# Describing Software-Based Systems with RDF

This training programme teaches software engineers, architects and platform teams how to describe a software system as
an RDF knowledge graph. Part 1 teaches RDF, SPARQL and SHACL from first principles. Part 2 applies them to one realistic
software system, from the first stakeholder need to automated checks in CI.

The programme is self-contained. It needs no earlier RDF or semantic web knowledge. Every tool that it uses is free and
open source.

## Who this programme is for

- Software architects who want one queryable record of components, interfaces, deployments and the decisions behind
  them.
- Platform and DevOps engineers who must answer questions such as "what breaks if this service goes down?" from data,
  not from memory.
- Engineers who work with software bills of materials (SBOMs), service catalogues or architecture records, and want them
  to link to each other.

Participants need basic programming experience, a little Python and familiarity with Git. No previous RDF knowledge is
necessary.

## Learning outcomes

After the programme, a participant can:

1. Read and write RDF in Turtle with confidence.
2. Design a vocabulary for a software domain with RDFS, and reuse existing vocabularies where they fit.
3. Explain the open-world assumption, and say what RDFS and OWL inference can and cannot tell you.
4. Query and transform a graph with SPARQL.
5. Validate a graph with SHACL, and turn architecture rules into shapes.
6. Model a software system's context, requirements, components, interfaces, behaviour and deployment as linked data.
7. Check the design against its requirements automatically in a CI pipeline.

## Structure

The programme has two parts and a capstone project. Each module has a `README.md` with learning objectives,
explanations, worked examples, an exercise and a solution. Each exercise also has checks, such as SHACL shapes,
expected query results or runs of a script, so the exercise checks itself.

### Part 1: RDF fundamentals

| Module | Topic                                                   |
| ------ | ------------------------------------------------------- |
| [F0](part1-fundamentals/F0-setup/README.md) | Set up the tools and validate your first graph |
| [F1](part1-fundamentals/F1-triples-and-iris/README.md) | Graphs, triples and IRIs |
| [F2](part1-fundamentals/F2-turtle/README.md) | Turtle in depth |
| [F3](part1-fundamentals/F3-rdfs-vocabularies/README.md) | Vocabularies with RDFS |
| [F4](part1-fundamentals/F4-open-world/README.md) | The open world: inference and a little OWL |
| [F5](part1-fundamentals/F5-sparql-queries/README.md) | Querying with SPARQL |
| [F6](part1-fundamentals/F6-sparql-construct-update/README.md) | Transforming graphs with SPARQL CONSTRUCT and UPDATE |
| [F7](part1-fundamentals/F7-shacl/README.md) | Validating graphs with SHACL |
| [F8](part1-fundamentals/F8-json-ld-and-graphs/README.md) | JSON-LD, named graphs and provenance |
| [F9](part1-fundamentals/F9-automation/README.md) | Automation: Python, rdflib and CI |

### Part 2: Describing a software system

Part 2 uses one running case study, **ParcelHub**. ParcelHub is a network of smart parcel lockers. It has firmware in
each locker, a set of cloud services, an operator portal, and APIs for courier companies and recipient apps. The
companion course [Designing Software-Based Systems with SysML v2](https://github.com/TokyoDanInJapan/sysml-software)
models the same system, so a reader of both courses can compare the two approaches.

| Module | Topic                                         | Case study files                        |
| ------ | --------------------------------------------- | --------------------------------------- |
| [S1](part2-software-design/S1-method/README.md) | A method for software knowledge graphs | `PH00_Vocabulary.ttl` |
| [S2](part2-software-design/S2-context-and-use-cases/README.md) | System context, stakeholders and use cases | `PH01_Context.ttl` |
| [S3](part2-software-design/S3-requirements/README.md) | Requirements and quality attributes | `PH02_Requirements.ttl` |
| [S4](part2-software-design/S4-logical-architecture/README.md) | Logical architecture: components and layers | `PH03_Architecture.ttl` |
| [S5](part2-software-design/S5-interfaces-and-data/README.md) | Interfaces, APIs and data | `PH04_Interfaces.ttl`, `PH04_ApiVocabulary.ttl` |
| [S6](part2-software-design/S6-behaviour/README.md) | Behaviour as data: workflows and lifecycles | `PH05_Behaviour.ttl` |
| [S7](part2-software-design/S7-deployment-and-variants/README.md) | Deployment, variants and the SBOM | `PH06_Deployment.ttl`, `variants/`, `sbom/` |
| [S8](part2-software-design/S8-verification/README.md) | Traceability, verification and automation | `PH07_Verification.ttl`, `scripts/verify_design.py` |
| [S9](part2-software-design/S9-capstone/README.md) | Capstone project | Your own extension, in `S9-capstone/exercise/` |

## Suggested schedule

The programme suits five days of instructor-led training, or ten half-day sessions spread over several weeks.

| Day | Morning | Afternoon      |
| --- | ------- | -------------- |
| 1   | F0, F1  | F2, F3         |
| 2   | F4, F5  | F6, F7         |
| 3   | F8, F9  | S1, S2         |
| 4   | S3, S4  | S5, S6         |
| 5   | S7, S8  | S9 capstone    |

Most modules take about 90 minutes. F0 takes about 30 minutes.

## Tools

- **[rdflib](https://rdflib.readthedocs.io/)**, a Python library that parses, queries and serialises RDF.
- **[pySHACL](https://github.com/RDFLib/pySHACL)**, a SHACL validator for Python, with a command-line tool.
- **Git** for version control of the graph.
- **GitHub Actions** for the checks on every pull request.

All of them are free and open source, and none needs a licence key. Module [F0](part1-fundamentals/F0-setup/README.md)
explains how to install them.

`tools/check.py` runs the checks of a module. Run it from the repository root:

```bash
python tools/check.py F0                     # check your exercise in module F0
python tools/check.py F0 --target solution   # check the solution instead
python tools/check.py --course               # check the whole course, as CI does
```

`tools/triples.py` prints the triples in a file, or compares the graphs in two files:

```bash
python tools/triples.py part1-fundamentals/F1-triples-and-iris/examples/F1_shop.ttl
python tools/triples.py --same first.ttl second.ttl
```

`tools/infer.py` shows what a reasoner adds to a graph, without the triples that every reasoner adds:

```bash
python tools/infer.py part1-fundamentals/F4-open-world/examples/F4_shop.ttl         # RDFS
python tools/infer.py --owl part1-fundamentals/F4-open-world/examples/F4_shop.ttl   # OWL 2 RL
```

`tools/query.py` runs a SPARQL query or update against RDF files. For an update, it prints the triples that the update
removes and adds. The files on disk never change:

```bash
python tools/query.py part1-fundamentals/F5-sparql-queries/examples/F5_path.rq part1-fundamentals/F5-sparql-queries/examples/F5_shop.ttl
python tools/query.py part1-fundamentals/F6-sparql-construct-update/examples/F6_scale_up.ru part1-fundamentals/F6-sparql-construct-update/examples/F6_shop.ttl
```

`tools/validate.py` validates RDF data against SHACL shapes, and prints each result with its severity:

```bash
python tools/validate.py --shapes part1-fundamentals/F7-shacl/examples/F7_shapes.ttl part1-fundamentals/F7-shacl/examples/F7_shop.ttl
```

With `--each-graph`, `validate.py` and `query.py` treat each named graph as a configuration. They run once for each
named graph, on the triples outside the named graphs plus that one graph. Module S7 uses this for the deployment
variants of ParcelHub.

The tools read the SPDX 3 JSON-LD context and the SPDX model from local copies in `tools/spdx/`, so that they work
offline. [`tools/spdx/README.md`](tools/spdx/README.md) gives their source and licence.

The workflow in `.github/workflows/course-check.yml` runs the checker on every push and pull request. In the course
repository it also runs `tools/selftest.py`, which tests the tools against the course's own examples.

## Contributing

To work through the exercises, fork the repository, as module [F0](part1-fundamentals/F0-setup/README.md) explains. To
report a mistake or suggest an improvement, see [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Licence

The course text, data, shapes and scripts is available under the [MIT licence](LICENSE).
