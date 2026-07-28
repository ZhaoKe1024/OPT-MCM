## Evaluation Method of the Impact of a New Satellite Concourse on Transfer Passengers at an Airport

## I. Background

Due to the rapid development of the tourism industry, the passenger flow at the existing Terminal T of a certain airline at a certain airport has reached saturation. To cope with future development, a new Satellite Concourse S is now being added. However, although the introduction of the Satellite Concourse S can alleviate the pressure of insufficient boarding gates at the original terminal, it obviously has a certain negative impact on the flight connections of transfer passengers. This problem requires participants to establish a mathematical model, optimize gate assignment, analyze the transfer tension of transfer passengers, and provide a reference for the adjustment of airline flight schedules.

An aircraft's parking at an airport gate (boarding gate) is usually identified by a pair of flights (arrival flight and departure flight, also called a "turnaround"). Flight-gate assignment is to assign such flight pairs to appropriate gates. Transfer passengers are passengers who transfer from an arrival flight to a departure flight operated by the same or a different aircraft.

The original "Schematic Diagram of Flights and Their Parking" has been transcribed into a textual description, see "Figure 1: Schematic Diagram of Flights and Their Parking" in [figure_descriptions.md](figure_descriptions.md).

The pure flight-gate optimization assignment problem has been well solved [1], and Sabre Airline Solutions® has very mature products to meet the needs of airlines and airport ground handling companies. However, considering minimizing passenger walking time while optimizing gate assignment is limited in academic research, and products on the market generally do not have this function.

Note: This problem is based on data from China Eastern Airlines and Shanghai Pudong International Airport, but the data has been appropriately modified.

## II. Problem Description

1. **Airport Layout**: The layout of Terminal T and Satellite Concourse S is shown in the figure below. T has the complete functions of an international airport terminal, including departure, arrival, immigration, and waiting. Satellite Concourse S is an extension of Terminal T, can be used for waiting, but has no immigration functions. For ease of description, we collectively refer to Terminal T and Satellite Concourse S as "terminal halls".

There is a rapid transit line between T and S, which can quickly transport domestic and international passengers. It is assumed that passengers do not need to wait and can depart at any time, with a one-way trip taking 8 minutes.

Terminal T has 28 gates, and Satellite Concourse S has 41 gates. Their configuration is provided in the data section.

The original "Schematic Diagram of Satellite Concourse S Relative to Terminal T" has been transcribed into a textual description, see "Figure 2: Schematic Diagram of Satellite Concourse S Relative to Terminal T" in [figure_descriptions.md](figure_descriptions.md).

2. **Gate Assignment**: Gates are fixed positions equipped with corresponding facilities to facilitate various technical operations when aircraft park. The assignment of flights to gates must consider the following rules:

   a) All gates of T and S are planned and assigned as a whole;

   b) The functional attributes of each gate, such as domestic/international, arrival/departure, wide-body/narrow-body, are given in advance and cannot be changed. The specific configuration is detailed in the data section. Flights in the aircraft turnaround plan (see data section) can only be assigned to gates with matching attributes;

   c) The arrival and departure flights of each aircraft turnaround must be assigned to the same gate and cannot be moved elsewhere in between;

   d) The time interval between two aircraft assigned to the same gate must be at least 45 minutes;

   e) The airport also has simple temporary stands for aircraft that cannot be assigned to fixed gates. It is assumed that the number of temporary stands is unlimited.

   Note: The wide-body and narrow-body aircraft models used in the data are:
   - Wide-body: 332, 333, 33E, 33H, 33L, 773
   - Narrow-body: 319, 320, 321, 323, 325, 738, 73A, 73E, 73H, 73L

3. **Passenger Flow**: Passenger flow can be categorized into originating passengers, terminating passengers, and transfer passengers. However, since the new Satellite Concourse S has little impact on originating and terminating passengers, they are not within the scope of this problem. The process for transfer passengers from the arrival of the previous flight to the departure of the next flight is combined into 16 different scenarios based on domestic (D) and international (I), Terminal (T), and Satellite Concourse (S). The minimum process times and number of rapid transit rides for these scenarios have been transcribed into a structured data file [transfer_scenarios.csv](transfer_scenarios.csv). In this file, `min_process_minutes` represents the minimum process time (in minutes), and `tram_rides` represents the number of rapid transit rides. The rapid transit time and passenger walking time are not included in the minimum process time.

   Example: A passenger arrives at Satellite Concourse S on an international flight and then transfers to a domestic flight departing from Satellite Concourse S. The minimum process time is 45 minutes, and the passenger needs to take the rapid transit twice (because they need to go to Terminal T for immigration procedures). This corresponds to the record in `transfer_scenarios.csv` where `arrival_type=I`, `arrival_terminal=S`, `departure_type=D`, `departure_terminal=S`.

## III. Problem Statement

To evaluate a system, one must first understand how it operates. The actual flight-gate assignment scheduling plan may be influenced by various constraints, but for evaluation purposes, we can assume it is an optimization plan under certain constraints. That is, this problem requires the establishment of mathematical optimization models for the flight-gate assignment problem under the following three scenarios, and to perform data evaluation and analysis by solving these models. Due to the limited time of the competition, all modeling and data analysis in this problem are for the situation where Terminal T and Satellite Concourse S are used simultaneously.

**Problem 1**: This problem only considers flight-gate assignment. As the first step in analyzing the impact of a new satellite concourse on flights, a mathematical optimization model should first be established to assign as many flights as possible to suitable gates, and on this basis, minimize the number of gates used. This problem does not need to consider the transfer of transfer passengers, but the established mathematical model must be programmed to find the optimal solution.

**Problem 2**: Consider the minimum process time for transfer passengers. This problem adds the factor of passenger transfer on the basis of Problem 1, requiring the minimization of the overall minimum process time for transfer passengers, and on this basis, minimize the number of gates used. This problem does not consider passenger rapid transit and walking time, but also requires programming to find the optimal solution.

**Problem 3**: Consider the transfer time for transfer passengers. As mentioned earlier, the greatest impact of the new satellite concourse on flights is the possible extension of transfer time for transfer passengers. Therefore, the mathematical model ultimately needs to minimize the overall tension of transfer passengers, and on this basis, minimize the number of gates used. This problem can be refined based on Problem 2 by introducing transfer connection variables and taking the transfer tension of transfer passengers as the primary factor in the objective function. Like the previous two problems, this problem also requires programming the established mathematical model to find the optimal solution. The definition of transfer tension:
$$
\begin{aligned}
\text{Transfer Tension} &= \frac{\text{Passenger Transfer Time}}{\text{Flight Connection Time}} \\
\text{Passenger Transfer Time} &= \text{Minimum Process Time} + \text{Rapid Transit Time} + \text{Walking Time} \\
\text{Flight Connection Time} &= \text{Departure Time of Later Flight} - \text{Arrival Time of Earlier Flight}
\end{aligned}
$$

Where the walking time has been transcribed into a structured data file [walking_times.csv](walking_times.csv) (unit: minutes; rapid transit time needs to be calculated separately). This file uses three columns: `from_area`, `to_area`, `walking_minutes`. The original table is a symmetric matrix, so the file retains only one record for each pair of areas; queries can be treated as undirected area pairs.

## IV. Submission Requirements

Participants must submit a paper report in the specified format according to competition rules. In addition, this problem has the following requirements:

### 1. Establish a complete mathematical model

   a. If a discrete model is used, the discrete time step can be set to 5 minutes;
   
   b. All variables and parameters used in the model must be clearly explained. Variables are generally represented by a single lowercase English letter; parameters can be Greek letters or strings starting with an uppercase English letter, but should be as concise as possible; subscripts should be represented by a single lowercase English letter as much as possible;
   
   c. For simplicity and readability, variables may have auxiliary notations such as superscript primes (') and overlines ( ̅);
   
   d. All variables, parameters, and notations must be consistent throughout the paper.

### 2. Design a solution algorithm based on the model

   a. Before presenting the algorithm, the characteristics of the above mathematical model must first be analyzed, including the scale and structure of the model, the difficulty of solving it, etc.;
   
   b. The algorithm must be designed according to the characteristics of the mathematical model. The paper should explain the rationale of the algorithm, including the ease of implementation, complexity estimation, and runtime analysis. If a practical algorithm is used, its idea must be explained;
   
   c. The description of the model algorithm must be logically rigorous, clearly structured, and easy to understand.

### 3. Write a program algorithm and conduct experiments using the given data

   a. Programming can be done using high-level languages or scripting languages according to one's expertise, or a combination of multiple methods;
   
   b. The program must be modular, goal-oriented in structure, and clearly commented;
   
   c. Participants need to provide a general introduction to the program and data structure in the appendix.

### 4. Perform data analysis on the experimental results. Charts and figures must be designed to be simple and understandable, with clear lines, distinct colors, prominent key points, and appropriate annotations

   a. Provide the number and proportion of flights successfully assigned to gates, and draw line charts for wide-body and narrow-body aircraft separately;
   
   b. Provide the number of gates used in T and S and the average utilization rate of used gates (gate occupancy time ratio), and draw line charts;
   
   c. Only for Problems 2 and 3: Provide the number and proportion of passengers with failed transfers;
   
   d. Only for Problems 2 and 3: Overall distribution chart of passenger transfer time: proportion of transfer passengers with transfer time within 5 minutes, within 10 minutes, within 15 minutes, ...;
   
   e. Only for Problems 2 and 3: Overall distribution chart of passenger transfer tension: proportion of transfer passengers with tension within 0.1, within 0.2, within 0.3, ....

### 5. Participants must also submit the calculation results for the three problems. Three columns can be added to the given aircraft turnaround plan (Excel table), namely "Gate for Problem 1", "Gate for Problem 2", and "Gate for Problem 3", corresponding to the assignments for the three sub-problems. The submitted results must be in CSV format exported from Excel.

## V. Input Data Description

The aircraft turnaround plan and transfer passenger information include data for January 19, 20, and 21, 2018, but this competition only needs to analyze flights and passengers arriving on the 20th or departing on the 20th. For example, if an aircraft arrives on the 19th and departs on the 20th, that aircraft must be considered. In addition, the aircraft turnaround data also includes some records with flights and airports marked as '*'. As long as their arrival or departure time occurs on the 20th, the established mathematical model must consider their gate assignment.

### 1. Aircraft Turnaround Plan (Pucks)

The original Excel worksheet has been exported as [pucks.csv](pucks.csv). This file contains 753 data records and 12 columns, which can be directly used for modeling and filtering. The column names have been standardized as:

`puck_id, arrival_date, arrival_time, arrival_flight, arrival_type, aircraft_model, departure_date, departure_time, departure_flight, departure_type, upstream_airport, downstream_airport`

Example record:

`PK001, 2018-01-19 00:00:00, 10:00:00, NV6294, D, 321, 2018-01-19 00:00:00, 12:40:00, NV3118, I, QFL, NGN`

D: Domestic flight; I: International flight.

### 2. Transfer Passenger Information (Tickets)

The original Excel worksheet has been exported as [tickets.csv](tickets.csv). This file contains 4796 data records and 6 columns. The column names have been standardized as:

`ticket_id, passenger_count, arrival_flight, arrival_date, departure_flight, departure_date`

Example record:

`T0001, 2, NV677, 2018-01-19 00:00:00, NV3446, 2018-01-19 00:00:00`

Each passenger record number represents a group of traveling companions.

### 3. Gate Data (Gates)

The original Excel worksheet has been exported as [gates.csv](gates.csv). This file contains 69 data records and 6 columns. The column names have been standardized as:

`gate, terminal, area, arrival_type, departure_type, aircraft_body_type`

Example record:

`T5, T, North, I, "D, I", W`

D: Domestic flights can be parked; I: International flights can be parked

W: Wide-body; N: Narrow-body

## VI. References

[1] Hemchand Kochukuttan and Sergey Shebalov, New Gate Planning Optimizer Perfects Gate Assignment Process, Ascend Magazine, https://www.sabreairlinesolutions.com/pdfs/Plan_Ahead.pdf

[2] Abdelghani Bouras, Mageed A. Ghaleb, Umar S. Suryahatmaja, and Ahmed M. Salem, The Airport Gate Assignment Problem: A Survey, The Scientific World Journal, Volume 2014, http://dx.doi.org/10.1155/2014/923859

[3] Dong Zhang, Diego Klabjan, Optimization for gate re-assignment, Transportation Research Part B: Methodological, Volume 95, January 2017

[4] Shuo Liu, Wenhua Chen, Jiyin Liu, Optimizing airport gate assignment with operational safety constraints, 2014 20th International Conference on Automation and Computing