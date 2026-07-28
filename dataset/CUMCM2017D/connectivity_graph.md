# Connected Graph Description

The original image in `sheet3` is an undirected weighted graph representing the direct connectivity between 26 inspection points.

- The nodes in the graph are inspection point numbers `1` to `26`.
- Each edge in the graph indicates that two points are directly accessible.
- The number next to an edge represents the walking time between the two points, in minutes.
- All valid information in the graph has been transcribed into `connectivity_edges.csv`, where each row corresponds to an undirected edge.

Therefore, when solving the problem, you can directly use the edge list in `connectivity_edges.csv` without relying on the original image.
