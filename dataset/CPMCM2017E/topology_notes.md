<output>
# Topology Transcription Notes

The location coordinates in this directory still follow the original attachment `Attachment 1 - Related Element Names and Location Coordinate Data.xls`, and no new coordinate files have been reorganized.

The information that needs to be additionally retained in Figure 1 but was not directly provided in Attachment 1 is the road network topology and road types. This part has been transcribed as:

- `road_network_topology.py`

Where:

- Each element in `all_edges` has the format `(Node_A, Node_B, Is_Red)`.
- `Is_Red=True` indicates a two-lane arterial road.
- `Is_Red=False` indicates a normal single-lane road section, or a connecting edge between a staging area/transfer point/launch point and a road network node.

## Usage Conventions

- Location coordinates: read the `xls` from Attachment 1.
- Connectivity relationships and road types: read `road_network_topology.py`.

## Notes

- The current topology is entirely based on the user-provided audited data.
- No additional normalization or correction is performed on the connection nodes of launch points.
- The original images in `figures/` are no longer relied upon to reconstruct the road network.
</output>