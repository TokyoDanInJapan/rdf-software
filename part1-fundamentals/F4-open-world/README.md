# F4: The open world: inference and a little OWL

RDF was designed for data that comes from many sources, any of which can add facts later. So RDF never assumes that it
has the whole story. This module explains the two assumptions that follow from that design. It shows what a reasoner
adds to a graph, and introduces the few OWL terms that are useful in a software graph. It ends with what a reasoner
cannot do, which is the reason for SHACL in module F7.

## Learning objectives

After this module, you can:

- Explain the open-world assumption, and what a missing triple means.
- Explain why two IRIs can name the same thing, and what `owl:sameAs` does.
- Predict the triples that RDFS inference adds to a graph, and check the prediction with a reasoner.
- Use `owl:TransitiveProperty`, `owl:inverseOf`, `owl:FunctionalProperty` and `owl:disjointWith`, and say what each one
  infers.
- Explain why a reasoner cannot report a missing value.

## Concepts

### A missing triple means "unknown"

The shop graph in [`examples/F4_shop.ttl`](examples/F4_shop.ttl) says that the discovery team owns the catalogue. It
says nothing about who owns the basket.

A database reads that as "the basket has no owner". RDF reads it as "the owner of the basket is unknown". Another file
might state the owner tomorrow, and the two files would merge without conflict. This is the **open-world assumption**.
A graph never claims to be complete, so the absence of a triple proves nothing.

The assumption suits a graph that many teams and tools feed. It does not suit a check such as "every service has an
owner". That check needs a closed world, which module F7 adds with SHACL.

### Two names can mean one thing

RDF also makes no **unique name assumption**. Two different IRIs can name the same thing. In
[`examples/F4_same_as.ttl`](examples/F4_same_as.ttl), the payments team calls a service `ex:checkout`, and the platform
team calls it `ex:checkoutService`. `owl:sameAs` says that they are one service:

```turtle
ex:checkout ex:ownedBy ex:paymentsTeam .
ex:checkoutService ex:replicas 3 .
ex:checkout owl:sameAs ex:checkoutService .
```

A reasoner then copies every fact from each name to the other, so both names have an owner and three replicas. Use
`owl:sameAs` only when the two names really mean one thing. A wrong `owl:sameAs` merges two services, and every query
afterwards mixes their facts.

### A reasoner adds what follows

A **reasoner** applies rules to a graph and adds the triples that follow from it. The RDFS rules are the ones that
module F3 described:

| Rule                 | If the graph has                                    | The reasoner adds   |
| -------------------- | --------------------------------------------------- | ------------------- |
| `rdfs:subClassOf`    | `ex:Service rdfs:subClassOf ex:Component` and `ex:x a ex:Service` | `ex:x a ex:Component` |
| `rdfs:subPropertyOf` | `ex:callsApiOf rdfs:subPropertyOf ex:dependsOn` and `ex:x ex:callsApiOf ex:y` | `ex:x ex:dependsOn ex:y` |
| `rdfs:domain`        | `ex:ownedBy rdfs:domain ex:Component` and `ex:x ex:ownedBy ex:t` | `ex:x a ex:Component` |
| `rdfs:range`         | `ex:ownedBy rdfs:range ex:Team` and `ex:x ex:ownedBy ex:t` | `ex:t a ex:Team` |

The reasoner never removes a triple, and it never rejects one. The rules only add.

`tools/infer.py` runs the reasoner from the [owlrl](https://github.com/RDFLib/OWL-RL) package, which pySHACL installs.
It prints only the new triples:

```bash
python tools/infer.py part1-fundamentals/F4-open-world/examples/F4_shop.ttl
```

A reasoner also adds many triples that are true of every graph, such as "every resource is an `rdfs:Resource`". The tool
hides those, and inferences about the vocabulary itself. Add `--all` to see everything.

### A little OWL

The Web Ontology Language (OWL) adds more rules. OWL is large, and most of it is not needed to describe software. Four
terms earn their place:

| Term                     | Meaning                                        | What the reasoner adds                       |
| ------------------------ | ---------------------------------------------- | -------------------------------------------- |
| `owl:TransitiveProperty` | If A relates to B and B to C, then A to C      | Indirect dependencies                        |
| `owl:inverseOf`          | One property is the other read backwards       | `ex:team ex:owns ex:x` from `ex:x ex:ownedBy ex:team` |
| `owl:FunctionalProperty` | A subject has at most one value                | `owl:sameAs` between the values, if there are two |
| `owl:disjointWith`       | No resource is in both classes                 | A contradiction, if one is                   |

`tools/infer.py --owl` applies the OWL 2 RL rules, a rule-based part of OWL that includes the RDFS rules. On the shop
graph, it adds two triples to the seven that RDFS adds. `ex:basket ex:dependsOn ex:productDatabase` comes from the
transitive property, and `ex:discoveryTeam ex:owns ex:catalogue` comes from the inverse.

### A functional property does not report two values

[`examples/F4_functional.ttl`](examples/F4_functional.ttl) makes `ex:ownedBy` functional, and gives the search service
two owners. A programmer expects an error. The reasoner gives none:

```text
ex:discoveryTeam owl:sameAs ex:searchTeam .
ex:searchTeam owl:sameAs ex:discoveryTeam .
```

There can be only one owner, and there is no unique name assumption. So the reasoner concludes that the two teams are
one team with two names. The data is consistent, and the mistake is now hidden in a `owl:sameAs`.

### Disjoint classes do give a contradiction

A contradiction needs a statement that two things cannot both be true. [`examples/F4_disjoint.ttl`](examples/F4_disjoint.ttl)
says that no person is a team, then makes a person the owner of a service:

```bash
python tools/infer.py --owl part1-fundamentals/F4-open-world/examples/F4_disjoint.ttl
```

The range of `ex:ownedBy` makes Alice a team, and she is already a person, so the reasoner reports:

```text
The reasoner found a contradiction:
  Disjoint classes https://shop.example/ns#Person and https://shop.example/ns#Team have a common individual https://shop.example/ns#alice
```

This is the only kind of mistake that a reasoner reports. It finds statements that cannot all be true. It cannot find
statements that are missing.

### What a reasoner cannot do

Suppose that every service must have an owner. OWL can state the rule as a class restriction. The reasoner still does not
report a service without an owner. Under the open-world assumption, the owner might exist and be stated somewhere else.
So OWL concludes that the service has an owner, and only its name is unknown.

A software team wants the opposite answer: "this service has no owner in our catalogue, so fix it". That is a
closed-world check on the data that is there. Module F7 does it with SHACL.

### Inference in a software graph

- **Use it for queries.** Sub-properties and transitive properties let one query find every kind of dependency, direct
  and indirect. Module F5 shows how SPARQL property paths do some of this without a reasoner.
- **Do not use it for checks.** Use SHACL for "must have", "at most one" and "must be a".
- **Keep the OWL small.** The four terms above cover most needs. Add more only when a query needs the result.

## Worked example

1. Open [`examples/F4_shop.ttl`](examples/F4_shop.ttl). Before you run anything, write down the triples that RDFS adds.
   Use the four rules in the table above.
2. Run `python tools/infer.py` on the file, and compare. RDFS adds 7 triples.
3. Run it again with `--owl`. Find the two extra triples, and name the OWL term behind each one.
4. Run `tools/infer.py --owl` on [`examples/F4_same_as.ttl`](examples/F4_same_as.ttl). Check that both names now have an
   owner and three replicas.
5. Run it on [`examples/F4_functional.ttl`](examples/F4_functional.ttl) and
   [`examples/F4_disjoint.ttl`](examples/F4_disjoint.ttl). Explain why only the second one reports a problem.

## Common mistakes

- Reading a missing triple as "false" or "none". It means "not stated here".
- Expecting `owl:FunctionalProperty` or `rdfs:range` to report bad data. They add triples instead.
- Using `owl:sameAs` for "similar to" or "a newer version of". It means "is the same thing as", and the reasoner copies
  every fact across.
- Declaring every pair of classes disjoint "to be safe". Each statement must be true, or the reasoner finds
  contradictions in good data.
- Running a full OWL reasoner on every change when a SPARQL property path would answer the question.

## Exercise

Open [`exercise/F4_predictions.ttl`](exercise/F4_predictions.ttl). Predict every triple that `tools/infer.py --owl` adds
to [`examples/F4_shop.ttl`](examples/F4_shop.ttl), and write each prediction as a triple. The file gives the first
prediction and four TODOs as hints.

Run `python tools/check.py F4` to compare your predictions with the reasoner. The checker lists each wrong prediction as
an `extra triple`. It does not list the missing ones. It only counts them, so that the exercise does not give away the
answer. The starting file has 8 triples still to find.

When your predictions pass, run `tools/infer.py --owl` on the file and check your reasoning against its output. The
solution, with the rule behind each triple, is in [`solution/F4_predictions.ttl`](solution/F4_predictions.ttl).

## Further reading

- [RDF 1.1 Semantics](https://www.w3.org/TR/rdf11-mt/), which defines RDFS entailment
- [OWL 2 Primer](https://www.w3.org/TR/owl2-primer/)
- [OWL 2 Profiles](https://www.w3.org/TR/owl2-profiles/), which defines OWL 2 RL
- [owlrl](https://github.com/RDFLib/OWL-RL), the reasoner that `tools/infer.py` uses
