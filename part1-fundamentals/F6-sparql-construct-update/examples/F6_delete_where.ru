PREFIX ex: <https://shop.example/ns#>

# Remove every triple about the recommendations service.
# Triples that point to it from other resources stay. Delete those too.
DELETE WHERE { ex:recommendations ?predicate ?object } ;
DELETE WHERE { ?subject ?predicate ex:recommendations }
