附件1 要素的节点坐标信息
文件名：{problem_dir}/数据文件/附件1_相关的要素名称及位置坐标数据.xls  
sheet1:
sheet_name: `Sheet1`
数据前6行示例：
要素编号	X坐标（单位：km）	Y坐标（单位：km）
D1	121	8
D2	193	137
        
Z01	205	92
Z02	159	62


附件2 问题1的结果被要求存储到的文档
文件名：{problem_dir}/数据文件/附件2_问题1的结果.xls
sheet1:
sheet_name: `Sheet1`
存储格式要求示例：
发射车编号	待机地域编号	出发时刻	道路节点编号	到达时刻	离开时刻	道路节点编号	到达时刻	离开时刻	……
A01	D1								
A02	D1								


附录3：
文件名："{problem_dir}/数据文件/map.json"
结构为：
{
  "nodes":[{"id":str, "type":str}], 
  "roads":[{"from":str, "to":str, "type":str}],
  "launch_site_links":[{"launch_site":str, "node":str}], 
  "reloading_zones":[str],
  "standby_zones":[str],
  "main_roads":[[str], [str]]
}
nodes字段为列表，元素为{"id": "", "type": ""}，type为"road"的为 J01~J62, type为"launch"的为F01~F60, type为"reload"的为Z01~Z06，type为"standby"的为D01~D02。
roads字段为列表，元素为{"from":"", "to":"", "type":""}， from和to的值包含任意节点，type包含main（主干道）和normal（其他道路。）。
launch_site_links为列表，给出了发射点位和道路节点的邻接关系。
reloading_zones为列表，给出了转载地域节点列表。
standby_zones 为列表，给出了待机地域的节点列表。
main_roads 为列表，给出了两个列表描述的主干道节点序列。
