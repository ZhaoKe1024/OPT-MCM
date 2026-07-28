**2017 China Post-Graduate Mathematical Contest in Modeling Problem C**

**Flight Recovery Problem**

**1. Background**

With economic development, air travel has become an increasingly popular choice for passengers. However, it is well known that if flights cannot operate as originally planned, it not only causes huge economic losses to airlines but also brings great inconvenience to passengers. Among the various factors that cause flight irregularities, some are irresistible natural causes, such as blizzards, hurricanes, etc.; some are unpredictable emergencies, such as sudden terrorist attacks, aircraft mechanical failures, etc.; and others are due to backward management practices, such as pilot absence, air traffic control, etc. The table below shows a comparison of flight on-time performance for major global airlines and some Chinese airlines in February of this year, as published by FlightStats. It can be seen that although China's flight on-time rate is very low, other countries and regions are not optimistic either; for example, the average on-time rate for domestic flights in the United States is only 77%.

| Airline | Rank | On-time Rate (%) | Airline | Rank | On-time Rate (%) |
|---|---|---|---|---|---|
| Iberia | 1 | 92.45 | United | 19 | 81.99 |
| Singapore Airlines | 2 | 88.14 | Cathay Pacific | 30 | 75.03 |
| Delta | 3 | 87.54 | Air China | 38 | 66.55 |
| American Airlines | 6 | 86.2 | China Eastern | 39 | 61.74 |

It should be noted that because Chinese airlines currently have relatively dense flight schedules on major domestic routes, once a flight has a problem, it may cause a series of chain reactions, affecting the travel of thousands of passengers. Some airlines do not prioritize flight delays and lack effective countermeasures. Adopting a passive "wait and see" attitude may not only cause more unnecessary delays but also result in a failed decision in the end. For example, after waiting for three hours, an airline finally decides to cancel the flight, and some passengers are rebooked on a flight departing two hours later. Such an outcome is obviously worse than announcing the cancellation immediately and rebooking passengers on another flight.

Globally, the rapid growth in air passenger numbers in recent years has exceeded the capacity of many major airports. Coupled with abnormal climate changes and increased security incidents, the flight recovery problem has drawn increasing attention from civil aviation authorities and major airlines worldwide. Major Chinese airlines have also placed the automation of flight recovery on their agenda.

The recent incident of a passenger being forcibly removed from a United Airlines flight appears on the surface to be a passenger service management issue, but in essence, it was a consequence of poor flight recovery management. United Airlines urgently dispatched a crew from its Chicago base to avoid a crew shortage at an outstation. Because a crew shortage causing flight disruptions could spread to the entire network, United gave them a very high boarding priority. These were correct decisions and were executed correctly, but at the final stage, the United Airlines staff did not hold the seat "auction" until the last moment, leading to this major incident in the history of civil aviation and causing irreparable significant losses to United Airlines.

In fact, the "difficulty" of the flight recovery problem, besides the complexity of related factors, is mainly due to the timeliness of the recovery plan. After a flight disruption occurs, the sooner the recovery plan is decided and implemented, the better. Under manual adjustment, dispatchers can only consider some basic factors affecting flight safety, and it is difficult to consider the optimization of the global network, let alone passenger itinerary planning or determining the priority of flight recovery based on passenger value information. To give a simplest example: if an aircraft in the flight network malfunctions and requires maintenance, the number of affected flights may not exceed 10. A dispatcher with many years of experience may need tens of minutes or even 1~2 hours to manually adjust the flights. It is conceivable that if a large-scale disruption occurs in the flight network, with dozens or even hundreds of flights affected, expecting a dispatcher to manually complete the adjustment of the entire network within ten minutes or even a few minutes is definitely unrealistic. However, solving the mathematical optimization model using a computer is feasible.

To finally achieve feasibility, two key factors must be addressed: 1. How to create an appropriate mathematical model; 2. How to use a suitable algorithm to quickly solve this mathematical model. The academic community has studied the flight recovery problem for a long time and has made good progress, but the industry still has few practical application solutions. This is because theoretical research is generally limited to limited time and space, and the operational constraints are only a subset of the actual constraints. Such methods are difficult for airline operations control departments to adopt for direct use in production practice. Currently, there are very few products in the world that solve the flight recovery problem. The only product with complete functions that meets various practical needs is Sabre's. This contest problem is designed around these two issues.

In summary, creating an appropriate mathematical model and using effective algorithms to solve it are the keys to solving the flight recovery problem. Currently, the academic community generally uses decomposition methods (e.g., Bender's Decomposition or Column Generation) to solve such integer programming models [1][4], and better algorithms remain to be discovered.

**2. Problem Introduction**

The flight recovery problem is essentially part of the operations recovery problem. In a broad sense, flight recovery is operations recovery, which includes (narrowly defined) flight recovery, crew recovery, and passenger re-accommodation. These three parts are mutually constrained and constitute an overall ultra-large-scale operations research optimization problem. This optimization problem has unimaginable complexity and is beyond the computational capacity of current industrial computers. In actual operations, airlines follow a sequential process: first, flight recovery, then crew recovery based on that, and finally passenger itinerary re-planning to send them to their respective destinations. Accordingly, solving the operations recovery problem using operations research optimization methods also decomposes the large problem into sub-problems in stages [1]: first solve the flight recovery problem, then solve the crew recovery problem and the passenger itinerary re-planning problem.

It should be noted that due to the lack of information interaction, although each sub-problem can achieve local optimality, the overall optimality cannot be guaranteed, and there may even be infeasible solutions. Some scholars have proven that integrating two or three sub-problems into a single mathematical model can yield better quality solutions [4]. Therefore, this contest problem on flight recovery consists of four sub-problems, starting from the most basic single fleet type flight recovery, multi-fleet type recovery, and finally to flight recovery considering passenger itinerary re-planning. To avoid excessive complexity, this problem does not consider crew recovery or passenger itinerary re-planning.

For the flight recovery problem, there are usually three flight adjustment methods: flight delay, aircraft swap, and flight cancellation. Flight delays and aircraft swaps can occur simultaneously.

**Flight Delay**
If a flight delay is chosen, the specific delay time (in minutes) must be given. Usually, airlines have a maximum delay time constraint. In this problem, the maximum flight delay is 5 hours; that is, if a delay exceeds 5 hours, the flight must be canceled. With a decision interval of 10 minutes, a flight has 30 delay options. The cost of flight delay includes not only reduced passenger satisfaction but, more importantly, the possibility that connecting passengers may miss their next flight.

In this problem, the flight time of an aircraft is not affected by delays.

**Aircraft Swap**
Aircraft swap means assigning a flight to a different aircraft than originally planned. For example, according to the plan, Flight 1 connecting to Flight 3 is operated by Aircraft A, and Flight 2 connecting to Flight 4 is operated by Aircraft B. However, due to delay, after completing Flight 1, Aircraft A does not have enough turnaround time to execute Flight 3 on time. Therefore, the dispatcher assigns Flight 3 to Aircraft B and Flight 4 to Aircraft A.

Aircraft swaps do not have to be between identical aircraft. Airlines can assign flights to any other aircraft that meets the constraints. In practice, it is generally assigned to any aircraft within the same fleet family (e.g., A320) or within the same sub-type (e.g., A320-200). Aircraft swap is usually the best flight recovery solution, as long as the minimum aircraft turnaround time is met. However, such opportunities do not always exist.

The aircraft turnaround time refers to the ground time for the same aircraft between completing the previous flight and starting the next flight. In this problem, the minimum aircraft turnaround time is 45 minutes.

**Flight Cancellation**
The meaning of flight cancellation is well known, so the explanation is omitted here. The cost of flight cancellation is obviously the most severe.

**3. Mathematical Model Example**

Below is a fully simplified linear programming model for the flight recovery problem, provided for contestants to understand the problem. Contestants can improve upon this model and introduce the specific objectives and constraints of this problem, such as minimum aircraft turnaround time, flight connections at the start of the recovery period, etc. However, it should be pointed out that there are many modeling approaches (for example, the models in the references are different), and many algorithms can be applied to the same mathematical model. The specific model and algorithm chosen, aiming for a balance among algorithm complexity, solution quality, and model simplicity, are left to the contestants' discretion.

**Figure 2: Time-Space Network** (Describes from time \( t_1 \) at Airport \( a_0 \) via \( f_1 \), arriving at Airport \( a \) at \( t_1 + \text{Fly}_{f_1} \), waiting until time \( t_2 \) to depart, then via \( f_2 \) arriving at Airport \( a_1 \) at \( t_1 + \text{Fly}_{f_2} \))

| Minimize | \( \sum_{f \in F} \text{CancelCost}_f \cdot (1 - x_f) + \sum_{f \in F} \text{DelayCost}_f \cdot \sum_{t \in T_f} (t - \text{Dpt}_f) \cdot x_{ft} \) |
| Constraints | \( x_f = \sum_{t \in T_f} x_{ft}, \forall f \in F \) <br> \( x_{ft} = \sum_{p \in P} x_{ftp}, \forall t \in T, \forall f \in F \) <br> \( y_{atp} = \sum_{f \in F_a^I} \sum_{\text{Dpt}_f \le s < t - \text{Fly}_f} x_{fsp} - \sum_{f \in F_a^O} \sum_{\text{Dpt}_f \le s < t} x_{fsp}, \forall a \in A, \forall t \in T, \forall p \in P, s \in T_f \) |
| Variable Definitions | \( x_f \): 0-1 variable indicating whether flight \( f \) is operated. <br> \( x_{ft} \): 0-1 variable indicating whether flight \( f \) departs at time point \( t \). <br> \( x_{ftp} \): 0-1 variable indicating whether flight \( f \) departs at time point \( t \) operated by aircraft \( p \). <br> \( y_{atp} \): 0-1 variable indicating whether aircraft \( p \) is parked at airport \( a \) at time point \( t \). |
| Parameter Symbols | \( T \): Set of all considered time points on the timeline <br> \( F \): Set of all flights <br> \( A \): Set of all airports <br> \( P \): Set of all aircraft <br> \( T_f \subseteq T \): Set of all allowable departure time points for flight \( f \). <br> \( \text{Dpt}_f \): Earliest allowable departure time point for flight \( f \), \( \text{Dpt}_f = \min\{s: s \in T_f\} \). <br> \( \text{Fly}_f \): Flight time of flight \( f \) <br> \( F_a^I \subseteq F \): Set of all flights arriving at airport \( a \). <br> \( F_a^O \subseteq F \): Set of all flights departing from airport \( a \). <br> \( \text{CancelCost}_f \): Cost of canceling flight \( f \). <br> \( \text{DelayCost}_f \): Cost per minute of delay for flight \( f \). |

The following example illustrates the complexity of this linear programming model. Suppose a sub-type network with \( |P| = 100 \) aircraft needs to execute 600 flights. The maximum delay time is 5 hours, each flight has \( |T_f| = 30 \) delay options, and each delay option can be assigned to any of the 100 aircraft. This roughly gives \( |F| \cdot |T_f| \cdot |P| = 600 \times 30 \times 100 = 1.8 \times 10^6 \) choice variables \( x_{ftp} \). Solving such a 0-1 integer programming problem with millions of choice variables directly using a commercial solver (e.g., CPLEX or GUROBI) is absolutely impossible to guarantee an optimal solution within the allowable time limit. In fact, such a problem could take days or even years to finish. If our flight recovery problem considers multiple sub-types, or reduces the 10-minute delay decision interval to 1 minute (completely flexible delay adjustment), the problem becomes even more complex.

In addition to the time-space network mathematical model above, we can also consider all flights assigned to an aircraft as a valid path and solve it using column generation. This can reduce the large number of decision variables generated by delay times [2].

**4. Contest Problems**

This contest problem has the following requirements and specifications:

1. All times in the attachment are expressed in Unix format, i.e., the number of seconds from 00:00:00 UTC, January 1, 1970. The conversion from Unix time format to general time format can refer to the conversion formula in the Excel table in the attachment, e.g., (((B2/60)/60)/24) + DATE(1970,1,1). In addition, all times are assumed to be UTC international standard time.
2. All flights can only be delayed, not advanced; the earliest departure time cannot be earlier than the originally planned departure time.
3. The flight time of each flight is a constant, i.e., the arrival time minus the departure time in the flight data.
4. Ensure that consecutive flights for each aircraft can be connected end-to-end, i.e., the arrival airport of the previous flight must be the same as the departure airport of the next flight, and the minimum turnaround time between the arrival time of the previous flight and the departure time of the next flight is 45 minutes.
5. The first flight of each aircraft must satisfy the following two conditions: (1) The departure airport of the flight is consistent with the aircraft's starting airport; (2) The departure time of the flight is not earlier than the aircraft's earliest available time.
6. The arrival time of the last flight of each aircraft cannot be later than the aircraft's latest available time.
7. The decision time interval for flight delays is 10 minutes (e.g., assign to aircraft X and depart as planned, assign to aircraft X and delay 10 minutes, assign to aircraft X and delay 20 minutes, assign to aircraft X and delay 30 minutes, and so on). If contestants are capable of finding more flexible delay times through other mathematical models, this assumption can be ignored.
8. The capacity of aircraft parking at airports is not considered. Theoretically, all airports can operate 24 hours a day.
9. Traveling companions are passengers who book together and have identical itineraries. They share the same passenger ID and are treated as a whole, meaning they cannot be split onto different flights.
10. All flights, including those during the closure period of airport OVS, need to consider their delay times. To protect flights as much as possible, avoid canceling flights.
11. Format requirements for submitting data results: In addition to describing how to interpret the results in the paper, contestants must also submit the complete new flight plan as an attachment along with the paper to the designated email address. The submitted new flight plan has the following format requirements:

    (1) Although the input data times are in Unix format, all output data times must be in general format, e.g., 4/22/16 16:15 represents April 22, 2016, 16:15.
    (2) Based on the original flight data format (see below), add columns for "New Aircraft Type", "New Aircraft Tail Number", "New Departure Time", "New Arrival Time", and "Delay Time". The order of columns is shown in the example below. If necessary, contestants can add new columns afterward. If the new departure time and new arrival time are different from the original times, please highlight them in a bright color.
    (3) Place the new flight plan results for Problems 1, 2, 3, and 4 in Sheet1, Sheet2, Sheet3, and Sheet4 of the output Excel workbook, respectively. The file name of this Excel workbook is "C_TeamNumber.xls". The format of each sheet is as shown in the example below:

**Header:**
Flight Unique ID \t Departure Time \t New Departure Time \t Arrival Time \t New Arrival Time \t Departure Airport \t Arrival Airport \t Aircraft Type \t New Aircraft Type \t Aircraft Tail Number \t New Aircraft Tail Number \t Delay Time \t …

In addition, although good algorithm design should consider various possibilities of input data, this contest problem is limited to solving the specific case provided in the attachment.

Due to a blizzard, the management authority decided to close airport OVS between 18:00 and 21:00 on April 22, 2016. During this period, no flights can take off or land at this airport. All flights before this period are in normal status. The airport can resume normal operations immediately after this period. Therefore, all flights originally scheduled to take off or land between 18:00 and 21:00 (excluding 18:00 and 21:00) on that day need to be rescheduled, and their rescheduling may cause further rescheduling of other flights after the closure. Due to runway constraints at OVS airport, the airport can take off a maximum of 5 aircraft and land a maximum of 5 aircraft every 5 minutes. For example, between 21:00 and 21:05 (excluding the time point 21:05), at most 5 departure flights and 5 arrival flights are allowed, with their takeoff and landing times both considered as 21:00; between 21:05 and 21:10 (excluding the time point 21:10), at most 5 departure flights and 5 arrival flights are allowed, with their takeoff and landing times both considered as 21:05; and so on. Other airports do not need to consider runway constraints.

The attachment contains all flight schedules, aircraft, and passenger information for the relevant time period for this airline. Excerpts are provided below for understanding.

**Flight Data (Schedules) Example**

| Flight Unique ID | Departure Time | Arrival Time | Departure Airport | Arrival Airport | Aircraft Type | Aircraft Tail Number | ... |
|---|---|---|---|---|---|---|---|
| 174774150 | 1461341700 | 1461348120 | OVS | LEH | 9 | 41098 | ... |
| 174774124 | 1461351000 | 1461356760 | LEH | OVS | 9 | 41098 | ... |
| 174777506 | 1461393900 | 1461399900 | OVS | FUK | 9 | 41098 | ... |
| 174777482 | 1461403200 | 1461409500 | FUK | OVS | 9 | 41098 | ... |
| 174777574 | 1461413400 | 1461422400 | OVS | KMM | 9 | 41098 | ... |
| 174773996 | 1461325560 | 1461335280 | GAZ | OVS | 9 | 51098 | ... |
| ... | ... | ... | ... | ... | ... | ... | ... |

**Aircraft Data Example**

| Aircraft Tail Number | Aircraft Type | Earliest Available Time | Latest Available Time | Starting Airport | Number of Seats | ... |
|---|---|---|---|---|---|---|
| 41098 | 9 | 1461333600 | 1461426000 | OVS | 87 | ... |
| 51098 | 9 | 1461325560 | 1461426000 | GAZ | 87 | ... |
| 32098 | 9 | 1461330660 | 1461445800 | VOR | 87 | ... |
| 42098 | 9 | 1461302220 | 1461424200 | OVS | 87 | ... |
| 82098 | 9 | 1461326400 | 1461428400 | OVS | 87 | ... |
| 23098 | 9 | 1461330000 | 1461444600 | QSM | 87 | ... |
| 14098 | 9 | 1461326820 | 1461428700 | OVS | 87 | ... |
| 44098 | 9 | 1461325620 | 1461423900 | OVS | 87 | ... |
| 64098 | 9 | 1461323880 | 1461482400 | OVS | 87 | ... |
| 15098 | 9 | 1461326220 | 1461510000 | OVS | 87 | ... |
| 75098 | 9 | 1461323700 | 1461445800 | OVS | 87 | ... |
| ... | ... | ... | ... | ... | ... | ... |

**Passenger Data (Paxinfo) Example**

| Passenger ID | Flight Unique ID | Number of Traveling Companions |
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

If a passenger ID corresponds to multiple records, it means that passenger ID is taking multiple connecting flights. For example, passenger ID 1 takes flights 174777880 and 174781120. If a passenger ID corresponds to only one record, it means that passenger ID only takes one direct flight. These data are only used to solve Question 4.

**Airport Closure Data (Airportclosures) Example**

| Airport | Closure Start Time | Closure End Time |
|---|---|---|
| OVS | 1461348000 | 1461358800 |

**Problem 1:** Without considering passenger information, how to re-plan the flight schedule for aircraft type 9 (ignoring other types), develop a departure timetable (specify delay minutes), so that flights originally scheduled for type 9 are canceled as little as possible while minimizing the total delay time of all flights of type 9? Reference [3] may be used for this problem.

**Problem 2:** Without considering passenger information, assume that all aircraft of the same type have the same passenger capacity, and there is no cost for adjusting flights within the same type, but there is a cost for adjusting flights between different types. For example, aircraft DIBPV belongs to the 320 type, and aircraft COBPV belongs to the 321 type. Flight 174774110 was originally assigned to aircraft DIBPV. If flight 174774110 is reassigned to aircraft COBPV, an additional cost is incurred. Assume this additional cost is equivalent to a 30-minute delay of the flight (if swap and delay occur simultaneously, the costs are cumulative). Under such assumptions, how to re-plan aircraft flights (including all flights of all types), develop a departure timetable (specify delay minutes) to minimize the cancellation of originally planned flights while minimizing the total delay time of all flights?

**Problem 3:** Further consider aircraft passenger capacity. Assume that the cost of adjusting flights between different types includes not only the 30-minute delay cost of the flight itself but also the cost of passengers who cannot board due to capacity mismatch (still not considering passenger connecting information, i.e., assume all passenger itineraries are direct, and assume all flights have 100% load factor). For example, aircraft DIBPV has a capacity of 140 passengers, and COBPV has a capacity of 170 passengers. If a flight originally assigned to COBPV is reassigned to DIBPV, 30 passengers will be unable to board due to lack of seats. However, if a flight originally assigned to DIBPV is reassigned to COBPV, there is no such issue. Assume that the cost of one passenger not boarding is equivalent to a 2-hour delay for that passenger. How should flights be re-planned to minimize the total passenger delay time?

**Problem 4:** Based on Problem 2, assume there is no cost for adjusting flights between different types. The passenger data provides itinerary information, including passenger ID, number of traveling companions, and corresponding flights. For each passenger itinerary, the minimum connection time between consecutive flights is 45 minutes. For example, flight 174778458 on the 23rd (02:05 JOG—03:00 OVS) and flight 174777524 on the 23rd (05:50 OVS—08:10 XVS) have a connection time of 2 hours 50 minutes. The passenger delay is calculated based on the planned arrival time at the final destination. For example, for passenger ID 6, the planned arrival time at XVS is 08:10 on the 23rd. If they arrive no later than that time, the delay is 0. If they arrive at XVS at 08:40 on the 23rd, the delay is 30 minutes. Considering the number of traveling companions for passenger ID 6 is 8, the total delay is 8 * 30 = 240 minutes. If passenger ID 6 ultimately cannot reach the destination, it is considered equivalent to a total delay of 8 * 24 hours. How should flights be re-planned to minimize total passenger delay time? If a flight number corresponding to a passenger ID cannot be found in the flight schedule, that passenger does not need to be considered. If a flight has no corresponding passenger information, it can be assumed that the flight currently has no passengers, so delaying that flight incurs no cost.

**References**
[1] Jon D. Petersen, Gustaf Sölveling, John-Paul Clarke, Ellis L. Johnson, and Sergey Shebalov (2012). An Optimization Approach to Airline Integrated Recovery. Transportation Science, 46(4), 482-500.
[2] J. M. Rosenberger, E. L. Johnson, G. L. Nemhauser (2003). Rerouting Aircraft for Airline Recovery. Transportation Science, 37(4), 408–421.
[3] Ahmad I. Z. Jarrah, Gang Yu, Nirup Krishnamurthy, and Ananda Rakshit (1993). A Decision Support Framework for Airline Flight Cancellations and Delays. Transportation Science, 27(3), 266-280.
[4] Stephen J. Maher (2015). Solving the Integrated Airline Recovery Problem Using Column-and-Row Generation. Transportation Science, 50(1), 216-237.