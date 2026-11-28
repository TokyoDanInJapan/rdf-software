# F6: Transforming graphs with SPARQL CONSTRUCT and UPDATE

Module F5 asked questions of a graph. This module changes graphs. A `CONSTRUCT` query makes a new graph from a pattern,
and a SPARQL update adds and removes triples. Together they let a team derive views of its data and migrate the data
when the vocabulary changes. Every example runs on one graph of the shop's services.

## Learning objectives

After this module, you can:

- Derive new triples from a pattern with `CONSTRUCT`.
- Add fixed triples with `INSERT DATA`, and remove matching triples with `DELETE WHERE`.
- Change values with `DELETE/INSERT ... WHERE`, and compute new values with `BIND`.
- Put several operations in one update.
- Write a vocabulary migration as an update, and keep the old term as a deprecated pointer to the new one.
- Read the triples that an update removes and adds, so that you can review the change.

## Concepts

### CONSTRUCT makes a graph

A `CONSTRUCT` query has a template and a `WHERE` pattern. For each solution of the pattern, the query fills the
template with the values of the variables. The answer is the set of triples that the template makes:

```sparql
PREFIX ex: <https://shop.example/ns#>

CONSTRUCT { ?team ex:owns ?service }
WHERE { ?service ex:ownedBy ?team }
```

```bash
python tools/query.py part1-fundamentals/F6-sparql-construct-update/examples/F6_construct_owns.rq part1-fundamentals/F6-sparql-construct-update/examples/F6_shop.ttl
```

```turtle
@prefix ex: <https://shop.example/ns#> .

ex:basketTeam ex:owns ex:basket .

ex:discoveryTeam ex:owns ex:catalogue,
        ex:search .

ex:paymentsTeam ex:owns ex:checkout,
        ex:payments .

ex:webTeam ex:owns ex:storefront .
```

Module F4 got the same triples from `owl:inverseOf` and a reasoner. `CONSTRUCT` needs no reasoner and no change to the
vocabulary. The query also does not change the input graph. It makes a separate graph, which you can save, load
into another store or compare with an expected graph.

Use `CONSTRUCT` for a view of the data that another tool or team needs, for example a team-level dependency graph from
service-level data.

### Updates change a graph

A SPARQL **update** is a separate language from queries, with the file extension `.ru`. It has four common forms:

| Form                               | Effect                                                              |
| ---------------------------------- | ------------------------------------------------------------------- |
| `INSERT DATA { ... }`              | Adds fixed triples. The block takes no variables.                   |
| `DELETE DATA { ... }`              | Removes fixed triples.                                              |
| `DELETE WHERE { ... }`             | Removes every triple that matches the pattern.                      |
| `DELETE { ... } INSERT { ... } WHERE { ... }` | Finds solutions, then removes and adds triples for each one. |

`tools/query.py` applies an update to the graph in memory and prints the triples that it removed and added. The files
on disk never change:

```bash
python tools/query.py part1-fundamentals/F6-sparql-construct-update/examples/F6_insert_data.ru part1-fundamentals/F6-sparql-construct-update/examples/F6_shop.ttl
```

```text
Removed 0 triples:
Added 1 triple:
  ex:search ex:dependsOn ex:catalogue .
```

Add `--graph` to print the whole graph after the update.

### Change values with DELETE/INSERT

To change a value, remove the old triple and add the new one in the same operation. This update adds one replica to
every service that the discovery team owns:

```sparql
DELETE { ?service ex:replicas ?old }
INSERT { ?service ex:replicas ?new }
WHERE {
    ?service ex:ownedBy ex:discoveryTeam ;
        ex:replicas ?old .
    BIND (?old + 1 AS ?new)
}
```

```text
Removed 2 triples:
  ex:catalogue ex:replicas 3 .
  ex:search ex:replicas 2 .
Added 2 triples:
  ex:catalogue ex:replicas 4 .
  ex:search ex:replicas 3 .
```

The engine finds every solution of `WHERE` first. Then it removes the `DELETE` triples and adds the `INSERT` triples
for all the solutions. `BIND` computes a new value from the values that the pattern found.

### Several operations in one update

One update can hold several operations, separated by semicolons. They run in order, and each one sees the result of
the one before:

```sparql
DELETE WHERE { ex:recommendations ?predicate ?object } ;
DELETE WHERE { ?subject ?predicate ex:recommendations }
```

The first operation removes the triples about the recommendations service. The second removes the triples that point
to it from other resources. In the shop graph, nothing points to the recommendations service, so the second operation
removes nothing.

### Migrations

Vocabularies change. A property gets a better name, or two classes merge. A **migration** is an update that moves the
data from the old terms to the new ones. Keep it in a `.ru` file in the repository, next to the vocabulary, so that the
team reviews it in a pull request like any other change.

A good migration does three things:

1. It moves the data. A `DELETE/INSERT ... WHERE` operation rewrites every triple that uses the old term.
2. It defines the new term, with a label and a comment.
3. It keeps the old term, and marks it as deprecated. `owl:deprecated true` says that the term should not be used, and
   `dcterms:isReplacedBy` says which term replaces it.

Do not delete the old term. Other graphs and old queries still use its IRI. The deprecation tells their users what to
use now.

Before you merge a migration, run it with `tools/query.py` and read the list of removed and added triples. The list is
the review. If the migration removes 7 triples and adds 12, check that you can account for each one.

## Worked example

The graph is [`examples/F6_shop.ttl`](examples/F6_shop.ttl). It has seven services and four owning teams. One service, the
recommendations service, has no owner. Run each example with `tools/query.py` and the graph:

1. [`F6_construct_owns.rq`](examples/F6_construct_owns.rq) derives `ex:owns` triples for the six services that have an
   owner. Find the service that is not in the result, and say why.
2. [`F6_insert_data.ru`](examples/F6_insert_data.ru) adds one dependency. Run it with `--graph` and find the new triple
   in the search service.
3. [`F6_scale_up.ru`](examples/F6_scale_up.ru) adds a replica to each discovery team service. Change `+ 1` to `* 2` and
   compare the result.
4. [`F6_delete_where.ru`](examples/F6_delete_where.ru) removes the recommendations service, which is three triples.
   Change `ex:recommendations` to `ex:catalogue` in both operations and run it again. It now removes five triples,
   because the second operation also removes the two dependencies on the catalogue.

## Common mistakes

- Using a variable in `INSERT DATA` or `DELETE DATA`. SPARQL does not allow it. rdflib runs the update and adds a
  triple that holds the variable itself, without a warning. Use `INSERT ... WHERE` when the triples depend on the data.
- Putting `FILTER` or `OPTIONAL` in `DELETE WHERE`. The short form takes triple patterns only. Write the full
  `DELETE { ... } WHERE { ... }` form.
- Leaving out the semicolon between two operations. The update does not parse.
- Misspelling a term in the `WHERE` pattern. The pattern matches nothing, so the update runs and changes nothing.
  Check the counts of removed and added triples.
- Removing the triples about a resource, but not the triples that point to it. The graph then still mentions the
  resource.
- Expecting `CONSTRUCT` to keep a template triple with a variable that has no value. The query leaves out that triple,
  and keeps the other triples of the same solution.

## Exercise

The [`exercise/`](exercise/) folder holds three files with TODOs. Each one runs on its own against
[`examples/F6_shop.ttl`](examples/F6_shop.ttl):

| File                         | Task                                                                          |
| ---------------------------- | ----------------------------------------------------------------------------- |
| `e1_owner.ru`                | Make the discovery team the owner of the recommendations service              |
| `e2_team_dependencies.rq`    | Construct `ex:teamDependsOn` triples between teams, from service dependencies |
| `e3_migrate.ru`              | Rename `ex:replicas` to `ex:replicaCount`, and deprecate the old property     |

Run a file on its own with `tools/query.py` while you work on it. Then run `python tools/check.py F6`. The checker runs
each file against the graph and compares the graph that it makes with the expected graph in [`checks/`](checks/):

- For a `CONSTRUCT` query, it compares the graph that the query makes.
- For an update, it compares the whole graph after the update.
- It lists every extra triple, so that you can see what your file adds or keeps by mistake.
- It counts the missing triples, but does not list them.

The solutions are in [`solution/`](solution/).

Extension: write `exercise/e3_rollback.ru`, which undoes the migration. Save the migrated graph, then run the rollback
on it:

```bash
python tools/query.py --graph part1-fundamentals/F6-sparql-construct-update/solution/e3_migrate.ru part1-fundamentals/F6-sparql-construct-update/examples/F6_shop.ttl > migrated.ttl
python tools/query.py part1-fundamentals/F6-sparql-construct-update/exercise/e3_rollback.ru migrated.ttl
```

The rollback must remove the 12 triples that the migration added, and add back the 7 that it removed.

## Further reading

- [SPARQL 1.1 Update](https://www.w3.org/TR/sparql11-update/), the W3C Recommendation
- [SPARQL 1.1 Query Language: CONSTRUCT](https://www.w3.org/TR/sparql11-query/#construct)
- [OWL 2: deprecation](https://www.w3.org/TR/owl2-syntax/#Annotation_Properties), for `owl:deprecated`
- [DCMI Metadata Terms: isReplacedBy](https://www.dublincore.org/specifications/dublin-core/dcmi-terms/terms/isReplacedBy/)
