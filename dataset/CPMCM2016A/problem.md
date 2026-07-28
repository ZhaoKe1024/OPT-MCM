<output>
## Multi-UAV Cooperative Mission Planning

Unmanned Aerial Vehicles (UAVs) are new combat platforms capable of autonomous flight and independent mission execution. They can perform not only non-attack tasks such as military reconnaissance, surveillance, search, and target designation, but also offensive operations like ground attack and target bombing. With the rapid development of UAV technology, an increasing number of UAVs will be deployed on future battlefields.

A certain UAV combat unit is currently equipped with seven UAV bases, P01 to P07. Each base is assigned a certain number of FY-series UAVs (specific coordinates, types, and quantities of UAVs at each base are provided in Appendix 1; a textual description of their positional relationships is given in [attachment2_position_summary.md](attachment2_position_summary.md)). Among them, the FY-1 UAV is primarily used for target reconnaissance and target designation, the FY-2 UAV is mainly used for communication relay, and the FY-3 UAV is used for ground attack. The cruising speed of the FY-1 UAV is 200 km/h, with a maximum cruising time of 10 hours and a cruising altitude of 1500 m. The cruising speed of the FY-2 and FY-3 UAVs is 300 km/h, with a maximum cruising time of 8 hours and a cruising altitude of 5000 m. Due to fuel limitations, UAVs should minimize maneuvers such as turning, climbing, and diving during flight; generally, fuel consumption during maneuvers is 2 to 4 times that of cruising. The minimum turning radius is 70 m.

The FY-1 UAV can carry three types of payloads: S-1, S-2, and S-3. Payload S-1 is an imaging sensor that uses wide-area search mode to image targets, with an imaging bandwidth of 2 km (its working principles and geometric constraints have been rewritten in [attachment3_sensor_constraints.md](attachment3_sensor_constraints.md)). Payload S-2 is an optical sensor; to achieve a certain target identification accuracy, the distance to the ground target when taking photos must not exceed 7.5 km, and the photo-taking task can be completed instantaneously. Payload S-3 is a target designator; when providing target designation for guided bombs, the distance to the target being attacked must not exceed 15 km. Due to various technical limitations, this series of UAVs can only carry one of the three payloads S-1, S-2, or S-3 at a time. To ensure reconnaissance effectiveness, each target must be reconnoitered at least once by both the S-1 and S-2 payloads, and the time interval between reconnaissance of the same target by the two different payloads must not exceed 4 hours.

To maintain communication between reconnaissance UAVs and the ground control center, dedicated FY-2 UAVs must be arranged for communication relay missions. The communication distance between the relay UAV and the reconnaissance UAV is limited to 50 km. Under normal operating conditions, the communication relay UAV can maintain communication with the ground control center at all times.

The FY-3 UAV can carry six bombs of type D-1 or D-2. The D-1 bomb is a type of "smart" bomb that is released in a throw mode for ground attack. After release, the bomb follows a parabolic trajectory with the speed of the aircraft at the moment of release. When the bomb approaches the target, it can actively seek and attack the intended target. Therefore, if the bomb impact point falls within 100 m of the target center, it is considered an effective hit. The D-2 bomb attacks ground targets in laser-guided mode, with a flight speed of 200 m/s, and its flight direction always points toward the target. D-2 bombs attacking the same target require an FY-1 UAV carrying payload S-3 to provide全程 guidance throughout the entire flight until the target is hit. Due to certain technical limitations, the UAV carrying D-2 bombs must release them at a distance of 10 km to 30 km from the target, and the ground projections of the launch points to the target points must not intersect (to ensure that the trajectories do not cross). To achieve a certain level of damage, each target (including radar stations and long-range search radars) requires 10 successful D-1 bomb drops, while dropping 2 D-2 bombs on the same target can achieve the same damage effect.

Multiple UAVs of this type can fly in formation when performing missions simultaneously, but the distance between two aircraft in flight must be at least 200 m. Due to logistical support limitations at the bases, the time interval between takeoffs and between landings of two UAVs from the same base must be at least 3 minutes. After completing a mission, UAVs must return to their original base.

According to mission requirements, there are 10 target groups, A01 to A10, that need to be reconnoitered and attacked. Each target group contains a varying number of ground targets, and each target group is equipped with a radar station (a description of the positional relationships between targets and radars is given in [attachment2_position_summary.md](attachment2_position_summary.md), and specific coordinate parameters are provided in Appendix 4). The effective detection range of the radars assigned to each target group against FY-series UAVs is 70 km.

Your team is required to build models based on the actual situation and study the following problems:

(1) Once a reconnaissance UAV enters the radar detection range of a target group of the defense, all radars of the 10 target groups will activate for air surveillance and target search, and will take corresponding countermeasures, including launching missiles to destroy the UAVs. Therefore, the longer a reconnaissance UAV stays within the defense's radar detection range, the greater the likelihood of being destroyed. Now, it is necessary to formulate the best route and UAV scheduling strategy (including the takeoff base for each UAV, the payload carried, takeoff time, flight path, and targets to be reconnoitered) for the FY-1 UAVs to complete the reconnaissance mission of 10 target groups (a total of 68 targets), so as to minimize the total time that reconnaissance UAVs stay within the defense's effective radar detection range.

(2) When FY-1 UAVs reconnoiter targets, the reconnaissance information must be transmitted in real time to the ground control center via FY-2 UAVs. Given the 50 km communication distance limitation, multiple FY-2 UAVs need to be deployed to ensure that airborne reconnaissance UAVs can always communicate with the FY-2 UAVs. An FY-2 UAV can simultaneously communicate with and relay information for multiple reconnaissance UAVs within its effective communication range. To accomplish the reconnaissance mission in problem (1), what is the minimum number of FY-2 communication relay UAV sorties required?

(3) All FY-1 UAVs have now completed their reconnaissance missions and returned to base. They can all carry payload S-3 for providing target designation for guided bombs. Now, it is required to complete the fire strike mission against all 68 ground targets in the 10 target groups within 7 hours (from the time the first attack UAV enters the defense's radar detection range to the time the last target is bombed). How should the mission be planned to minimize the total time that attack UAVs stay within the defense's effective radar detection range? Please provide specific UAV mission planning results (including the flight path of each UAV, the specific list of bombs carried by FY-3 UAVs, and the list of targets to be attacked).

(4) Information from relevant channels indicates that three long-range search radars may be deployed near A02, A05, and A09. The effective range of these radars against FY-series UAVs is 200 km. These three radars operate in a sequential activation mode: the second radar is activated only after the first activated radar is attacked, and the third radar is activated only after the second radar is attacked. Once a long-range search radar is activated, the attacking UAV group can immediately detect the signal and lock onto the target, and then the nearest UAV will be assigned to destroy it. Please reconsider problem (3) based on the scenario where the defense has deployed long-range search radars.

(5) Analyze the complexity of the algorithms used to solve the models; and discuss how to effectively improve the efficiency of the algorithms to enhance the timeliness of mission planning. Based on the mathematical models constructed by your team and the results of the model solution, discuss which technical parameters, if improved, would significantly enhance the combat capabilities of the UAVs.

---

### Appendix 1: Information on UAV Bases

| Base Name | (X,Y) Coordinates (unit: km) | FY-1 Allocation (units) | FY-2 Allocation (units) | FY-3 Allocation (units) |
| --- | --- | --- | --- | --- |
| Base P01 | (368,319) | 2 | 1 | 13 |
| Base P02 | (264,44) | 0 | 1 | 15 |
| Base P03 | (392,220) | 2 | 1 | 13 |
| Base P04 | (360,110) | 0 | 1 | 15 |
| Base P05 | (392,275) | 2 | 1 | 13 |
| Base P06 | (296,242) | 0 | 1 | 15 |
| Base P07 | (256,121) | 2 | 1 | 13 |

### Appendix 2: Schematic Diagram of Target Groups and UAV Base Locations

The image information in Appendix 2 has been rewritten into textual description and no longer relies on the original image. See [attachment2_position_summary.md](attachment2_position_summary.md).  
This figure does not provide new numerical inputs; modeling should directly use the coordinate data from Appendix 1 and Appendix 4.

### Appendix 3: Working Principle and Performance Parameters of the Imaging Sensor

In practice, UAV payload imaging sensors use different scanning methods based on the characteristics of the target when conducting reconnaissance. To simplify the problem, the imaging sensor in this competition uniformly adopts the wide-area search mode for target imaging, meaning that the target falls within the imaging bandwidth of the sensor. The geometric relationship, constraint definitions, and textual schematic in the 2D plane are provided in [attachment3_sensor_constraints.md](attachment3_sensor_constraints.md). Generally, the imaging sensor is constrained to image on one side of the UAV. This competition restricts that after the UAV is loaded with the S-1 payload, device debugging is completed before takeoff, meaning it is fixed to image on one side of the UAV and is not adjusted during flight.

Typically, imaging a target with the sensor requires a certain amount of time to collect the necessary information, so the lateral distance OA must be greater than a certain threshold, and there is also a maximum operating distance limit, meaning that OB in the schematic definition must be less than a certain threshold. To simplify the problem, this competition uniformly specifies that $OA > 2\ \text{km}$ and $OB < 8\ \text{km}$, while retaining the imaging bandwidth constraint $AB = 2\ \text{km}$. When the imaging sensor uses wide-area search mode for target imaging, the carrier aircraft is generally required to fly in a straight line at constant speed to ensure imaging quality.

### Appendix 4: Target Information

| Point Name | (X,Y) Coordinates (unit: km) | Remarks | Point Name | (X,Y) Coordinates (unit: km) | Remarks |
| --- | --- | --- | --- | --- | --- |
| Target Group A01 |  |  | Target Group A05 |  |  |
| Target A0101 | (264,715) | Radar Station | Target A0501 | (120,400) | Radar Station |
| Target A0102 | (258,719) |  | Target A0502 | (119,388) |  |
| Target A0103 | (274,728) |  | Target A0503 | (112,394) |  |
| Target A0104 | (264,728) |  | Target A0504 | (125,410) |  |
| Target A0105 | (254,728) |  | Target A0505 | (114,405) |  |
| Target A0106 | (257,733) |  | Target A0506 | (116,410) |  |
| Target A0107 | (260,731) |  | Target A0507 | (113,416) |  |
| Target A0108 | (262,733) |  |  |  |  |
| Target A0109 | (268,733) |  | Target Group A06 |  |  |
| Target A0110 | (270,739) |  | Target A0601 | (96,304) | Radar Station |
|  |  |  | Target A0602 | (88,305) |  |
| Target Group A02 |  |  | Target A0603 | (100,312) |  |
| Target A0201 | (225,605) | Radar Station | Target A0604 | (93,311) |  |
| Target A0202 | (223,598) |  | Target A0605 | (86,310) |  |
| Target A0203 | (210,605) |  | Target A0606 | (94,315) |  |
| Target A0204 | (220,610) |  |  |  |  |
| Target A0205 | (223,615) |  | Target Group A07 |  |  |
| Target A0206 | (209,615) |  | Target A0701 | (10,451) | Radar Station |
| Target A0207 | (230,620) |  | Target A0702 | (11,449) |  |
| Target A0208 | (220,622) |  | Target A0703 | (13,450) |  |
| Target A0209 | (205,618) |  | Target A0704 | (16,450) |  |
|  |  |  | Target A0705 | (12,453) |  |
| Target Group A03 |  |  | Target A0706 | (15,455) |  |
| Target A0301 | (168,538) | Radar Station |  |  |  |
| Target A0302 | (168,542) |  | Target Group A08 |  |  |
| Target A0303 | (164,544) |  | Target A0801 | (162,660) | Radar Station |
| Target A0304 | (168,545) |  | Target A0802 | (161,659) |  |
| Target A0305 | (174,544) |  | Target A0803 | (159,659) |  |
|  |  |  | Target A0804 | (160,657) |  |
| Target Group A04 |  |  | Target A0805 | (164,658) |  |
| Target A0401 | (210,455) | Radar Station |  |  |  |
| Target A0402 | (180,455) |  | Target Group A09 |  |  |
| Target A0403 | (175,452) |  | Target A0901 | (110,561) | Radar Station |
| Target A0404 | (170,453) |  | Target A0902 | (110,563) |  |
| Target A0405 | (185,460) |  | Target A0903 | (110,565) |  |
| Target A0406 | (178,460) |  | Target A0904 | (109,567) |  |
| Target A0407 | (190,470) |  | Target A0905 | (112,568) |  |
| Target A0408 | (183,473) |  |  |  |  |
| Target A0409 | (175,472) |  | Target Group A10 |  |  |
| Target A0410 | (180,476) |  | Target A1001 | (105,473) | Radar Station |
|  |  |  | Target A1002 | (106,471) |  |
|  |  |  | Target A1003 | (103,473) |  |
|  |  |  | Target A1004 | (107,475) |  |
|  |  |  | Target A1005 | (104,477) |  |
|  |  |  |  |  |  |

## Appendix 5: Overview of UAV Mission Planning

Mission planning in multi-UAV cooperative operations can be functionally divided into system resource allocation, task allocation, route planning, trajectory optimization, and weapon delivery planning. Resource allocation decomposes the overall mission to be executed by the multi-UAV system into a series of basic tasks that can be completed by individual UAVs or formations, then proposes resource requirements for executing each basic task based on the overall system resources, and provides a general time window for task execution. Task allocation determines one or more basic tasks to be executed or participated in by each UAV platform based on the payload configuration and mission capabilities of each UAV platform within the system, and provides specific execution times. Route planning plans and coordinates the routes of each UAV in the system based on enemy threats in the battlefield, guiding the UAV platforms to arrive at the designated mission area at the specified time while avoiding spatial conflicts between UAV platforms/formations. Trajectory optimization further smooths and optimizes the flight paths of UAVs based on route planning, resulting in flight trajectories that the UAV platform's flight control system can effectively track. Weapon delivery planning comprehensively considers factors such as the UAV platform's flight altitude, speed, and the performance of its carried munitions, calculates the attack direction and weapon delivery area, then determines the UAV platform's bombing maneuver and weapon release timing, controlling the UAV platform to strike the target and improving weapon hit accuracy.
</output>