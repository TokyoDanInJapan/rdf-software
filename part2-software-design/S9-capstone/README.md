# S9: Capstone project

In the capstone project, you add one new feature to ParcelHub and carry it through every view, from the stakeholder
need to a test case. The project tests whether you can apply the whole method on your own. Work alone or in pairs.
Plan for one day. The feature is the same as in the capstone of the
[SysML v2 course](https://github.com/TokyoDanInJapan/sysml-software), so you can compare the two designs.

## The feature: temperature-controlled compartments

A grocery chain wants to deliver chilled food to ParcelHub lockers. Some lockers will have refrigerated compartments.
The food must stay between 2 °C and 8 °C until the recipient collects it. If the temperature leaves that range for
more than 15 minutes, the parcel is unsafe. The grocery chain must then be told, and the recipient must not be able to
collect the parcel.

## Deliverables

Put your files in [`exercise/`](exercise/), in as many Turtle and TriG files as you like. Do not edit the case study
files, so that every participant starts from the same base. Start from
[`exercise/S9_capstone.ttl`](exercise/S9_capstone.ttl), which lists the steps.

Use two IRIs from this brief, so that the checker can find your work: `hub:groceryChain` for the grocery chain, and
`hub:temperatureMonitor` for the temperature monitoring component. Choose every other name yourself.

| Step | View                | What to deliver                                                                         | Modules |
| ---- | ------------------- | --------------------------------------------------------------------------------------- | ------- |
| 1    | Context             | The grocery chain as an actor. A use case for chilled delivery. Any new external interface. | S2   |
| 2    | Requirements        | At least one stakeholder need and three system requirements. At least two of them have a limit, on a property with a unit. | S3 |
| 3    | Logical architecture | The temperature monitor in the locker firmware, and any cloud changes. A chain for each new property that the design computes. | S4 |
| 4    | Interfaces and data | New messages in the API vocabulary, and the interface that carries them.                 | S5      |
| 5    | Behaviour           | A state machine with a 15-minute timeout. A change to a workflow, if collection or deposit changes. | S6 |
| 6    | Deployment          | Refrigeration as a variation point. A configuration that selects it, in a named graph.  | S7      |
| 7    | Verification        | At least one software requirement. Satisfaction claims. At least one test case.         | S8      |
| 8    | Review              | A short `README.md` in your folder, with your design decisions and open questions.       | All     |

## Hints

- Start from the need and the system requirements. They decide what the rest of the graph must show.
- "Between 2 °C and 8 °C" is two requirements, each with one limit. `unit:DEG_C` is the QUDT unit for degrees
  Celsius.
- `ph:after` is in hours, so 15 minutes is `ph:after 0.25`. A sensor reading comes late by up to one sampling interval, so a
  shorter timeout can be right.
- Ask where the decision "this parcel is unsafe" is made. If the locker makes the decision, the rule works offline. If the
  cloud makes the decision, the locker must report every reading. Record your choice and the reason in your review file.
- A new variation point is a decision that every configuration must make. The city and campus networks must select an
  option too. Your file can add triples to their named graphs, because graphs with the same name merge.
- Add up the memory of the firmware before you choose where the temperature monitor runs. The budget is 256 MiB.
- A new property needs a label, a comment, a domain, a range and, for a quantity, a unit, as module S1 says. Define
  your new terms in your own files. In a real change, they would go into `PH00_Vocabulary.ttl` in the same pull
  request.

## Check your work

Before you hand in the project:

1. Run `python tools/check.py S9`. It checks that each deliverable is there, and it applies every rule of the case
   study to your files, in each configuration. Fix every violation. Read every warning, and explain in your review
   file each one that you keep.
2. Check your claims with the verification script of module S8:

   ```bash
   python part2-software-design/parcelhub/scripts/verify_design.py part2-software-design/parcelhub/data/*.ttl part2-software-design/S9-capstone/exercise/*.ttl part2-software-design/S9-capstone/exercise/*.trig
   ```

   Leave out the `*.trig` pattern until you have a TriG file. Every claim with a design value must hold, or your
   review file must explain why it fails. For a claim with no
   design value, name the test case that will measure it.
3. Run the queries of the earlier modules on your design, for example `transition-table.rq` and `trace-chain.rq`, and
   read the results as a reviewer would.
4. Open a pull request in your fork, as in module [F0](../../part1-fundamentals/F0-setup/README.md). Ask another
   participant to review it, using the checklist below.

The checker finds missing pieces and broken rules. It cannot judge whether the design is good. The review and the
rubric do that.

## Review checklist

- Can you trace each system requirement to a need, and each need to at least one system requirement?
- Does every requirement with a limit constrain a property of the system, or of one component, with a unit?
- Does every new component have an owner, a kind, a layer and a place in the structure?
- Does every new interface have a provider, messages, and for an HTTPS API a version, a specification and a context?
- Does the state machine handle every event that can occur in each state? Is every state reachable, and does every
  state that is not final have a way out?
- Does every new component run on a platform, in every configuration?
- Does every configuration select one option for every variation point?
- Does every software requirement have a satisfaction claim and a test case?
- Does the design still work offline where SR-05 says that it must?

## Assessment rubric

Score each criterion from 0 to 3. The maximum score is 24.

| Criterion               | 0       | 1                                  | 2                                          | 3                                                   |
| ----------------------- | ------- | ---------------------------------- | ------------------------------------------ | --------------------------------------------------- |
| Graph validity          | Does not parse | Violations                  | Warnings only, some unexplained            | No violations, and every warning explained          |
| Requirements            | Missing | Informal only                      | Limits, but some are not measurable        | Limits with units, traced to needs                  |
| Architecture            | Missing | Components with no dependencies    | Dependencies, some rules broken            | Complete, with chains for the computed properties   |
| Interfaces and data     | Missing | Messages only                      | Messages and interface, some gaps          | Interface with provider, messages and specification |
| Behaviour               | Missing | States, not linked to a component  | Linked, some events unhandled              | Complete state machine with the timeout, linked to a component |
| Deployment and variants | Missing | Allocation only                    | A variation point, some configurations undecided | Variation point, every configuration decided, and a new configuration |
| Verification            | Missing | Claims only                        | Claims and tests, not checked              | Claims and tests, checked with the verification script |
| Design rationale        | Missing | Lists decisions                    | Explains decisions                         | Explains decisions, alternatives and open questions |

A score of 16 or more is a pass. A score of 21 or more shows that the participant can lead a modelling effort on a
real project.

## Reference design

[`solution/`](solution/) holds one reference design, with its own review file,
[`solution/README.md`](solution/README.md). It passes the checks, and the course CI checks it on every push. Read it
after you hand in your own, and compare the decisions rather than the names.

## After the programme

Apply the method to your own system:

1. Describe the context and the system requirements first, as a graph with shapes. Review them with the people who own
   the requirements.
2. Add the components and the interfaces for the part of the system that changes most often.
3. Keep the graph in the same repository as the code, and review changes to it in pull requests, with the checks in
   CI.
4. Generate what other people need from the graph: the interface catalogue, the transition tables, the SBOM and the
   verification report.
