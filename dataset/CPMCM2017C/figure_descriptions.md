<output>
# Image Descriptions

This document converts the two schematic diagrams originally relying on images in `problem.md` into textual descriptions. Both diagrams are used to explain conceptual relationships and do not contain data that need to be extracted separately into numerical tables.

## Figure 1: Aircraft Swap

- Before adjustment: Aircraft A was originally scheduled to operate `Flight 1 -> Flight 3`, and Aircraft B was originally scheduled to operate `Flight 2 -> Flight 4`.
- Due to a delay, after completing Flight 1, Aircraft A can no longer operate Flight 3 in time.
- After adjustment: Flight 3 is reassigned to Aircraft B, and Flight 4 is reassigned to Aircraft A.
- This diagram illustrates the basic concept of "aircraft swap": under the premise of satisfying subsequent operational constraints, the plan is recovered by exchanging the subsequent flights operated by different aircraft.

## Figure 2: Time-Space Network (Symbolic Reference to Mathematical Model)

- The vertical direction indicates the progression of time.
- Each vertical line represents a state node of an airport on the time axis, shown in the diagram as `Airport a_0`, `Airport a`, `Airport a_1`.
- Flight `f_1` departs from airport `a_0` at time `t_1` and arrives at airport `a` at time `t_1 + Fly_{f_1}`.
- Flight `f_2` departs from airport `a` at time `t_2` and arrives at airport `a_1` at time `t_2 + Fly_{f_2}`.
- If the same aircraft operates `f_1` and `f_2` consecutively, a ground turnaround time at airport `a` must be satisfied; therefore, `t_2` cannot be earlier than the previous arrival time plus the minimum interval.
- This diagram illustrates the time-space network representation in the mathematical model: airports correspond to nodes on the time axis, and flights correspond to directed arcs connecting different airports and times.
</output>