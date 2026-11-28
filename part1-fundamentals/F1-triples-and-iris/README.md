# F1: Graphs, triples and IRIs

RDF describes the world as a set of statements, and every statement has the same three parts. This module explains the
three parts, the kinds of thing that can fill them, and how to name things so that the names work across teams and
systems. It uses one running example, part of an online shop.

## Learning objectives

After this module, you can:

- Explain what a triple is, and why a graph is a set of triples.
- Tell IRIs, literals and blank nodes apart, and say where each one can appear.
- Read a literal's datatype and language tag.
- Compare an RDF graph with a table and with a JSON document.
- Choose IRIs for a software domain.

## Concepts

### A triple is one statement

A **triple** has a **subject**, a **predicate** and an **object**:

```turtle
ex:checkout ex:dependsOn ex:payments .
```

| Part      | Value          | Role                    |
| --------- | -------------- | ----------------------- |
| Subject   | `ex:checkout`  | The thing that the statement is about |
| Predicate | `ex:dependsOn` | The relationship or property         |
| Object    | `ex:payments`  | The value, or the other thing        |

The statement reads "checkout depends on payments". Every fact in RDF has this shape, whether it states a type, a name,
a number or a link. In Turtle, the notation that this course uses, a triple ends with a full stop.

### A graph is a set of triples

A **graph** is a set of triples. Draw each subject and object as a node and each predicate as an arrow, and the triples
form a network:

```text
                 ex:dependsOn
  ex:checkout ------------------> ex:payments
       |                              |
       | ex:ownedBy                   | ex:ownedBy
       v                              v
  ex:paymentsTeam <-------------------+
```

Because a graph is a set:

- **The order of triples has no meaning.** Two files with the same triples in a different order hold the same graph.
- **A repeated triple counts once.** Write the same statement twice, and the graph still holds it once.
- **There is no schema to fill in.** Any resource can have any property, and you can add a new kind of statement at any
  time.

### IRIs name things

An **IRI** (Internationalised Resource Identifier) is a global name, written like a web address. `ex:checkout` is short
for this IRI:

```text
https://shop.example/ns#checkout
```

The `@prefix` line at the top of a Turtle file says what `ex:` stands for:

```turtle
@prefix ex: <https://shop.example/ns#> .
```

The same IRI means the same thing in every file and every system. If two teams both write
`<https://shop.example/ns#checkout>`, their statements are about the same service, and you can merge their files
without any mapping. Predicates are IRIs too, so `ex:dependsOn` has one meaning everywhere that it appears.

An IRI does not have to lead to a web page. It is a name first.

### Literals are values

A **literal** is a value, such as a string, a number or a date. A literal has a **datatype**:

| Turtle                        | Datatype         | Meaning                       |
| ----------------------------- | ---------------- | ----------------------------- |
| `3`                           | `xsd:integer`    | The number 3                  |
| `"3"`                         | `xsd:string`     | The text "3"                  |
| `"2024-03-01"^^xsd:date`      | `xsd:date`       | 1 March 2024                  |
| `"Checkout"@en`               | `rdf:langString` | The English word "Checkout"   |

`3` and `"3"` are different literals, so `ex:replicas 3` and `ex:replicas "3"` are two different triples. A **language
tag** such as `@en` or `@de` marks the language of a string. One resource can have a label in each language:

```turtle
ex:checkout rdfs:label "Checkout"@en .
ex:checkout rdfs:label "Kasse"@de .
```

A literal can only be an object. A value has no properties of its own, so it can never be the subject of a triple.

### Blank nodes are things without a name

A **blank node** is a resource with no IRI. Use it for something that only matters as part of something else, such as
the endpoint of one service:

```turtle
ex:checkout ex:endpoint _:checkoutEndpoint .
_:checkoutEndpoint ex:path "/api/checkout" .
_:checkoutEndpoint ex:method "POST" .
```

The label `_:checkoutEndpoint` is local to the file. Nothing outside the file can refer to the endpoint. Module F2 shows
a shorter way to write blank nodes, and explains why they make diffs harder to read.

### Compared with tables and JSON

| Question                         | Table                   | JSON                       | RDF                                 |
| -------------------------------- | ----------------------- | -------------------------- | ----------------------------------- |
| What is one fact?                | A cell in a row         | A key and a value          | A triple                            |
| Who decides the structure?       | The schema, in advance  | Each document              | Nobody. Any resource, any property  |
| How do you refer to another row? | A foreign key           | A copy, or an ID by convention | An IRI that means the same everywhere |
| How do you merge two sources?    | Match the schemas first | Write code                 | Put the triples in one graph        |

The last row is the main reason to use RDF for software descriptions. The service catalogue, the deployment records and
the requirements can come from different teams and tools, and they join wherever they use the same IRIs.

### Choosing IRIs

- **Use a domain that you control**, so that nobody else mints the same IRIs. This course uses the `.example` top-level
  domain, which is reserved for documentation and can never belong to a real site.
- **Keep IRIs stable.** Other graphs will refer to them. Leave out facts that change, such as the owning team, the
  version or the environment. Write those as triples instead.
- **Make local names readable.** `ex:checkout` is easier to review than `ex:svc-0042`.
- **Give each thing one IRI.** Two IRIs for the same service split its facts in two. Module F4 explains how RDF handles
  that when it happens anyway.

## Worked example

Open [`examples/F1_shop.ttl`](examples/F1_shop.ttl). It writes one triple per statement, which is long but easy to read.
Module F2 shows the shorthands.

1. Find the triples about `ex:checkout`. There are nine, including the blank node that links to its endpoint.
2. Print the whole graph with full IRIs:

   ```bash
   python tools/triples.py part1-fundamentals/F1-triples-and-iris/examples/F1_shop.ttl
   ```

   The tool prints each triple as one line of N-Triples, sorted, then the count. The first lines are:

   ```text
   <https://shop.example/ns#checkout> <http://www.w3.org/1999/02/22-rdf-syntax-ns#type> <https://shop.example/ns#Service> .
   <https://shop.example/ns#checkout> <http://www.w3.org/2000/01/rdf-schema#label> "Checkout"@en .
   <https://shop.example/ns#checkout> <http://www.w3.org/2000/01/rdf-schema#label> "Kasse"@de .
   ```

   The last line says `16 triples`.

3. Copy the file, add the line `ex:checkout ex:dependsOn ex:payments .` a second time and print the copy. It still has
   16 triples, because a graph is a set.
4. Now add `ex:checkout ex:replicas "3" .` to the copy instead. The count rises to 17, because `"3"` is not `3`.
5. Compare the example with your copy:

   ```bash
   python tools/triples.py --same part1-fundamentals/F1-triples-and-iris/examples/F1_shop.ttl <your-copy>.ttl
   ```

   The tool lists the triples that only one of the files holds.

## Common mistakes

- Writing an IRI as a string. `"https://git.shop.example/search"` is text, and nothing can link to it. Write
  `<https://git.shop.example/search>`.
- Writing a number in quotation marks. `"3"` is a string, so a check for a number fails.
- Leaving out the language tag on a label that a person reads. Add `@en`, so that a second language can follow.
- Putting a changing fact in an IRI, such as `ex:paymentsTeam-checkout`. When the team changes, every link breaks.
- Using two IRIs for one thing, for example `ex:checkout` in one file and `ex:checkoutService` in another.

## Exercise

Open [`exercise/F1_exercise.ttl`](exercise/F1_exercise.ttl). It describes two teams. Complete the three TODOs, one triple
per statement:

1. Describe the search service `ex:search`. It is an `ex:Service`, its English label is "Search", the discovery team
   owns it, and its repository is `https://git.shop.example/search`.
2. Describe the catalogue service `ex:catalogue` in the same way. Its label is "Catalogue", the discovery team owns
   it, and its repository is `https://git.shop.example/catalogue`.
3. Describe the basket service `ex:basket`. Its label is "Basket", the basket team owns it, its repository is
   `https://git.shop.example/basket`, and it depends on the catalogue.

Run `python tools/check.py F1` after each TODO. The checker starts with 13 problems, and each message says what is
missing. The solution is in [`solution/F1_solution.ttl`](solution/F1_solution.ttl).

Extension: draw the graph of your solution on paper, with one node for each subject and object and one arrow for each
triple. Count the arrows, then check the count with `tools/triples.py`.

## Further reading

- [RDF 1.1 Primer](https://www.w3.org/TR/rdf11-primer/), a short introduction from the W3C
- [RDF 1.1 Concepts and Abstract Syntax](https://www.w3.org/TR/rdf11-concepts/), the definitions of triples, graphs,
  IRIs, literals and blank nodes
- [Cool URIs for the Semantic Web](https://www.w3.org/TR/cooluris/), on choosing IRIs
- [RFC 2606](https://www.rfc-editor.org/rfc/rfc2606), which reserves the `.example` domain
