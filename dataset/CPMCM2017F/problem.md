<output>
# Construction of Underground Logistics System Network

## Data Description

For subsequent modeling in this task, only the file "Current_OD_Data_and_Other_Data.xls" will be retained and directly used.

This file contains two core worksheets:

- "Current Full-Day OD"
  - Provides the freight OD flow matrix between regions and between regions and the 4 logistics parks.
  - Unit: tons.
  - Data in the table represent the shipment volume from the horizontal-axis region to the vertical-axis region.
- "Regional Centers and Areas"
  - Provides region numbers.
  - Provides region areas.
  - Provides coordinates of regional center points, in meters.
  - Provides regional traffic congestion indices.

Apart from the above structured data, no image-related descriptions are retained.

## Background and Modeling Object

Urban traffic congestion is closely related to the growth of freight vehicles. The Underground Logistics System (ULS) refers to a system that transports goods within and between cities through underground pipelines or tunnels similar to subways. Its main functions include:

- Reducing the occupation of road space by surface freight vehicles, alleviating traffic congestion;
- Using clean energy to reduce pollution and energy consumption;
- Improving the stability and reliability of freight transport.

This task requires building models for node selection, channel design, network improvement, and construction sequencing for a city-level underground logistics network based on data from the Xianlin area of Nanjing.

## Basic Characteristics of the Underground Logistics System

1. High construction and operation costs; network forms can be ring, tree, mesh, etc., varying with regional characteristics.
2. Underground logistics cannot fully replace surface logistics; "multimodal transport" is an important organizational method.
3. Priority should be given to constructing lines in areas with single cargo types, large and stable flows, and poor surface traffic conditions.
4. The underground logistics system can adapt to different cargo transport needs; channel dimensions can be designed as required; operating speeds can reach 20 to 60 km/h, with a minimum interval of 2 minutes between two trains in the same direction on the same line.
5. The underground logistics network consists of primary nodes, secondary nodes, and underground channels between nodes. Nodes at all levels connect to the surface and enable multimodal transport:
   - Primary nodes connect to logistics parks, using 10-ton large vehicles for underground transport, capable of cross-region cargo transfer;
   - The total volume of cargo received and dispatched from the surface at a primary node is capped at 4,000 tons; primary nodes are interconnected;
   - The total volume of cargo received and dispatched from the surface at a secondary node is capped at 3,000 tons; secondary nodes connect to primary nodes outside their own region only through the primary node within their region.

## Vehicle Parameters

- A train typically consists of 4 to 8 vehicles.
- Two types of vehicles have design load capacities of 10 tons and 5 tons, respectively.
- Operating speed: 13.5 m/s, approximately 49 km/h.
- Acceleration and deceleration: 1 m/s².
- Voltage: three-phase 380 V, frequency 50 Hz, single linear motor induction plate current: 460 A.
- Turning radius: 70 to 80 meters.
- Each node can dispatch one train every 12 minutes, including loading/unloading, startup, and waiting time; maximum of 5 trains per hour; operates 18 hours per day, with remaining time for maintenance.
- Bidirectional double-track (double tunnel) form should be adopted where possible; lines with particularly high freight volumes may be designed with bidirectional four-track (double tunnel).

## Provided Data

The modeling input given in the problem is based on "Current_OD_Data_and_Other_Data.xls", which mainly includes:

- Freight OD flows between regions and logistics parks;
- Coordinates of regional center points;
- Regional areas;
- Regional traffic congestion coefficients.

Other relevant data may be obtained independently, but only data that genuinely aids in establishing the underground logistics network for this region should be retained.

## Task 1: Selection of Underground Logistics Nodes

Objective: Under the dual goals of "alleviating traffic congestion to at least a basic smooth level" and "reducing logistics costs", establish a node selection model to determine the set of nodes for the underground logistics network.

Results should at least include:

- Number and locations of primary and secondary nodes;
- Service area of each node;
- Actual freight volume of each node;
- Transfer rate of each primary node.

Constraints and Explanations:

1. The traffic congestion index ranges from 0 to 10, with every 2 points representing one level:
   - `0-2`: Smooth
   - `2-4`: Basically smooth
   - `4-6`: Mild congestion
   - `6-8`: Moderate congestion
   - `8-10`: Severe congestion
2. It can be approximately assumed that the regional traffic congestion index is proportional to the total freight volume (sum of inflow and outflow) in that region; after proportional conversion, the maximum index can exceed 10. For simplicity, the congestion index is calculated based solely on freight volume.
3. The transfer rate φ of a primary node is defined as the percentage of goods transported from a logistics park via the nearest primary node to all other primary nodes, relative to the total outbound volume of that logistics park. When transport requirements are met, a lower transfer rate is better.
4. If a node covers the center point of a region, it is considered to cover that region.
5. The service radius of all nodes can be freely chosen within a range of 3 km; distances between nodes are unrestricted.
6. The final transport of goods from secondary nodes to the surface after delivery uses manual or small vehicles and can be considered not to affect traffic.
7. Goods entering and leaving the four logistics parks should be incorporated into underground transport as much as possible; goods within a region may be decided whether to enter the underground system based on congestion conditions.

## Task 2: Design of Underground Channel Network

Based on the node set, select underground routes to establish the ULS network for the region. If the overall network can be optimized with little change in the transfer rate, the positions of primary and secondary nodes may be adjusted appropriately.

Except for the underground channels from logistics parks to primary nodes, all other underground channels use 5-ton underground transport vehicles.

Results should at least include:

- Network composition, i.e., locations of nodes and channels;
- Actual freight volume at each node;
- Locations and actual traffic volumes of channels at each level.

Constraints and Explanations:

1. All goods stored at underground nodes and in channels must be cleared daily.
2. For any pair of adjacent nodes, the underground logistics channel dimensions are the same in both directions, with the direction having the larger one-way flow used as the design basis.
3. The objective is to minimize total daily cost. The total daily cost consists of:
   - Freight transport cost;
   - Depreciation cost of underground tunnels and nodes.
4. The average transport cost is calculated as `1 yuan / ton·km`, which already includes vehicle and equipment depreciation and is independent of tunnel dimensions.
5. Construction costs:
   - Bidirectional four-track (double tunnel, 10-ton) tunnel: `500 million yuan / km`
   - Bidirectional double-track (double tunnel, 10-ton) tunnel: `400 million yuan / km`
   - Bidirectional four-track (double tunnel, 5-ton) tunnel: `350 million yuan / km`
   - Bidirectional double-track (double tunnel, 5-ton) tunnel: `300 million yuan / km`
   - Primary node: `150 million yuan / unit`
   - Secondary node: `100 million yuan / unit`
6. The design life of both channels and nodes is 100 years, with an annual comprehensive depreciation rate of 1%.
7. Construction costs for logistics parks themselves and underground nodes within the parks are not considered, but the length of channels starting from the parks must be included in the total cost.

## Task 3: Network Improvement

The first two tasks produce a stepwise designed network, which is not globally optimal. Based on simulation or analysis, determine whether the network needs modification, and consider:

- Increasing or decreasing the number of nodes;
- Adjusting node positions or levels;
- Adding, removing, or changing channel routes;

To reduce the total freight transport mileage, save transport time, and lower transport costs.

Additionally, discuss from a risk resistance perspective: if a certain channel is interrupted, or if the freight volume in one direction surges, how should the ULS network obtained in Task 2 be adjusted.

## Task 4: Construction Sequencing and Dynamic Optimization

The underground logistics system has high cost, high risk, and is difficult to modify, so top-level design is necessary. Assume:

- Demand grows at 5% per year over the next 30 years;
- The underground logistics network system will be completed in 8 years;
- The length of roads constructed each year is roughly equal;

Provide the construction sequence and evolution process for each route in the network, and compare with the network from Task 3.

Questions to be answered include:

1. In what order should each route be built, and how should the network evolve year by year.
2. Compared with the network set in Task 3, what are the differences, advantages, and disadvantages.
3. As demand grows, is the network designed in Task 3 still feasible?
4. When do train frequencies and the number of carriages per train reach full capacity, and how to expand capacity, e.g., by increasing network capacity, adding nodes, etc.

## Appendices

- "Current_OD_Data_and_Other_Data.xls"
  - "Current Full-Day OD": Freight OD flow matrix, in tons; data represent shipments from horizontal-axis region to vertical-axis region.
  - "Regional Centers and Areas": Regional areas, center point coordinates (in meters), and traffic congestion coefficients.
</output>