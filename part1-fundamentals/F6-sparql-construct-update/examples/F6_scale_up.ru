PREFIX ex: <https://shop.example/ns#>

# Add one replica to every service that the discovery team owns.
# DELETE/INSERT ... WHERE finds the old value, removes it and adds the new one.
DELETE { ?service ex:replicas ?old }
INSERT { ?service ex:replicas ?new }
WHERE {
    ?service ex:ownedBy ex:discoveryTeam ;
        ex:replicas ?old .
    BIND (?old + 1 AS ?new)
}
