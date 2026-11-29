# S5: Interfaces, APIs and data

An interface is a promise. Send this, and you get that back. This module records the promises that ParcelHub makes at
its boundary. It names the component behind each external interface, the messages that cross it and where its full
specification is. It then turns each message into a contract that checks real messages. A JSON-LD context lets the
running API's JSON responses become triples, so the same shapes that check the design also check the traffic.

## Learning objectives

After this module, you can:

- Record which component provides each external interface, and which messages it receives and sends.
- Keep a published API vocabulary apart from the design vocabulary.
- Write a message contract as a closed SHACL shape, including a rule that depends on a value.
- Validate a JSON response from the API, through its JSON-LD context.
- Generate API documentation from the contracts with a query.

## Concepts

### The interfaces

[`PH04_Interfaces.ttl`](../parcelhub/data/PH04_Interfaces.ttl) adds to the four external interfaces from module S2:

```turtle
hub:carrierApi ph:providedBy hub:apiGateway ;
    ph:apiVersion "1" ;
    ph:specification <https://api.parcelhub.example/carrier/v1/openapi.yaml> ;
    ph:jsonLdContext <https://api.parcelhub.example/carrier/v1/context.jsonld> ;
    ph:receives api:BookingRequest ;
    ph:sends api:BookingResponse .
```

`ph:providedBy` is the link from the black box to the white box. The SysML v2 course draws the same link as a binding
from a boundary port to a component port. The **specification** is the full contract, such as an OpenAPI file in the
code repository. The graph links to it and does not copy it. Model the fields that the design depends on, and leave the
rest to the specification.

This module covers the external interfaces. The connections inside the system are the calls and events of module S4.

### A second vocabulary, for the API

The messages are classes in their own vocabulary,
[`PH04_ApiVocabulary.ttl`](../parcelhub/data/PH04_ApiVocabulary.ttl), under `api:` (`https://parcelhub.example/api/`):

```turtle
api:ParcelInfo a rdfs:Class ;
    rdfs:subClassOf api:Message ;
    rdfs:label "parcel information"@en ;
    rdfs:comment "One parcel of the recipient, with its locker and its state. It cannot carry the pickup code, because ParcelHub stores only a hash."@en .

api:parcelState a rdf:Property ;
    rdfs:label "parcel state"@en ;
    rdfs:domain api:Message ;
    rdfs:range xsd:string .
```

Parcel information has no pickup code. SR-07 says that ParcelHub does not store codes in clear text, and nobody can turn a
hash back into a code. The access code service sends each new code to the notification service, for the SMS to the
recipient, and then keeps only the hash.

This is the one exception to the rule of module S1 that every term lives in `PH00_Vocabulary.ttl`. The API vocabulary
is published with the APIs, so the API partners depend on it, and it changes with the API versions, not with the design. A
field such as `bookingId` appears in several messages, so every field has `api:Message` as its domain, and the
contracts say which message uses which field.

### Contracts as shapes

[`shapes/PH04_Messages.shapes.ttl`](../parcelhub/shapes/PH04_Messages.shapes.ttl) has one closed shape for each
message:

```turtle
msg:ParcelInfo a sh:NodeShape ;
    sh:targetClass api:ParcelInfo ;
    sh:closed true ;
    sh:ignoredProperties ( rdf:type ) ;
    sh:message "Parcel information has only bookingId, lockerId and parcelState." ;
    sh:property [ sh:path api:bookingId ; sh:minCount 1 ; sh:maxCount 1 ; sh:datatype xsd:string ;
        sh:message "Parcel information needs one bookingId." ] ;
    sh:property [ sh:path api:lockerId ; sh:minCount 1 ; sh:maxCount 1 ; sh:datatype xsd:string ;
        sh:message "Parcel information needs one lockerId." ] ;
    sh:property [ sh:path api:parcelState ; sh:minCount 1 ; sh:maxCount 1 ;
        sh:in ( "announced" "inLocker" "collected" "expired" "returned" ) ;
        sh:message "The state is announced, inLocker, collected, expired or returned." ] .
```

A closed contract catches fields that nobody agreed to. That matters most for personal data. A response that suddenly
carries the recipient's name breaks the contract, even though every client would read it without complaint.

Some rules depend on a value. An accepted booking must name its locker and compartment, and a rejected one need not.
`sh:or` with two nested shapes says exactly that:

```turtle
msg:AcceptedBookingResponse a sh:NodeShape ;
    sh:targetClass api:BookingResponse ;
    sh:or (
        [ sh:property [ sh:path api:accepted ; sh:hasValue false ] ]
        [ sh:property [ sh:path api:lockerId ; sh:minCount 1 ] ;
          sh:property [ sh:path api:compartmentNumber ; sh:minCount 1 ] ]
    ) .
```

### RDF inside running software

The API sends ordinary JSON, with one extra field, `type`. Its JSON-LD context,
[`api/recipient-v1.context.jsonld`](../parcelhub/api/recipient-v1.context.jsonld), is short:

```json
{
  "@context": {
    "@vocab": "https://parcelhub.example/api/",
    "type": "@type"
  }
}
```

The JSON keys match the local names of the API vocabulary, so `@vocab` maps every key. An unknown key becomes an
`api:` property too, and the closed contract then reports it. A real API names the context in an HTTP `Link` header.
The sample messages in [`../parcelhub/examples/`](../parcelhub/examples/) name it in `@context` instead:

```json
{
  "@context": "../api/recipient-v1.context.jsonld",
  "type": "ParcelInfo",
  "bookingId": "B-48213",
  "parcelState": "waiting",
  "recipientName": "Hanako Yamada"
}
```

Validate it like any graph:

```bash
python tools/validate.py --shapes part2-software-design/parcelhub/shapes/PH04_Messages.shapes.ttl part2-software-design/parcelhub/examples/parcel-info-broken.jsonld
```

```text
violation [a api:ParcelInfo] api:lockerId: Parcel information needs one lockerId.
violation [a api:ParcelInfo] api:parcelState: The state is announced, inLocker, collected, expired or returned.
violation [a api:ParcelInfo] api:recipientName: Parcel information has only bookingId, lockerId and parcelState.
```

A message has no IRI of its own, so the tools name it by its type. A contract test in the API's own CI can run the same
shapes on recorded responses.

### Rules for the interfaces

[`shapes/PH04_Interfaces.shapes.ttl`](../parcelhub/shapes/PH04_Interfaces.shapes.ttl) checks the design. Every
interface has one provider and at least one message. Every message is a subclass of `api:Message` in the API
vocabulary. Every HTTPS API that ParcelHub offers has a version, a specification and a JSON-LD context.

### Documentation from the contracts

Shapes are RDF, so a query can read them. [`queries/message-fields.rq`](../parcelhub/queries/message-fields.rq) runs on
the contracts and lists every field of every message, whether it is required, and its rule.
[`queries/interface-catalogue.rq`](../parcelhub/queries/interface-catalogue.rq) runs on the design and lists every
interface with its provider, protocol, version and messages. Together they are the interface catalogue that the SysML
v2 course proposes to generate.

## Worked example

1. Print the interface catalogue:

   ```bash
   python tools/query.py part2-software-design/parcelhub/queries/interface-catalogue.rq part2-software-design/parcelhub/data/*.ttl
   ```

   The API gateway provides two interfaces. The messaging interface only sends.
2. Print the fields of every message from the contracts:

   ```bash
   python tools/query.py part2-software-design/parcelhub/queries/message-fields.rq part2-software-design/parcelhub/shapes/PH04_Messages.shapes.ttl
   ```

3. Validate the four sample messages in `parcelhub/examples/`. Three conform. `parcel-info-broken.jsonld` has the three
   violations shown above.
4. In a copy of `booking-response.jsonld`, set `"accepted": false` and delete `lockerId` and `compartmentNumber`. The
   copy conforms, because a rejected booking needs neither.

## Common mistakes

- Copying the whole OpenAPI file into the graph. Model what the design depends on, and link to the specification.
- Writing open contracts. Unknown fields then pass without a word.
- Writing `sh:ignoredProperties` without `sh:closed true`. pySHACL cannot load the shape at all, and the checker
  reports it.
- Forgetting the `type` field in the JSON. Without it, no contract targets the message, and it passes unchecked.
- Defining the API terms in the design vocabulary. Partners depend on the API vocabulary, so it changes only with the
  API.

## Exercise

Version 2 of the Carrier API adds cancellations, for the use case that you added in module S2. Open
[`exercise/S5_cancellation.ttl`](exercise/S5_cancellation.ttl), which adds to the case study, and complete the three
TODOs:

1. Add the messages `api:CancellationRequest` and `api:CancellationResponse`, and the boolean field `api:cancelled`.
2. Write a closed contract for each message.
3. Add the interface `hub:carrierApiV2`, which replaces version 1.

`python tools/check.py S5` does three things:

- It applies the case study's rules up to this module, as [`checks/include.txt`](checks/include.txt) says.
- It applies the module's own checks.
- It tests your contracts against the messages in [`checks/cases/`](checks/cases/). They must accept a correct request
  and response, and reject a request with no booking, a `cancelled` that is a string, a response with no answer, and a
  request with an extra field.

The starting file has 14 problems. The solution is in [`solution/S5_cancellation.ttl`](solution/S5_cancellation.ttl).

## Further reading

- [JSON-LD 1.1: interpreting JSON as JSON-LD](https://www.w3.org/TR/json-ld11/#interpreting-json-as-json-ld), with the
  `Link` header
- [OpenAPI Specification](https://spec.openapis.org/oas/latest.html)
- [SHACL closed shapes](https://www.w3.org/TR/shacl/#ClosedConstraintComponent)
