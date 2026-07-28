# Problem B: Dynamic Scheduling Strategy for Intelligent RGV

Figure 1 is a schematic diagram of an intelligent machining system, consisting of 8 Computer Numerical Control (CNC) machine tools, one Rail Guide Vehicle (RGV), one straight RGV track, one loading conveyor belt, one unloading conveyor belt, and other auxiliary equipment. The RGV is an unmanned intelligent vehicle that can move freely on a fixed track. It automatically controls its movement direction and distance according to instructions, and is equipped with a robotic arm, two mechanical grippers, and a material cleaning tank, capable of performing tasks such as loading/unloading and cleaning materials (see Appendix 1).

The information in Figure 1 has been rewritten in text form and no longer relies on the original image file. The system layout, CNC numbering distribution, and operation procedure are provided in [system_layout.md](system_layout.md).

For the following three specific scenarios:

(1) Material processing operation with a single process, where each CNC is equipped with the same tool, and materials can be processed on any CNC;  
(2) Material processing operation with two processes, where the first and second processes of each material are sequentially processed by two different CNCs;  
(3) CNC may malfunction during processing (according to statistics, the probability of failure is about $1\%$), and the time for each fault repair (manual handling, unfinished materials are scrapped) ranges from $10$ to $20$ minutes. After the fault is cleared, the CNC immediately rejoins the operation sequence. The scenarios for both single-process and two-process material processing operations need to be considered separately.

Your team is required to complete the following two tasks:

Task 1: Conduct research on the general problem and develop a dynamic scheduling model for the RGV along with a corresponding solution algorithm.

Task 2: Use the three sets of system operation parameters from Table 1 to test the practicality of the model and the effectiveness of the algorithm, provide the RGV scheduling strategy and the system's operational efficiency, and fill the specific results into the Excel table in Appendix 2.

The original image/table of Table 1 has been converted into a structured data file and no longer relies on embedded HTML or images. The three sets of system operation parameters are provided in [system_operation_parameters.csv](system_operation_parameters.csv), with time units in seconds.

Note: Each shift operates continuously for 8 hours.  
Appendix 1: Composition and operation procedure of the intelligent machining system.

Appendix 2: Excel table for model validation results (the complete electronic table is submitted as an attachment in the supporting materials).
