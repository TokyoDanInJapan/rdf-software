# F3: Vocabularies with RDFS

The shop graph in modules F1 and F2 used terms such as `ex:Service` and `ex:ownedBy` without saying what they mean. A
**vocabulary** defines those terms: which classes exist, which properties connect them, and what each one means. RDF
Schema (RDFS) is the W3C language for writing a vocabulary. This module writes a small vocabulary for the shop's
software, and shows when to reuse an existing vocabulary instead of inventing a term.

## Learning objectives

After this module, you can:

- Define classes and properties with RDFS, and document each one with a label and a comment.
- Build hierarchies with `rdfs:subClassOf` and `rdfs:subPropertyOf`.
- Explain what `rdfs:domain` and `rdfs:range` do, and why they do not check data.
- Reuse Dublin Core, SKOS, schema.org and QUDT terms where they fit.
- Decide when to define your own term.

## Concepts

### A vocabulary is also a graph

A vocabulary is written in RDF, like the data that uses it. A class is a resource with the type `rdfs:Class`, and a
property is a resource with the type `rdf:Property`:

```turtle
ex:Service a rdfs:Class ;
    rdfs:subClassOf ex:Component ;
    rdfs:label "Service"@en ;
    rdfs:comment "A component that runs as a process and answers requests."@en .

ex:ownedBy a rdf:Property ;
    rdfs:label "owned by"@en ;
    rdfs:comment "The team that is responsible for the component."@en ;
    rdfs:domain ex:Component ;
    rdfs:range ex:Team .
```

The vocabulary and the data can sit in one file, or in two. This course keeps them apart, so that the vocabulary can
change through its own reviews.

Give every term a label and a comment. The label is the name that people read. The comment is the definition, and it is
the only thing that tells a new reader what the term means.

### Hierarchies

`rdfs:subClassOf` says that every member of one class is also a member of another:

```text
ex:Component
├── ex:Service
└── ex:DataStore
    └── ex:Cache
```

A cache is a data store, and a data store is a component, so anything that is true of every component is true of every
cache.

`rdfs:subPropertyOf` does the same for properties. In the example vocabulary, calling another service's API is one way of
depending on it:

```turtle
ex:callsApiOf rdfs:subPropertyOf ex:dependsOn .
```

So `ex:checkout ex:callsApiOf ex:payments` also means `ex:checkout ex:dependsOn ex:payments`. A query for dependencies
finds both kinds once module F4 adds inference.

### Domain and range add types

`rdfs:domain` and `rdfs:range` look like type declarations from a programming language. In RDFS, they tell a
reasoner what to **infer**:

- `ex:ownedBy rdfs:domain ex:Component` means "anything with an owner is a component".
- `ex:ownedBy rdfs:range ex:Team` means "anything that owns something is a team".

Now suppose someone writes this:

```turtle
ex:search ex:ownedBy ex:alice .
```

Alice is a person, not a team. A programmer expects an error. RDFS gives no error. It infers that `ex:alice` is an
`ex:Team`, and, through `ex:Team rdfs:subClassOf schema:Organization`, a `schema:Organization` too. The statement is
consistent, so nothing is wrong as far as RDFS can tell.

This is the most common surprise for software engineers. Module F4 explains the reason, the open-world assumption.
Module F7 shows how to check data with SHACL, which does report this kind of mistake.

### Reuse before you invent

Many terms that a software vocabulary needs exist already. A reused term means the same thing to every tool and team
that knows it.

| Vocabulary  | Prefix     | Reuse it for                                           | Example                        |
| ----------- | ---------- | ------------------------------------------------------ | ------------------------------ |
| RDFS        | `rdfs:`    | Names and definitions                                  | `rdfs:label`, `rdfs:comment`   |
| Dublin Core | `dcterms:` | Descriptions, dates, creators, titles                  | `dcterms:description`          |
| SKOS        | `skos:`    | Controlled lists, such as stages, tiers or categories  | `skos:Concept`, `skos:prefLabel` |
| schema.org  | `schema:`  | Common things on the web, including software           | `schema:codeRepository`        |
| QUDT        | `qudt:`    | Quantities with units                                  | `qudt:hasUnit unit:MebiBYTE`   |

The example data uses all of them except SKOS, which the exercise uses for a list of lifecycle stages:

```turtle
ex:checkout a ex:Service ;
    rdfs:label "Checkout"@en ;
    dcterms:description "Takes the basket, charges the customer and creates the order."@en ;
    ex:memoryLimit [
        a qudt:QuantityValue ;
        qudt:numericValue 512 ;
        qudt:hasUnit unit:MebiBYTE
    ] ;
    schema:codeRepository <https://git.shop.example/checkout> .
```

`512` alone could mean bytes, megabytes or mebibytes. QUDT records the unit with the number, so a tool can convert it or
compare it with a limit in another unit.

### Controlled lists with SKOS

A **controlled list** is a fixed set of values, such as lifecycle stages. Model each value as a resource, not as a
string. SKOS gives the pattern: a concept scheme, and a concept for each value.

```turtle
ex:Lifecycle a skos:ConceptScheme .

ex:production a skos:Concept ;
    skos:inScheme ex:Lifecycle ;
    skos:prefLabel "production"@en .
```

A resource can have labels in several languages, and other graphs can link to it. A string such as `"prod"` can do
neither, and the next team writes `"production"`.

### When to define your own term

Define a term in your own namespace when:

- no existing term has the meaning that you need, or
- an existing term is close, but its definition does not fit. Then define your own and link it with
  `rdfs:subClassOf` or `rdfs:subPropertyOf`, as `ex:Team` does with `schema:Organization`.

Do not reuse a term only because its name matches. Read its definition first. A term whose meaning you change
misleads every tool that knows the original.

## Worked example

Open [`examples/F3_vocabulary.ttl`](examples/F3_vocabulary.ttl) and [`examples/F3_data.ttl`](examples/F3_data.ttl).

1. In the vocabulary, find the three classes and draw their hierarchy. Include `schema:Organization`.
2. Find `ex:callsApiOf`. Say what a reasoner adds to the data because of its `rdfs:subPropertyOf`, `rdfs:domain` and
   `rdfs:range`. The answer is three triples: `ex:checkout ex:dependsOn ex:payments`, and `ex:Component` as a type of
   both services.
3. In the data, find each reused term and name the vocabulary that it comes from.
4. Suppose that someone adds `ex:search ex:ownedBy ex:alice`. Write down the types that RDFS infers for `ex:alice` and
   `ex:search`. Module F4 checks your answer with a reasoner.

## Common mistakes

- Treating `rdfs:domain` and `rdfs:range` as checks. They add types. They never reject data.
- Giving a property two domains, such as `rdfs:domain ex:Service, ex:DataStore`, to mean "either". RDFS reads it as
  "both", so every subject becomes a service and a data store.
- Writing controlled values as strings, such as `ex:lifecycle "prod"`. Use SKOS concepts.
- Leaving out the unit of a quantity. Use QUDT, or at least put the unit in the property name, such as `ex:memoryMiB`.
- Reusing a term for its name and not its meaning.

## Exercise

Open [`exercise/F3_exercise.ttl`](exercise/F3_exercise.ttl). It has the vocabulary from the example, a team and a
service. Complete the six TODOs:

1. Define the class `ex:DataStore`, a kind of `ex:Component`.
2. Define the class `ex:Cache`, a kind of `ex:DataStore`.
3. Define the property `ex:usesDataStore`, from a service to a data store.
4. Define `ex:readsFrom` and `ex:writesTo` as sub-properties of `ex:usesDataStore`.
5. Define the SKOS concept scheme `ex:Lifecycle` with three stages, and the property `ex:lifecycle`.
6. Describe the session cache, and say that the basket writes to it.

Give every new class and property an English label and comment. Run `python tools/check.py F3` as you go. The starting
file has 29 problems. The solution is in [`solution/F3_solution.ttl`](solution/F3_solution.ttl).

Extension: give `ex:sessionCache` a memory limit of 256 MiB with QUDT, as in the example data.

## Further reading

- [RDF Schema 1.1](https://www.w3.org/TR/rdf-schema/), the W3C Recommendation
- [DCMI Metadata Terms](https://www.dublincore.org/specifications/dublin-core/dcmi-terms/), the Dublin Core terms
- [SKOS Simple Knowledge Organization System Primer](https://www.w3.org/TR/skos-primer/)
- [schema.org](https://schema.org/), including [`codeRepository`](https://schema.org/codeRepository)
- [QUDT](https://qudt.org/), with the [unit vocabulary](https://qudt.org/vocab/unit/), for example
  [`MebiBYTE`](https://qudt.org/vocab/unit/MebiBYTE.html)
