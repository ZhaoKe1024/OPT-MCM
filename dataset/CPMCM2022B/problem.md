<output>
**Problem B of the 2022 China Graduate Mathematical Contest in Modeling (Huawei Problem)**

# **Square Component Batch Optimization Problem**

## **I. Background**

Smart manufacturing has been designated as the main direction of "Made in China 2025". Personalized customization, shorter product and system life cycles, and interconnected service models have become key competitive points for enterprises undergoing smart manufacturing transformation. Taking products in discrete industries as examples, such as electronic devices, automobiles, aerospace components, etc., these products rely on mechanical design, can be processed separately, flexibly assembled, and come in a wide variety of similar product types. For such products, customer demands are difficult to enumerate, order scales are hard to predict, and product quality requirements are extremely high. The "personalized customization" service model thus requires enterprises to have efficient and fast demand analysis and product design capabilities, flexible and lean production processes, and complete and refined full-process production management and control capabilities.

Square component products (also known as panel-type products) are a category of products assembled from several panel-type fittings after flat processing, with板材 (panel/board) as the primary raw material. Common manufacturers of square component products, such as those in 3C (computing, communication, consumer electronics), panel furniture, glass, sheet metal parts, etc., mostly adopt "multi-variety, small-batch" personalized customized production. Due to the large number of orders, production organization usually adopts a mode of "order batching + batch production + order sorting". Order batching is used to achieve batch cutting, improving raw material utilization, and after processing, products are sorted according to different customer orders.

In the above personalized customization production mode, **order batching** and **layout optimization** are crucial. **Order batching** involves combining different orders into several batches to realize batch production. When batching mass orders of small quantity, many varieties, and large scale, if the batch size is too small, material utilization is low and production efficiency is low; if the batch size is too large, material utilization may increase, but order delivery times cannot be guaranteed, order sorting difficulty increases, production efficiency decreases, and buffer capacity may be insufficient causing congestion, etc. The contradiction between personalization and production efficiency needs to be resolved.

Layout optimization is essentially a cutting stock problem (also called a cutting and packing problem). The optimization objective is to rationally plan the layout of square components on the sheet to reduce material waste during cutting and simplify the cutting process. This problem is a combinatorial optimization problem with high computational complexity and an important branch of operations research. Cutting, as the first step in the production chain of products and parts in many manufacturing enterprises, consumes considerable materials and resources. How to improve material utilization and reduce raw material consumption is a key issue enterprises must address to reduce resource and energy waste and fulfill environmental responsibilities.

## **II. Problem Description**

**Order Batching Problem**: Considering constraints such as order delivery dates, equipment capacity load, storage capacity, material utilization, production efficiency, and production process constraints, perform batching optimization on production orders. Orders with the same material, similar delivery dates, and similar processes are arranged in the same production batch. Through order batching optimization, delivery dates are guaranteed, raw material utilization is improved, and equipment production efficiency is increased. For ease of data processing and to reflect the essence of the problem, all orders in this competition have the same delivery date, so no distinction is made. A batch is defined as a set of orders that completes all tasks of several orders and contains no incomplete order tasks.

**Cutting Stock Optimization Problem (also called Layout Optimization Problem)**: Based on the dimensions and quantities of square components within the same production batch, select the specifications and quantities of raw sheets for cutting layout optimization to maximize sheet raw material utilization. According to the process requirements of the cutting operation, the layout plan must satisfy the "guillotine cut" constraint (any straight cut must ensure the sheet can be separated; in other words, each straight cut divides the sheet into two pieces). The cutting stock optimization problem is a square component layout optimization problem on panels under the "guillotine cut" constraint.

Considering different cutting process methods, there are guillotine cuts and non-guillotine cuts. Guillotine cuts can be further subdivided into exact and non-exact methods (involving the number of cutting stages). There are three main types of three-stage layout patterns: three-stage non-exact (3NE), three-stage exact (3E), and three-stage homogeneous (3H). Among these, 3E and 3H layout patterns can cut square components to exact dimensions within three stages, so both are exact layout patterns. In the 3NE layout pattern, some square components require an additional fourth stage of cutting to meet specification size requirements.

The information from Figures 1 to 3 has been converted into text descriptions and no longer relies on image files. See [Illustration_Description.md](Illustration_Description.md). It includes:
- The difference between guillotine and non-guillotine cuts;
- The meanings of the three three-stage layout patterns: `3NE`, `3E`, `3H`;
- Definitions of the three cutting modules: `stripe`, `stack`, `item`.

Due to different numbers of stages, different literature may use different terms for each cutting stage. For ease of understanding and unified expression, English terms are used to describe key stage modules. In actual cutting, the first cut may be perpendicular to the long edge or perpendicular to the short edge; the illustration description provides a hierarchy definition under one direction.

Since common stages are at most 3-4, take the three-stage cutting method as an example (Figure 3). The first stage horizontal cut generates modules called stripes (e.g., Stripe1, Stripe2); the second stage vertical cut generates modules called stacks (e.g., Stripe1 is further cut into Stack1, Stack2, Stack3); the third stage horizontal cut generates modules called items (e.g., Stack1 is further cut into Item1, Item2, Item3).

## **III. Problems**

This competition consists of two sub-problems. The constraints of the second sub-problem are based on and compatible with those of the first sub-problem, but the data provided for the two sub-problems are independent. If concept definitions and process descriptions differ from industry practice, the definitions in this competition shall prevail. This problem assumes:

1. Only guillotine cuts (straight cuts, cutting direction perpendicular to one edge of the sheet, ensuring each straight cut separates the sheet into two pieces) are considered.
2. The number of cutting stages does not exceed 3, and the cutting direction within the same stage is the same.
3. The layout pattern is exact.
4. It is assumed that there is only one specification of raw sheet and the quantity is sufficient.
5. The layout plan does not need to consider the kerf width (i.e., the width of the cutting gap) effect.

**<u>Sub-problem 1</u>**: Layout optimization problem. A mixed integer programming model is required to minimize the amount of sheet material used while satisfying production order requirements and relevant constraints.

Constraints:
1. The width (or length) of items within the same stack should be the same.
2. The final cut items are complete and not spliced.

This sub-problem requires programming. Use Dataset A as input. Output requirements are specified in Section V.

**<u>Sub-problem 2</u>**: Order batching problem. A mixed integer programming model is required to batch all orders in Dataset B, then perform independent layout for each batch, while satisfying order requirements and relevant constraints to minimize the amount of raw sheet material used.

Based on the constraints of Sub-problem 1, further requirements:
1. Each order appears in exactly one batch.
2. Only items of the same material in each batch can be laid out on the same raw sheet.
3. To ensure rapid processing flow, the total number of items in each batch cannot exceed a limit.
4. Due to factory capacity constraints, the total area of items in each batch cannot exceed a limit.

This sub-problem requires programming. Use Dataset B as input. Output requirements are specified in Section V.

## **IV. Input Data Description**

Each set of input data consists of two parts: input parameters (see below) and item data (to be downloaded separately). Only the format description is provided here.

1. Input parameters:

- Maximum number of items per batch: max\_item\_num = 1000
- Maximum total area of items per batch: max\_item\_area = 250 (m²)
- Plate length: plate\_length = 2440 (mm)
- Plate width: plate\_width = 1220 (mm)

2. Item data format

| Field Name | Meaning | Example |
| --- | --- | --- |
| `item_id` | Item serial number | `0` |
| `item_material` | Material | `JL-18-E0` |
| `item_num` | Quantity | `1` |
| `item_length` | Length (mm) | `553` |
| `item_width` | Width (mm) | `60` |
| `item_order` | Order number | `CR02707168` |

3. Datasets:

- Dataset A: Located in `Data_Files/Subproblem1-DatasetA/`, including `dataA1.csv` to `dataA5.csv`.
- Dataset B: Located in `Data_Files/Subproblem2-DatasetB/`, including `dataB1.csv` to `dataB5.csv`.

## **V. Submission Requirements**

Contestants must submit a paper report in the required format according to the competition rules. Additionally, this problem has the following requirements:

1. Establish a complete mathematical model

1. All variables and parameters used in the model must be clearly explained. Variables are generally represented by a single lowercase English letter; parameters can be Greek letters or English strings with the first letter capitalized, but should be as concise as possible; subscripts should only use single lowercase English letters where possible. For simplicity and readability, variables may have auxiliary notations such as prime ( ′ ), overbar ( ̄ ), etc.
2. All variables, parameters, and notations must be consistent throughout the text.

2. Design a solution algorithm based on the model

1. Model and algorithm are two independent concepts. The submitted paper must analyze the characteristics of the mathematical model, including model scale, structure, ease of solution, etc.
2. The algorithm must be designed based on the characteristics of the mathematical model. The paper needs to explain the rationality of the algorithm, including ease of implementation, complexity estimation, and runtime analysis. If a practical algorithm is used, its rationale must be explained.
3. The description of the model algorithm must be logically rigorous, clearly structured, and easy to understand.

3. Write program algorithm and solve using given data

1. Programming can be done using high-level languages or scripting languages according to one's expertise, or a combination of multiple methods. Solvers can be commercial, open-source, or self-developed, chosen by the contestant based on their own situation.
2. The program must be modular, goal-oriented, and clearly commented.
3. Contestants need to introduce the program and data structure in the appendix of the report.

4. The paper report must explicitly include the following data and layout effect diagrams (if two layout plans are the same, only an additional quantity description is needed). Authors are also welcome to use other charts to describe experimental results, but they should be simple, clear, well-lined, distinct in color, focused, with appropriate annotations.

| Result Indicator [Note] | Sub-problem 1 | Sub-problem 2 |
| --- | --- | --- |
| Sheet utilization rate | Required | Required |

[Note]: Sheet utilization rate = sum of item areas / sum of used raw sheet areas

5. This problem also requires submitting the calculated results from the program, as well as the following two text files:

1. Layout plan: Using the lower-left corner of the raw sheet as the coordinate origin, describe the position distribution of items in a coordinate system to reproduce the layout plan. Submit as a file named `cut_program.csv`. Output data format is as follows:

| Sheet Material | Sheet Sequence No. | Item ID | Item X Coordinate | Item Y Coordinate | Item X Dimension | Item Y Dimension |
| --- | --- | --- | --- | --- | --- | --- |
| `5-0218S` | `0` | `3` | `0` | `0` | `646.5` | `148` |

2. Batching plan: Output batching results (including the layout plan for each batch). Add a batch number column to the item data. Submit as a file named `sum_order.csv`. Output data format is as follows:

| Batch Sequence No. | Sheet Material | Sheet Sequence No. | Item ID | Item X Coordinate | Item Y Coordinate | Item X Dimension | Item Y Dimension |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `0` | `5-0218S` | `0` | `3` | `0` | `0` | `646.5` | `148` |

## **References**

1. Silva E, Alvelos F, Valério de Carvalho J M. An integer programming model for two-and three-stage two-dimensional cutting stock problems [J]. European Journal of Operational Research, 2010, 205(3): 699-708.
2. Cui Y D, Huang B X. Reducing the number of cuts in generating three-staged cutting patterns [J]. European Journal of Operational Research, 2012, 218: 358-365.
3. Puchinger J, Raidl G R. Models and algorithms for three-stage two-dimensional bin packing [J]. European Journal of Operational Research, 2007, 183(3): 1304-1327.
</output>