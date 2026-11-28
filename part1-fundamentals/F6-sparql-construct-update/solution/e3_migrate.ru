PREFIX ex:      <https://shop.example/ns#>
PREFIX rdf:     <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs:    <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl:     <http://www.w3.org/2002/07/owl#>
PREFIX dcterms: <http://purl.org/dc/terms/>

# Exercise 3: rename ex:replicas to ex:replicaCount, and keep the old term as a
# deprecated pointer to the new one.

# Step 1: move every value to the new property.
DELETE { ?service ex:replicas ?count }
INSERT { ?service ex:replicaCount ?count }
WHERE { ?service ex:replicas ?count } ;

# Step 2: define the new property.
INSERT DATA {
    ex:replicaCount a rdf:Property ;
        rdfs:label "replica count"@en ;
        rdfs:comment "The number of copies of the service that run at the same time."@en .
} ;

# Step 3: deprecate the old property, and say what replaces it.
INSERT DATA {
    ex:replicas owl:deprecated true ;
        dcterms:isReplacedBy ex:replicaCount .
}
