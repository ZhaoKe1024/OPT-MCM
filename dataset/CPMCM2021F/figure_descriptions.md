<output>
# Image Transcription Notes

This file transcribes the five schematic diagrams originally dependent on images in `problem.md` into textual descriptions. They are all used to explain conceptual relationships and do not contain independent data that need to be extracted as numerical tables.

## Figure 1: Schematic Diagram of Crew Scheduling Problem

- Two pilots each perform tasks along their respective routes.
- Pilot A's route: `AAA -> BBB -> CCC -> DDD -> EEE`.
- Pilot B's route: `FFF -> GGG -> BBB -> CCC -> HHH`.
- Both operate the flight segment `BBB -> CCC`, forming coordination on that segment.

The purpose of this diagram is to illustrate that crew scheduling is not just assigning personnel to a single flight, but arranging interconnected tasks across the complete routes of multiple crew members.

## Figure 2: Example Diagram of Flight Segments and Crew Assignment Flow

- Flight `FA121` flies from `AAA` to `BBB`, with a minimum configuration of `C1F2`.
- For flight `FA122` from `AAA` to `BBB`, part of the crew performs the flight duties, while another part moves to `BBB` as passengers.
- At airport `BBB`, arriving crews can be split, merged, and transferred to subsequent flights.
- Subsequent flights include:
  - `FA231`: `BBB -> CCC`, minimum configuration `C1F1`
  - `FA232`: `BBB -> CCC`, minimum configuration `C2F4`
- The dashed lines in the diagram represent the transfer or passenger movement of crew between adjacent flight segments, not new flights.

The purpose of this diagram is to illustrate:
- Segment coverage has flow continuity;
- Crew from an arriving segment can be split to serve different subsequent segments;
- Passenger assignment allows crew to reposition for later duties.

## Figure 3: Example of a Duty

A duty consists of a sequence of flight segments that all depart on the same day, along with the connection times between them. The example structure is as follows:
- Flight 1: `AAA -> BBB`
- Connection: Stopover at `BBB` and complete the handover
- Flight 2: `BBB -> CCC`
- Connection: Stopover at `CCC` and complete the handover
- Flight 3: `CCC -> DDD`

This diagram emphasizes:
- A duty is a continuous work period, not a single flight;
- Connection time is included in the duty time;
- All flight segments within a duty must depart on the same day.

## Figure 4: Example of a Task Cycle (Trip)

A task cycle consists of multiple duties and intervening rest periods, starting from the base and eventually returning to the base. The example structure is as follows:
- Day 1: Depart from base `AAA`, perform duty 1, arrive at `CCC`
- Rest
- Days 2–3: Depart from `CCC`, perform duty 2, arrive at `FFF`
- Rest
- Day 4: Depart from `FFF`, perform duty 3, return to base `AAA`

This diagram emphasizes:
- Between adjacent duties, a rest period that meets constraints must be inserted;
- Both the start and end positions of a task cycle must be the crew member's own base;
- A task cycle can span multiple days.

## Figure 5: Example of a Crew Member's Schedule

Within the scheduling period, a crew member's plan consists of task cycles and leave. The example structure is as follows:
- Days 1–3: Task cycle 1
- Days 4–5: Leave
- Days 6–12: Task cycle 2
- Day 13: Gap
- Days 14–15: Leave
- Days 16–20: Task cycle 3

The purpose of this diagram is to illustrate:
- The schedule is organized over the entire scheduling period;
- Leave or gaps can be inserted between task cycles;
- The optimization target includes not only individual duties but also the overall distribution of task cycles within the period.
</output>