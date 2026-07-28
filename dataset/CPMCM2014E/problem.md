<output>
## Vehicle Logistics Transportation Planning Problem

Complete vehicle logistics refers to the entire process of rapid delivery of complete vehicles according to customer orders. With the rapid development of China's automobile industry, the volume of complete vehicle logistics, especially for passenger cars, has grown rapidly. Figures 1, 2, and 3 were originally photo illustrations of three types of car carriers, and their modeling-related information has been rewritten in [carrier_layouts.md](carrier_layouts.md).

Passenger car manufacturers issue tasks to logistics companies to transport passenger cars to various parts of the country based on customer purchase orders nationwide. The logistics company then formulates a transportation plan and delivers these passenger cars according to the assigned tasks. To this end, the logistics company must first select a number of "car carriers" from those currently available, and then determine the loading plan and destination for each car carrier to ensure the completion of the transportation task. "Car carriers" are specialized transport vehicles that transport complete passenger cars by road. Depending on the model, there are single-deck and double-deck types. Since single-deck car carriers are rarely used in practice, this problem only considers double-deck car carriers. Double-deck car carriers are further divided into three subtypes: loading one row of passenger cars on both the upper and lower decks, hence denoted as Type 1-1 (Figure 1); loading one row on the lower deck and two rows on the upper deck, denoted as Type 1-2 (Figure 2); and loading two rows on both decks, denoted as Type 2-2 (Figure 3). The maximum number of passenger cars that each car carrier can carry ranges from 6 to 27.

On the premise of ensuring the completion of the transportation task, the logistics company aims to reduce transportation costs. However, due to various specifications of car carriers and passenger cars, many logistics companies currently rely on the experience of dispatchers when formulating transportation plans. When faced with complex transportation tasks, this approach is often inefficient and the transportation costs are not ideal.

## Please establish a mathematical model for the logistics company, and provide a general algorithm and program (to be reviewed during evaluation).

The specific loading requirements are as follows: The loading areas of the upper and lower decks of each car carrier can be equivalently considered as rectangles. All rows of passenger cars are placed longitudinally. The longitudinal and lateral safety distances between adjacent passenger cars must be at least 0.1 meters. The lower deck should be filled as much as possible, and the two rows on the upper deck should be symmetrical to ensure stable driving of the car carrier. Due to deck height limitations, passenger cars with a height exceeding 1.7 meters can only be loaded on the lower deck of Type 1-1 and Type 1-2 car carriers. The specifications of car carriers and passenger cars (see attachment for Question 5) are as follows:

Table 1: Passenger Car Specifications
| Passenger Car Model | Length (m) | Width (m) | Height (m) |
| --- | --- | --- | --- |
| I | 4.61 | 1.7 | 1.51 |
| II | 3.615 | 1.605 | 1.394 |
| III | 4.63 | 1.785 | 1.77 |

Table 2: Car Carrier Specifications
| Car Carrier Type | Upper/Lower Deck Length (m) | Upper Deck Width (m) | Lower Deck Width (m) |
| --- | --- | --- | --- |
| 1-1 | 19 | 2.7 | 2.7 |
| 1-2 | 24.3 | 3.5 | 2.7 |

The calculation of transportation costs for complete vehicle logistics is quite complicated. Here it is simplified as follows: The primary factor affecting cost is the number of car carriers used. Second, when the number of car carriers used is the same, Type 1-1 car carriers have lower usage costs, Type 2-2 have higher costs, and Type 1-2 is slightly lower than the average of the first two. However, the logistics company has a small number of Type 1-2 car carriers. For the convenience of subsequent task arrangements, the number of Type 1-2 car carriers used each time should not exceed 20% of the number of Type 1-1 car carriers used. Third, when the number and type of car carriers used are the same, lower mileage leads to lower costs. Note that since the logistics company is a national company and has complete vehicle logistics operations in various locations, the car carriers remain at the destination after arrival and do not need to return empty. Finally, the cost of unloading each time is almost negligible.

Please arrange the following five transportation tasks for the logistics company, and develop a detailed plan, including the required number of each type of car carrier, the loading plan for each car carrier, and the driving route. (For the first three questions, there is only one destination, and a general program can be provided; for the last two questions, a heuristic algorithm program is also required, and an optimization model is even better.)

1. The logistics company needs to transport 100 passenger cars of Model I and 68 passenger cars of Model II.
2. The logistics company needs to transport 72 passenger cars of Model II and 52 passenger cars of Model III.
3. The logistics company needs to transport 156 passenger cars of Model I, 102 passenger cars of Model II, and 39 passenger cars of Model III.
4. The logistics company needs to transport 166 passenger cars of Model I (with destinations A, B, C, D being 42, 50, 33, and 41 respectively) and 78 passenger cars of Model II (with destinations A and C being 31 and 47 respectively). The specific route is shown in Figure 4, with segment lengths: OD=160, DC=76, DA=200, DB=120, BE=104, AE=60.
5. Table 1 in the attachment gives the types (including serial numbers), dimensions, quantities, and destinations of the passenger cars to be transported by the logistics company. Table 2 in the attachment gives the types (including serial numbers), quantities, and loading area sizes of the available car carriers (the data in the table are the length and width of the lower loading area; for Type 1-1 and Type 2-2 car carriers, the upper and lower loading areas are the same; for Type 1-2 car carriers, the upper and lower loading areas have the same length, but the upper deck is 0.8 meters wider than the lower deck. In addition, due to the low deck height of Type 2-2 car carriers, neither the upper nor lower decks can load passenger cars with a height exceeding 1.7 meters.

Since there are too many loading and transportation plans for Question 5, graduate students are reminded that it is impractical to find the optimal solution. Instead, heuristic algorithms can be used, similar to the ideas of experienced dispatchers to arrange tasks, simplifying the objective function to be easy to solve and obtaining a relatively good solution to the original problem. For this purpose, the simplification must be problem-specific, with insight into the main contradictions or key points of the problem. Broaden your thinking and be bold in innovation. In general, feasible solutions are easy to obtain, and continuously improving feasible solutions is also a common method. Finally, design the expression of the transportation plan yourself.

Note: The electronic version of the executable program is named: e_team_number.exe. If it cannot be completed with one program, it can be divided into several programs, but the usage method and steps should be explained in detail. The input interface of the initial executable file should be an Excel file, as shown in Table 3; the output format of the final executable file should be an Excel file, with specific field contents shown in Table 4. Finally, count the number of each type of car carrier used (still in the order of the car carrier serial numbers, with unused types recorded as 0) and output it as a separate Excel file.

Figures 1 to 3 have been rewritten as [carrier_layouts.md](carrier_layouts.md). This file only retains the number of decks, number of rows, symmetry, and height restrictions of the three types of car carriers, and no longer relies on photos.

Table 3: Input Format
| Passenger Car Serial Number (i.e., Type) | Quantity of Passenger Cars to be Transported (fill in 0 if none) |
| --- | --- |
| 1 |  |
| 2 |  |
| 3 |  |
| 4 |  |
| ... |  |

Table 4: Output Format
| Car Carrier Type (Serial Number for Question 5) | Number of Vehicles of the Same Type and Same Loading Method | Number of Passenger Cars of Serial Number 1 Loaded on Upper Deck | Number of Passenger Cars of Serial Number 2 Loaded on Upper Deck | ...... | Number of Passenger Cars of Serial Number 1 Loaded on Lower Deck | Number of Passenger Cars of Serial Number 2 Loaded on Lower Deck | ...... | Intermediate Stop | Destination |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| * |  |  |  |  |  |  |  |  |  |
| * |  |  |  |  |  |  |  |  |  |
| * |  |  |  |  |  |  |  |  |  |
| * |  |  |  |  |  |  |  |  |  |
| * |  |  |  |  |  |  |  |  |  |

Note: (If none, fill in the corresponding position with 0)

Figure 4 has been rewritten as [route_topology.md](route_topology.md). This file provides the nodes and edges of the road network for Question 4, along with the road segment lengths already given in the problem statement, which can be directly used for modeling.
</output>