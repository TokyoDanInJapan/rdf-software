# Capstone reference design: review

This is one design for temperature-controlled compartments, among many good ones. Read it after you hand in your own,
and compare the decisions, not the IRIs.

## Files

| File                                 | Steps | Holds                                                         |
| ------------------------------------ | ----- | ------------------------------------------------------------- |
| `S9_1_context_and_requirements.ttl`  | 1, 2  | The grocery chain, the use case, the alert interface, SN-05 and SR-08 to SR-11 |
| `S9_2_design.ttl`                    | 3 to 5 | The temperature monitor, the cold chain service, the alert chain and message, and the chilled parcel lifecycle |
| `S9_3_configurations.trig`           | 6     | Refrigeration as a variation point, and the chilled city network |
| `S9_4_verification.ttl`              | 7     | SWR-05, the claims, and TC-08 to TC-10                         |

## Decisions

1. **The locker decides that a parcel is unsafe.** The temperature monitor applies the 15-minute rule and blocks the
   code in the code cache. The rule then works offline, like the rest of collection, and the locker sends one event
   instead of a reading every 30 seconds. The alternative, a decision in the cloud, would make a lost connection hide
   a warm parcel.
2. **Blocking a code, not a new check.** An unsafe parcel's code leaves the cache. The collection workflow needs no
   change, because its decision already refuses a code that the cache does not have.
3. **One firmware image.** The temperature monitor runs on every locker, and stays idle without a cooling unit. The
   firmware then needs 252 MiB of its 256 MiB budget in every configuration. The alternative, a monitor only in the
   chilled configuration, saves 12 MiB, but adds a second image to build, test and update.
4. **Two requirements for the range.** SR-08 and SR-09 give one limit each, so each has one clear verdict.
5. **A test for the temperature.** The design has no number for the temperature that a cooling unit holds. The
   verification script therefore reports "no value" for SR-08 and SR-09, and TC-08 measures them in a climate chamber.
6. **Every configuration decides.** The city and campus networks select "no refrigeration". The file adds the
   selection to their named graphs, so the case study's files do not change.

## Open questions

- The firmware is 4 MiB under its budget. The next feature will not fit on the standard board. Is the large board of
  module S7 the default for new lockers?
- The locker that blocks a code does not tell the recipient. Should the recipient get an SMS too?
- The SBOM does not list the temperature monitor yet, so the check warns. The next build of the firmware adds it.
- What happens to a chilled parcel during a power cut? The design assumes that the locker keeps running.
