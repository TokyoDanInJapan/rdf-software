# S2: System context, stakeholders and use cases

Before anyone designs a component, the team must agree on what the system is for. The context view answers three
questions. Who uses the system? Which other systems does it talk to, and through which interfaces? What does each of
them want to achieve? This module adds that view to the ParcelHub graph, with the system as a black box.

## Learning objectives

After this module, you can:

- Describe a system as a black box, with its external interfaces and the measurable properties that requirements will
  constrain.
- Model actors as people's roles and external systems.
- Write use cases with a subject, actors, an objective and ordered steps.
- Check a context view with shapes that use inverse and sequence paths.
- Query an RDF list in order.

## Concepts

### The system as a black box

[`PH01_Context.ttl`](../parcelhub/data/PH01_Context.ttl) describes ParcelHub from outside:

```turtle
hub:parcelHub a ph:System ;
    rdfs:label "ParcelHub"@en ;
    ph:hasInterface hub:carrierApi, hub:recipientApi, hub:touchPanel, hub:messaging .
```

The file says nothing about components. It names the four **external interfaces** on the boundary, with the protocol
of each one that uses a network, and stops there.

The vocabulary also defines six **measurable properties** of the system, such as `ph:doorOpenLatency` (in seconds) and
`ph:apiAvailability` (a fraction). The context view gives them no values. Module S3 writes the requirements that
constrain them, and module S4 computes their values from the design. Keeping the properties on the black box means that
the requirements can be written before the design exists, and checked when it does.

### Actors are things, not classes

An actor is a role that someone or something plays towards the system:

| Actor                    | Kind                 | Connects through                 |
| ------------------------ | -------------------- | -------------------------------- |
| `hub:recipient`          | `ph:PersonRole`      | Touch panel, Recipient API       |
| `hub:courier`            | `ph:PersonRole`      | Touch panel                      |
| `hub:operator`           | `ph:PersonRole`      | (the operator portal is part of the system) |
| `hub:carrierSystem`      | `ph:ExternalSystem`  | Carrier API                      |
| `hub:messagingGateway`   | `ph:ExternalSystem`  | Messaging                        |

Each actor is a thing in the graph. "Courier" is one role, with one description and one set of use cases.
Individual couriers are not part of the design, so the graph does not need a class for them. `ph:PersonRole` and
`ph:ExternalSystem` are subclasses of `ph:Actor`, so a shape or a query on `ph:Actor` reaches both.

### Use cases

A use case states a goal from the actor's point of view:

```turtle
hub:deliverParcel a ph:UseCase ;
    rdfs:label "Deliver a parcel"@en ;
    ph:subject hub:parcelHub ;
    ph:actor hub:courier, hub:messagingGateway ;
    ph:objective "The parcel is locked in, and the recipient has a pickup code."@en ;
    ph:steps (
        "Authenticate the courier"@en
        "Open the reserved compartment"@en
        "Place the parcel"@en
        "Close the door"@en
        "Notify the recipient"@en
    ) .
```

The **objective** says what is true when the use case succeeds. It is the first thing that a reviewer reads, and later
the basis for a test. The **steps** are a list, because their order matters. Keep them at the level of the actor's
experience. Module S6 turns them into a workflow of the software. `ph:includes` links a use case to another that it
always performs, such as authentication within collection.

### Rules for the context

[`shapes/PH01_Context.shapes.ttl`](../parcelhub/shapes/PH01_Context.shapes.ttl) holds the rules. Two of them need paths
that module F7 only mentioned:

- **An inverse path.** An actor takes part in at least one use case. The link goes from the use case to the actor, so
  the shape follows it backwards:

  ```turtle
  sh:property [
      sh:path [ sh:inversePath ph:actor ] ;
      sh:minCount 1 ;
      sh:message "An actor takes part in at least one use case." ;
  ] .
  ```

  The same pattern says that every external interface belongs to a system.
- **A nested shape.** A protocol must come from the `ph:Protocols` scheme. `sh:node phs:ProtocolShape` checks each
  value against a second shape, which requires `skos:inScheme ph:Protocols`.

The course tools print a path in short form: `^ph:actor` for an inverse path, and `ph:steps/rdf:first` for a sequence.

### Lists in queries

SPARQL can walk a list with `rdf:rest*/rdf:first`, but it returns the items in no fixed order, and it has no list
index. [`queries/use-case-steps.rq`](../parcelhub/queries/use-case-steps.rq) counts the list nodes up to each item, so
the first step has position 1:

```sparql
SELECT (COUNT(?before) AS ?position) ?step
WHERE {
    hub:deliverParcel ph:steps ?list .
    ?list rdf:rest* ?before .
    ?before rdf:rest* ?node .
    ?node rdf:first ?step .
}
GROUP BY ?node ?step
ORDER BY ?position
```

This works, and it is not pretty. Use a list only where the order is part of the meaning, as it is for steps.

## Worked example

Run these from the repository root. Each query reads the vocabulary and the context.

1. List the use cases with their actors and objectives:

   ```bash
   python tools/query.py part2-software-design/parcelhub/queries/use-cases.rq part2-software-design/parcelhub/data/PH00_Vocabulary.ttl part2-software-design/parcelhub/data/PH01_Context.ttl
   ```

   There are six. "Deliver a parcel" has two actors.
2. Run `queries/use-case-steps.rq` in the same way. It lists the five steps of the delivery in order.
3. Validate the context, with the vocabulary for its class hierarchy:

   ```bash
   python tools/validate.py --shapes part2-software-design/parcelhub/shapes/PH01_Context.shapes.ttl part2-software-design/parcelhub/data/PH00_Vocabulary.ttl part2-software-design/parcelhub/data/PH01_Context.ttl
   ```

4. In a copy of the context, change the actor of `hub:monitorLockerNetwork` from the operator to the courier, and
   validate the copy. The report says `hub:operator ^ph:actor: An actor takes part in at least one use case.`

## Common mistakes

- Putting components in the context view. The context shows the system from outside. Components come in S4.
- Writing an objective as an action, such as "Book a compartment". Write the result: "A compartment of the right size is
  reserved for the parcel."
- Making every actor a class. Make a class only when the graph describes many individuals of that kind.
- Giving the black-box properties values in the context view. The design gives them values, and the requirements
  constrain them.
- Writing steps as separate triples, such as `ph:step "..."` five times. A repeated property has no order. Use a list.

## Exercise

ParcelHub has two new requests. Open [`exercise/S2_context.ttl`](exercise/S2_context.ttl), which adds to the case study
without editing it, and complete the three TODOs:

1. Add the use case `hub:cancelBooking`, for carriers who cancel a booking before the parcel is deposited, with four
   steps in order.
2. Add the person role `hub:buildingManager` and the use case `hub:viewLockerStatus`.
3. Add the external interface `hub:buildingPortal`, over HTTPS, on `hub:parcelHub`.

`python tools/check.py S2` reads your file together with the ParcelHub graph. It applies the case study's shapes as well
as the module's own, as [`checks/include.txt`](checks/include.txt) says. So your use cases need subjects and objectives,
your actor needs a use case, and your interface needs a system, like everything else in the graph. The starting file
has 10 problems. The solution is in [`solution/S2_context.ttl`](solution/S2_context.ttl).

## Further reading

- [SHACL property paths](https://www.w3.org/TR/shacl/#property-paths)
- Module S2 of the [SysML v2 course](https://github.com/TokyoDanInJapan/sysml-software), for the same context as a
  SysML v2 model
