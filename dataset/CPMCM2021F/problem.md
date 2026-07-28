# Airline Crew Optimization Scheduling Problem

## 1. Background

As is well known, a civil aviation flight can only take off under specific conditions, including national laws and regulations, international conventions, government administrative regulations, and the company's own policies and interests. Union organizations in some countries also impose rules regarding crew welfare preferences. All these conditions are among the most important factors for ensuring flight safety and passenger service quality.

The broad definition of crew includes pilots (or Flight Deck), cabin crew, and air marshals. The so-called crew scheduling problem involves constructing crew schedules for a specific period, including when and where each crew member performs which tasks on which flights. For an airline with 100 aircraft, the number of crew members can reach 5,000 to 7,000. A high-quality crew flight task plan not only saves operational costs for the airline but also reasonably considers work-life balance, crew preference, teaming, training, recency, and vacation leave, among other factors. Since these three types of crew are not interchangeable, the crew scheduling problem is generally solved separately for each type. Additionally, pilots of different aircraft types are usually not interchangeable, so the pilot scheduling problem is also typically solved separately for different aircraft types.

The information in Figure 1 has been transcribed as text descriptions and no longer relies on the original image. See [figure_descriptions.md](figure_descriptions.md) for "Figure 1: Schematic diagram of the crew scheduling problem."

The crew scheduling problem is one of the earliest classic applications of operations research. Over the past ~60 years of development, although it still has shortcomings in computational speed and application complexity, relatively mature and even universal solutions have been developed. These solutions decompose the crew scheduling problem into two sub-problems: the generation of pairings, which primarily aims to meet regulations and save costs, and the assignment of pairings, which primarily aims for fairness and reasonableness. The corresponding optimization problems are called Pairing Optimization (PO) and Roster Optimization (RO). Both problems are solved by establishing a network flow model and then using column generation. Column generation easily handles various complex constraints, the optimization model is relatively simple, and it has significant advantages in computational performance and is very effective for solving assignment problems, although the quality of the algorithm also depends on the sub-problems and local processing methods of the algorithm components.

On the other hand, the two-stage sub-problem solution method also has its obvious drawbacks. For example, in actual scheduling, a manual pre-scheduling function is needed; a crew member might take a designated flight to a location but the return trip is arranged by the system. The two-stage solution cannot handle such incomplete pairing problems well. Moreover, theoretically, the two-stage solution reduces the optimization space, and the so-called optimal solution is actually a suboptimal solution. At the same time, for column generation, various regulatory constraint parameters are mainly considered during the column generation process; the optimization model itself lacks explicit expression of these constraint parameters, and common parameter sensitivity analysis methods cannot be applied, making it difficult to guide the formulation of business rules.

The purpose of this problem is to establish a linear optimization model that clearly expresses constraints such as flight time, duty time, and rest time, and directly assigns flights to crew members.

It should be noted that the actual crew scheduling problem involves very complex considerations. This problem abstracts and merges core concepts, removing non-core trivial concepts and constraints while retaining the core complexity. At the same time, various academic literature on crew scheduling problems can only serve as background information for the industry. If contestants insist on referring to models and algorithms from the literature, please list the steps in detail.

Note: Sabre was the first company in the world to use computer algorithms to solve large-scale crew scheduling problems, which were used at American Airlines. It was also the first to introduce augmentation and down-ranking functions for long-haul segments in pairing solutions, which were effectively used at Singapore Airlines. Air China has also been using Sabre's Aircrews crew scheduling and management system to this day.

## 2. Problem Description

Airline operations management is very complex, involving many processes that cycle through long-term, medium-term, and short-term phases. The crew scheduling problem assumes that the flight planning phase has been completed, the aircraft assignment is finalized, the requirements for crew numbers and qualifications are clear, and the available crew members are determined. The description of the crew optimization scheduling problem is presented through the following concepts.

Time: Airline operations span both time and space. In this problem, time is expressed in terms of year, month, day, hour, and minute; precision below seconds is ignored. All times are defined based on a single designated time zone (e.g., Beijing time zone). The time division between consecutive days is midnight of the designated time zone.

Airport: The departure and arrival of flights, as well as the departure and arrival of crew members, are all based on airports. Airport identifiers generally follow the IATA standard. For example, Beijing Capital Airport is PEK, and Shanghai Pudong International Airport is PVG.

Crew: The description in this problem is only for pilots but is fully applicable to cabin crew and air marshals. Modern civil aircraft operation typically requires two types of qualified pilots: Captain (also called Pilot-in-Command or Captain) and First Officer (also called Co-pilot or First Officer).

1. Each crew member has a fixed base, expressed by the airport where they are based.

2. Each crew member has one and only one primary qualification but may also have other substitute qualifications. Crew scheduling prioritizes primary qualifications, but when primary qualifications are insufficient, substitute qualifications can be used. In this problem, it is assumed that pilots qualified as Captains have Captain as their primary qualification; otherwise, the primary qualification is First Officer. Some Captains can substitute as First Officers to perform flight tasks. Tasks performed by crew members under either primary or substitute qualifications are called flight tasks.

3. In addition to performing flight tasks, crew members can also perform deadhead tasks. Deadhead tasks refer to crew members traveling as passengers on regular flights from one airport to another to perform flight tasks. Note: The number of deadhead crew members is usually limited.

Flight: Refers to one takeoff and landing of an aircraft. In this problem, it is assumed that each flight is unique, although in practice flight numbers may repeat by day or week. Note: When applied to crew scheduling, a flight is also called a leg or sector.

1. Each flight has given departure date, time, and arrival date, time.

2. Each flight has given departure and arrival airports.

3. Each flight has a given minimum crew qualification composition, described in the format C<number> F<number>, where C<number> is the number of captains and F<number> is the number of first officers. A flight can only take off if the minimum crew qualification composition is met. Note: This problem assumes only one aircraft type and one composition; actual situations may differ.

The information in Figure 2 has been transcribed as text descriptions and no longer relies on the original image. See [figure_descriptions.md](figure_descriptions.md) for "Figure 2: Example diagram of flight legs and crew assignment flow."

For example, flight FA121 has crew composition C1F2. After arriving at airport BBB, C1F1 transfers to serve flight FA231, and the remaining C0F1 transfers to serve flight FA232. Flight FA122 has crew composition C1F1, with an additional C1F2 deadheading to the airport.

Duty: A duty consists of a sequence of legs (flight or deadhead) and connection intervals, equivalent to one work shift. The legs within the same duty must satisfy the following relationships:

1. The arrival airport of the previous leg must be the same as the departure airport of the next leg.

2. The connection time between the arrival of the previous leg and the departure of the next leg must satisfy the minimum connection time constraint.

3. Each leg in the same duty must depart on the same day, but arrival time is not subject to this restriction. Based on departure time, we say the duty belongs to that day.

The connection time between legs is counted as duty time but not as flight time. The start time of a duty is calculated from the departure time of the first flight performed that day, and the end time is calculated based on the arrival time of the last flight. Therefore, the end time of a duty may not be on the same day as its start time.

The information in Figure 3 has been transcribed as text descriptions and no longer relies on the original image. See [figure_descriptions.md](figure_descriptions.md) for "Figure 3: Example of a duty."

Pairing: A pairing consists of a sequence of duties and rest periods, starting from one's base and eventually returning to one's base, equivalent to a business trip. The duties within the same pairing must satisfy the following relationships:

1. The end airport of the previous duty must match the start airport of the next duty;

2. The rest time between two consecutive duties must meet the minimum rest time limit, but there is no upper limit;

3. The first duty in each pairing must start from the base, and the last duty must return to the base.

The information in Figure 4 has been transcribed as text descriptions and no longer relies on the original image. See [figure_descriptions.md](figure_descriptions.md) for "Figure 4: Example of a pairing."

Roster and Scheduling Period: Each crew member has a roster for each scheduling period, consisting of a series of pairings and vacation days, with certain vacation days between pairings. A scheduling period is typically two weeks (bi-weekly plan) or one month (monthly plan). The crew roster is scheduled by scheduling period, completed a few days before the start of each period and published to crew members.

The information in Figure 5 has been transcribed as text descriptions and no longer relies on the original image. See [figure_descriptions.md](figure_descriptions.md) for "Figure 5: Example of a crew roster."

Scheduling periods are strictly separated in time. The last pairing of a crew member in a given scheduling period may cross this time division point into the next scheduling period. To reduce model complexity, this problem assumes that all crew members' initial positions and final positions at the end of the scheduling period are at their bases, and the scheduling period has been appropriately extended.

## 3. Problem Statement

This problem consists of three sub-problems, each based on and compatible with the previous one. If concept definitions and process descriptions deviate from industry standards, this problem statement shall prevail. Anything not mentioned in this problem statement is not considered. This problem assumes:

1. Crew members can be combined arbitrarily;

2. It is allowed that some flights cannot take off due to inability to meet the minimum crew qualification composition;

3. Flights that do not meet the minimum crew qualification composition cannot be assigned any crew members;

4. Crew members can be deadheaded; i.e., the actual crew composition can exceed the minimum requirement. The leg time of deadheaded crew members is counted as duty time but not as flight time.

### Sub-problem 1: Basic Problem
Requires establishing a linear programming model to assign crew members to flights (or assign flights to crew members), satisfying the following objectives in order of priority:

① Maximize the number of flights meeting the crew composition;
④ Minimize the total number of deadhead trips;
⑦ Minimize the use of substitute qualifications.

Constraints:
1. Each crew member starts from their base and eventually returns to the base;
2. The departure airport of each crew member's next leg must be the same as the arrival airport of the previous leg;
3. The connection time between two consecutive legs for each crew member must be no less than MinCT minutes.

This sub-problem requires programming, running with the provided data, and output results as specified in Part 5.

### Sub-problem 2: Introduction of Duty Concept
Assume each crew member has a given duty cost per hour (conceivably hourly wage). In addition to meeting all objectives of Sub-problem 1, this sub-problem must also satisfy the following objectives (in order of priority):

② Minimize the total duty cost of crew members;
⑤ Balance the duty durations among crew members as much as possible.

Furthermore, on top of the constraints of Sub-problem 1, additional constraints are:

1. Each crew member can perform at most one duty per day;
2. The total flight time of each duty must not exceed MaxBlk minutes;
3. The total duration of each duty must not exceed MaxDP minutes;
4. The start airport of each crew member's next duty must be the same as the end airport of the previous duty;
5. The rest time between two consecutive duties for each crew member must be no less than MinRest minutes.

This sub-problem requires programming, running with the provided data, and output results as specified in Part 5.

### Sub-problem 3: Roster Construction
Assume each crew member has a given pairing cost per hour (note: does not include duty cost; can be considered as travel allowance). In addition to meeting all objectives of Sub-problems 1 and 2, this sub-problem must also satisfy the following objectives (in order of priority):

③ Minimize the total pairing cost of crew members;
⑥ Balance the pairing durations among crew members as much as possible.

Furthermore, on top of the constraints of Sub-problems 1 and 2, additional constraints are:

1. The total pairing duration for each crew member in each scheduling period must not exceed MaxTAFB minutes;
2. There must be at least MinVacDay days of rest between two consecutive pairings for each crew member;
3. The number of consecutive duty days for each crew member must not exceed MaxSuccOn days.

This sub-problem requires programming, running with the provided data, and output results as specified in Part 5.

## 4. Input Data Description

This problem has two sets of test data. Contestants are required to run Set A data first, then Set B data.

| Data | Number of Bases | Schedule Period Start | Schedule Period End | Number of Flights | Number of Crew | Number of Airports |
|------|-----------------|----------------------|---------------------|-------------------|----------------|---------------------|
| Set A | 1              | 2021-08-11          | 2021-08-25         | 206              | 21            | 7                   |
| Set B | 2              | 2021-08-01          | 2021-08-31         | 13954            | 465           | 39                  |

Note: Some flight arrival times may be on the first day after the schedule period ends.

Each set of input data consists of three parts. The input parameters are given here; the flight schedule and crew data need to be downloaded separately. Only the format description is provided here.

### 1. Input Parameters:
- Minimum connection time between legs MinCT = 40 minutes
- Maximum flight duration per duty MaxBlk = 600 minutes
- Maximum duty duration MaxDP = 720 minutes
- Minimum rest time between consecutive duties MinRest = 660 minutes
- Maximum number of deadheads per flight MaxDH = 5
- Maximum total pairing duration per crew member per scheduling period MaxTAFB = 14400 minutes
- Maximum consecutive duty days MaxSuccOn = 4 days
- Minimum rest days between two consecutive pairings MinVacDay = 2 days

### 2. Flight Schedule Data Format

| Flight Number FltNum | Departure Date DptrDate | Departure Time DptrTime | Departure Station DptrStn | Arrival Date ArrvDate | Arrival Time ArrvTime | Arrival Station ArrvStn | Minimum Composition Comp |
|----------------------|-------------------------|-------------------------|---------------------------|-----------------------|-----------------------|--------------------------|--------------------------|
| FA865                | 8/14/2021               | 20:00                   | PXB                       | 8/14/2021             | 21:45                 | NKX                      | C1F1                     |
| FB1100               | 8/18/2019               | 23:10                   | TUK                       | 8/19/2019             | 1:00                  | TGD                      | C1F1                     |

### 3. Crew Information Data Format

| Employee Number EmpNo | Captain | First Officer | Deadhead Allowed | Base | Duty Cost per Hour (¥) DutyCostPerHr | Pairing Cost per Hour (¥) ParingCostPerHr |
|-----------------------|---------|---------------|------------------|------|--------------------------------------|-------------------------------------------|
| A0005                 | Y       | Y             | Y                | NKX  | 640                                  | 20                                        |
| B0200                 | Y       |               | Y                | TGD  | 680                                  | 20                                        |
| B0050                 |         | Y             | Y                | HOM  | 600                                  | 20                                        |

## 5. Submission Requirements

Contestants must submit their paper report in the required format according to the competition rules. In addition, this problem has the following requirements:

### 1. Establish a Complete Mathematical Model
a. All variables and parameters used in the model must be clearly explained. Variables should generally be represented by single lowercase English letters; parameters can be Greek letters or English strings starting with a capital letter, but should be as concise as possible; subscripts should be as simple as possible, preferably using single lowercase English letters. For simplicity and readability, variables may have auxiliary notations such as prime (') or overbar ( ̅ );
b. All variables, parameters, and notations must be consistent throughout the entire paper.

### 2. Design a Solution Algorithm Based on the Model
a. The model and algorithm are two independent concepts. The submitted paper must analyze the characteristics of the mathematical model, including its scale and structure, difficulty of solution, etc.;
b. The algorithm must be designed based on the characteristics of the mathematical model. The paper needs to explain the rationale of the algorithm, including the difficulty of implementation, complexity estimation, and runtime analysis. If a practical algorithm is used, the reasoning must be explained;
c. The description of the model and algorithm must be logically rigorous, well-structured, and easy to understand.

### 3. Write a Program Algorithm and Conduct Experiments with the Given Data
a. Programming can be done in a high-level language or scripting language, or a combination of methods, as per the contestant's expertise. The solver can be commercial, open-source, or self-developed, chosen by the contestant according to their situation.
b. The program must be modular, goal-oriented in structure, and clearly commented;
c. Contestants need to introduce the program and data structures in the appendix of the report.

### 4. The Paper Report Must Clearly Include the Following Data. Authors are also welcome to use other chart forms to describe experimental results, but they should be designed to be simple and easy to understand, with clear lines, distinct colors, prominent highlights, and appropriate labeling.

| Result Indicator [Note] | Sub-problem 1 | Sub-problem 2 | Sub-problem 3 |
|--------------------------|---------------|---------------|---------------|
| Number of flights not meeting crew composition | Required | Required | Required |
| Number of flights meeting crew composition | Required | Required | Required |
| Total number of deadhead trips by crew | Required | Required | Required |
| Number of times substitute qualification used | Required | Required | Required |
| Overall crew utilization rate | | Required | Required |
| Minimum/Average/Maximum flight duration per duty | | Required | Required |
| Minimum/Average/Maximum duty duration per duty | | Required | Required |
| Minimum/Average/Maximum number of duty days per crew member | | Required | Required |
| Distribution of pairings by length (1/2/3/4 days) | | | Required |
| Total duty cost (10,000 ¥) | | Required | Required |
| Total pairing cost (10,000 ¥) | | | Required |
| Program runtime in minutes | Required | Required | Required |

[Note 1]: Except for "Number of flights not meeting crew composition," all other statistical indicators are for flights that meet the crew composition.
[Note 2]: Except for "Program runtime in minutes," all other time units are hours, e.g., 4.25.
[Note 3]: Overall crew utilization rate = Total flight time at minimum composition / Total duty time, where Total flight time at minimum composition = Total duty time - Total connection time - Total deadhead time.

### 5. This Problem Also Requires Submission of the Computational Results from the Program, and the Following Two Text Files:
a. List flights without crew assignment, ordered by scheduled departure date and time, departure and arrival airports, along with their minimum composition requirements. This result should be exported from an Excel table in CSV format, with data item names simple and easy to understand, submitted under the filename "UncoveredFlights.csv".
b. For each crew member, by date, and by leg order, list the flight assignments, including flight number, departure date/time/airport, arrival date/time/airport, and task type (Captain, First Officer, Substitute, Deadhead). Vacation days should also be noted if applicable. This result should be exported from an Excel table in CSV format, with data item names simple and easy to understand, submitted under the filename "CrewRosters.csv".

## References

1. Xiaodong Luo, Yogesh Dashora, Tina Shaw (2015) Airline Crew Augmentation: Decades of Improvements from Sabre. Interfaces 45(5): 409-424.

2. Saeed Saemi, Alireza Rashidi Komijan, Reza Tavakkoli-Moghaddam and Mohammad Fallah, A new mathematical model to cover crew pairing and rostering problems simultaneously, Journal of Engg. Research Vol. 9 No. (2) June 2021 pp. 218-233

3. Mohamed Haouari, Farah Zeghal Mansour, Hanif D. Sherali (2019) A New Compact Formulation for the Daily Crew Pairing Problem. Transportation Science 53(3): 811-828