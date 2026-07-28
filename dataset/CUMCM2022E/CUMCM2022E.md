Problem E: Production Arrangement for Small-Batch Materials

An electronics manufacturing company faces the following problem: In the production of multiple varieties of small-batch materials, the actual demand for materials cannot be known in advance. The company hopes to use mathematical methods to analyze existing historical data, establish mathematical models, and assist the enterprise in rationally arranging material production.

**Problem 1** Please analyze the historical data in the attachment, select 6 types of materials that should be given priority attention (considering factors such as the frequency of material demand occurrence, quantity, trends, and sales unit price), establish a weekly demand forecasting model for the materials (i.e., using the week as the basic time unit to predict the weekly demand for materials, see Appendix (1)), and evaluate the forecasting model using historical data.

**Problem 2** If production is arranged based on the predicted values of material demand, it may lead to large inventories or frequent shortages, causing economic and reputational losses to the company. The company hopes to comprehensively consider factors such as predicted demand values, demand characteristics, inventory levels, and shortages to arrange production more rationally.

Please provide a method for formulating a production plan. Starting from week 101 (see Appendix (1)), at the beginning of each week, formulate the weekly material production plan (see Appendix (2)) and arrange production until week 177, such that the average service level is no less than 85% (see Appendix (3)). Assume that materials planned for production in the current week can only be used in the following week and beyond. To facilitate uniform calculation of results, further assume that inventory and shortage at the end of week 100 are both zero, and that the planned production quantity for week 100 is exactly equal to the actual demand in week 101.

Select one material from the 6 materials chosen in Problem 1, and fill in the planned production quantities, actual demand, inventory, shortage (see Appendix (4)), and service level for weeks 101-110 in the format of Table 1, and place it in the main text.

Table 1: Production Plan, Actual Demand, Inventory, Shortage, and Service Level for Material XXXX from Week 101 to 110  

The original Table 1 in the image is only for illustrating the submission format. It has been converted into a structured template that can be directly filled: [Table1_101_110_week_production_plan_template.csv](./表1_101_110周生产计划模板.csv). This file expands row by row from week 101 to 110, retaining five result fields: Production Plan, Actual Demand, Inventory, Shortage, and Service Level.

Please fill the complete calculation results (weeks 101-177) for the 6 materials selected in Problem 1 into an Excel file in the format of Table 1, and submit it as supporting material. Fill the comprehensive results (average values for weeks 101-177) for the 6 materials in the format of Table 2, and place them in the main text.

Table 2: Comprehensive Results for the 6 Materials  

The original Table 2 in the image is only for illustrating the summary format. It has been converted into a structured template that can be directly filled: [Table2_6_materials_comprehensive_result_template.csv](./表2_6种物料综合结果模板.csv). This file retains all necessary fields for summarizing the 6 materials row by row.

**Problem 3** Considering the price of materials, inventory requires capital occupation. In order to achieve a balance between inventory level and service level, how should the existing weekly production plan be adjusted, and what are the reasons? Please recalculate for the 6 materials selected in Problem 1 according to the new weekly production plan, and fill all calculation results in the format of Table 1 into an Excel file for submission as supporting material. Fill the comprehensive results in the format of Table 2 and place them in the main text. For the one material selected in Problem 2, fill its planned production quantities, actual demand, inventory, shortage, and service level for weeks 101-110 in the format of Table 1 and place it in the main text.

**Problem 4** If materials planned for production in the current week can only be used two weeks later or later, please reconsider Problems 2 and 3. Can your method be generalized to the general case, i.e., if materials planned for production in the current week can only be used \(k (\geq 2)\) weeks later or later, how should the production plan be formulated?

**Attachment**: Demand Data from 2019 to 2022

**Appendix: Explanation**

(1) Set the week in which the first date in the attachment data (January 2, 2019) appears as week 1. Subsequent weeks run from Monday to Sunday. For example, January 7-13, 2019 is week 2, and so on.  
(2) When formulating the production plan for the current week, any historical data, demand characteristics, and forecast data may be used, but actual demand data for the current week and future weeks cannot be used.  
(3) Service level = \(1 - \frac{\text{Shortage}}{\text{Actual Demand}}\).  
(4) Inventory and shortage refer to the inventory and shortage at the end of the week, respectively.