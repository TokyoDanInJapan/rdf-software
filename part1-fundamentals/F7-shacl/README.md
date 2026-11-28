# F7: Validating graphs with SHACL

Modules F3 and F4 ended on the same problem. Make a person the owner of a service, and RDFS infers that the person is a
team. Give a service two owners, and OWL infers that the two teams are one. Neither reports a mistake. SHACL, the Shapes
Constraint Language, does. It checks the data that is in the graph against rules that you write, and reports every place
where the data breaks a rule. This module writes those rules for the shop, including rules that only a SPARQL query can
express.

## Learning objectives

After this module, you can:

- Write node shapes and property shapes, and choose their targets.
- Use the core constraints for counts, datatypes, classes, value lists and languages.
- Read a validation report, and set the severity of a rule.
- Write a rule as a SPARQL constraint.
- Turn an architecture rule into a shape.

## Concepts

### Shapes check the data that is there

A **shape** describes what valid data looks like. A SHACL processor reads two graphs, the **data graph** and the
**shapes graph**, and reports every place where the data does not match a shape.

SHACL works in a closed world. If a shape says that every service has an owner, a service with no owner triple is a
violation. SHACL does not ask whether the owner might be stated elsewhere. That is the check that module F4 could not
make with a reasoner.

`tools/validate.py` runs pySHACL on any data and shapes:

```bash
python tools/validate.py --shapes part1-fundamentals/F7-shacl/examples/F7_shapes.ttl part1-fundamentals/F7-shacl/examples/F7_shop.ttl
```

`tools/check.py` has used the same engine since module F0. The `checks/` folder of each module holds shapes like these.

### Node shapes, targets and property shapes

A **node shape** says which nodes it checks, through a **target**:

| Target                | Checks                                              |
| --------------------- | --------------------------------------------------- |
| `sh:targetClass`      | Every member of a class                             |
| `sh:targetNode`       | One named node, even if the graph says nothing about it |
| `sh:targetSubjectsOf` | Every subject of a property                         |
| `sh:targetObjectsOf`  | Every object of a property                          |

A **property shape** inside the node shape checks the values of one property, named by `sh:path`:

```turtle
shp:DataStoreShape a sh:NodeShape ;
    sh:targetClass ex:DataStore ;
    sh:property [
        sh:path ex:ownedBy ;
        sh:minCount 1 ;
        sh:maxCount 1 ;
        sh:class ex:Team ;
        sh:message "A data store needs exactly one owner, and the owner must be an ex:Team." ;
    ] .
```

`sh:targetClass` follows the `rdfs:subClassOf` triples in the data graph. The example data says that `ex:Cache` is a
subclass of `ex:DataStore`, so this shape also checks the session cache. SHACL follows `rdfs:subClassOf` for targets
and for `sh:class`, and makes no other inference.

### The core constraints

| Constraint                         | Requires                                                    |
| ---------------------------------- | ----------------------------------------------------------- |
| `sh:minCount`, `sh:maxCount`       | At least, or at most, this many values                      |
| `sh:datatype`                      | Literals of this datatype, such as `xsd:integer`            |
| `sh:class`                         | Nodes that are members of this class                        |
| `sh:nodeKind`                      | IRIs, literals or blank nodes                               |
| `sh:in`                            | One of a fixed list of values                               |
| `sh:hasValue`                      | This exact value among the values                           |
| `sh:minInclusive`, `sh:maxInclusive` | Numbers in a range                                        |
| `sh:pattern`                       | Text that matches a regular expression                      |
| `sh:languageIn`                    | Language-tagged strings in these languages, for **every** value |
| `sh:qualifiedValueShape`           | At least, or at most, this many values that match another shape |
| `sh:closed`                        | No properties apart from the ones that the shape lists      |

`sh:class ex:Team` is the rule that F3 and F4 needed. A person is not an `ex:Team`, so SHACL reports the person as an
owner instead of making them a team. It also catches the misspelt class from module F0, because `ex:Teem` is not
`ex:Team`.

A closed shape catches a misspelt property. The example team shape lists `rdfs:label` and `ex:contact`, and the payments
team has `ex:lable`, so the processor reports it. Add `rdf:type` to `sh:ignoredProperties`, or every typed node breaks
the shape.

### The report

Each result in a report names the **focus node** (the node that breaks the rule) and the **path** (the property, if the
rule is about one). It also gives the value, the message and the **severity**:

```text
violation ex:orderDatabase ex:ownedBy: A data store needs exactly one owner, and the owner must be an ex:Team.
warning   ex:sessionCache ex:backupPolicy: Give the data store a backup policy: ex:none, ex:daily or ex:hourly.
info      ex:oldReports: No service depends on this data store. Is it still needed?
```

| Severity       | Use it for                                     | Fails the check |
| -------------- | ---------------------------------------------- | --------------- |
| `sh:Violation` | A rule that must hold. This is the default.    | Yes             |
| `sh:Warning`   | A rule that should hold, with exceptions       | No              |
| `sh:Info`      | Something worth a look, such as unused data    | No              |

Severity belongs to a shape. Put `sh:severity` on a property shape, or on a node shape of its own, as the example does
for the informational rule.

### Rules as SPARQL

Some rules need more than one node, such as "a service in production must not depend on a retired component". A
**SPARQL constraint** holds a `SELECT` query. Each row that it returns is a violation, and `$this` is the focus node:

```turtle
shp:NoRetiredDependencyShape a sh:NodeShape ;
    sh:targetClass ex:Service ;
    sh:sparql [
        a sh:SPARQLConstraint ;
        sh:message "{$this} is in production, but it depends on {?component}, which is retired." ;
        sh:prefixes shp: ;
        sh:select """
            SELECT $this ?component
            WHERE {
                $this ex:lifecycle ex:production ;
                    ex:dependsOn ?component .
                ?component ex:lifecycle ex:retired .
            }
        """ ;
    ] .
```

The query cannot use the Turtle prefixes of the shapes file. `sh:prefixes` points to a node with `sh:declare` triples,
which declare the prefixes for the query. `{$this}` and `{?component}` in the message take the values of the row.

### Shapes as architecture rules

Most rules that a software team keeps in a wiki can be shapes:

- Every service has exactly one owning team.
- Every data store has a backup policy.
- Every public API has a version.
- Nothing in production depends on anything retired.
- A component in the firmware layer does not depend on a component in the cloud layer.

A shape runs on every pull request, as module F9 shows, so the rule cannot drift from the data.

## Worked example

Run the example from the start of this module. It reports five results:

1. `ex:orderDatabase ex:ownedBy` is a violation. Alice is a person, not a team.
2. `ex:paymentsTeam ex:lable` is a violation of the closed team shape. The property is misspelt.
3. `ex:paymentsTeam rdfs:label` is a violation too. Because of the misspelling, the team has no label.
4. `ex:sessionCache ex:backupPolicy` is a warning. The cache is checked as a data store, through its subclass.
5. `ex:oldReports` is informational. Nothing depends on it.

Fix the misspelling in a copy of [`examples/F7_shop.ttl`](examples/F7_shop.ttl) and run the shapes on the copy. Two
results disappear.

## Common mistakes

- Using `sh:languageIn ( "en" )` to mean "has an English label". It requires every label to be English. Use
  `sh:qualifiedValueShape` with `sh:qualifiedMinCount 1`, as the exercise does.
- Writing `sh:maxCount 1` without `sh:minCount 1`. That allows zero values.
- Closing a shape without `sh:ignoredProperties ( rdf:type )`.
- Putting `sh:severity` on a SPARQL constraint. Put it on the shape.
- Naming a SPARQL variable `?service`. pySHACL reads the word `SERVICE` as a federated query. It rejects the whole
  shapes graph with the message "A SPARQL Constraint must not contain a federated query (SERVICE)."
- Forgetting `sh:prefixes`, so that `ex:` is unknown inside the query.

## Exercise

This time you write the shapes, and the checker tests them. Open [`exercise/F7_shapes.ttl`](exercise/F7_shapes.ttl). It
has a service shape with one rule, for the English label, and four TODOs:

1. Every service has exactly one owner, and the owner is an `ex:Team`.
2. Every service has exactly one `ex:replicas` value, an `xsd:integer` of at least 1.
3. Every service has exactly one lifecycle stage from `ex:experimental`, `ex:production` and `ex:retired`.
4. A SPARQL constraint: a service in production must not depend on a retired component.

`python tools/check.py F7` runs your shapes against the graphs in [`checks/cases/`](checks/cases/):

- [`good_shop.ttl`](checks/cases/good_shop.ttl) is correct, so your shapes must accept it. It includes an experimental
  service that depends on a retired one, which the rule allows.
- Each `bad_*.ttl` has one mistake, so your shapes must reject it at the right node and property. The comments at the
  top of each file say what the mistake is.

The starting file misses 8 mistakes. The solution is in [`solution/F7_shapes.ttl`](solution/F7_shapes.ttl).

Extension: add a warning for a service with only one replica in production. Then run your shapes on
[`examples/F7_shop.ttl`](examples/F7_shop.ttl) and the case graphs with `tools/validate.py`.

## Further reading

- [Shapes Constraint Language (SHACL)](https://www.w3.org/TR/shacl/), the W3C Recommendation
- [pySHACL](https://github.com/RDFLib/pySHACL), the processor that the course uses
- [SHACL 1.2 Core](https://www.w3.org/TR/shacl12-core/), the next version, still a Working Draft
