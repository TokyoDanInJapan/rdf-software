# S7: Deployment, variants and the SBOM

The deployment view says where each component runs. This module adds the platforms of ParcelHub, and the decisions
that differ between deployments, such as public cloud or on-premises hosting. Each **configuration** of ParcelHub is a
named graph, and the checker validates each configuration on its own. The module then adds a software bill of
materials (SBOM) for the locker firmware, in SPDX 3. The SBOM names the components of the design with the same IRIs, so a
query joins the packages with the design without a mapping.

## Learning objectives

After this module, you can:

- Describe platforms, and say which platform runs each component.
- Describe a variation point with its options, and configurations that select one option each.
- Keep the statements of each configuration in a named graph, and check each configuration on its own.
- Check a memory budget in each configuration with a shape.
- Read an SPDX 3 SBOM as RDF, validate it with the shapes that SPDX publishes, and join it with the design.

## Concepts

### Platforms

Keep the logical view and the physical view apart. Module S4 says what the components do and how they depend on each
other. This module says what hardware and infrastructure exist, and which of them runs each component. You can then
change the hosting without changing the architecture.

[`PH06_Deployment.ttl`](../parcelhub/data/PH06_Deployment.ttl) describes each platform:

```turtle
# The firmware must leave half of the board's memory free, for updates and
# logs, so its budget is 256 MiB.
hub:standardBoard a ph:ExecutionPlatform ;
    rdfs:label "Standard locker board"@en ;
    ph:platformKind ph:embeddedBoard ;
    ph:memory 512 ;
    ph:memoryBudget 256 ;
    ph:cpuCores 4 .
```

`ph:deployedOn` says where a component runs. The locker firmware is one image, so it runs on the board as a whole, and
its parts run with it. Each cloud service is a separate container, so each one has its own `ph:deployedOn`. A rule
checks that every component without parts runs on exactly one platform, its own or that of a larger component.

### Variation points

Some decisions differ between deployments. A **variation point** names the decision and lists its options:

```turtle
hub:cloudHosting a ph:ExecutionPlatform, ph:VariationPoint ;
    rdfs:label "Cloud hosting"@en ;
    ph:option hub:publicCluster, hub:campusServer .

hub:bookingService ph:deployedOn hub:cloudHosting .
```

`hub:cloudHosting` is a platform as well as a variation point, so the services can run on it before anyone decides
which platform it is. ParcelHub has three variation points: the cloud hosting, the locker board and the locker
connection.

In the SysML v2 course, a variation is a closed set, and no other definition can add a variant to it. In RDF, any file
can add an option, with one triple. The exercise adds a satellite modem that way. If a set of options must stay
closed, write a shape with `sh:in` that lists them.

### Configurations as named graphs

A configuration selects one option for each variation point. It can also add statements that are true only in that
configuration, such as a driver that only one kind of locker needs. Each configuration is therefore a
[named graph](../../part1-fundamentals/F8-json-ld-and-graphs/README.md), with the same name as the configuration, in
[`variants/PH06_Configurations.trig`](../parcelhub/variants/PH06_Configurations.trig):

```trig
hub:cityNetwork {
    hub:cityNetwork a ph:Configuration ;
        rdfs:label "City network"@en ;
        ph:selects hub:standardBoard, hub:lteModem, hub:publicCluster .
}

hub:campusNetwork {
    hub:campusNetwork a ph:Configuration ;
        rdfs:label "Campus network"@en ;
        ph:selects hub:standardBoard, hub:ethernetAdapter, hub:campusServer .
}
```

The statements outside the named graphs are true in every configuration. A check of one configuration reads them,
plus one named graph. `--each-graph` makes `validate.py` and `query.py` do this once for each named graph:

```bash
python tools/query.py --each-graph part2-software-design/parcelhub/queries/deployment.rq part2-software-design/parcelhub/data/*.ttl part2-software-design/parcelhub/variants/*.trig
```

```text
== hub:campusNetwork
?component                 ?platform
"API gateway"@en           "Campus server"@en
...
== hub:cityNetwork
?component                 ?platform
"Parcel database"@en       "Managed database"@en
"API gateway"@en           "Public cloud cluster"@en
...
```

A query can also look at every configuration at once, with the `GRAPH` keyword of SPARQL.
[`queries/configurations.rq`](../parcelhub/queries/configurations.rq) lists what each configuration selects:

```sparql
GRAPH ?c {
    ?c a ph:Configuration ;
        ph:selects ?option .
}
```

### Rules for each configuration

[`shapes/PH06_Deployment.shapes.ttl`](../parcelhub/shapes/PH06_Deployment.shapes.ttl) checks one configuration at a
time:

| Rule                       | Finds                                                                     |
| -------------------------- | ------------------------------------------------------------------------- |
| One option for each point  | A configuration that selects no option, or two, for a variation point     |
| A known option             | A selection that is not an option of any variation point                  |
| Memory budget              | A platform whose software needs more memory than its budget               |
| One platform               | A component that runs on no platform, or on two                           |
| One configuration          | Two configurations in one check, because one of them is not in a named graph |
| In the SBOM                | A component in the locker that the SBOM does not list (a warning)         |

The memory rule resolves each variation point to the option that the configuration selects, then adds up the memory
of the components on each platform. The firmware needs 240 MiB on the standard board, against a budget of 256 MiB.

### The SBOM

An SBOM lists the packages that a piece of software contains, with their versions and licences. When a security
advisory names a package, the SBOM answers which products contain it. SPDX is an open standard for SBOMs, and
version 2.2.1 is also the international standard ISO/IEC 5962:2021. The model of SPDX 3 is RDF, so the JSON-LD files
that SPDX 3 tools write are graphs.

[`sbom/locker-firmware.spdx.jsonld`](../parcelhub/sbom/locker-firmware.spdx.jsonld) lists the 12 third-party packages of the
locker firmware. Each component of the design is a package in the SBOM, with the IRI that it has in the design:

```json
{
  "type": "software_Package",
  "spdxId": "https://parcelhub.example/id/cloudConnector",
  "creationInfo": "_:creationInfo",
  "name": "Cloud connector",
  "software_packageVersion": "2.4.0",
  "software_primaryPurpose": "application"
},
{
  "type": "Relationship",
  "spdxId": "https://parcelhub.example/sbom/locker-firmware-2.4.0#cloudConnector-depends-on",
  "creationInfo": "_:creationInfo",
  "from": "https://parcelhub.example/id/cloudConnector",
  "relationshipType": "dependsOn",
  "to": [
    "https://parcelhub.example/sbom/locker-firmware-2.4.0#openssl",
    ...
  ]
}
```

SPDX states a dependency as a relationship of its own, with `from`, `to` and a type. The relationship can then
carry more information, such as who stated it. Load the SBOM with the design, and `hub:cloudConnector` has the triples
of both. No mapping table is needed:

```bash
python tools/query.py part2-software-design/parcelhub/queries/package-users.rq part2-software-design/parcelhub/data/*.ttl part2-software-design/parcelhub/sbom/*.jsonld
```

```text
?component            ?team           ?package   ?version
"Cloud connector"@en  "Edge team"@en  "OpenSSL"  "3.0.15"
```

The SBOM names the published SPDX context by its URL. The course tools read a local copy of the context from
[`tools/spdx/`](../../tools/spdx/README.md), so they work offline.

### SPDX checks its own SBOMs

SPDX publishes its model with SHACL shapes in it. The course check validates the SBOM against them, as the second line
of its output shows:

```bash
python tools/validate.py --shapes tools/spdx/spdx-model.ttl part2-software-design/parcelhub/sbom/locker-firmware.spdx.jsonld
```

A relationship type that SPDX does not define, or a package with no creation information, fails these shapes. You
write none of them, because they come with the standard.

### A generated SBOM

Nobody writes an SBOM by hand. A build writes it from its lock files and package lists.
[`sbom/generate_sbom.py`](../parcelhub/sbom/generate_sbom.py) is a short example. It reads the packages of each
component from [`sbom/firmware-dependencies.csv`](../parcelhub/sbom/firmware-dependencies.csv), and the components and
their names from the design. The SBOM in `sbom/` is its output, and a self-test checks that the two stay the same. The
SBOM is short enough to read because the firmware uses only 12 third-party packages. A real one lists hundreds.

## Worked example

Run each command from the repository root:

```bash
P=part2-software-design/parcelhub
python tools/query.py $P/queries/configurations.rq $P/data/*.ttl $P/variants/*.trig
python tools/query.py --each-graph $P/queries/platform-memory.rq $P/data/*.ttl $P/variants/*.trig
python tools/query.py $P/queries/licences.rq $P/sbom/*.jsonld
```

1. `configurations.rq` gives three selections for each of the two configurations.
2. `platform-memory.rq` gives 240 MiB of 256 MiB on the standard board, in both configurations.
3. `licences.rq` lists 8 licence expressions, among them GPL-2.0-only for BusyBox and LGPL-3.0-only for Qt. A licence
   review starts from this list.
4. In a copy of `PH06_Configurations.trig`, make the campus network select `hub:lteModem` as well. Validate the copy
   with the deployment shapes:

   ```bash
   python tools/validate.py --each-graph --shapes $P/shapes/PH06_Deployment.shapes.ttl $P/data/*.ttl $P/sbom/*.jsonld copy.trig
   ```

   The campus network now selects two options for the locker connection. Leave out the SBOM, and every component in
   the locker gets a warning.

## Common mistakes

- A configuration outside a named graph. Every check then sees it, and the rule for one configuration reports it.
- A statement in a named graph that every configuration needs, such as where a service runs. It belongs outside the
  named graphs.
- A component that only one configuration has, outside the named graphs. Every configuration then pays for its memory.
- An SBOM with its own names for the components, such as `pkg-ui`. A query then needs a mapping table to join the SBOM
  with the design.
- A remote JSON-LD context in a check that must work offline. Keep a local copy, as `tools/spdx/` does.

## Exercise

Some locker sites have no LTE coverage and no wired network. Open [`exercise/S7_rural.trig`](exercise/S7_rural.trig),
which adds to the case study, and complete the three TODOs:

1. Add the satellite modem as an option of the locker connection.
2. Add the configuration `hub:ruralNetwork`, in a named graph of its own, with the satellite modem driver that only
   this configuration has.
3. Run the check. The software on the standard board now needs 260 MiB, against a budget of 256 MiB. The SysML v2
   course stops at this point, with a constraint that fails. Here the product team decides that rural lockers get a
   larger board. Add it, and select it in the rural network.

`python tools/check.py S7` applies the case study's rules to each configuration on its own, as
[`checks/include.txt`](checks/include.txt) says. It also applies the module's own checks to the whole graph. The
starting file has 13 problems. When the check passes, it still shows one warning, because the SBOM does not list the driver.
The solution is in [`solution/S7_rural.trig`](solution/S7_rural.trig).

Extension: generate an SBOM for the rural firmware. Run the generator with your file as part of the design:

```bash
P=part2-software-design/parcelhub
python $P/sbom/generate_sbom.py --version 2.5.0 $P/sbom/firmware-dependencies.csv $P/data/*.ttl part2-software-design/S7-deployment-and-variants/exercise/S7_rural.trig > part2-software-design/S7-deployment-and-variants/exercise/rural-firmware.spdx.jsonld
```

Validate the new SBOM with the SPDX shapes, then run the check again. The warning has gone, because the new SBOM lists
the driver.

## Further reading

- [SPDX 3.0.1](https://spdx.github.io/spdx-spec/v3.0.1/), the specification
- [RDF 1.1 TriG](https://www.w3.org/TR/trig/), the syntax of the configurations file
- Module S7 of the [SysML v2 course](https://github.com/TokyoDanInJapan/sysml-software), with the same configurations
  as variations and variants
