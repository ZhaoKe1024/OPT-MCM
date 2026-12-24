# 数学建模数据分析报告：B 题“穿越沙漠”

## 1. 数据概述

### 1.1 附件数据整体描述
本题（B 题）的核心在于构建一个基于离散时间步长（天）和离散空间节点（区域）的优化决策模型。虽然题目文本提供了详细的规则逻辑，但具体的求解依赖于附件中提供的**地图拓扑结构**、**关卡参数设定**以及**天气序列**。

根据题目描述及常规数学建模竞赛的数据提供方式，附件数据主要包含以下几类核心信息：
1.  **地图拓扑数据**：定义区域（起点、终点、矿山、村庄、普通沙地）及其相邻关系。
2.  **关卡参数数据**：针对六个不同关卡（第一关至第六关）的具体设定，包括初始资金、负重上限、基础消耗量、基础收益、基准价格、总天数限制等。
3.  **天气序列数据**：针对已知天气的关卡（第一、二、五关），提供整个游戏时段内每天的天气状况（晴朗、高温、沙暴）。

# 数据预览
## 附件.md

# 第一关
穿越沙漠游戏地图，包含起点、终点、村庄（区域15）、矿山（区域12）及编号1-27的区域节点

地图的拓扑结构：
{problem_dir}/数据文件/img_2b941cd5bab4.json
其中内容结构示例：
{
    "nodes": [i1, i2, ...],
    "edges"[
        [i_j1, i_j2],[],[],...
    ],
    "special_nodes": {
        "start": 1,
        "end": 27,
        "village": 15,
        "mine": 12
    },
    "notes": "根据注1，相邻定义为有公共边界；图中区域12标注'矿山 12'，区域15标注'村庄 15'，区域1标注'起点'，区域27标注'终点'"
}

参数设定：  

<table><tr><td colspan="2">负重上限</td><td>1200千克</td><td>初始资金</td><td colspan="2">10000元</td></tr><tr><td colspan="2">截止日期</td><td>第30天</td><td>基础收益</td><td colspan="2">1000元</td></tr><tr><td rowspan="2">资源</td><td rowspan="2">每箱质量
（千克）</td><td rowspan="2">基准价格
（元/箱）</td><td colspan="3">基础消耗量（箱）</td></tr><tr><td>晴朗</td><td>高温</td><td>沙暴</td></tr><tr><td>水</td><td>3</td><td>5</td><td>5</td><td>8</td><td>10</td></tr><tr><td>食物</td><td>2</td><td>10</td><td>7</td><td>6</td><td>10</td></tr></table>

天气状况：  

<table><tr><td>日期</td><td>1</td><td>2</td><td>3</td><td>4</td><td>5</td><td>6</td><td>7</td><td>8</td><td>9</td><td>10</td></tr><tr><td>天气</td><td>高温</td><td>高温</td><td>晴朗</td><td>沙暴</td><td>晴朗</td><td>高温</td><td>沙暴</td><td>晴朗</td><td>高温</td><td>高温</td></tr><tr><td>日期</td><td>11</td><td>12</td><td>13</td><td>14</td><td>15</td><td>16</td><td>17</td><td>18</td><td>19</td><td>20</td></tr><tr><td>天气</td><td>沙暴</td><td>高温</td><td>晴朗</td><td>高温</td><td>高温</td><td>高温</td><td>沙暴</td><td>沙暴</td><td>高温</td><td>高温</td></tr><tr><td>日期</td><td>21</td><td>22</td><td>23</td><td>24</td><td>25</td><td>26</td><td>27</td><td>28</td><td>29</td><td>30</td></tr><tr><td>天气</td><td>晴朗</td><td>晴朗</td><td>高温</td><td>晴朗</td><td>沙暴</td><td>高温</td><td>晴朗</td><td>晴朗</td><td>高温</td><td>高温</td></tr></table>

# 第二关
六边形网格沙漠地图，含起点、终点、矿山、村庄及编号区域

地图拓扑结构：
{problem_dir}/数据文件/img_dde0668ce59c.json
结构如上面第一关示例。

参数设定：  

<table><tr><td colspan="2">负重上限</td><td>1200千克</td><td>初始资金</td><td colspan="2">10000元</td></tr><tr><td colspan="2">截止日期</td><td>第30天</td><td>基础收益</td><td colspan="2">1000元</td></tr><tr><td rowspan="2">资源</td><td rowspan="2">每箱质量
（千克）</td><td rowspan="2">基准价格
（元/箱）</td><td colspan="3">基础消耗量（箱）</td></tr><tr><td>晴朗</td><td>高温</td><td>沙暴</td></tr><tr><td>水</td><td>3</td><td>5</td><td>5</td><td>8</td><td>10</td></tr><tr><td>食物</td><td>2</td><td>10</td><td>7</td><td>6</td><td>10</td></tr></table>

天气状况：  

<table><tr><td>日期</td><td>1</td><td>2</td><td>3</td><td>4</td><td>5</td><td>6</td><td>7</td><td>8</td><td>9</td><td>10</td></tr><tr><td>天气</td><td>高温</td><td>高温</td><td>晴朗</td><td>沙暴</td><td>晴朗</td><td>高温</td><td>沙暴</td><td>晴朗</td><td>高温</td><td>高温</td></tr><tr><td>日期</td><td>11</td><td>12</td><td>13</td><td>14</td><td>15</td><td>16</td><td>17</td><td>18</td><td>19</td><td>20</td></tr><tr><td>天气</td><td>沙暴</td><td>高温</td><td>晴朗</td><td>高温</td><td>高温</td><td>高温</td><td>沙暴</td><td>沙暴</td><td>高温</td><td>高温</td></tr><tr><td>日期</td><td>21</td><td>22</td><td>23</td><td>24</td><td>25</td><td>26</td><td>27</td><td>28</td><td>29</td><td>30</td></tr><tr><td>天气</td><td>晴朗</td><td>晴朗</td><td>高温</td><td>晴朗</td><td>沙暴</td><td>高温</td><td>晴朗</td><td>晴朗</td><td>高温</td><td>高温</td></tr></table>

# 第三关
穿越沙漠游戏地图，包含起点、终点、矿山、村庄（编号2,3,5,6,7,8,10,11,12）及区域编号1-13

地图结构拓扑：
{problem_dir}/数据文件/img_6d067bae6b9d.json
结构如上面第一关示例。

参数设定：  

<table><tr><td colspan="2">负重上限</td><td>1200千克</td><td>初始资金</td><td colspan="2">10000元</td></tr><tr><td colspan="2">截止日期</td><td>第10天</td><td>基础收益</td><td colspan="2">200元</td></tr><tr><td rowspan="2">资源</td><td rowspan="2">每箱质量
（千克）</td><td rowspan="2">基准价格
（元/箱）</td><td colspan="3">基础消耗量（箱）</td></tr><tr><td>晴朗</td><td>高温</td><td>沙暴</td></tr><tr><td>水</td><td>3</td><td>5</td><td>3</td><td>9</td><td>10</td></tr><tr><td>食物</td><td>2</td><td>10</td><td>4</td><td>9</td><td>10</td></tr></table>

天气状况：玩家仅知道当天的天气状况，但已知10天内不会出现沙暴天气。


# 第四关
穿越沙漠游戏地图，5×5网格状区域，编号1-25
 
地图结构拓扑：
{problem_dir}/数据文件/img_21de57ae9c6b.json
结构如上面第一关示例。

参数设定：  

<table><tr><td colspan="2">负重上限</td><td>1200千克</td><td>初始资金</td><td colspan="2">10000元</td></tr><tr><td colspan="2">截止日期</td><td>第30天</td><td>基础收益</td><td colspan="2">1000元</td></tr><tr><td rowspan="2">资源</td><td rowspan="2">每箱质量
（千克）</td><td rowspan="2">基准价格
（元/箱）</td><td colspan="3">基础消耗量（箱）</td></tr><tr><td>晴朗</td><td>高温</td><td>沙暴</td></tr><tr><td>水</td><td>3</td><td>5</td><td>3</td><td>9</td><td>10</td></tr><tr><td>食物</td><td>2</td><td>10</td><td>4</td><td>9</td><td>10</td></tr></table>

天气状况：玩家仅知道当天的天气状况，但已知30天内较少出现沙暴天气。

# 第五关
穿越沙漠游戏地图，包含起点、终点、矿山、村庄（编号2,5,6,8,10,11,12）及中间区域，共13个区域节点

地图结构拓扑：
{problem_dir}/数据文件/img_580b39bcbce0.json
结构如上面第一关示例。

玩家个数：  $n = 2$

参数设定：  

<table><tr><td colspan="2">负重上限</td><td>1200千克</td><td>初始资金</td><td colspan="2">10000元</td></tr><tr><td colspan="2">截止日期</td><td>第10天</td><td>基础收益</td><td colspan="2">200元</td></tr><tr><td rowspan="2">资源</td><td rowspan="2">每箱质量
（千克）</td><td rowspan="2">基准价格
（元/箱）</td><td colspan="3">基础消耗量（箱）</td></tr><tr><td>晴朗</td><td>高温</td><td>沙暴</td></tr><tr><td>水</td><td>3</td><td>5</td><td>3</td><td>9</td><td>10</td></tr><tr><td>食物</td><td>2</td><td>10</td><td>4</td><td>9</td><td>10</td></tr></table>

天气状况：  

<table><tr><td>日期</td><td>1</td><td>2</td><td>3</td><td>4</td><td>5</td><td>6</td><td>7</td><td>8</td><td>9</td><td>10</td></tr><tr><td>天气</td><td>晴朗</td><td>高温</td><td>晴朗</td><td>晴朗</td><td>晴朗</td><td>晴朗</td><td>高温</td><td>高温</td><td>高温</td><td>高温</td></tr></table>

# 第六关
穿越沙漠游戏地图，5×5网格状区域，含起点(1)、终点(25)、村庄(14)、矿山(18)及编号1-25的区域节点

地图结构拓扑：
{problem_dir}/数据文件/img_545cecea31db.json
结构如上面第一关示例。

玩家个数：  $n = 3$

参数设定：  

<table><tr><td colspan="2">负重上限</td><td>1200千克</td><td>初始资金</td><td colspan="2">10000元</td></tr><tr><td colspan="2">截止日期</td><td>第30天</td><td>基础收益</td><td colspan="2">1000元</td></tr><tr><td rowspan="2">资源</td><td rowspan="2">每箱质量
（千克）</td><td rowspan="2">基准价格
（元/箱）</td><td colspan="3">基础消耗量（箱）</td></tr><tr><td>晴朗</td><td>高温</td><td>沙暴</td></tr><tr><td>水</td><td>3</td><td>5</td><td>3</td><td>9</td><td>10</td></tr><tr><td>食物</td><td>2</td><td>10</td><td>4</td><td>9</td><td>10</td></tr></table>

天气状况：玩家仅知道当天的天气状况，但已知30天内较少出现沙暴气候。

## 5. 代码实现建议
将上述数据硬编码到问题或代码里面，然后在代码中读取地图的拓扑结构json文件。
