# S3: Requirements and quality attributes

A requirement in a document is a sentence. A requirement in the graph is a resource that links to the need behind it,
to the system that it constrains and, later, to the design and the tests. This module adds the requirements view to
ParcelHub: four stakeholder needs, seven system requirements, and limits that a query can compare with the design.

## Learning objectives

After this module, you can:

- Separate stakeholder needs from system requirements, and trace each one to the other.
- Write a measurable requirement as a property, a limit and a unit.
- Use `sh:xone` and a SPARQL constraint to check the form of requirements.
- Write a traceability matrix and a table of limits as SPARQL queries.

## Concepts

### Needs and requirements

A **stakeholder need** says what someone wants, in their own words. A **system requirement** says what the system
shall do, or how well, so that the need is met. [`PH02_Requirements.ttl`](../parcelhub/data/PH02_Requirements.ttl)
holds both:

```turtle
hub:SN-01 a ph:StakeholderNeed ;
    dcterms:identifier "SN-01" ;
    rdfs:label "Quick collection"@en ;
    ph:statement "Recipients want to collect a parcel in less than one minute, at any time of day."@en ;
    ph:appliesTo hub:parcelHub ;
    ph:stakeholder hub:recipient .

hub:SR-04 a ph:SystemRequirement ;
    dcterms:identifier "SR-04" ;
    rdfs:label "Door open latency"@en ;
    ph:statement "The system shall unlock the compartment within 2 seconds after a valid code is entered."@en ;
    ph:appliesTo hub:parcelHub ;
    ph:derivedFrom hub:SN-01 ;
    ph:constrains ph:doorOpenLatency ;
    ph:maximum 2 .
```

`ph:derivedFrom` links each system requirement to the needs that it serves. The shapes check the link in both
directions: every system requirement has a need, and every need has at least one system requirement. A need with no
requirement is a need that nothing in the design will meet.

### `ph:appliesTo`, not `ph:subject`

Use cases already have `ph:subject`, with the domain `ph:UseCase`. If requirements reused it, RDFS would infer that
every requirement is a use case. That is the domain trap from module [F3](../../part1-fundamentals/F3-rdfs-vocabularies/README.md).
Requirements therefore have their own property, `ph:appliesTo`. Before you reuse a property, read its domain.

### Measurable requirements

A measurable requirement has three parts:

| Part                    | Property                                        | SR-04                  |
| ----------------------- | ----------------------------------------------- | ---------------------- |
| What it constrains      | `ph:constrains`                                 | `ph:doorOpenLatency`   |
| The kind of limit       | `ph:maximum`, `ph:minimum` or `ph:requiredValue` | `ph:maximum`          |
| The limit               | A number, or a value such as `false`            | `2`                    |

The constrained property is one of the black-box properties from module S2. Its unit is on the property, so `2` means
2 seconds because `ph:doorOpenLatency qudt:hasUnit unit:SEC`. The requirement does not repeat the unit, and it cannot
disagree with it.

The SysML v2 course writes the same requirements with templates, such as `MaximumDuration` with a `require constraint`.
The graph does not need templates. The kind of limit is the property `ph:maximum`, and the comparison with the design
is a query, in modules S4 and S8.

SR-01 constrains no property. "Open the correct compartment" describes a behaviour, which has no number. Such a
requirement is still useful, but a query cannot check it, so module S8 verifies it with a test.

### Rules for requirements

[`shapes/PH02_Requirements.shapes.ttl`](../parcelhub/shapes/PH02_Requirements.shapes.ttl) holds the rules. Three of them
use techniques that are new in Part 2:

- **The IRI is the identifier.** A SPARQL constraint compares the IRI with `dcterms:identifier`, so `hub:SR-05` cannot
  say `"SR-15"`. A ticket, a test report and the graph then all use the same name.
- **Exactly one limit.** `sh:xone` passes when exactly one of its shapes passes:

  ```turtle
  sh:xone (
      [ sh:path ph:maximum ; sh:minCount 1 ]
      [ sh:path ph:minimum ; sh:minCount 1 ]
      [ sh:path ph:requiredValue ; sh:minCount 1 ]
  ) .
  ```

  A requirement with a maximum and a minimum is two requirements. Split it.
- **"Shall".** A system requirement's statement must contain the word "shall". A pattern cannot judge a good
  requirement, but it catches a wish written as a requirement.

The shapes also check that the property that a system requirement constrains belongs to the black box, which means
that its domain must be `ph:System`. A requirement on `ph:processingTime`, a property of components, is a design decision, not a system
requirement.

### Writing a good requirement

- **One requirement, one statement.** "Fast and secure" is two requirements.
- **On the black box.** Say what the system does, not which component does it. Software requirements, for single components, come in module S8.
- **Measurable where you can.** A limit, a property and a unit, so that a query can check the design.
- **Traced.** Every requirement to a need, and every need to a requirement.

## Worked example

Run these from the repository root. Each query reads the vocabulary, the context and the requirements.

1. Print the traceability matrix:

   ```bash
   python tools/query.py part2-software-design/parcelhub/queries/traceability.rq part2-software-design/parcelhub/data/PH00_Vocabulary.ttl part2-software-design/parcelhub/data/PH01_Context.ttl part2-software-design/parcelhub/data/PH02_Requirements.ttl
   ```

   Every need has at least one requirement. SN-01 has two, SR-01 and SR-04.
2. Run `queries/measurable-requirements.rq` in the same way. It lists six measurable requirements with their limits and
   units. SR-01 is not in the list, because it constrains nothing.
3. In a copy of `PH02_Requirements.ttl`, give SR-04 a second limit, `ph:minimum 1`, and validate the copy with the
   requirement shapes, together with the vocabulary and the context:

   ```bash
   P=part2-software-design/parcelhub
   python tools/validate.py --shapes $P/shapes/PH02_Requirements.shapes.ttl $P/data/PH00_Vocabulary.ttl $P/data/PH01_Context.ttl copy.ttl
   ```

   The report says that a measurable requirement has exactly one limit.

## Common mistakes

- Writing the limit in another unit, such as `ph:maximum 2000` for 2 seconds. The limit is always in the unit of the
  constrained property.
- Putting a maximum and a minimum on one requirement. Write two requirements.
- Constraining a component's property in a system requirement. The system requirement describes the black box.
- Leaving a need with no requirement. Either derive a requirement, or ask whether the need is in scope.
- Reusing a property for its name without reading its domain.

## Exercise

Carriers have asked for a fast booking API. Open [`exercise/S3_requirements.ttl`](exercise/S3_requirements.ttl), which
adds to the case study, and complete the three TODOs:

1. Add the stakeholder need `hub:SN-05`, "Fast booking".
2. Define the measurable property `ph:bookingResponseTime`. In a real change it would go in the vocabulary. Here, define
   it in your file.
3. Add the system requirement `hub:SR-08`: the Carrier API shall answer a booking request within 500 milliseconds.

Think about the unit before you write the limit. `python tools/check.py S3` applies the case study's shapes as well as
the module's, so your requirement also needs an identifier that matches its IRI, a statement with "shall" and exactly
one limit. The starting file has 9 problems. The solution is in [`solution/S3_requirements.ttl`](solution/S3_requirements.ttl).

## Further reading

- ISO/IEC/IEEE 29148, the international standard for requirements engineering, which describes the qualities of a
  good requirement
- [SHACL logical constraints](https://www.w3.org/TR/shacl/#core-components-logical), including `sh:xone`
- Module S3 of the [SysML v2 course](https://github.com/TokyoDanInJapan/sysml-software), for the same requirements with
  templates and formal constraints
