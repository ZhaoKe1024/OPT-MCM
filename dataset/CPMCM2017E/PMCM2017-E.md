<output>
Problem E of the 2017 China Graduate Mathematical Contest in Modeling

Planning Problems in Multi-Wave Missile Launching

With the continuous development of missile weapon systems, missiles will play an increasingly important role in future warfare, and missile operations will become one of the main combat styles on future battlefields.

To improve the survivability and mobility of missile units, conventional missiles are mostly mounted on vehicle-mounted launchers. These launchers usually remain concealed in standby areas during peacetime. After receiving a launch mission, each vehicle-mounted launcher, carrying a missile, moves from the standby area along roads to its designated launch point for launching. Each launcher can carry only one missile. When conducting multi-wave launches, the launchers that have completed the previous wave must immediately move to a reloading area (a special area for loading missiles onto launchers) to reload. After reloading, the launchers then move to the designated launch points for the next wave. Consecutive waves of launches ensure that each launch point is used no more than once.

A unit participating in combat operations has a total of 24 vehicle-mounted launchers, which are roughly divided into three categories A, B, and C based on the type of launcher. The numbers of type A, B, and C launchers are 6, 6, and 12, respectively. Before the mission, they are evenly deployed in two standby areas (D1, D2). Within the operational area, there are 6 reloading areas (Z01~Z06) and 60 launch points (F01~F60). Each launch point can accommodate only one launcher. Each reloading area can accommodate at most two launchers, but they cannot operate simultaneously. A single reloading operation takes 10 minutes. The types and quantities of missiles in each reloading area meet the requirements. The relevant road conditions are shown in Figure 1 (road nodes J01~J62), and the coordinate data of relevant elements are provided in Appendix 1. In Figure 1, the main roads (red lines in the figure) are two-lane roads and allow two-way traffic; other roads (blue lines in the figure) are single-lane roads, and vehicles can only pass each other at road nodes. The average speeds of type A, B, and C launchers on main roads are 70 km/h, 60 km/h, and 50 km/h, respectively; on other roads, the average speeds are 45 km/h, 35 km/h, and 30 km/h, respectively.

After receiving the launch mission, the unit needs to plan the launch point and movement route for each vehicle-mounted launcher for each wave, with the goal of minimizing the total exposure time (the sum of exposure times of all launchers). In this problem, "exposure time" refers to the time from the moment a launcher departs from its standby area to the moment of the second wave launch. The time a launcher spends in a reloading area is not counted as exposure time. The necessary technical preparation time at the launch point and the recovery time after launching are not considered.

Figure 1: Schematic diagram of the operational area road network. The schematic diagram is a map structure. Node and edge information is detailed in Appendix 3 "{problem_dir}/Data files/map.json".
The structure is:
{
  "nodes":[{"id":str, "type":str}], 
  "roads":[{"from":str, "to":str, "type":str}],
  "launch_site_links":[{"launch_site":str, "node":str}], 
  "reloading_zones":[str],
  "standby_zones":[str],
  "main_roads":[[str], [str]]
}
The "nodes" field is a list, with elements {"id": "", "type": ""}. Nodes with type "road" are J01~J62, type "launch" are F01~F60, type "reload" are Z01~Z06, and type "standby" are D01~D02.
The "roads" field is a list, with elements {"from":"", "to":"", "type":""}. The values of "from" and "to" can be any node. The "type" includes "main" (main road) and "normal" (other roads).
The "launch_site_links" is a list that gives the adjacency relationships between launch points and road nodes.
The "reloading_zones" is a list that gives the list of reloading area nodes.
The "standby_zones" is a list that gives the list of standby area nodes.
The "main_roads" is a list that gives two lists describing the sequence of main road nodes.

Your team, in combination with the actual situation, should establish mathematical models to study the following problems:

(1) The unit receives a mission to carry out two waves of salvo launches (a salvo means that missiles of the same wave are launched simultaneously), with 24 missiles launched in each wave. Provide a specific allocation of launch points and a movement route plan to minimize the overall exposure time for completing the two-wave launch mission. The plan must be given in the format specified after the description of Appendix 2 and saved in the file "E_team_number.xls", which should be uploaded to the designated email along with the paper as an important basis for evaluating the competition paper. Uniformly take the launch time of the first wave as the start time for the second wave movement.

(2) The reasonable placement of reloading areas is one of the "bottlenecks" of the problem. In addition to the six existing reloading areas, two additional temporary reloading areas can be set up near road nodes J25, J34, J36, J42, and J49 (coordinates are taken as the coordinates of the corresponding nodes). How should the temporary reloading areas be placed to minimize the overall exposure time for completing the two-wave launch mission?

(3) Three additional type C launchers are added for the second wave launch. These three launchers can choose to hide and wait near nodes J04, J06, J08, J13, J14, and J15 in advance (coordinates are taken as the coordinates of the corresponding nodes). That is, the time for these three launchers to move from the standby area to the hidden waiting points after loading is not counted as exposure time. Each hidden waiting point can accommodate at most two launchers. After the first wave of missiles is launched, these three launchers move to the launch points to participate in the second wave salvo, while the three replaced type C launchers, after completing the first wave salvo, return to the standby area at an appropriate time (the return time is not counted as exposure time). With the reloading areas still being the six pre-established ones, how should the hidden waiting points be chosen to minimize the overall exposure time for completing the two-wave launch mission?

(4) Attacks and damage to road nodes can delay or even prevent launchers from arriving at designated launch points on time. Considering the characteristics of the road network in Figure 1 and the confrontation game between offense and defense, establish a reasonable evaluation index to quantitatively analyze the three road nodes most likely to be attacked and damaged by the enemy in this road network.

(5) In formulating the movement plan, not only should the overall exposure time be as short as possible, but also enemy reconnaissance and strikes should be avoided. A strategy of appropriately dispersed movement should be adopted, and the longest exposure time of a single launcher should be shortened. Taking these factors into comprehensive consideration, re-discuss problem (1).

Appendix 1: Data on names and location coordinates of relevant elements: attachment1_name_and_location_coordinates.xls

Appendix 2: Result of Problem 1: attachment2_result_of_problem1.xls

Explanation of Appendix 2: (Please read carefully and complete strictly as required)

(1) This appendix requires participating graduate students to fill in the solution results of Problem 1 into Appendix 2 in a unified format, which will serve as an important basis for evaluation.

(2) The record format for each row in Appendix 2 is:

Launcher number — Standby area number — Departure time — Road node number — Arrival time — Departure time — Road node number — Arrival time — Departure time ... First wave launch point — Arrival time — Second wave start time — Road node number — Arrival time — Departure time ... Reloading area number — Arrival time — Departure time — Road node number — Arrival time — Departure time ... — Second wave launch point — Arrival time — Second wave salvo time.

The above record format requires: Each row records the movement of a certain launcher from the standby area through several road nodes to the designated launch point. After completing the first wave launch mission, it goes to the corresponding reloading area to reload, then passes through several road nodes to the second wave launch point. The table uses two numerical values to describe the situation of each launcher passing through each road node in its movement plan; in fact, the difference between the departure time and the arrival time at a certain node describes the possible waiting time for passing at that node.

(3) Since different launchers may pass through a different number of road nodes, the length of the table occupied by each row when recording the solution results of Problem 1 in the specified format may also differ. It is only necessary to completely record the launch point allocation and movement route plan for each launcher in the specified format. That is, the last column of each row is the second wave salvo time of that launcher, with no blank spaces in between.

(4) The first wave starts timing at time 0, and the launch time of the first wave is taken as the start time of the second wave. Uniformly convert to minutes, and keep one decimal place. For example, to describe that A01 departs from D1, passes through nodes J11 and J46 to reach launch point F43, after completing the first wave launch mission, departs from launch point F43 to the corresponding reloading area to reload, and then travels along roads to the second wave launch point according to the movement plan; A05 departs from D2 after a delay of 15 minutes to node J32, waits at node J32 for 5 minutes, then travels along roads to the corresponding launch point according to the movement plan, and after completing the launch, proceeds to the second wave mission. The result should be recorded as:

<table>
<tr><td>Launcher Number</td><td>Standby Area Number</td><td>Departure Time</td><td>Node Number</td><td>Arrival Time</td><td>Departure Time</td><td>Node Number</td><td>Arrival Time</td><td>Departure Time</td><td>Launch Point Number</td><td>Arrival Time</td><td>Second Wave Start Time</td><td>...</td></tr>
<tr><td>A01</td><td>D1</td><td>0</td><td>J11</td><td>45.1</td><td>45.1</td><td>J46</td><td>88.1</td><td>88.1</td><td>F43</td><td>105.2</td><td>...</td><td>...</td></tr>
<tr><td>A05</td><td>D2</td><td>15</td><td>J32</td><td>67.4</td><td>72.4</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td></tr>
</table>
</output>