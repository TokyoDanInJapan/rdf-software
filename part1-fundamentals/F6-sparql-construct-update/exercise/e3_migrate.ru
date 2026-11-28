PREFIX ex:      <https://shop.example/ns#>
PREFIX rdf:     <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs:    <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl:     <http://www.w3.org/2002/07/owl#>
PREFIX dcterms: <http://purl.org/dc/terms/>

# Exercise 3: rename the property ex:replicas to ex:replicaCount.
# Write three operations, separated by semicolons:
#   1. Move every ex:replicas value to ex:replicaCount (DELETE/INSERT ... WHERE).
#   2. Define ex:replicaCount as a property, with the label "replica count"@en
#      and the same comment as ex:replicas.
#   3. Mark ex:replicas as deprecated (owl:deprecated true), and say that
#      ex:replicaCount replaces it (dcterms:isReplacedBy).
INSERT DATA {
    # TODO
}
