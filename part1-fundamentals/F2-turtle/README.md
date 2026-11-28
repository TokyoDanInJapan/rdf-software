# F2: Turtle in depth

Module F1 wrote one triple per statement. Real graphs use Turtle's shorthands, which group the triples about one
subject into one readable block. This module covers every shorthand that the course uses, the literal forms, blank nodes
and lists, and a house style that keeps diffs easy to review. The graph never changes. Only the text does.

## Learning objectives

After this module, you can:

- Write prefixes, and use `a`, `;` and `,` to group triples.
- Write numbers, booleans, dates, durations and long strings as literals.
- Write blank nodes with `[ ]` and lists with `( )`, and say which triples they stand for.
- Explain why blank nodes make diffs and merges harder.
- Read N-Triples, and say when to use it instead of Turtle.

## Concepts

### Prefixes

A prefix declaration gives a short name to the start of an IRI:

```turtle
@prefix ex:   <https://shop.example/ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd:  <http://www.w3.org/2001/XMLSchema#> .
```

After these lines, `ex:checkout` means `<https://shop.example/ns#checkout>`. Turtle also accepts the SPARQL form
`PREFIX ex: <https://shop.example/ns#>`, without the `@` and the full stop. This course uses `@prefix`.

### `a`, `;` and `,`

Three shorthands remove repetition:

| Shorthand | Meaning                                    |
| --------- | ------------------------------------------ |
| `a`       | `rdf:type`                                 |
| `;`       | Same subject, next predicate               |
| `,`       | Same subject and predicate, next object    |

These five triples from module F1:

```turtle
ex:checkout rdf:type ex:Service .
ex:checkout rdfs:label "Checkout"@en .
ex:checkout rdfs:label "Kasse"@de .
ex:checkout ex:dependsOn ex:payments .
ex:checkout ex:dependsOn ex:basket .
```

become one statement:

```turtle
ex:checkout a ex:Service ;
    rdfs:label "Checkout"@en, "Kasse"@de ;
    ex:dependsOn ex:payments, ex:basket .
```

The graph is the same, with the same five triples. Only the full stop ends the statement.

### Literals

Numbers and booleans have a short form. Other datatypes need `^^` and the datatype IRI:

| Turtle                        | Datatype       | Notes                                      |
| ----------------------------- | -------------- | ------------------------------------------ |
| `3`                           | `xsd:integer`  | A whole number                             |
| `1.5`                         | `xsd:decimal`  | An exact decimal                           |
| `1.5e3`                       | `xsd:double`   | A floating-point number                    |
| `true`                        | `xsd:boolean`  | Also `false`                               |
| `"PT30S"^^xsd:duration`       | `xsd:duration` | 30 seconds, in ISO 8601 form               |
| `"2024-03-01"^^xsd:date`      | `xsd:date`     | 1 March 2024                               |
| `"Checkout"@en`               | `rdf:langString` | A string in a language                   |
| `"""…"""@en`                  | `rdf:langString` | Three quotation marks allow real line breaks inside the string |

Without `^^xsd:duration`, `"PT30S"` is a plain string, and a check for a duration fails.

### Blank nodes with `[ ]`

Square brackets write a blank node in place, with its triples inside:

```turtle
ex:checkout ex:endpoint [
    ex:path "/api/checkout" ;
    ex:method "POST"
] .
```

This is the same graph as the labelled form from module F1, `ex:checkout ex:endpoint _:e . _:e ex:path ... .`. The
endpoint now sits inside the service that owns it.

### Lists with `( )`

Parentheses write an ordered list:

```turtle
ex:checkout ex:regions ( "eu-west" "us-east" "ap-northeast" ) .
```

RDF has no list type, so Turtle expands the list into a chain of blank nodes with `rdf:first` and `rdf:rest`. The line
above is seven triples:

```text
ex:checkout ex:regions _:1 .
_:1 rdf:first "eu-west" .       _:1 rdf:rest _:2 .
_:2 rdf:first "us-east" .       _:2 rdf:rest _:3 .
_:3 rdf:first "ap-northeast" .  _:3 rdf:rest rdf:nil .
```

Use a list only when the order matters. For an unordered set of values, repeat the predicate with `,`.

### Why blank nodes make diffs harder

A blank node has no name outside its file, and a tool gives it a new label every time it reads the file. This has three
effects:

- **Another graph cannot refer to it.** A deployment record cannot say "this endpoint" about the checkout endpoint.
- **Line diffs become noisy.** Write the graph out twice as N-Triples, and every blank node label changes.
- **Comparing graphs needs more than a text diff.** `tools/triples.py --same` matches blank nodes by structure, which a
  line diff cannot do.

Give an IRI to anything that another file might refer to, or that a reviewer needs to follow over time. Keep blank nodes
for small details inside one resource, such as an endpoint or a list.

### N-Triples

**N-Triples** writes one triple per line, with full IRIs and no prefixes:

```text
<https://shop.example/ns#checkout> <https://shop.example/ns#replicas> "3"^^<http://www.w3.org/2001/XMLSchema#integer> .
```

It is hard to read, but easy for tools. Each line stands alone, so you can sort, split, count and merge files with
ordinary text tools. Every N-Triples file is also valid Turtle. Use Turtle for files that people edit and review, and
N-Triples for files that tools exchange.

### A house style for review

Turtle allows many layouts for the same graph. Pick one, so that a diff shows the change and not the layout:

- One statement per subject, with a blank line between statements.
- `a` first, then labels and comments, then the other predicates in a fixed order.
- Four spaces of indent, and prefixes aligned at the top of the file.
- One object per line when a predicate has long objects. Short objects can share a line with `,`.

## Worked example

Open [`examples/F2_service.ttl`](examples/F2_service.ttl) and [`examples/F2_service.nt`](examples/F2_service.nt). They
hold the same graph, the checkout service and its team.

1. Find each shorthand in the Turtle file: `a`, `;`, `,`, a short number, a boolean, a duration, a date, a long string,
   a blank node in brackets and a list.
2. Confirm that the two files hold the same graph:

   ```bash
   python tools/triples.py --same part1-fundamentals/F2-turtle/examples/F2_service.ttl part1-fundamentals/F2-turtle/examples/F2_service.nt
   ```

   The tool reports `Same graph: both files hold the same 25 triples.`

3. Find the six `rdf:first` and `rdf:rest` lines in the N-Triples file. They are the list of regions.
4. In a copy of the Turtle file, move `ex:repository` to the top of the statement and compare again. The graph is still
   the same.

## Common mistakes

- Ending a statement with `.` instead of `;`. The next line then starts with a predicate, which is a syntax error.
- Writing a typed value without its datatype, such as `"PT30S"` instead of `"PT30S"^^xsd:duration`.
- Writing a number in quotation marks, such as `"0.5"`. That is a string, not a decimal.
- Expecting `_:e` in one file to match `_:e` in another. Blank node labels are local to their file.
- Using a list for values whose order does not matter. A list is seven triples where three would do.

## Exercise

Open [`exercise/F2_exercise.ttl`](exercise/F2_exercise.ttl). It describes the catalogue service as N-Triples, 23 triples
on 23 lines. Rewrite the file in place as tidy Turtle with the same triples:

1. Add the prefixes `ex:`, `rdfs:` and `xsd:`.
2. Write one statement for the catalogue and one for the discovery team, with `a`, `;` and `,`.
3. Write the numbers and the boolean in their short form.
4. Write the endpoint with `[ ]` and the locales with `( )`.

Run `python tools/check.py F2` as you go. The checker runs two kinds of check:

- **Style rules** in [`checks/style.txt`](checks/style.txt) report full IRIs, `_:` labels and subjects that start more
  than one statement.
- **The graph check** compares your graph with [`checks/F2_catalogue.expected.nt`](checks/F2_catalogue.expected.nt). It
  lists every `missing triple` and `extra triple`, so you know at once if a rewrite changed the meaning.

The starting file has 12 problems. The solution is in [`solution/F2_solution.ttl`](solution/F2_solution.ttl).

Extension: write the same graph again in a different layout, in a new file outside the course folders, and compare it
with your solution with `tools/triples.py --same`.

## Further reading

- [RDF 1.1 Turtle](https://www.w3.org/TR/turtle/), the full grammar
- [RDF 1.1 N-Triples](https://www.w3.org/TR/n-triples/)
- [XML Schema datatypes](https://www.w3.org/TR/xmlschema11-2/), which define `xsd:duration`, `xsd:date` and the others
