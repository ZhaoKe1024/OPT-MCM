# Flight Recovery Problem

## 1. Background

With economic development, air travel has become the choice of more and more travelers. However, it is well known that if aircraft flights cannot operate as originally planned, it not only causes huge economic losses to airlines but also brings great inconvenience to travelers. Among the various factors causing flight irregularities, some are unavoidable natural factors such as blizzards, hurricanes, etc., some are unpredictable emergencies such as sudden terrorist attacks, aircraft mechanical failures, etc., and some are due to outdated management methods, such as pilot absence, air traffic control, etc. The table below shows a comparison of on-time rates for major airlines worldwide and some Chinese airlines in February of this year, as published by FlightStats. It can be seen that although China's flight on-time rate is very low, other countries and regions are not optimistic either; for example, the average on-time rate for domestic US flights is only 77%.

| Airline | Rank | On-time % | Airline | Rank | On-time % |
|---|---|---|---|---|---|
| Iberia | 1 | 92.45 | United | 19 | 81.99 |
| Singapore Airlines | 2 | 88.14% | Cathay Pacific | 30 | 75.03 |
| Delta | 3 | 87.54 | Air China | 38 | 66.55 |
| American | 6 | 86.2 | China Eastern | 39 | 61.74 |

It should be noted that because Chinese airlines currently have relatively dense flight schedules on major domestic routes, once a flight fails, it can cause a series of chain reactions, affecting the travel of thousands of passengers. Some airlines have not prioritized flight delays as an important matter and lack effective response measures. Adopting a passive "wait and see" attitude may not only cause more unnecessary delays but also ultimately lead to a failed decision. For example, after waiting for 3 hours, an airline finally decides to cancel the flight, and some passengers are rebooked on a flight departing 2 hours later. Such an outcome is obviously worse than announcing the cancellation at the beginning and rebooking passengers on a later flight.

Worldwide, the rapid growth in the number of air travelers in recent years has exceeded the capacity of many major airports. Coupled with abnormal climate changes and an increase in security emergencies in recent years, the flight recovery problem has received increasing attention from civil aviation authorities and major airlines around the world. Major Chinese airlines have also put the automation of flight recovery on their agendas.

The recent incident of a United Airlines passenger being forcibly removed is superficially a passenger service management issue, but in essence, it is the result of poor flight recovery management. To avoid the absence of crew members from an outstation flight, United urgently dispatched a crew from its Chicago base. Because the flight disruption caused by crew absence could spread throughout the network, United gave them a very high boarding priority. These were all correct decisions and were executed correctly, but in the final step, United staff failed to "auction" the seat until the last moment, leading to this major incident in world aviation history and causing irreparable major losses to United.

In fact, the "difficulty" of the flight recovery problem lies not only in the complexity of related factors but more importantly in the timeliness of the recovery plan. After a flight disruption occurs, the sooner the recovery plan is decided and implemented, the better. In the case of manual adjustment, dispatchers can only consider basic factors affecting flight safety; it is difficult to consider the optimization of the global network, let alone passenger itinerary planning or determining the priority of flight recovery based on passenger value information. To take a simple example, if an aircraft in the flight network needs maintenance due to a malfunction, the number of affected flights may not exceed 10. A dispatcher with many years of scheduling experience may need several tens of minutes or even 1-2 hours to manually adjust the flights. It is easy to imagine that if there is a large-scale disruption in the flight network, with dozens or even hundreds of affected flights, expecting a dispatcher to manually adjust the entire network within ten-plus minutes or even a few minutes is definitely wishful thinking. However, solving mathematical optimization models with the help of computers is feasible.

For the final feasibility, two key factors must be addressed: 1. How to create an appropriate mathematical model; 2. How to use a suitable algorithm to quickly solve this mathematical model. Academia has studied the flight recovery problem for a long time and has made good progress, but there are still few practical application solutions in the industry. This is because theoretical research is generally limited to finite time and space, and operational constraints are only a subset of actual constraints. Such methods are difficult for airline operations control departments to adopt directly for production practice. Currently, there are very few products worldwide that provide solutions to the flight recovery problem. Only Sabre has a product with complete functionality that meets various practical needs. This contest problem is designed for these two issues. Sabre conducts academic competitions in universities to increase academic attention on irregular flight recovery research.

In summary, creating appropriate mathematical models and using effective algorithms to solve them are the keys to solving the flight recovery problem. Currently, academia generally uses decomposition methods (e.g., Bender's Decomposition or Column Generation) to solve this type of integer programming model [1][4]. Better algorithms remain to be discovered.

## 2. Problem Introduction

The flight recovery problem is essentially part of the operations recovery problem. Or broadly speaking, flight recovery is operations recovery, including (narrowly defined) flight recovery, crew recovery, and passenger re-accommodation. These three parts are mutually constrained and constitute an overall large-scale operations research optimization problem. This optimization problem has unimaginable complexity and is beyond the computational capacity of current industrial computers. In actual operations, airlines consider flight recovery first in sequential order, then crew recovery on that basis, and finally re-plan passenger itineraries to send them to their respective destinations. Correspondingly, using operations research optimization methods to solve the operations recovery problem also decomposes the overall large problem into sub-problems in sequential stages [1]: first solve the flight recovery problem, then solve the crew recovery problem and the passenger re-accommodation problem on that basis.

It should be noted that due to a lack of information interaction, although each sub-problem can be solved to local optimality, the global optimum is not guaranteed, and infeasible solutions may even appear. Some scholars have proven that integrating two or three sub-problems into a single mathematical model can yield better quality solutions [4]. Therefore, this contest problem on flight recovery consists of four sub-questions, starting from the most basic single fleet type flight recovery, to multi-fleet type recovery, and finally to flight recovery considering passenger itinerary re-planning. To avoid over-complication, this contest problem does not consider crew recovery or passenger re-accommodation.

For the flight recovery problem, there are typically three methods of flight adjustment: flight delays, aircraft swaps, and flight cancellations. Flight delays and aircraft swaps can occur simultaneously.

### Flight Delays

If a flight delay is chosen, the specific delay time (in minutes) must be given. Usually, airlines have a maximum delay time constraint. This contest problem stipulates that the maximum flight delay is 5 hours; i.e., if the delay exceeds 5 hours, the flight must be canceled. With a decision unit of 10 minutes, a flight has 30 delay options. The cost of flight delays, besides reduced passenger satisfaction, is more importantly that connecting passengers may miss their next flight.

This contest problem stipulates that a flight's flying time is not affected by delays.

### Aircraft Swaps

Aircraft swapping means assigning a flight to a different aircraft than originally planned. As shown in the figure below, according to the plan, Flight 1 connecting to Flight 3 is operated by Aircraft A, and Flight 2 connecting to Flight 4 is operated by Aircraft B. However, due to a delay, after Aircraft A finishes Flight 1, there is insufficient ground time to perform Flight 3 in time. Therefore, the dispatcher assigns Flight 3 to Aircraft B and Flight 4 to Aircraft A for execution.

[Figure 1 description: Aircraft Swap]

Aircraft swaps do not necessarily have to be between identical aircraft; airlines can assign flights to any other aircraft that meets the constraints. In practice, it is generally assigned to any aircraft within the same fleet family (e.g., A320) or the same sub-type (e.g., A320-200). Aircraft swapping is usually the best flight recovery solution, as long as the minimum aircraft turnaround time can be met. However, such opportunities are not always available.

Aircraft turnaround time refers to the ground time between an aircraft completing one flight and starting the next flight. This problem stipulates a minimum aircraft turnaround time of 45 minutes.

### Flight Cancellations

The meaning of flight cancellation is well known, so the explanation is omitted here. The cost of flight cancellation is obviously the most severe.

## 3. Mathematical Model Example

Below is a simplified linear programming model for the flight recovery problem, provided for contestants to understand this contest problem. Contestants can build upon this model and introduce the specific objectives and constraints of this contest problem, such as minimum aircraft turnaround time, flight connections at the start of the recovery period, etc. However, it should be noted that there are many modeling methods (e.g., the models in the references are different), and there can be many algorithms for the same mathematical model. The specific model and algorithm used, aiming for a balance among algorithm complexity, solution quality, and model conciseness, is up to the contestants.

[Figure 2 description: Time-Space Network (symbols refer to mathematical model)]

| Minimize | \(\sum_{f \in F} CancelCost_f \cdot (1 - x_f) + \sum_{f \in F} DelayCost_f \cdot \sum_{t \in T_f} (t - Dpt_f) \cdot x_{ft}\) |
|---|---|
| Constraints | \(x_f = \sum_{t \in T_f} x_{ft}, \forall f \in F\) |
| | \(x_{ft} = \sum_{p \in P} x_{ftp}, \forall t \in T, \forall f \in F\) |
| | \(y_{atp} = \sum_{f \in F_a^I} \sum_{Dpt_f \leq s < t - Fly_f} x_{fsp} - \sum_{f \in F_a^O} \sum_{Dpt_f \leq s < t} x_{fsp}, \forall a \in A, \forall t \in T, \forall p \in P, s \in T_f\) |
| Variable Definitions | \(x_f: 0-1 \text{ variable indicating whether flight } f \text{ is operated.}\) |
| | \(x_{ft}: 0-1 \text{ variable indicating whether flight } f \text{ departs at time } t.\) |
| | \(x_{ftp}: 0-1 \text{ variable indicating whether flight } f \text{ departs at time } t \text{ by aircraft } p.\) |
| | \(y_{atp}: 0-1 \text{ variable indicating whether aircraft } p \text{ is at airport } a \text{ at time } t.\) |
| Parameter Symbols | \(T: \text{ set of time points considered on the time axis}\) |
| | \(F: \text{ set of all flights}\) |
| | \(A: \text{ set of all airports}\) |
| | \(P: \text{ set of all aircraft}\) |
| | \(T_f \subseteq T: \text{ set of all allowable departure time points for flight } f.\) |
| | \(Dpt_f: \text{ earliest allowable departure time point for flight } f, Dpt_f = \min\{s: s \in T_f\}.\) |
| | \(Fly_f: \text{ flight time of flight } f\) |
| | \(F_a^I \subseteq F: \text{ set of all flights arriving at airport } a.\) |
| | \(F_a^O \subseteq F: \text{ set of all flights departing from airport } a.\) |
| | \(CancelCost_f: \text{ cost of canceling flight } f.\) |
| | \(DelayCost_f: \text{ cost per minute of delay for flight } f.\) |

The following example illustrates the complexity of this linear programming model. Assume a sub-fleet network with \(|A| = 100\) aircraft needs to execute 600 flights. Maximum delay is 5 hours, each flight has \(|T_f| = 30\) delay options, and each delay option can be assigned to any of the 100 aircraft. This roughly yields \(|F| \cdot |T_f| \cdot |P| = 600 * 30 * 100 = 1.8 * 10^6\) choice variables \(x_{ftp}\). It is absolutely impossible to guarantee an optimal solution within the allowed time limit if such a 0-1 integer programming problem with millions of choice variables is directly solved using commercial solvers (e.g., CPLEX or GUROBI). In fact, such a problem could potentially run for days or even years to finish. If our flight recovery problem considers multiple sub-fleets, or reduces the delay decision interval from 10 minutes to 1 minute (completely flexible delay adjustments), the problem becomes even more complex.

In addition to the above time-space network mathematical model, all flights assigned to an aircraft can also be considered as a valid path, and solved using column generation. This can reduce the large number of decision variables generated due to delay times [2].

## 4. Contest Questions

This contest problem has the following requirements and regulations:

1. All times in the attachments are in Unix format, i.e., the number of seconds since January 1, 1970, 00:00:00 UTC. For conversion from Unix time format to general time format, refer to the conversion formula in the Excel table in the attachment, e.g., (((B2/60)/60)/24) + DATE(1970,1,1). Additionally, all times are assumed to be UTC international standard time.

2. All flights can only be delayed, not advanced; the earliest departure time cannot be earlier than the originally planned departure time.

3. The flight time of each flight is a constant, i.e., the arrival time minus the departure time in the flight data.

4. Ensure that consecutive flights for each aircraft are connected end-to-end, i.e., the arrival airport of the previous flight must be the same as the departure airport of the next flight, and the minimum interval between the arrival time of the previous flight and the departure time of the next flight is 45 minutes.

5. The first flight of each aircraft must satisfy the following two conditions: (1) The departure airport of the flight must be the same as the aircraft's starting airport; (2) The departure time of the flight must not be earlier than the aircraft's earliest available time.

6. The arrival time of the last flight of each aircraft must not be later than the aircraft's latest available time.

7. The decision time points for flight delays are at 10-minute intervals (e.g., assigned to Aircraft X and departing as planned, assigned to Aircraft X with a 10-minute delay, assigned to Aircraft X with a 20-minute delay, assigned to Aircraft X with a 30-minute delay, etc.). If contestants have the ability to find more flexible delay times through other mathematical models, they may disregard this assumption.

8. The capacity of aircraft parking at airports is not considered. All airports are theoretically operational 24 hours a day.

9. Traveling companions refer to passengers who book tickets together and have exactly the same itinerary. They share the same passenger ID and are considered as a whole, i.e., they cannot be split onto different flights.

10. All flights, including those during the OVS airport closure period, need to have their delay times considered. To maximize flight protection, try not to cancel flights.

11. Format requirements for submitting results: In addition to explaining how to interpret the results in the paper, contestants must also submit the complete new flight schedule as an attachment along with the paper to the designated email. The submitted new flight schedule must meet the following format requirements:

(1) Although the input data times are in Unix format, all output data times must be in general format, e.g., 4/22/16 16:15 means April 22, 2016, 16:15.

(2) Based on the original flight data format (see below), add "New Aircraft Type", "New Aircraft Tail Number", "New Departure Time", "New Arrival Time", and "Delay Time". The column order is as shown in the example below. If necessary, contestants can add new columns after these. If the new departure time and new arrival time differ from the original times, highlight them in bright color.

(3) Place the new flight plan results for Questions 1, 2, 3, and 4 in Sheet1, Sheet2, Sheet3, and Sheet4 of the overall output Excel file. The overall Excel file name is "C_team_number.xls". The format of each sheet is as shown in the example below:

| Unique Flight ID | Departure Time | New Departure Time | Arrival Time | New Arrival Time | Departure Airport | Arrival Airport | Aircraft Type | New Aircraft Type | Aircraft Tail Number | New Aircraft Tail Number | Delay Time | …… |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| | | | | | | | | | | | | …… |

(4) Special note: Except for the external file name, the Excel file content must not contain any information about the contest team; otherwise, the submission will be treated as invalid.

Additionally, it should be noted that although a good algorithm design should consider various possibilities of input data, this contest problem is limited to solving the specific cases in the attachment.

Due to the impact of a blizzard, the management has decided to close OVS airport from 18:00 to 21:00 on April 22, 2016. During this period, no flights can take off or land at this airport. All flights before this period are in normal status, and the airport can resume normal operations immediately after this period. Therefore, all flights originally scheduled to take off or land between 18:00 and 21:00 (excluding the times 18:00 and 21:00) on that day need to be rescheduled, and their rescheduling may cause further rescheduling of other flights after the closure. Due to runway limitations at OVS airport, a maximum of 5 aircraft can take off and 5 aircraft can land every 5 minutes. For example, between 21:00 - 21:05 (excluding the time point 21:05), a maximum of 5 departing flights and 5 arriving flights are allowed; their takeoff and landing times can be counted as 21:00. Between 21:05 - 21:10 (excluding the time point 21:10), a maximum of 5 departing flights and 5 arriving flights are allowed; their takeoff and landing times can be counted as 21:05, and so on. Runway limitations do not need to be considered for other airports.

The attachment provides all flight schedules, aircraft, and passenger information for the relevant time period for this airline. Excerpts are provided below for understanding.

### Flight Data (Schedules) Example

| Unique Flight ID | Departure Time | Arrival Time | Departure Airport | Arrival Airport | Aircraft Type | Aircraft Tail Number | …… |
|---|---|---|---|---|---|---|---|
| 174774150 | 1461341700 | 1461348120 | OVS | LEH | 9 | 41098 | |
| 174774124 | 1461351000 | 1461356760 | LEH | OVS | 9 | 41098 | |
| 174777506 | 1461393900 | 1461399900 | OVS | FUK | 9 | 41098 | |
| 174777482 | 1461403200 | 1461409500 | FUK | OVS | 9 | 41098 | |
| 174777574 | 1461413400 | 1461422400 | OVS | KMM | 9 | 41098 | |
| 174773996 | 1461325560 | 1461335280 | GAZ | OVS | 9 | 51098 | |
| ... | ... | ... | ... | ... | ... | ... | |

### Aircraft Data (Aircraft) Example

| Aircraft Tail Number | Aircraft Type | Earliest Available Time | Latest Available Time | Starting Airport | Seat Capacity | …… |
|---|---|---|---|---|---|---|
| 41098 | 9 | 1461333600 | 1461426000 | OVS | 87 | |
| 51098 | 9 | 1461325560 | 1461426000 | GAZ | 87 | |
| 32098 | 9 | 1461330660 | 1461445800 | VOR | 87 | |
| 42098 | 9 | 1461302220 | 1461424200 | OVS | 87 | |
| 82098 | 9 | 1461326400 | 1461428400 | OVS | 87 | |
| 23098 | 9 | 1461330000 | 1461444600 | QSM | 87 | |
| 14098 | 9 | 1461326820 | 1461428700 | OVS | 87 | |
| 44098 | 9 | 1461325620 | 1461423900 | OVS | 87 | |
| 64098 | 9 | 1461323880 | 1461482400 | OVS | 87 | |
| 15098 | 9 | 1461326220 | 1461510000 | OVS | 87 | |
| 75098 | 9 | 1461323700 | 1461445800 | OVS | 87 | |
| ... | ... | ... | ... | ... | ... | |

### Passenger Data (Paxinfo) Example

| Passenger ID | Unique Flight ID | Number of Traveling Companions |
|---|---|---|
| 1 | 174777880 | 14 |
| 1 | 174781120 | 14 |
| 2 | 174773867 | 7 |
| 2 | 174778110 | 7 |
| 3 | 174778406 | 10 |
| 3 | 174777718 | 10 |
| 4 | 174777706 | 11 |
| 4 | 174777942 | 11 |
| ... | ... | ... |

If a passenger ID corresponds to multiple records, it means that passenger ID is taking multiple connecting flights. For example, Passenger ID 1 takes flights 174777880 and 174781120. If a passenger ID corresponds to only one record, it means that passenger ID is taking only one direct flight. This data is only used for solving Question 4.

### Flow Control Data (Airport Closures) Example

| Airport | Closure Start Time | Closure End Time |
|---|---|---|
| OVS | 1461348000 | 1461358800 |

**Question 1:** Without considering passenger information, how to re-plan the flight schedule for aircraft type 9 (ignoring other aircraft types), and develop a departure timetable (giving delay minutes) such that all flights originally assigned to type 9 are as little canceled as possible, while ensuring the overall delay time for all type 9 flights is minimized? This question can refer to reference [3].

**Question 2:** Without considering passenger information, assume that all aircraft of the same type have the same passenger capacity, and there is no cost for flight adjustments within the same type, but there is a cost for adjustments between different types. For example, aircraft DIBPV belongs to the 320 type, aircraft COBPV belongs to the 321 type. Flight 174774110 was originally scheduled to be operated by aircraft DIBPV. If flight 174774110 is assigned to aircraft COBPV, an additional cost is incurred. Assume this additional cost is equivalent to a flight delay of half an hour (swaps and delays may occur simultaneously, so costs are cumulative). Under this assumption, how to re-plan the aircraft flights (including all flights of all types), and develop a departure timetable (giving delay minutes) so that the original flights are as little canceled as possible, while ensuring the overall delay time for all flights is minimized?

**Question 3:** Further considering aircraft passenger capacity, assume that the cost of adjusting flights between different types not only includes the half-hour delay itself but also the cost of passengers who cannot board (still not considering passenger connecting information; i.e., assume all passenger itineraries are direct, and assume all flights have 100% load factor). For example, aircraft DIBPV has a capacity of 140 passengers, and aircraft COBPV has a capacity of 170 passengers. If a flight originally operated by COBPV is assigned to DIBPV, 30 passengers will not be able to board due to lack of seats. However, if the original flight of DIBPV is assigned to COBPV, this situation does not occur. Assume that one passenger unable to board is equivalent to a 2-hour delay for that passenger. How should flights be re-planned to ensure the overall passenger delay time is minimized?

**Question 4:** Based on Question 2, assume that adjusting flights between different types does not incur any cost. We provide passenger itinerary information in the passenger data, including passenger ID, number of traveling companions, and corresponding flights. A minimum interval of 45 minutes is required for connections between consecutive flights in a passenger's itinerary. For example, flight 174778458 on the 23rd (02:05 JOG—03:00 OVS) and flight 174777524 on the 23rd (05:50 OVS – 08:10 XVS) have an interval of 2 hours 50 minutes. Passenger delay is calculated based on the passenger's planned arrival time at the final destination. For example, in the case of passenger ID 6, the planned arrival time at XVS is 08:10 on the 23rd. If the passenger arrives no later than that time, the delay is 0. If the arrival time at XVS is 08:40 on the 23rd, the delay is 30 minutes. Considering the number of traveling companions for passenger ID 6 is 8, the total delay is \(8 * 30 = 240\) minutes. Assume that if passenger ID 6 ultimately cannot reach the destination, it is equivalent to a total delay of \(8 * 24\) hours. How should flights be re-planned to ensure the overall passenger delay time is minimized? If a flight number corresponding to a passenger ID is not found in the flight schedule, that passenger does not need to be considered. If a flight has no corresponding passenger information, it can be assumed that the flight currently has no passengers, so delaying that flight has no cost.

## References

[1] Jon D. Petersen, Gustaf Sölveling, John-Paul Clarke, Ellis L. Johnson, and Sergey Shebalov (2012). An Optimization Approach to Airline Integrated Recovery. Transportation Science, 46(4), 482-500

[2] J. M. Rosenberger, E. L. Johnson, G. L. Nemhauser (2003). Rerouting Aircraft for Airline Recovery. Transportation Science, 37(4), 408–421.

[3] Ahmad I. Z. Jarrah, Gang Yu, Nirup Krishnamurthy, and Ananda Rakshit (1993). A Decision Support Framework for Airline Flight Cancellations and Delays. Transportation Science, 27(3), 266-280.

[4] Stephen J. Maher (2015). Solving the Integrated Airline Recovery Problem Using Column-and-Row Generation. Transportation Science, 50(1), 216-237