# S1: A method for software knowledge graphs

Part 1 taught the parts of RDF one at a time. Part 2 uses them together on one system, ParcelHub, a network of smart
parcel lockers. This module gives the method that the rest of Part 2 follows: what to put in the graph, how to split it
into views, how to name things, and how to record quantities. It also walks through the foundation of the ParcelHub
vocabulary, which every later view builds on.

## Learning objectives

After this module, you can:

- Decide what belongs in a software knowledge graph, and what to leave to the code.
- Organise a graph into one vocabulary file and one data file for each view, with shapes beside the data.
- Name terms and things in two namespaces, with stable, readable IRIs.
- Record a quantity with its unit on the property.
- Extend the vocabulary for a new concern, following the method.

## ParcelHub

ParcelHub is a made-up network of parcel lockers. A courier company books a compartment through an API. A courier puts
the parcel in, and the recipient gets a pickup code by SMS. The recipient types the code on the locker's touchscreen,
and the door opens.

Most of that function is software, and it runs in three places:

- **Locker firmware** on an embedded board. It runs the touchscreen, checks codes and drives the locks, and it works when
  the network is down.
- **Cloud services** for bookings, codes, notifications and the link to every locker.
- **An operator portal** in a browser, for the staff who watch the network.

The companion course, [Designing Software-Based Systems with SysML v2](https://github.com/TokyoDanInJapan/sysml-software),
models the same system with the same design values. A reader of both courses can compare the two approaches view by
view.

## What goes in the graph

Put a thing in the graph if a team **owns** it, **deploys** it, **depends** on it or must **check** it: systems,
components, teams, interfaces, requirements, platforms, tests and the links between them. Each of those has an owner who
can keep its triples true.

Leave classes, functions and configuration values to the code. The graph describes the parts that people make decisions
about. If the graph changes every time someone refactors a class, it is too detailed.

## Views

Each view answers one set of questions, and has a data file of its own:

| View                 | Questions it answers                                              | File                    | Module |
| -------------------- | ----------------------------------------------------------------- | ----------------------- | ------ |
| Vocabulary           | What do the terms mean?                                           | `PH00_Vocabulary.ttl`   | S1     |
| Context              | Who uses the system? Which external systems does it talk to?      | `PH01_Context.ttl`      | S2     |
| Requirements         | What must the system do, and how well?                            | `PH02_Requirements.ttl` | S3     |
| Logical architecture | Which components exist? Who owns them? How do they depend on each other? | `PH03_Architecture.ttl` | S4 |
| Interfaces and data  | What are the API contracts? Which messages cross each boundary?   | `PH04_Interfaces.ttl`   | S5     |
| Behaviour            | In which order do things happen? How does a component react to events? | `PH05_Behaviour.ttl` | S6     |
| Deployment           | Where does each component run? What is inside the firmware?       | `PH06_Deployment.ttl`   | S7     |
| Verification         | Does the design meet the requirements? Which tests prove it?      | `PH07_Verification.ttl` | S8     |

Start with context and requirements. Add another view when it helps you make or check a decision.

## Organise the files

The case study lives in [`../parcelhub/`](../parcelhub/README.md):

```text
parcelhub/
  data/      PH00_Vocabulary.ttl and one file for each view
  shapes/    The rules for each view, as SHACL shapes
  queries/   The questions that the team asks often, as SPARQL
  api/       The JSON-LD contexts of the APIs (module S5)
  examples/  Sample API messages (module S5)
  variants/  The deployment configurations, one named graph each (module S7)
  sbom/      The software bill of materials of the locker firmware (module S7)
  scripts/   The checks that SPARQL cannot express, in Python (module S8)
```

RDF has no imports. Files join wherever they use the same IRIs, so the order in which a tool reads them does not matter.
Two rules keep the files in order anyway:

- **One vocabulary.** Every term is defined once, in `PH00_Vocabulary.ttl`, with a section for each view. A view file
  holds data only. The one exception is the published API vocabulary of module S5, which has a namespace and a file of
  its own because it changes with the API versions.
- **Shapes beside the data.** Each view has a shapes file with the same number. The course CI validates the whole
  ParcelHub graph against all the shapes on every push, so the case study cannot drift from its own rules.

## Names

Terms and things live in two namespaces, as module [F8](../../part1-fundamentals/F8-json-ld-and-graphs/README.md)
recommends:

| Prefix | Namespace                         | Holds                              | Examples                                   |
| ------ | --------------------------------- | ---------------------------------- | ------------------------------------------ |
| `ph:`  | `https://parcelhub.example/ns#`   | Classes, properties, list values   | `ph:Component`, `ph:ownedBy`, `ph:firmware` |
| `hub:` | `https://parcelhub.example/id/`   | The things that the graph describes | `hub:lockerFirmware`, `hub:SR-04`          |

Follow these rules:

- Write classes in `UpperCamelCase` and properties and things in `lowerCamelCase`.
- Name a thing that has an identifier after the identifier, and record the identifier too:
  `hub:SR-04 dcterms:identifier "SR-04"`. Tickets, documents and test reports can then use the same name.
- Give every term an English `rdfs:label` and an `rdfs:comment` that defines it. Give every thing an English
  `rdfs:label`.
- Keep facts that change, such as the owning team or the version, out of the IRI.

## Quantities: the unit is on the property

Module [F3](../../part1-fundamentals/F3-rdfs-vocabularies/README.md) recorded a quantity as a QUDT value with its unit.
That form is exact, but each quantity becomes a blank node with three triples, and a sum needs a path through every
blank node. ParcelHub has dozens of quantities, and the requirements add them up, so the case study puts the unit on the
property instead:

```turtle
ph:processingTime a rdf:Property ;
    rdfs:label "processing time"@en ;
    rdfs:comment "The time that the component takes to handle one request, in seconds."@en ;
    rdfs:domain ph:Component ;
    rdfs:range xsd:decimal ;
    qudt:hasUnit unit:SEC .
```

Each value is then a plain number, such as `hub:accessControl ph:processingTime 0.05`, and `SUM(?time)` adds the values
up. `qudt:hasUnit` still records the unit, so a tool or a reader can find it. The cost of the rule is that one quantity
in two units needs two properties. Never let a sum or a comparison mix units. ParcelHub measures
short durations, such as latencies and delays, in seconds, and long ones, such as code validity, in hours. No
calculation in the case study mixes the two.

## The foundation of the vocabulary

[`PH00_Vocabulary.ttl`](../parcelhub/data/PH00_Vocabulary.ttl) starts with the terms that every view needs:

- **Classes.** `ph:System` (the system seen from outside), `ph:Component` (anything that a team builds, deploys or
  runs), `ph:Team` and `ph:ExecutionPlatform`.
- **Properties.** `ph:ownedBy`, `ph:componentKind`, `ph:technology`, and three quantities with their units:
  `ph:processingTime` (seconds), `ph:memoryFootprint` and `ph:memory` (mebibytes). `ph:cpuCores` is a count.
- **Controlled lists.** `ph:ComponentKinds` (firmware, service, gateway, mobile app, web app, data store) and
  `ph:Protocols` (HTTPS, MQTT, Bluetooth Low Energy, in-process calls and GPIO).

[`shapes/PH00_Vocabulary.shapes.ttl`](../parcelhub/shapes/PH00_Vocabulary.shapes.ttl) holds the rules for the vocabulary
itself. Every term has a label and a comment, every property has a domain and a range, every property with a unit holds
numbers, and every list value belongs to a scheme.

## Coming from the SysML v2 course

| SysML v2                        | ParcelHub graph                                                        |
| ------------------------------- | ---------------------------------------------------------------------- |
| `package` for each view         | One data file for each view                                            |
| `part def` with `attribute`     | A class in `PH00_Vocabulary.ttl`, with properties that name it as their domain |
| `part` usage                    | A thing under `hub:`, with `rdf:type`                                  |
| `attribute x :> ISQ::duration`  | A property with `qudt:hasUnit unit:SEC`, and a plain number            |
| `enum def`                      | A SKOS concept scheme                                                  |
| `metadata def`                  | Ordinary properties. RDF needs no separate mechanism                   |
| The model check in the editor   | SHACL shapes, run in CI                                                |
| Expressions that the tool evaluates | SPARQL queries and, where SPARQL stops, Python                     |

The largest difference is the last one. A SysML v2 model can compute a total inside the model. An RDF graph stores the
values, and a query computes the total. Module S4 shows what that means for the latency budget.

## Worked example

1. Open [`PH00_Vocabulary.ttl`](../parcelhub/data/PH00_Vocabulary.ttl). In its foundation section, find the four
   classes, the seven properties and the two controlled lists. Each later module adds a section.
2. List every quantity and its unit:

   ```bash
   python tools/query.py part2-software-design/parcelhub/queries/units.rq part2-software-design/parcelhub/data/PH00_Vocabulary.ttl
   ```

   The foundation section gives three of them: `ph:memory`, `ph:memoryFootprint` and `ph:processingTime`. The
   later sections add the rest, such as `ph:doorOpenLatency` in module S2.
3. Validate the vocabulary against its rules:

   ```bash
   python tools/validate.py --shapes part2-software-design/parcelhub/shapes/PH00_Vocabulary.shapes.ttl part2-software-design/parcelhub/data/PH00_Vocabulary.ttl
   ```

4. In a copy of the vocabulary, delete the comment of `ph:technology` and validate the copy. The shapes report it.

## Common mistakes

- Defining a term in a view file. Keep every term in the vocabulary, so that there is one place to look.
- Naming a thing under `ph:`, or a term under `hub:`.
- Putting the unit in a comment only. A tool cannot read a comment. Add `qudt:hasUnit`.
- Adding up values in two units, such as seconds from one property and milliseconds from another. Give the
  properties in one calculation the same unit.
- Modelling every class in the code. Model what a team owns, deploys, depends on or checks.

## Exercise

ParcelHub's operations team wants to record incidents in the graph, so that a query can link an outage to the component
and, later, to the requirement that it breaks. Open [`exercise/S1_incidents.ttl`](exercise/S1_incidents.ttl) and
complete the five TODOs:

1. Define the class `ph:Incident`.
2. Define `ph:affects`, from an incident to a component.
3. Define the controlled list `ph:Severities` with three levels, and the property `ph:severity`.
4. Define `ph:openedAt` and `ph:timeToRestore`, with the unit on the property.
5. Record incident INC-0042.

Run `python tools/check.py S1`. The shapes check the rules of the method as well as the terms. A term under `hub:` or a
thing under `ph:` is reported. The starting file has 25 problems. The solution is in
[`solution/S1_incidents.ttl`](solution/S1_incidents.ttl).

## Further reading

- The [case study README](../parcelhub/README.md)
- [Best Practices for Publishing Linked Data](https://www.w3.org/TR/ld-bp/), on naming and vocabularies
- [QUDT](https://qudt.org/), including the [unit vocabulary](https://qudt.org/vocab/unit/)
