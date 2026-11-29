# S6: Behaviour as data: workflows and lifecycles

RDF cannot run behaviour, but it can describe it. This module records two kinds of behaviour in the ParcelHub graph.
A **workflow** is a sequence of steps, such as "check the code, then open the door". A **state machine** shows how an
object reacts to events over time, such as a compartment that goes from available to reserved to occupied. Once the
behaviour is data, queries and shapes find the gaps that running code would hit. These gaps include states that nothing reaches,
states that nothing leaves, and events that a state does not handle.

## Learning objectives

After this module, you can:

- Describe a workflow as steps, with decisions, forks and joins, and say which component performs each step.
- Describe a state machine as states, transitions, events, timeouts and parallel regions.
- Find unreachable states and dead ends with a property path.
- Find events that a state does not handle, and events that the architecture cannot carry.
- Generate a transition table from the graph, for reviewers who do not read Turtle.

## Concepts

### Workflow or state machine

| Question                   | Use a workflow                              | Use a state machine                       |
| -------------------------- | ------------------------------------------- | ----------------------------------------- |
| What drives the behaviour? | The behaviour runs from start to end        | Events arrive in any order                |
| How long does it last?     | Short: one request or one job               | Long: the life of an object               |
| What matters most?         | The order of the steps                      | Which events each state allows            |
| ParcelHub example          | Collect a parcel at the locker              | The lifecycle of a compartment            |

[`PH05_Behaviour.ttl`](../parcelhub/data/PH05_Behaviour.ttl) holds three workflows and three state machines. The
behaviour is the same as in the SysML v2 course. Components carry out the behaviour:

```turtle
hub:lockerFirmware ph:performs hub:collectParcelFlow, hub:depositParcelFlow ;
    ph:exhibits hub:lockerOperatingMode .

hub:compartmentManager ph:exhibits hub:compartmentLifecycle .
```

### Workflows

A workflow names its first step, and each step names the next one. The order matters in a workflow, so the steps form
a path. The unordered `ph:stage` of module S4 would lose the order.

```turtle
hub:collectParcelFlow a ph:Workflow ;
    rdfs:label "Collect a parcel at the locker"@en ;
    ph:refines hub:collectParcel ;
    ph:worksOffline true ;
    ph:firstStep hub:collectValidate .

hub:collectValidate a ph:Action ;
    rdfs:label "Validate the code"@en ;
    ph:performedBy hub:accessControl ;
    ph:runs hub:validateCode ;
    ph:next hub:collectCodeValid .

hub:collectCodeValid a ph:Decision ;
    rdfs:label "Is the code valid?"@en ;
    ph:condition "The hash of the code is in the code cache, and the code has not expired."@en ;
    ph:ifTrue hub:collectUnlock ;
    ph:ifFalse hub:collectReject .
```

There are four kinds of step:

| Kind         | What it does                                      | Where it goes next              |
| ------------ | ------------------------------------------------- | ------------------------------- |
| `ph:Action`   | Work, performed by one component                  | One `ph:next`, or none at the end |
| `ph:Decision` | Tests a condition                                 | `ph:ifTrue` and `ph:ifFalse`    |
| `ph:Fork`     | Starts steps that run at the same time            | Two or more `ph:next`           |
| `ph:Join`     | Waits until every step that leads to it is done   | One `ph:next`, or none at the end |

`ph:refines` links the workflow to the use case of module S2 that it describes in more detail. `ph:runs` links a step
to a smaller workflow. Stop breaking a step into smaller steps when one developer writes it as one function.

Each action names the component that performs it, so the graph can check SR-05 from the behaviour side as well. The
collection workflow is marked `ph:worksOffline true`, and a rule reports any step that runs outside the locker:

```text
violation hub:collectParcelFlow: The step 'Unlock the compartment' runs on Booking service, outside the locker, but this workflow must work offline.
```

### State machines

A state machine names its states and its initial state. Each state holds its transitions. A transition fires on an
event (`ph:trigger`) or after a time in the state (`ph:after`, in hours). It can emit an event (`ph:emits`), and it
leads to a state (`ph:to`):

```turtle
# A reservation that no courier uses expires after 24 hours.
hub:compartmentReserved a ph:State ;
    rdfs:label "Reserved"@en ;
    ph:transition [ ph:trigger hub:courierAuthenticated ; ph:emits hub:unlockCommand ; ph:to hub:compartmentDepositing ] ,
        [ ph:after 24 ; ph:to hub:compartmentAvailable ] .
```

The transitions are blank nodes, so the Turtle reads like a transition table. A transition has no name of its own, so
the tools name it by its state, as in `[ph:transition of hub:compartmentReserved]`. Another file can add a transition
to a state, in the same way as a stage to a chain in module S4. The exercise does this.

A timeout can depend on a value elsewhere in the design. The access code service says how long a code is valid, SR-02
limits that value, and the parcel lifecycle must use the same one. `ph:timeoutSetBy` names the component:

```turtle
[ ph:after 72 ; ph:timeoutSetBy hub:accessCodeService ; ph:to hub:parcelExpired ]
```

Rules check that the timeouts which a component sets add up to its `ph:codeExpiry`, and that every timeout to the expired
state is one of them. `ph:expiryOf` marks that state. If someone changes one value, the check finds the difference. Without
the rules, SR-02 would hold on paper while the parcel stayed in the locker for longer.

The expired state also accepts a late collection. A locker that was offline at the moment of collection reports it when
the link comes back, and the cloud may have expired the parcel in between.

A state can also act while the object is in it:

```turtle
hub:lockerOffline a ph:State ;
    rdfs:label "Offline"@en ;
    ph:activity "Checks codes against the local code cache, and buffers events for the cloud."@en ;
    ph:emitsOnExit hub:syncRequest ;
    ph:transition [ ph:trigger hub:connectionRestored ; ph:to hub:lockerOnline ] .
```

`ph:emitsOnEntry` and `ph:emitsOnExit` raise an event each time that the object enters or leaves the state. Here the
locker asks the cloud for what it missed as soon as the link comes back.

### Parallel regions

A locker can be offline and in maintenance at the same time. The two concerns change independently, so they are
**regions** of the running state. A region is a state machine of its own:

```turtle
hub:lockerRunning a ph:State ;
    rdfs:label "Running"@en ;
    ph:region hub:lockerConnectivity, hub:lockerServiceMode .

hub:lockerConnectivity a ph:StateMachine ;
    rdfs:label "Connectivity"@en ;
    ph:initialState hub:lockerOnline ;
    ph:hasState hub:lockerOnline, hub:lockerOffline .
```

Without regions, the locker needs a state for each combination, such as "online and in maintenance". The number of
states then doubles with each new concern.

### Events

Each event names the component in which it starts. Two more properties make the gaps visible:

```turtle
hub:doorClosed a ph:Event ;
    rdfs:label "Door closed"@en ;
    ph:raisedBy hub:doorDriver ;
    ph:canOccurIn hub:compartmentDepositing, hub:compartmentCollecting .

hub:unlockCommand a ph:Event ;
    rdfs:label "Unlock command"@en ;
    ph:raisedBy hub:compartmentManager ;
    ph:receivedBy hub:doorDriver .
```

- `ph:canOccurIn` names the states in which the event can arrive. Each of those states must have a transition for it.
  The door closes only while it is open, so the event can occur in two states.
- `ph:receivedBy` names the component that the event goes to directly. The architecture of module S4 must then carry
  the event. Here the compartment manager calls the door driver, so the unlock command can reach the door driver.

### Rules for behaviour

[`shapes/PH05_Behaviour.shapes.ttl`](../parcelhub/shapes/PH05_Behaviour.shapes.ttl) checks the behaviour view.
Most rules are about structure: a workflow has one first step, a decision has two branches, a fork starts two steps
and a transition has one target. The following rules find gaps:

| Rule                 | Finds                                                                 |
| -------------------- | --------------------------------------------------------------------- |
| Unreachable state    | A state that no path of transitions reaches from the initial state    |
| Dead end             | A state that no transition leaves, which is not a final state         |
| Unhandled event      | An event that can occur in a state that has no transition for it     |
| Event not carried    | An event whose source neither calls its receiver nor sends events to it |
| Unreachable step     | A step that no workflow reaches from its first step                   |
| Offline workflow     | A step of an offline workflow that runs outside the locker            |
| Competing timeouts   | A state with two timeouts, so that the longer one never fires (a warning) |
| Timeout value        | Timeouts that do not add up to the code expiry that sets them, or an expiry that leads nowhere |
| Clear-text code      | An event that brings a code in clear text to a component that does not send notifications |

The unreachable-state rule is one property path. `ph:transition/ph:to` goes from a state, through one of its
transitions, to the next state, and `*` repeats it:

```sparql
FILTER NOT EXISTS { ?machine ph:initialState/(ph:transition/ph:to)* $this }
```

### Documents from the behaviour

| Query                             | Answers                                                          |
| --------------------------------- | ---------------------------------------------------------------- |
| `queries/workflow-steps.rq`       | The steps of every workflow, with the component that performs each one |
| `queries/transition-table.rq`     | The transition table of every state machine                      |
| `queries/events.rq`               | Every event, its source and receiver, and the states that react to it |
| `queries/unreachable-states.rq`   | States that no path of transitions reaches                       |
| `queries/unhandled-events.rq`     | Events that can arrive in a state that has no transition for them |

The SysML v2 course writes the transition table by hand, in a comment, for reviewers who do not read SysML. Here
`transition-table.rq` generates it, so it cannot drift from the design:

```text
?machine                    ?from                 ?on                         ?emits               ?to
"Compartment lifecycle"@en  "Occupied"@en         "Code accepted"@en          "Unlock command"@en  "Collecting"@en
"Compartment lifecycle"@en  "Occupied"@en         "Code expired"@en           ""                   "Awaiting return"@en
"Compartment lifecycle"@en  "Reserved"@en         "after 24 h"                ""                   "Available"@en
```

### What the graph cannot tell you

SysML v2 defines what its behaviour means when it runs, and some SysML v2 tools can simulate it. RDF has no such
meaning, so the checks in this module are about the structure of the behaviour. They find a state that nothing reaches, but they cannot run a sequence of events through the state
machine. For that, generate code or tests from the graph. The states become an enumeration, the events become message
types, and the transitions become a function that takes a state and an event and returns the next state.
`transition-table.rq` already returns the rows of that function.

## Worked example

Run each query from the repository root with the whole graph:

```bash
python tools/query.py part2-software-design/parcelhub/queries/transition-table.rq part2-software-design/parcelhub/data/*.ttl
```

1. `workflow-steps.rq` lists the steps of the three workflows. Every step of collection runs on an edge component.
2. `transition-table.rq` gives 19 transitions in five state machines. Two of them, the regions, belong to the running
   state of the locker.
3. `events.rq` shows that no state reacts to "Fault reported", and that it has no receiver. The compartment manager
   raises it when the compartment goes out of service, but nothing uses it yet. The graph cannot say whether that is
   a gap in the design or work for a later release. A review can.
4. `unreachable-states.rq` and `unhandled-events.rq` return no rows for the case study.
5. In a copy of `PH05_Behaviour.ttl`, delete the transition from "Awaiting return" to "Available". Validate the copy
   with the behaviour shapes:

   ```bash
   python tools/validate.py --shapes part2-software-design/parcelhub/shapes/PH05_Behaviour.shapes.ttl part2-software-design/parcelhub/data/PH0[0-4]*.ttl copy.ttl
   ```

   "Awaiting return" is now a dead end. A compartment that holds an expired parcel would never be free again.

## Common mistakes

- A state machine for steps that always run in the same order. Use a workflow.
- States named after actions, such as "sending notification". A state is a condition that lasts, such as "occupied".
- Workflow steps as `ph:stage` values. A repeated property has no order, and a workflow needs one.
- The same IRI for an event and a state, such as `hub:parcelCollected`. A query can then not tell them apart. The
  case study names the event after the report that carries it: `hub:collectionReported`.
- Two timeouts on one state. The shorter one always fires first, so the longer one is dead. The warning reports it.
- A file that tries to remove a transition. A file can add triples to the graph, but it cannot take them away. To
  change a transition, edit the file that states it, in a pull request.

## Exercise

Open [`exercise/S6_behaviour.ttl`](exercise/S6_behaviour.ttl), which adds to the case study, and complete the four
TODOs:

1. A door can jam. The file adds the event `hub:doorJammed`, which can occur while the door is open. Add the
   transitions that take the compartment out of service.
2. A courier company can cancel a booking before the parcel is in the locker, with version 2 of the Carrier API from
   module S5. Add the event `hub:bookingCancelled`, and the event `hub:cancellationNotice` that tells the recipient.
3. Add the final state `hub:parcelCancelled` to the parcel lifecycle, and the transitions on the new event.
4. Run the check. It reports that the architecture cannot carry the new event. Fix the architecture in your file.

`python tools/check.py S6` applies the case study's rules up to this module, as [`checks/include.txt`](checks/include.txt)
says, and the module's own checks. The starting file has 14 problems. When you add the event, the check finds new
problems. It finds a state that does not handle the event, a state that nothing reaches, or an event that the
architecture cannot carry.
Fix them until the check passes. The solution is in [`solution/S6_behaviour.ttl`](solution/S6_behaviour.ttl).

The SysML v2 course also adds a reminder to the parcel lifecycle, after 48 hours. In this course, that change needs an
edit to the case study, because the 72 hours must split into 48 hours before the reminder and 24 hours after it. Extension:
add the reminder in a copy of `PH05_Behaviour.ttl`. Add an event `hub:reminderDue` for the notification service, a state
`hub:parcelReminded`, a 48-hour transition to the new state from "In the locker", and a 24-hour transition from there to
"Expired". Both timeouts are set by the access code service, so they must add up to 72. Validate the graph with the
behaviour shapes. They also find that the booking service sends no events to the notification service.

## Further reading

- [SPARQL 1.1 property paths](https://www.w3.org/TR/sparql11-query/#propertypaths), which the reachability rules use
- [SCXML](https://www.w3.org/TR/scxml/), the W3C notation for state machines. Qt, the framework of the touchscreen UI,
  can compile SCXML into C++.
- Module S6 of the [SysML v2 course](https://github.com/TokyoDanInJapan/sysml-software), with the same behaviour as
  SysML v2 action and state definitions
