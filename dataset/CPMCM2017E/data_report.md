<output>
Appendix 1: Node Coordinate Information of Elements
Filename: {problem_dir}/data/attachment1_name_and_location_coordinates.xls
Sheet1:
sheet_name: `Sheet1`
Example of the first 6 rows of data:
Element ID	X coordinate (unit: km)	Y coordinate (unit: km)
D1	121	8
D2	193	137

Z01	205	92
Z02	159	62

Appendix 2: Document where the results of Problem 1 are required to be stored
Filename: {problem_dir}/data/attachment2_result_of_problem1.xls
Sheet1:
sheet_name: `Sheet1`
Example of storage format requirements:
Launch Vehicle ID	Standby Zone ID	Departure Time	Road Node ID	Arrival Time	Departure Time	Road Node ID	Arrival Time	Departure Time	……
A01	D1								
A02	D1								

Appendix 3:
Filename: "{problem_dir}/data/map.json"
Structure:
{
  "nodes":[{"id":str, "type":str}], 
  "roads":[{"from":str, "to":str, "type":str}],
  "launch_site_links":[{"launch_site":str, "node":str}], 
  "reloading_zones":[str],
  "standby_zones":[str],
  "main_roads":[[str], [str]]
}
The nodes field is a list, each element is {"id": "", "type": ""}. Nodes with type "road" are J01~J62, type "launch" are F01~F60, type "reload" are Z01~Z06, type "standby" are D01~D02.
The roads field is a list, each element is {"from":"", "to":"", "type":""}. The values of from and to include any node, and type includes main (main roads) and normal (other roads).
launch_site_links is a list, providing the adjacency relationships between launch points and road nodes.
reloading_zones is a list, providing the list of reload zone nodes.
standby_zones is a list, providing the list of standby zone nodes.
main_roads is a list, providing two lists describing the sequences of main road nodes.
</output>