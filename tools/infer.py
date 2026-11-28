"""Show the triples that a reasoner infers from RDF files.

Usage, from the repository root:

    python tools/infer.py FILE [FILE ...]          RDFS inference
    python tools/infer.py --owl FILE [FILE ...]    OWL 2 RL inference, which includes RDFS
    python tools/infer.py --schema FILE [...]      Also show inferences about classes
                                                   and properties
    python tools/infer.py --all FILE [FILE ...]    Show every inferred triple

The tool reads the files into one graph, runs the reasoner from the owlrl
package and prints only the new triples, in Turtle-like form with the files'
prefixes. It leaves out two kinds of triple unless you ask for them:

- triples that every reasoner adds to every graph, such as "every resource is
  an rdfs:Resource" (--all shows them)
- triples about the vocabulary itself, such as the domain that a sub-property
  inherits (--schema shows them).

If the reasoner finds a contradiction, such as a resource in two disjoint
classes, the tool says so and exits with status 1.
"""

from __future__ import annotations

import argparse
import pathlib
import sys

import owlrl
from owlrl.Namespaces import ERRNS
from rdflib import OWL, RDF, RDFS, XSD, BNode, Graph, Literal
from rdfio import parse_into  # tools/rdfio.py

FORMATS = {".ttl": "turtle", ".trig": "trig", ".nt": "nt", ".nq": "nquads", ".jsonld": "json-ld"}
BUILT_IN = (str(RDF), str(RDFS), str(OWL), str(XSD))
TRIVIAL_TYPES = {RDFS.Resource, OWL.Thing, RDFS.Class, OWL.Class, RDF.Property}
REFLEXIVE = {OWL.sameAs, RDFS.subClassOf, RDFS.subPropertyOf, OWL.equivalentClass, OWL.equivalentProperty}


def load(paths: list[str]) -> Graph:
    graph = Graph()
    for name in paths:
        path = pathlib.Path(name)
        fmt = FORMATS.get(path.suffix)
        if fmt is None:
            sys.exit(f"{name}: unknown file type. Use one of {', '.join(FORMATS)}")
        try:
            parse_into(graph, path, fmt)
        except Exception as error:
            line = getattr(error, "lines", None)
            where = f"{name}:{line + 1}" if line is not None else name
            sys.exit(f"{where}: syntax error: {getattr(error, '_why', error)}")
    return graph


def is_trivial(triple) -> bool:
    subject, predicate, obj = triple
    if isinstance(subject, Literal) or isinstance(obj, Literal) and predicate == RDF.type:
        return True
    if str(subject).startswith(BUILT_IN):
        return True
    if predicate == RDF.type and (obj in TRIVIAL_TYPES or str(obj).startswith(str(XSD))):
        return True
    if predicate in REFLEXIVE and subject == obj:
        return True
    if predicate in (RDFS.subClassOf, OWL.equivalentClass) and obj in (RDFS.Resource, OWL.Thing):
        return True
    # A class or property is a subclass or sub-property of a built-in term.
    if predicate in (RDFS.subClassOf, RDFS.subPropertyOf) and str(obj).startswith(BUILT_IN):
        return True
    # Blank nodes that the reasoner creates to stand for literals.
    if isinstance(subject, BNode) or isinstance(obj, BNode) and predicate != RDF.first:
        return True
    return False


SCHEMA_TYPES = {
    RDFS.Class, OWL.Class, RDF.Property, OWL.ObjectProperty, OWL.DatatypeProperty,
    OWL.TransitiveProperty, OWL.FunctionalProperty, OWL.InverseFunctionalProperty,
    OWL.SymmetricProperty, OWL.AsymmetricProperty, OWL.ReflexiveProperty, OWL.IrreflexiveProperty,
}
SCHEMA_PREDICATES = {
    RDFS.subClassOf, RDFS.subPropertyOf, RDFS.domain, RDFS.range,
    OWL.inverseOf, OWL.disjointWith, OWL.equivalentClass, OWL.equivalentProperty,
}


def schema_terms(graph: Graph) -> set:
    """The classes and properties that the graph defines or uses as types."""
    terms = set()
    for subject, _, kind in graph.triples((None, RDF.type, None)):
        if kind in SCHEMA_TYPES:
            terms.add(subject)
    for predicate in SCHEMA_PREDICATES:
        for subject, _, obj in graph.triples((None, predicate, None)):
            terms.update((subject, obj))
    return terms


def contradictions(graph: Graph) -> list[str]:
    """owlrl records a contradiction as a node with an ERRNS:error message."""
    return sorted({str(message) for _, _, message in graph.triples((None, ERRNS.error, None))})


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("files", nargs="+", help="RDF files to read")
    parser.add_argument("--owl", action="store_true", help="use OWL 2 RL inference, not only RDFS")
    parser.add_argument("--schema", action="store_true", help="also show inferences about classes and properties")
    parser.add_argument("--all", action="store_true", help="show every inferred triple")
    args = parser.parse_args()

    graph = load(args.files)
    before = set(graph)
    semantics = owlrl.OWLRL_Semantics if args.owl else owlrl.RDFS_Semantics
    owlrl.DeductiveClosure(semantics).expand(graph)
    errors = contradictions(graph)
    schema = schema_terms(graph)
    inferred = []
    for triple in set(graph) - before:
        if str(triple[1]).startswith(str(ERRNS)) or triple[2] == ERRNS.ErrorMessage:
            continue
        if not args.all and (is_trivial(triple) or (triple[0] in schema and not args.schema)):
            continue
        inferred.append(triple)

    names = graph.namespace_manager
    lines = sorted(" ".join(term.n3(names) for term in triple) + " ." for triple in inferred)
    for line in lines:
        print(line)
    print(f"\n{len(lines)} inferred triple{'s' if len(lines) != 1 else ''} ({'OWL 2 RL' if args.owl else 'RDFS'})")
    if errors:
        print("\nThe reasoner found a contradiction:")
        for message in errors:
            print(f"  {message}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
