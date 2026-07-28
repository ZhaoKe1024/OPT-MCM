# Problem D: Scheduling of Inspection Routes

A chemical plant has 26 points that need to be inspected to ensure normal production. The inspection period, inspection time, connectivity between points, and walking time between them are given in the attachment.

Each point requires one worker per inspection. The starting point for inspectors is the inspection dispatch center (XJ0022). Workers can start work at fixed times or at staggered times. They begin their inspection tasks after receiving assignments at the dispatch center. A model needs to be established to arrange the number of inspectors and inspection routes, so that all points can be inspected as required, and the human resources consumed are as minimal as possible. At the same time, the workload of each worker over a period (e.g., one week or one month) should be as balanced as possible.

**Problem 1**: If fixed working hours are adopted, without considering rest time for inspectors, using a three-shift system per day with each shift working about 8 hours, how many workers are needed per shift? How should the inspection routes be arranged? Provide the inspection routes and the inspection schedule for the workers.

**Problem 2**: If inspectors need to rest every 2 hours or so for about 5 to 10 minutes, and need to have meals around 12:00 noon and 6:00 pm, each meal taking 30 minutes, still using a three-shift system per day, how many workers are needed per shift? How should the inspection routes be arranged? Provide the inspection routes and the inspection schedule for the workers.

**Problem 3**: If staggered working hours are adopted, re-discuss Problems 1 and 2. Analyze whether staggered working hours save more manpower.

The connectivity graph information in `sheet3` of the attachment has been rewritten and no longer relies on the original image.

- The connecting edges and corresponding walking times are given in `connectivity_edges.csv`.
- The structure of the graph is explained in `connectivity_graph.md`.

In `connectivity_edges.csv`, the original graph is represented as an edge list of an undirected weighted graph. Each row gives a directly traversable edge and its walking time (in minutes).
