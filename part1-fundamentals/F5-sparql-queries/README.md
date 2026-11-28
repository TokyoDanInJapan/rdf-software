# F5: Querying with SPARQL

SPARQL is the query language for RDF. A SPARQL query describes a pattern of triples with some parts left open, and the
answer is every way that the pattern matches the graph. This module covers the parts of SPARQL that a software team uses
every day: patterns, filters, optional parts, aggregates, property paths and yes-or-no questions. Every example runs on
one graph of the shop's services.

## Learning objectives

After this module, you can:

- Write a `SELECT` query with triple patterns, and read its results.
- Use `FILTER`, `OPTIONAL` and `FILTER NOT EXISTS`, and say how they differ.
- Count, add and group with `COUNT`, `SUM` and `GROUP BY`.
- Follow chains of links with property paths such as `ex:dependsOn+`.
- Answer a yes-or-no question with `ASK`.
- Explain why a query sees only the triples that are in the graph.

## Concepts

### A query is a pattern

A query looks like Turtle with variables. A variable starts with `?`:

```sparql
PREFIX ex:   <https://shop.example/ns#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT ?service ?label
WHERE {
    ?service a ex:Service ;
        ex:ownedBy ex:discoveryTeam ;
        rdfs:label ?label .
    FILTER (lang(?label) = "en")
}
ORDER BY ?label
```

The `WHERE` block holds the pattern. Each way of filling the variables so that every triple pattern is in the graph is
one **solution**. `SELECT` picks the variables to show, and `ORDER BY` sorts the solutions. SPARQL writes prefixes as
`PREFIX`, without the `@` and the full stop of Turtle.

`tools/query.py` runs a query against one or more files and prints a table:

```bash
python tools/query.py part1-fundamentals/F5-sparql-queries/examples/F5_basic.rq part1-fundamentals/F5-sparql-queries/examples/F5_shop.ttl
```

```text
?service      ?label
------------  --------------
ex:catalogue  "Catalogue"@en
ex:search     "Search"@en

2 rows
```

### Filters

`FILTER` keeps only the solutions for which a condition is true:

| Filter                             | Keeps                                      |
| ---------------------------------- | ------------------------------------------ |
| `FILTER (?replicas >= 3)`          | Services with at least three replicas      |
| `FILTER (lang(?label) = "en")`     | English labels only                        |
| `FILTER (contains(?label, "e"))`   | Labels that contain the letter e           |
| `FILTER (?team != ex:webTeam)`     | Every team except the web team             |

### Optional parts

A pattern must match completely, or the solution is lost. `OPTIONAL` marks a part that may be missing. The solution
stays, and the variable has no value:

```sparql
SELECT ?service ?owner
WHERE {
    ?service a ex:Service .
    OPTIONAL { ?service ex:ownedBy ?owner }
}
```

Without `OPTIONAL`, the two services with no owner would vanish from the results.

### Missing triples

`FILTER NOT EXISTS` keeps a solution only if a pattern does **not** match:

```sparql
SELECT ?service
WHERE {
    ?service a ex:Service .
    FILTER NOT EXISTS { ?service ex:ownedBy ?owner }
}
```

This query lists the services with no owner. Module F4 said that a missing triple means "unknown". A query does not
change that. It answers a narrower question: "which services have no owner **in this graph**?" That question has a
definite answer, and it is usually the one that a team needs.

### Aggregates

`GROUP BY` puts solutions into groups, and an aggregate computes one value for each group:

```sparql
SELECT ?stage (COUNT(?service) AS ?services)
WHERE {
    ?service a ex:Service ;
        ex:lifecycle ?stage .
}
GROUP BY ?stage
```

The aggregates are `COUNT`, `SUM`, `MIN`, `MAX`, `AVG`, `SAMPLE` and `GROUP_CONCAT`. `AS` names the result. `HAVING`
filters the groups, in the same way that `FILTER` filters the solutions.

### Property paths

A **property path** follows a chain of links in one pattern:

| Path                    | Meaning                                          |
| ----------------------- | ------------------------------------------------ |
| `ex:dependsOn+`         | One or more `ex:dependsOn` links                 |
| `ex:dependsOn*`         | Zero or more links, so it includes the start     |
| `ex:dependsOn/ex:ownedBy` | A dependency, then its owner                   |
| `^ex:dependsOn`         | The link read backwards: "is depended on by"     |
| `ex:readsFrom\|ex:writesTo` | Either property                              |

`ex:storefront ex:dependsOn+ ?component` finds everything that the storefront needs, directly or through other
services. In the shop graph that is ten components. Module F4 got the same kind of answer from a reasoner with
`owl:TransitiveProperty`. A path gets it with no reasoner and no change to the vocabulary.

### No inference by default

A query sees only the triples that are in the graph. The session cache is an `ex:Cache`, and the graph says that
`ex:Cache rdfs:subClassOf ex:DataStore`. Still, `?store a ex:DataStore` does not find it, because the triple
`ex:sessionCache a ex:DataStore` is not in the graph. There are two fixes:

- Follow the class hierarchy in the query: `?store a/rdfs:subClassOf* ex:DataStore`.
- Run a reasoner first, as in module F4, so that the inferred triples are in the graph.

The first fix is usually enough, and it keeps the query independent of any reasoner.

### Yes-or-no questions

`ASK` answers `true` if the pattern matches at least once, and `false` if not:

```sparql
ASK {
    ?service ex:lifecycle ex:production ;
        ex:dependsOn ?component .
    ?component ex:lifecycle ex:retired .
}
```

An `ASK` query is a good test for a rule, such as "nothing in production depends on a retired component". Module F9
runs this kind of query in CI.

## Worked example

The graph is [`examples/F5_shop.ttl`](examples/F5_shop.ttl). It has nine services, four data stores and four teams. Run
each example query with `tools/query.py` and the graph:

1. [`F5_basic.rq`](examples/F5_basic.rq) lists the discovery team's services. Remove the `FILTER` and run it again. The
   search service now appears twice, once with its Japanese label.
2. [`F5_optional.rq`](examples/F5_optional.rq) lists every service with its owner. Find the two services with an empty
   owner column.
3. [`F5_aggregate.rq`](examples/F5_aggregate.rq) counts the services in each lifecycle stage. Seven are in production.
4. [`F5_path.rq`](examples/F5_path.rq) lists the ten components that the storefront needs. Change `+` to nothing, so
   that the path is a single link, and compare. Four remain.
5. [`F5_subclass.rq`](examples/F5_subclass.rq) lists the data stores, including the session cache. Change the pattern to
   `?store a ex:DataStore` and see the cache disappear.

## Common mistakes

- Comparing a label with a plain string. `?label = "Search"` never matches `"Search"@en`, because the two literals
  differ. Compare with `"Search"@en`, or use `str(?label) = "Search"`.
- Forgetting that a resource with two labels gives two rows. Filter on the language, or use `DISTINCT`.
- Selecting a variable that is not in `GROUP BY` and not in an aggregate. SPARQL does not allow it. Some engines reject
  the query. rdflib runs it and returns one value from the group, without a warning.
- Expecting a query to use `rdfs:subClassOf` or `rdfs:domain`. Follow the hierarchy with a path, or run a reasoner
  first.
- Writing two triple patterns without the `.` between them. The query does not parse.

## Exercise

The [`exercise/`](exercise/) folder holds five queries with TODOs. Each one answers a question about
[`examples/F5_shop.ttl`](examples/F5_shop.ttl):

| Query                           | Question                                                                  |
| ------------------------------- | ------------------------------------------------------------------------- |
| `q1_services.rq`                | Every service with its English label, ordered by label                    |
| `q2_unowned.rq`                 | The services with no owner                                                |
| `q3_replicas_per_team.rq`       | The total replicas that each team runs, largest first                     |
| `q4_order_database_users.rq`    | The services that depend on the order database, directly or indirectly    |
| `q5_retired_dependency.rq`      | Does any service in production depend directly on a retired component?    |

Run a query on its own with `tools/query.py` while you work on it. Then run `python tools/check.py F5`. The checker runs
each query against the graph and compares the results with the expected results in [`checks/`](checks/):

- If the number of rows is wrong, it says how many rows there should be.
- It lists every extra row, so that you can see what your query lets through.
- It counts the missing rows, but does not list them.
- For `q1` and `q3`, it also checks the order of the rows.

The solutions are in [`solution/`](solution/).

Extension: write a query that lists each team with the labels of the data stores that its services use. Use a property
path from the team, through `^ex:ownedBy`, to the data stores.

## Further reading

- [SPARQL 1.1 Query Language](https://www.w3.org/TR/sparql11-query/), the W3C Recommendation
- [SPARQL 1.1 Property Paths](https://www.w3.org/TR/sparql11-query/#propertypaths)
- [rdflib SPARQL documentation](https://rdflib.readthedocs.io/en/stable/intro_to_sparql.html)
