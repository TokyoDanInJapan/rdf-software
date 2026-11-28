# F8: JSON-LD, named graphs and provenance

Software already speaks JSON. JSON-LD lets an ordinary JSON document mean a set of triples, so an API response or a
catalogue export can join the graph without a converter. This module also adds two things that a graph fed by many
sources needs: **named graphs**, which keep each source's triples apart, and **provenance**, which records who stated
them and when.

## Learning objectives

After this module, you can:

- Explain how a JSON-LD `@context` turns JSON keys and values into IRIs and literals.
- Write a context for an existing JSON document, without changing the document.
- Put the triples from each source in a named graph, and query them with `GRAPH`.
- Record where a graph came from with PROV-O.

## Concepts

### JSON-LD is JSON with a context

A JSON-LD document is a JSON document with one extra key, `@context`. The context says what each key and value means:

```json
{
  "@context": {
    "@base": "https://shop.example/id/",
    "@vocab": "https://shop.example/ns#",
    "rdfs": "http://www.w3.org/2000/01/rdf-schema#",
    "schema": "https://schema.org/",
    "id": "@id",
    "type": "@type",
    "name": { "@id": "rdfs:label", "@language": "en" },
    "owner": { "@id": "ownedBy", "@type": "@id" },
    "dependsOn": { "@type": "@id" },
    "repository": { "@id": "schema:codeRepository", "@type": "@id" }
  },
  "id": "checkout",
  "type": "Service",
  "name": "Checkout",
  "owner": "payments-team",
  "replicas": 3,
  "dependsOn": ["basket", "payments"],
  "repository": "https://git.shop.example/checkout"
}
```

Everything below the context is ordinary JSON that any program can read. A JSON-LD processor reads the same document as
seven triples, the same graph as this Turtle:

```turtle
id:checkout a ex:Service ;
    rdfs:label "Checkout"@en ;
    ex:ownedBy id:payments-team ;
    ex:replicas 3 ;
    ex:dependsOn id:basket, id:payments ;
    schema:codeRepository <https://git.shop.example/checkout> .
```

### What the context says

| Context entry                              | Effect                                                              |
| ------------------------------------------ | ------------------------------------------------------------------- |
| `"id": "@id"`                              | The value of `id` is the IRI of the node                            |
| `"type": "@type"`                          | The value of `type` is its class                                    |
| `"@base": "https://shop.example/id/"`      | A relative IRI such as `checkout` becomes `https://shop.example/id/checkout` |
| `"@vocab": "https://shop.example/ns#"`     | A key or a type with no other mapping, such as `replicas`, becomes `ex:replicas` |
| `"rdfs": "http://...rdf-schema#"`          | A prefix, as in Turtle                                              |
| `"name": { "@id": "rdfs:label" }`          | The key `name` means `rdfs:label`                                   |
| `"@language": "en"`                        | The value is an English string                                      |
| `"@type": "@id"`                           | The value is an IRI, not a string                                   |
| `"@type": "xsd:dateTime"`                  | The value is a literal of that datatype                             |

JSON numbers and booleans become `xsd:integer`, `xsd:double` and `xsd:boolean` literals with no extra mapping. A JSON
array gives one triple for each item, so `"dependsOn": ["basket", "payments"]` is two triples.

### Things and terms in two namespaces

The example puts the things that the shop describes, such as services and teams, under `https://shop.example/id/`, and
keeps the vocabulary under `https://shop.example/ns#`. JSON identifiers such as `"checkout"` then resolve against
`@base` with no change to the JSON. Many published graphs use this split.

### A key with no mapping is dropped

A JSON-LD processor ignores any key that the context does not map, and it gives no warning. An empty context therefore
gives an empty graph. The exercise starts from that point.

### Named graphs

A **named graph** is a graph with an IRI of its own. A **dataset** holds a default graph and any number of named graphs.
TriG is Turtle with braces around each named graph:

```turtle
src:catalogue {
    id:checkout a ex:Service ;
        ex:ownedBy id:payments-team .
}

src:deployments {
    id:checkout ex:replicas 3 .
}
```

Put the triples from each source in a graph of their own. When a source sends a new export, replace its graph and leave
the others alone. When two sources disagree, the graph names say which source stated what.

A `GRAPH` pattern in SPARQL matches inside named graphs, and binds the graph name to a variable:

```sparql
SELECT ?property ?value ?source
WHERE { GRAPH ?source { id:checkout ?property ?value } }
```

The course tools read TriG with every named graph. Reading TriG needs care. rdflib reads a TriG file into a plain graph
without an error, but keeps only the default graph. The tools use a dataset instead, in `tools/rdfio.py`.

### Provenance with PROV-O

A graph name is an IRI, so triples can describe the graph itself. [PROV-O](https://www.w3.org/TR/prov-o/) is the W3C
vocabulary for provenance. It has three main classes. An **entity** is a thing, such as a graph or a file. An
**activity** is something that happened, such as an export. An **agent** is a person, a team or a program:

```turtle
src:catalogue a prov:Entity ;
    prov:wasAttributedTo id:platform-team ;
    prov:wasGeneratedBy id:catalogue-export ;
    prov:generatedAtTime "2026-11-28T02:00:00Z"^^xsd:dateTime .
```

| Property                  | From     | To        | Meaning                                  |
| ------------------------- | -------- | --------- | ---------------------------------------- |
| `prov:wasAttributedTo`    | Entity   | Agent     | Who is responsible for it                |
| `prov:wasGeneratedBy`     | Entity   | Activity  | What made it                             |
| `prov:generatedAtTime`    | Entity   | Date-time | When it was made                         |
| `prov:wasDerivedFrom`     | Entity   | Entity    | What it was made from                    |
| `prov:wasAssociatedWith`  | Activity | Agent     | Who ran the activity                     |

### Statements about statements

Named graphs give provenance for a whole source. Sometimes one triple needs a note of its own, such as "the platform
team says that checkout has three replicas, with high confidence". RDF 1.2 adds **triple terms** for this, so that a
triple can be the object of another triple. RDF 1.2 is not yet a W3C Recommendation, so this course uses named graphs.
See [What's New in RDF 1.2](https://www.w3.org/TR/rdf12-new/).

## Worked example

1. Open [`examples/F8_service.jsonld`](examples/F8_service.jsonld) and [`examples/F8_service.ttl`](examples/F8_service.ttl).
   Match each JSON key with its triple. Then confirm that they hold the same graph:

   ```bash
   python tools/triples.py --same part1-fundamentals/F8-json-ld-and-graphs/examples/F8_service.jsonld part1-fundamentals/F8-json-ld-and-graphs/examples/F8_service.ttl
   ```

2. In a copy of the JSON-LD file, delete `"@type": "@id"` from `owner` and compare again. The owner is now the string
   `"payments-team"`, not a team.
3. Open [`examples/F8_sources.trig`](examples/F8_sources.trig). Find the two named graphs and the provenance of each.
4. Run [`examples/F8_who_said.rq`](examples/F8_who_said.rq) against it with `tools/query.py`. Each fact about the
   checkout service comes with its source, the agent behind the source and the time.

## Common mistakes

- Leaving out `"@type": "@id"` for a key whose value is a reference. The value becomes a string.
- Leaving out a mapping. The key and its value disappear without a warning.
- Expecting `@base` to work like a prefix. A relative IRI resolves like a link on a web page, so `@base` should end with
  `/`. With a base that ends in `#`, such as `https://shop.example/ns#`, the identifier `checkout` resolves to
  `https://shop.example/checkout`.
- Reading TriG into a tool that keeps only the default graph. Count the triples before and after.
- Recording provenance in comments. Comments are not triples, so no query can find them.

## Exercise

Open [`exercise/F8_catalogue.jsonld`](exercise/F8_catalogue.jsonld). It is a catalogue export from the platform team,
with two services and the details of the export. Its `@context` is empty, so it holds no triples.

Write the context. Do not change anything below it. The checker compares the result with
[`checks/F8_catalogue.expected.ttl`](checks/F8_catalogue.expected.ttl):

| JSON key       | Means                                                       |
| -------------- | ----------------------------------------------------------- |
| `id`, `type`   | The node's IRI and class. Identifiers resolve against `https://shop.example/id/`, and types against `https://shop.example/ns#` |
| `name`         | `rdfs:label`, in English                                    |
| `owner`        | `ex:ownedBy`, a reference                                   |
| `replicas`     | `ex:replicas`                                               |
| `dependsOn`    | `ex:dependsOn`, references                                  |
| `repository`   | `schema:codeRepository`, a reference                        |
| `services`     | `ex:includes`, from the catalogue to each service           |
| `attributedTo` | `prov:wasAttributedTo`, a reference                         |
| `generatedBy`  | `prov:wasGeneratedBy`, a reference                          |
| `generatedAt`  | `prov:generatedAtTime`, an `xsd:dateTime`                   |

Run `python tools/check.py F8` as you go. It lists the missing and extra triples, so a string where an IRI belongs
shows up as one of each. The starting file is missing all 19 triples. The solution is in
[`solution/F8_catalogue.jsonld`](solution/F8_catalogue.jsonld).

Extension: write a TriG file with two named graphs, one for your catalogue graph and one for a deployment record of the
same two services, and give each graph its provenance.

## Further reading

- [JSON-LD 1.1](https://www.w3.org/TR/json-ld11/), the W3C Recommendation
- [JSON-LD Playground](https://json-ld.org/playground/), to try a context in a browser
- [RDF 1.1 TriG](https://www.w3.org/TR/trig/)
- [PROV-O: The PROV Ontology](https://www.w3.org/TR/prov-o/)
- [What's New in RDF 1.2](https://www.w3.org/TR/rdf12-new/), including triple terms
