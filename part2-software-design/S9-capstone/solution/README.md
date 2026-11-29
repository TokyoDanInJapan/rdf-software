# Capstone reference design: review

This is one design for temperature-controlled compartments, among many good ones. Read it after you hand in your own,
and compare the decisions, not the IRIs.

## Files

| File                                 | Steps | Holds                                                         |
| ------------------------------------ | ----- | ------------------------------------------------------------- |
| `S9_1_context_and_requirements.ttl`  | 1, 2  | The grocery chain, the use case, the alert interface, SN-06 and SR-09 to SR-12 |
| `S9_2_design.ttl`                    | 3 to 5 | The temperature monitor, the cold chain service, the alert chain and message, and the chilled parcel lifecycle |
| `S9_3_configurations.trig`           | 6     | Refrigeration as a variation point, and the chilled city network |
| `S9_4_verification.ttl`              | 7     | SWR-05, the claims, and TC-09, TC-11 and TC-12                         |

## Decisions

1. **The locker decides that a parcel is unsafe.** The temperature monitor applies the 15-minute rule, with a timeout of
   13.8 minutes that leaves room for the sampling interval, and blocks the
   code in the code cache. The rule then works offline, like the rest of collection, and the locker sends one event
   instead of a reading every 30 seconds. The alternative, a decision in the cloud, would make a lost connection hide
   a warm parcel.
2. **Blocking a code, not a new check.** The cache marks an unsafe parcel's code as blocked. The collection workflow needs no
   change, because its decision already refuses a code that the cache does not accept.
3. **One firmware image.** The temperature monitor runs on every locker, and stays idle without a cooling unit. The
   firmware then needs 252 MiB of its 256 MiB budget in every configuration. The alternative, a monitor only in the
   chilled configuration, saves 12 MiB, but adds a second image to build, test and update.
4. **Two requirements for the range.** SR-09 and SR-10 give one limit each, so each has one clear verdict.
5. **A test for the temperature.** The design has no number for the temperature that a cooling unit holds. The
   verification script therefore reports "no value" for SR-09 and SR-10, and TC-09 measures them in a climate chamber.
6. **Every configuration decides.** The city and campus networks select "no refrigeration". The file adds the
   selection to their named graphs, so the case study's files do not change.

## Open questions

- Only 4 MiB of the firmware budget remain. Is the large board of module S7 the default for new lockers?
- The locker that blocks a code does not tell the recipient. Should the recipient get an SMS too?
- The SBOM does not list the temperature monitor yet, so the check warns. The next build of the firmware adds it.
- What happens to a chilled parcel during a power cut? The design assumes that the locker keeps running.
