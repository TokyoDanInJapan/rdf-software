"""Read RDF files for the course tools.

rdflib reads a TriG file into a plain Graph without an error, but it keeps only
the default graph and drops every named graph. parse_into() reads a TriG file
as a dataset instead, and adds the triples of all its graphs to the target
graph. The course tools that check, compare, infer or validate use it, so they
see every triple in the file. tools/query.py keeps the named graphs, so that
GRAPH patterns work.

A JSON-LD file can name a remote context, such as the SPDX 3 context. The
tools read a few well-known contexts from local copies in tools/, so that
they work offline and always read the same version.
"""

from __future__ import annotations

import pathlib
import re

import rdflib.plugins.shared.jsonld.context as jsonld_context
from rdflib import RDF, RDFS, BNode, Dataset, Graph, Namespace
from rdflib.graph import DATASET_DEFAULT_GRAPH_ID
from rdflib.collection import Collection

FORMATS = {".ttl": "turtle", ".trig": "trig", ".nt": "nt", ".nq": "nquads", ".jsonld": "json-ld"}
DATASET_FORMATS = {"trig", "nquads"}

TOOLS = pathlib.Path(__file__).resolve().parent
LOCAL_CONTEXTS = {
    "https://spdx.org/rdf/3.0.1/spdx-context.jsonld": TOOLS / "spdx/spdx-context.jsonld",
}
SPDX_SHAPES = TOOLS / "spdx/spdx-model.ttl"

_fetch_json = jsonld_context.source_to_json


def _local_context_first(source, *args, **kwargs):
    """rdflib fetches a remote context with source_to_json. Read a local copy instead, if there is one."""
    local = LOCAL_CONTEXTS.get(str(source))
    return _fetch_json(local if local else source, *args, **kwargs)


jsonld_context.source_to_json = _local_context_first


def parse_into(graph: Graph, path: pathlib.Path, fmt: str | None = None) -> None:
    """Add every triple in the file to graph, from all of its graphs."""
    fmt = fmt or FORMATS[pathlib.Path(path).suffix]
    if fmt not in DATASET_FORMATS:
        graph.parse(path, format=fmt)
        return
    dataset = Dataset()
    dataset.parse(path, format=fmt)
    for subject, predicate, obj, _ in dataset.quads((None, None, None, None)):
        graph.add((subject, predicate, obj))
    for prefix, namespace in dataset.namespaces():
        graph.bind(prefix, namespace, override=False)


def read_configurations(paths) -> tuple[Graph, dict]:
    """Read the files for a check of each named graph on its own.

    Returns the base graph, which holds every triple outside a named graph,
    and one graph for each named graph, by name. Graphs with the same name in
    two files are merged.
    """
    base, named = Graph(), {}
    for path in map(pathlib.Path, paths):
        fmt = FORMATS[path.suffix]
        if fmt not in DATASET_FORMATS:
            parse_into(base, path, fmt)
            continue
        dataset = Dataset()
        dataset.parse(path, format=fmt)
        for prefix, namespace in dataset.namespaces():
            base.bind(prefix, namespace, override=False)
        for subject, predicate, obj, context in dataset.quads((None, None, None, None)):
            name = getattr(context, "identifier", context)
            if name is None or name == DATASET_DEFAULT_GRAPH_ID:
                base.add((subject, predicate, obj))
            else:
                named.setdefault(name, Graph()).add((subject, predicate, obj))
    return base, named


def with_graph(base: Graph, extra: Graph) -> Graph:
    """A copy of the base graph, with the triples of one named graph added."""
    merged = Graph()
    for prefix, namespace in base.namespaces():
        merged.bind(prefix, namespace, override=True, replace=True)
    for triple in base:
        merged.add(triple)
    for triple in extra:
        merged.add(triple)
    return merged


def ontology_of(shapes: Graph) -> Graph | None:
    """The shapes graph, if it is also an ontology, and otherwise None.

    SHACL finds the instances of a class through the rdfs:subClassOf triples
    in the data graph, and sh:class checks the rdf:type of a value. Some
    published shapes, such as those of SPDX 3, keep the class hierarchy and
    the types of their list values in the shapes file. The tools hand such a
    file to pySHACL as an ontology too, which adds it to the data before
    validation.
    """
    return shapes if (None, RDFS.subClassOf, None) in shapes else None


# Readable prefixes for the SPDX 3 namespaces, which the SPDX model file
# names ns1, ns2 and so on.
KNOWN_PREFIXES = {
    "spdx": "https://spdx.org/rdf/3.0.1/terms/Core/",
    "software": "https://spdx.org/rdf/3.0.1/terms/Software/",
    "licensing": "https://spdx.org/rdf/3.0.1/terms/SimpleLicensing/",
}


def short_message(text: str) -> str:
    """A pySHACL message without the long lists that it adds for sh:in."""
    return re.sub(r" not in list \[.*\]$", " is not one of the allowed values", text)


def bind_known_prefixes(graph: Graph) -> None:
    for prefix, namespace in KNOWN_PREFIXES.items():
        graph.bind(prefix, namespace, override=True, replace=True)

# ---------------------------------------------------------------------------
# SHACL reports
# ---------------------------------------------------------------------------
SH = Namespace("http://www.w3.org/ns/shacl#")


def shacl_path(report: Graph, path) -> str:
    """A SHACL path in a short, readable form, such as ^ph:actor or ph:a/ph:b."""
    names = report.namespace_manager
    if not isinstance(path, BNode):
        return path.n3(names)
    inverse = report.value(path, SH.inversePath)
    if inverse is not None:
        return "^" + shacl_path(report, inverse)
    for operator, suffix in ((SH.zeroOrMorePath, "*"), (SH.oneOrMorePath, "+"), (SH.zeroOrOnePath, "?")):
        inner = report.value(path, operator)
        if inner is not None:
            return shacl_path(report, inner) + suffix
    alternatives = report.value(path, SH.alternativePath)
    if alternatives is not None:
        return "(" + "|".join(shacl_path(report, p) for p in Collection(report, alternatives)) + ")"
    if report.value(path, RDF.first) is not None:
        return "/".join(shacl_path(report, p) for p in Collection(report, path))
    return "(a path)"


def top_level_results(report: Graph, severity):
    """The results of a report with this severity, without the details of nested shapes.

    A result for sh:node or sh:qualifiedValueShape can carry the results of the
    nested shape as sh:detail. They repeat the same problem, so leave them out.
    """
    details = set(report.objects(None, SH.detail))
    for result in report.subjects(SH.resultSeverity, severity):
        if result not in details:
            yield result


def node_name(data: Graph, node) -> str:
    """A focus node in a short form. A blank node, such as a JSON message with no
    @id, is named by its type: [a api:ParcelInfo]. A blank node with no type,
    such as a transition, is named by the node that points to it:
    [ph:transition of hub:compartmentReserved]."""
    names = data.namespace_manager
    if not isinstance(node, BNode):
        return node.n3(names)
    types = sorted(t.n3(names) for t in data.objects(node, RDF.type))
    if types:
        return f"[a {', '.join(types)}]"
    owners = sorted(
        f"{p.n3(names)} of {s.n3(names)}"
        for s, p in data.subject_predicates(node)
        if not isinstance(s, BNode)
    )
    return f"[{owners[0]}]" if owners else "[a blank node]"
