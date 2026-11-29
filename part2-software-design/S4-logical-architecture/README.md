# S4: Logical architecture: components and layers

Modules S2 and S3 described ParcelHub from outside. This module opens the black box. It adds the components that a team
builds, owns and runs, how they depend on each other, and the design values that give the black-box properties their
numbers. At the end, a query computes the door open latency and the notification delay from the design, and shapes
check two architecture rules that a code review would easily miss.

## Learning objectives

After this module, you can:

- Describe a white-box design as components with owners, kinds, layers and parts.
- Separate synchronous calls from events, and query all dependencies without a reasoner.
- Compute the values of black-box properties from the design with one `CONSTRUCT` query.
- Write architecture rules as shapes, including rules that follow dependency paths.
- Answer the questions that a team asks of its architecture: who owns what, what breaks if something fails, and which
  requirements a change affects.

## Concepts

### The white box

[`PH03_Architecture.ttl`](../parcelhub/data/PH03_Architecture.ttl) holds 15 components, owned by 5 teams:

```text
hub:parcelHub  ph:realizedBy
├── hub:lockerFirmware   (edge)     touchscreen UI, access control, code cache,
│                                   compartment manager, door driver, cloud connector
├── hub:cloudBackend     (cloud)    API gateway, booking, access codes, notifications,
│                                   locker fleet, parcel database
└── hub:operatorPortal   (client)
```

`ph:realizedBy` links the black box to the top-level components of its design, and `ph:partOf` links each component to
the one that contains it. Each component has an owning team, a kind, a layer and a technology:

```turtle
hub:accessControl a ph:Component ;
    rdfs:label "Access control"@en ;
    ph:componentKind ph:firmware ;
    ph:technology "Rust" ;
    ph:ownedBy hub:edgeTeam ;
    ph:layer ph:edge ;
    ph:partOf hub:lockerFirmware ;
    ph:calls hub:codeCache, hub:compartmentManager ;
    ph:processingTime 0.05 ;
    ph:memoryFootprint 16 .
```

The SysML v2 course records the owner and the kind as metadata. In the graph they are ordinary triples, so a query can
group by them and a shape can require them.

### Calls and events

A component **calls** another when it sends a request and waits for the answer. It **sends events** when it publishes
something and carries on. Both are sub-properties of `ph:dependsOn`. The course runs no reasoner, so a query that wants
every dependency follows all three properties:

```sparql
?c (ph:dependsOn|ph:calls|ph:sendsEventsTo)+ hub:parcelDatabase .
```

The difference matters for failures. A failed call fails the caller at once. A failed event consumer delays the work,
and the publisher carries on.

### Design values

The components carry the numbers that the requirements depend on, each in the unit of its property: processing times
in seconds, retention and code expiry in hours, availability as a fraction, and memory in MiB. The door driver's
processing time is the 0.8 s that the lock takes to open.

### Chains

A black-box property often comes from several components. The door open latency is the time that a request takes
through four of them. A **chain** names the components, the property that they determine, and how their values
combine:

```turtle
hub:unlockChain a ph:Chain ;
    rdfs:label "Unlock path"@en ;
    ph:determines ph:doorOpenLatency ;
    ph:aggregation ph:sum ;
    ph:worksOffline true ;
    ph:stage hub:touchScreenUi, hub:accessControl, hub:compartmentManager, hub:doorDriver .
```

The stages are a repeated property, not a list. A sum does not need the order, and another file can add a stage to the
chain, which is what the exercise does. A list from module S2 would be closed, because only the file that writes it can
change it. The SysML v2 course meets the same problem from the other side, and gives the notification delay as a `default`
value so that a specialisation can replace it.

### Computing the black box

[`queries/design-values.rq`](../parcelhub/queries/design-values.rq) is one `CONSTRUCT` query, as in module
[F6](../../part1-fundamentals/F6-sparql-construct-update/README.md). It writes the value that the design gives each
black-box property as a triple about `hub:parcelHub`:

```turtle
hub:parcelHub ph:codeValidity 72 ;
    ph:codesStoredInClear false ;
    ph:doorOpenLatency 1.02 ;
    ph:notificationDelay 20.6 ;
    ph:offlineAutonomy 72 .
```

The two sums come from the chains: 0.15 + 0.05 + 0.02 + 0.8 = 1.02 s, and 0.1 + 0.2 + 0.1 + 0.2 + 20 = 20.6 s, where
20 s is the dispatch delay of the SMS provider. The other three come from single components. The values are the same
as in the SysML v2 course.

The API availability is missing. It is a product, 0.9995 × 0.999 × 0.9999, and SPARQL 1.1 has no product aggregate.
Module S8 computes it with a short script.

The query does not store its results. The design values are always computed from the components, so they cannot drift
from them. Module S8 compares them with the limits from S3.

### Architecture rules

[`shapes/PH03_Architecture.shapes.ttl`](../parcelhub/shapes/PH03_Architecture.shapes.ttl) holds the rules for the
design. Most are core constraints: one owner, one kind, one layer, a technology. Three need a closer look:

- **Part of something, or the top.** `sh:or` passes when at least one of its shapes passes. A component is part of a
  larger component, or the system names it with `ph:realizedBy`. A component that is neither is lost.
- **No cycle of calls.** `$this ph:calls+ $this` finds a component that calls itself through other components. Each
  call waits for the next, so a cycle can wait forever.
- **The unlock path works offline.** SR-05 says that a locker accepts codes without the cloud. The unlock chain is
  marked `ph:worksOffline true`, and a SPARQL constraint looks for an edge component on that chain, or below it, whose
  dependency crosses into the cloud:

  ```text
  violation hub:unlockChain: Access control depends on Access code service in the cloud, but this chain must work offline.
  ```

  The constraint reports only the dependency that crosses the boundary, so one mistake gives one line. A code review
  sees one new call. The rule sees that the call breaks a requirement.

### Questions for the architecture

| Query                                  | Answers                                               |
| -------------------------------------- | ----------------------------------------------------- |
| `queries/components-by-team.rq`        | Which components does each team own?                  |
| `queries/outage-impact.rq`             | Which components, and which teams, does a failure reach? |
| `queries/requirements-affected.rq`     | Which requirements can a component's values change?   |
| `queries/firmware-memory.rq`           | How much memory does the locker firmware need?        |
| `queries/design-values.rq`             | What values does the design give the black box?       |

## Worked example

Run each query from the repository root with the four ParcelHub files written so far:

```bash
P=part2-software-design/parcelhub/data
python tools/query.py part2-software-design/parcelhub/queries/design-values.rq $P/PH00_Vocabulary.ttl $P/PH01_Context.ttl $P/PH02_Requirements.ttl $P/PH03_Architecture.ttl
```

1. `design-values.rq` gives five values. Compare each one with its limit from module S3. Every requirement is met: for
   example 1.02 s against at most 2 s for SR-04.
2. `outage-impact.rq` lists the six components that depend on the parcel database. The cloud connector is one of them,
   through events from the fleet service.
3. `requirements-affected.rq` names SR-03 and SR-06 for the booking service, because it is a stage of the notification
   chain and the API chain.
4. `firmware-memory.rq` adds up the six parts of the firmware: 240 MiB. Module S7 compares it with the board.
5. In a copy of `PH03_Architecture.ttl`, make access control call `hub:accessCodeService`. Validate the copy with the
   architecture shapes, and find the offline rule in the report.

## Common mistakes

- Following only `ph:dependsOn` in a query. The graph has no inference, so add `ph:calls` and `ph:sendsEventsTo`.
- Writing a design value on the black box by hand, such as `hub:parcelHub ph:doorOpenLatency 1.02`. Compute it from
  the components, so that it changes when they do.
- Writing a chain's stages as a list. Nobody can add a stage from another file.
- Putting a component in two larger components. A component has one place in the structure.
- Giving the door driver's actuation time a property of its own that no chain adds up. Every time on a path must be
  one of the properties that the sum reads.

## Exercise

Security wants an audit log of every booking and of the issue of every code. The log keeps the hash of a code, never the
code. Each event waits until the log has written it, so the log is a stage on the notification path. Open
[`exercise/S4_audit_log.ttl`](exercise/S4_audit_log.ttl), which adds to the case study, and complete the three TODOs:

1. Add the component `hub:auditLogService`.
2. Make the booking service and the access code service send their events to it.
3. Add it as a stage of the notification chain.

`python tools/check.py S4` applies the case study's shapes, so your component needs an owner, a kind, a layer, a
technology and a place in the structure. The module's shapes also add up the notification chain, which must now give
20.65 s. That is still within the 60 s of SR-03. The starting file has 8 problems. The solution is in
[`solution/S4_audit_log.ttl`](solution/S4_audit_log.ttl).

Extension: run `design-values.rq` with your file added, and `requirements-affected.rq` for `hub:auditLogService`.

## Further reading

- [SHACL logical constraints](https://www.w3.org/TR/shacl/#core-components-logical), including `sh:or`
- [SPARQL 1.1 subqueries](https://www.w3.org/TR/sparql11-query/#subqueries), which the design-values query uses
- Module S4 of the [SysML v2 course](https://github.com/TokyoDanInJapan/sysml-software), where the model computes the
  same values itself
