# SPDX 3.0.1 files

The course tools read these two files instead of fetching them from spdx.org, so that they work offline and always
read the same version:

| File                  | Source                                              | Used for                                   |
| --------------------- | --------------------------------------------------- | ------------------------------------------ |
| `spdx-context.jsonld` | <https://spdx.org/rdf/3.0.1/spdx-context.jsonld>    | Reading SPDX 3 JSON-LD into triples        |
| `spdx-model.ttl`      | <https://spdx.org/rdf/3.0.1/spdx-model.ttl>         | The SPDX classes, properties and SHACL shapes |

`tools/rdfio.py` maps the context URL to the local copy. Both files are unchanged copies, made in November 2026.

Copyright (C) 2024 SPDX Project. The SPDX specification and these files are made available under the
[Community Specification License 1.0](https://spdx.org/licenses/Community-Spec-1.0.html). SPDX is a registered
trademark of the Linux Foundation.
