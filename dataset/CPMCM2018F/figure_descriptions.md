<output>
## Diagram Conversion Notes

This document converts the two schematic diagrams in the problem statement into directly readable text descriptions. The goal is to retain the information needed for modeling so that `problem.md` no longer relies on the original image files.

### Figure 1: Flight Parking Diagram

This diagram illustrates that a gate occupancy cycle corresponds to a pair of flights, i.e., a "turnaround":

- The aircraft first operates an arrival flight.
- After arrival, it undergoes landing and taxiing, then enters the gate for parking.
- During the gate parking period, passenger boarding/deboarding and ground services are completed. This phase corresponds to the flight-gate assignment object in the problem.
- Subsequently, the same aircraft leaves the gate as a departure flight.
- Before departure, it undergoes taxiing and climb, then enters the subsequent cruise.

Core implications useful for modeling:

- An assignment unit is not a single flight, but a turnaround pair of "arrival flight + departure flight".
- The arrival time and departure time together determine the gate occupancy time window.
- The object of gate assignment is the entire parking process, not just the arrival or departure individually.

### Figure 2: Satellite Hall S Relative to Terminal T

This diagram shows the relative layout and people mover connection between Terminal T and Satellite Hall S:

- The airport has two terminal halls: Terminal `T` and Satellite Hall `S`.
- `T` and `S` each have their own set of gates.
- Both `T` and `S` have people mover stations inside.
- There is a direct people mover line connecting the two stations, which can transport passengers between `T` and `S`.
- Satellite Hall `S` is an extension area of Terminal `T` and does not have immigration/customs functions; international transfer scenarios involving immigration procedures may require returning to `T` for processing.

Core implications useful for modeling:

- Gates are spatially assigned to either terminal hall `T` or `S`.
- Transfers between terminal halls incur additional people mover travel costs.
- `S` does not have full border control functions, so some international passenger flows are constrained by the terminal hall location.

### Omitted Information

The following visual details are not retained because they do not affect modeling:

- Number and positions of aircraft icons.
- Decorative trajectory shapes in the diagrams.
- Proportions, orientations, and drawing styles that do not affect constraint definitions.
</output>