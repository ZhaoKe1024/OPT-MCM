<output>
Attachment 1: Completed Project Task Data
file_name: {problem_dir}/data/Attachment1-Completed_project_task_data.xls
Attachment 1 contains the task data of a completed project, including the location, pricing, and completion status of each task ("1" indicates completed, "0" indicates not completed);
Data example:
Task Number	Task GPS Latitude	Task GPS Longitude	Task Price	Task Completion Status
A0001	22.56614225	113.9808368	66	0
A0002	22.68620526	113.9405252	65.5	0
A0003	22.57651183	113.957198	65.5	1

Attachment 2: Member Information Data
file_name: {problem_dir}/data/Attachment2-Member_information_data.xlsx
Attachment 2 contains member information data, including the member's location, credit score, task booking start time and booking limit determined by their credit score. In principle, the higher a member's credit score, the earlier they can start selecting tasks and the larger their quota (task allocation is actually based on the proportion of the booking limit);
Data example:
Member Number	Member Location (GPS)	Task Booking Limit	Booking Start Time	Credit Score
B0001	22.947097 113.679983	114	6:30:00	67997.3868
B0002	22.577792 113.966524	163	6:30:00	37926.5416
B0003	23.192458 113.347272	139	6:30:00	27953.0363
B0004	23.255965 113.31875	98	6:30:00	25085.6986

Attachment 3: New Project Task Data
file_name: {problem_dir}/data/Attachment3-New_project_task_data.xls
Attachment 3 contains the task data of a new inspection project, with only the location information of the tasks.
Data example:
Task Number	Task GPS Latitude	Task GPS Longitude
C0001	22.73004117	114.2408795
C0002	22.72704287	114.2996199
C0003	22.70131065	114.2336007
C0004	22.73235925	114.2866672
</output>