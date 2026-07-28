**Optimization of Scheduling in the Automobile Manufacturing Paint-Shop-to-Assembly-Shop Buffer Resequencing Area (PBS)**

**I. Background Introduction**

An automobile manufacturing plant mainly consists of a welding workshop, a paint shop, and an assembly workshop. Each workshop has different production preferences. For example, the welding workshop, due to limitations of body fixtures, prefers to minimize the switching of vehicle models and configurations during production. The paint shop, due to paint spraying constraints (fixed cleaning of spray nozzles every 5 vehicles, and nozzle cleaning is also required when changing colors), prefers to switch colors in multiples of 5. The assembly workshop, due to constraints such as labor hours (which vary for different models and configurations) and hardware (number of parts, etc.), prefers to switch production in proportion according to vehicle models and configurations.

Because the constraints of each workshop differ, production scheduling cannot be carried out continuously according to the same sequence, especially since the sequence difference between the paint shop and the assembly workshop is relatively large. Therefore, a buffer area with resequencing functionality, namely PBS (Painted Body Store), needs to be established between the two workshops to adjust the outbound sequence from the paint shop into an inbound sequence that satisfies the constraints of the assembly workshop.

Currently, the number of vehicles scheduled for production per day ranges from 200 to 450. For vehicles scheduled for production each day, attributes such as model and color vary. Currently, there are 2 major vehicle models and about 10 colors. The production capacity of each workshop is not fixed and is mainly adjusted according to the daily production schedule. The process flows of the paint shop and the assembly workshop are as follows:

- The paint shop handles the painting process, which mainly involves applying paint to the surface of the white body to finally form a coating or paint film. The detailed process flow of the paint shop is shown in Figure 1: the white body undergoes pretreatment, electrophoresis, primer, base coat, and clear coat to finally obtain a fully finished body.
  *The information in Figure 1 has been converted to text description and no longer relies on the original image; see [Paint Shop Process Flow Description](./PaintShopProcessFlow.md).*

- The assembly workshop handles the assembly process, which mainly involves assembling the remaining parts to obtain the final finished vehicle. The detailed process flow of the assembly workshop is shown in Figure 2 and mainly consists of the trim line, chassis line, and final line. After testing and inspection, the finished vehicles are taken offline and stored.
  *The information in Figure 2 has been converted to text description and no longer relies on the original image; see [Assembly Workshop Process Flow Description](./AssemblyWorkshopProcessFlow.md).*

**II. Problem Description**

According to the outbound sequence from the paint shop, the inbound sequence for the assembly workshop is obtained through PBS scheduling adjustments. The detailed layout of PBS is shown in Figure 3.
*The information in Figure 3 has been converted to text description and no longer relies on the original image; see [PBS Layout Description](./PBSLayoutDescription.md).*

PBS consists of seven areas: the Paint-PBS exit, the inbound shuttle, 6 inbound lanes (each with 10 parking spaces, FIFO structure), 1 return lane (with 10 parking spaces), the outbound shuttle, and the PBS-Assembly entry point. All lane distances are equally spaced; each lane is 2 meters wide, with a 1-meter gap between adjacent lanes. The movement speed of the shuttles is constant.

- **Example Data:**

| Entry Order | Model | Powertrain | Drive |
|-------------|-------|------------|-------|
| 1           | A     | Hybrid     | 2WD   |
| 2           | B     | Hybrid     | 2WD   |
| 3           | A     | Fuel       | 2WD   |
| 4           | B     | Fuel       | 2WD   |
| 5           | A     | Fuel       | 4WD   |
| 6           | B     | Fuel       | 4WD   |

- **PBS Inbound Shuttle:**
  1. Transports bodies from the Paint-PBS exit to the appropriate inbound lane.
  2. Transports bodies from the return lane to the appropriate inbound lane.

- **PBS Outbound Shuttle:**
  1. Transports a selected body from an inbound lane to the PBS-Assembly entry point.
  2. Transports a body requiring resequencing from an inbound lane to the return lane.

- **PBS Constraints:**
  1. The outbound shuttle cannot transport a body from the return lane to the PBS-Assembly entry point.
  2. The movement direction of bodies in the inbound lanes and the return lane is as indicated in the diagram and must not be changed.
  3. The inbound shuttle and outbound shuttle can each hold at most one body at any given time.
  4. After completing any action, both the inbound and outbound shuttles must return to the initial middle position before performing the next action.
  5. The inbound shuttle and outbound shuttle cannot be interrupted while executing any action.
  6. When a body is at parking space 10 of the return lane and the inbound shuttle is idle, priority is given to handling the body at parking space 10 of the return lane.
  7. When there are bodies waiting at parking space 1 of several inbound lanes and the outbound shuttle is idle, priority is given to the body that arrived at parking space 1 first.
  8. If there is a body at parking space 1 of any inbound lane, the outbound shuttle cannot be set to idle status.
  9. Each inbound lane and the return lane can hold at most 10 bodies at any time, and each parking space can hold at most one body.
  10. Within the same lane, the movement of multiple bodies at different parking spaces can occur asynchronously.
  11. When the next parking space after the current parking space of a body becomes empty, the body must immediately start moving to the next parking space.
  12. While a body is moving between different parking spaces in an inbound lane or the return lane, it cannot be scheduled.

- **PBS Related Time Data:**
  1. Assume that the time for loading/unloading a body from a shuttle to parking space 10 of any inbound lane or parking space 1 of the return lane, and from parking space 1 of any inbound lane or parking space 10 of the return lane onto a shuttle, is negligible.
  2. Assume that the time for loading a body onto the inbound shuttle at the Paint-PBS exit, and for unloading a body from the outbound shuttle at the middle position of the 4-lane exit to the PBS-Assembly entry point, is negligible.
  3. Inbound process: When a body arrives at the Paint-PBS exit, it is at the middlemost position, directly opposite inbound lane 4. The inbound shuttle transports the body from this position to parking space 10 of different inbound lanes and returns to the initial position. For lanes 1-6, the consumption times are [18, 12, 6, 0, 12, 18] seconds respectively.
  4. Outbound process: The outbound shuttle starts from the initial middle position, transports the body at parking space 1 of each inbound lane to the PBS-Assembly entry point, which is at the middlemost position directly opposite inbound lane 4. For lanes 1-6, the consumption times are [18, 12, 6, 0, 12, 18] seconds respectively.
  5. Body-to-return-lane process: When necessary, the outbound shuttle starts from the initial middle position, transports the body at parking space 1 of each inbound lane to parking space 1 of the return lane, and returns to the initial position. For lanes 1-6, the consumption times are [24, 18, 12, 6, 12, 18] seconds respectively.
  6. Body-from-return-lane process: The inbound shuttle starts from the initial middle position, transports the body at parking space 10 of the return lane to parking space 10 of any inbound lane, and returns to the initial position. For lanes 1-6, the consumption times are [24, 18, 12, 6, 12, 18] seconds respectively.
  7. Body movement process: When a body moves from one parking space to the next within an inbound lane or the return lane, the consumption time is 9 seconds.

- **Available Scheduling Actions:**
  1. The inbound shuttle can deliver the first body in the current Paint-PBS exit queue or the body at parking space 10 of the return lane to parking space 10 of any inbound lane.
  2. The outbound shuttle can deliver the body at parking space 1 of any inbound lane to parking space 1 of the return lane or to the PBS-Assembly entry point.
  3. Both the inbound shuttle and the outbound shuttle can be set to idle for a period of time.

- **Input and Output:**
  1. Input: A list of the paint shop outbound sequence, which can be provided in multiple data files.
  2. Output: For each body, the area it is in at every second (Paint-PBS exit, inbound shuttle, any parking space in any inbound lane, any parking space in the return lane, outbound shuttle, PBS-Assembly entry point). A two-dimensional matrix can be constructed, storing area codes (for example, if 200 bodies complete all scheduling by the 1000th second, a 200×1000 matrix must be submitted). Each value in the matrix corresponds to an area code. There are a total of 74 area codes. The correspondence between areas and codes is provided in attachment 3. When a body is not in any of the above 74 areas, the corresponding matrix cell is blank. Specific output template files are given in attachment 4 (the template file is only an illustration; the illustrated scenario is 50 bodies completing all scheduling by the 100th second. Each row represents the area each body is in at each time point, and each column represents the area of each body at each time point. The area codes are not filled in detail; specific area codes are in attachment 3. The actual output matrix must be calculated based on actual data and algorithms. The relevant data are in Appendices 1-3. attachment 4 is only an illustration and does not imply that the problem involves only 50 bodies). Due to assumptions 1 and 2 in the PBS related time description, a body may be in several different areas at the same instant. In that case, fill the corresponding cell of that body at that time with the code of the last of these areas. For example, at time 0, if the first body (body 1) at the Paint-PBS exit is loaded onto the inbound shuttle and then unloaded to parking space 10 of inbound lane 4, then fill the cell for body 1 at time 0 with area code "410" (parking space 10 of inbound lane 4). Similarly, at time 75, if body 5 is unloaded from the outbound shuttle to the PBS-Assembly entry point, fill the cell for body 5 at time 75 with area code "3" (PBS-Assembly entry point).

- **Optimization Objectives:**
  1. It is preferred to have an interval of 2 non-hybrid vehicles between hybrid vehicles. Weight coefficient: 0.4.
  2. It is preferred that the outbound sequence has a 1:1 ratio of 4WD vehicles to 2WD vehicles. Weight coefficient: 0.3.
  3. It is preferred that the return lane usage count is as close to 0 as possible. Weight coefficient: 0.2.
  4. It is preferred that the total scheduling time is as short as possible. Weight coefficient: 0.1.

**Note:** These weight coefficients are used to weight the scores of multiple objectives. The sum of all weight coefficients equals 1.

- **Specific Quantification Logic for Optimization Objectives:**

Set an initial score for each optimization objective, update the score according to the logic below, then multiply by the corresponding coefficient to obtain the final weighted total score (theoretical maximum score is 100).

  1. Optimization objective 1 (weight 0.4, initial score 100): Check the outbound sequence, find all hybrid vehicles. Starting from the head of the outbound sequence in order, calculate the number of non-hybrid vehicles between each consecutive pair of hybrid vehicles. If the number is not equal to 2, deduct 1 point.
  2. Optimization objective 2 (weight 0.3, initial score 100): Segment the outbound sequence. For each segment, determine whether the ratio of 4WD to 2WD vehicles is 1:1. If it is not, deduct 1 point. The basis for segmenting the outbound sequence is: if the sequence starts with 4, segment the sequence at points where it changes from 2 to 4; if the sequence starts with 2, segment at points where it changes from 4 to 2. For example, if the outbound sequence is 442242444224 (4 represents 4WD, 2 represents 2WD), then the segmentation result is: 4422, 42, 44422, 4. The last two segments, 44422 and 4, do not satisfy the 1:1 ratio, so deduct 2 points.
  3. Optimization objective 3 (weight 0.2, initial score 100): Count the number of times the return lane is used. Each use deducts 1 point.
  4. Optimization objective 4 (weight 0.1, initial score 100): Suppose the outbound queue length is C. The moment the first body enters the Paint-PBS exit is recorded as zero. The time when the last body enters the PBS-Assembly entry point is denoted as T, the total completion time. The theoretical fastest completion time is 9C+72 (if all bodies go through lane 4 and the outbound sequence is identical to the inbound sequence). The time penalty value is set as 0.01 × (T – 9C – 72). The final score for this objective is 100 – the time penalty.

**Please model the following optimization problems:**

**Problem 1:** Strictly following the PBS constraints and related time data descriptions, based on the paint shop outbound sequence, considering the scheduling capabilities and limitations of the PBS area, establish a PBS optimization scheduling model so that the assembly workshop inbound sequence satisfies the assembly production requirements as much as possible. Provide the score results of applying your optimal scheduling scheme to the data in attachment 1 and attachment 2 respectively, and save the scheduling output results for both datasets in the format of attachment 4 as result11.xlsx and result12.xlsx.

**Problem 2:** If constraints 6 and 7 in the PBS constraints are removed, while the other constraints remain unchanged, based on the paint shop outbound sequence, considering the scheduling capabilities and limitations of the PBS area, establish a PBS optimization scheduling model so that the assembly workshop inbound sequence satisfies the assembly production requirements as much as possible. Provide the score results of applying your optimal scheduling scheme to the data in attachment 1 and attachment 2 respectively, and save the scheduling output results for both datasets in the format of attachment 4 as result21.xlsx and result22.xlsx.

- **Data Description:** There are two sets of data in this problem. The data in attachment 1 is normal data after desensitization of production data. The data in attachment 2 is adjusted data to test the adaptability of the model and algorithm.

**References:**

1. Zohali H, Reformulation, linearization, and a hybrid iterated local search algorithm for economic lot-sizing and sequencing in hybrid flow shop problems. Computers & Operations Research, 2019, 104:127-138.
2. Shen Z, Tang Q, Huang T. Dynamic Production Scheduling Modeling and Multi-objective Optimization for Automobile Mixed-Model Production. Communications in Computer and Information Science, 2018, 924: 25-33.
3. Jalilvand-Nejad A, Fattahi P. A mathematical model and genetic algorithm to cyclic flexible job shop scheduling problem. Journal of Intelligent Manufacturing, 2015, 26(6):1085-1098.
4. Boysen N, Zenker M. A decomposition approach for the car resequencing problem with selectivity banks. Computers & Operations Research, 2013, 40(1):98-108.
5. Yavuz, Mesut. Iterated beam search for the combined car sequencing and level scheduling problem. International Journal of Production Research, 2013, 51(12):3698-3718.
6. Chen Zhengmao. Multi-shop related sequencing research based on sorting buffers [D]. Huazhong University of Science and Technology, 2008.