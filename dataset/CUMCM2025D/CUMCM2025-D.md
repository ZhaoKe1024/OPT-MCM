**Problem D: Mine Water Inrush Flow Spread Model and Escape Plan**

Mine water disasters are one of the "five major disasters" in mine safety mining and production, often causing significant casualties and property losses. Due to the complex hydrogeological conditions of mines, water disaster accidents are difficult to avoid. When a water disaster occurs, if the spread process of the inrush water can be rapidly simulated and a scientific rescue plan and escape route can be formulated, the risk to personnel in danger can be reduced, and economic losses can be minimized.

The mine roadway system is arranged according to the distribution of mineral deposits and the direction of ore veins, usually forming a complex three-dimensional intersecting network structure. There are various types of roadway cross-sections (e.g., rectangular, arched, trapezoidal, etc.). This problem only considers rectangular cross-sections, with the bottom edge of the cross-section parallel to the horizontal plane. A segment of roadway is represented by the line connecting the midpoints of the bottom edges of the two end cross-sections, denoted as line segment \(AB\).

The information in the original Figures 1 and 2 has been rewritten into text descriptions and no longer relies on image files; see [Image_Transcription_Description.md](./Image_Transcription_Description.md).

Figure 2 illustrates the schematic relationship of the mine roadway network, where nodes represent the midpoints of the bottom edges of roadway cross-sections, entrances/exits are special nodes in the network, and line segments between nodes represent a segment of roadway in the mine. Attachments 1 and 2 provide data for two different mine roadway networks.

Assume that the roadway cross-section is a rectangle with width \(4\mathrm{m}\) and height \(3\mathrm{m}\), and the inrush water spreads forward with an initial water depth of \(0.1\mathrm{m}\) (the height that can be maintained after the water first arrives). When the water spreads to a junction node, it splits equally into horizontal and downward roadways, maintaining the initial water depth. Let the start time of the water inrush be time zero, and the inflow rate at each inrush point is \(30\mathrm{m}^3/\mathrm{min}\).

Please establish mathematical models to solve the following problems:

**Problem 1:** If a water inrush occurs at a certain point in the roadway, analyze the water flow process and establish a model for the spread of the inrush water flow in the roadway.

For the two mine roadway networks given in Attachments 1 and 2, provide the changes in water flow in each roadway of the network. The inrush point location in Attachment 1 is A1 (5349.03, 4931.90, 10.00), and in Attachment 2, it is A2 (4143.12, 4376.28, 6.33). Save the results in files result1-1.xlsx and result1-2.xlsx, respectively (template files are provided in Attachment 3; all results are kept to two decimal places, same below). The water arrival time at an endpoint refers to the moment when the inrush water first flows through that point, and the roadway full time refers to the moment when the water level in the roadway reaches the highest point of the roadway.

**Problem 2:** When a water inrush occurs in the mine, the safety production department immediately monitors the inrush situation and should develop an effective escape plan for each worker as soon as possible. Based on the water flow spread model established in Problem 1, assist the safety production department in designing the best escape path for each miner.

Assume that when a worker is in a roadway without inrush water, the forward speed is \(4\mathrm{m/s}\). If the water depth in the roadway is less than or equal to \(0.3\mathrm{m}\), the worker's speed is \(1\mathrm{m/s}\) when moving against the current and \(2\mathrm{m/s}\) when moving with the current. If the water depth in the roadway exceeds \(0.3\mathrm{m}\), wading is not recommended.

Assume that the escape notification is issued 1 minute after the water inrush. For the two mine roadway networks given in Attachments 1 and 2, provide the best escape path for each miner. The entrance/exit locations in Attachment 1 are (3252.16, 3326.63, 10.00) and (3173.10, 2819.97, 10.00), and the miner locations are (5808.18, 5367.75, 10.00), (5194.00, 4785.31, 10.00), and (6190.81, 3434.29, 10.00). The entrance/exit locations in Attachment 2 are (6336.99, 6073.22, 36.15) and (6416.05, 6579.88, 8.69), and the miner locations are (4395.15, 4614.53, 6.59), (3398.34, 5965.56, 1.31), and (3879.44, 4125.47, 6.22). Save the results in files result2-1.xlsx and result2-2.xlsx, respectively (template files are provided in Attachment 3).

**Problem 3:** If a second water inrush point occurs in the mine, analyze the water flow process and establish a model for the spread of the inrush water flow in the roadway.

For the two mine roadway networks given in Attachments 1 and 2, provide the changes in water flow in each roadway of the network. The second inrush point location in Attachment 1 is B1 (3760.40, 3808.33, 10.00), and it starts 4 minutes after the inrush at point A1. The second inrush point location in Attachment 2 is B2 (5883.14, 5643.35, 40.37), and it starts 5 minutes after the inrush at point A2. Save the results in files result3-1.xlsx and result3-2.xlsx, respectively (template files are provided in Attachment 3).

**Problem 4:** After the second water inrush point appears, the safety production department immediately monitors the situation and adjusts the escape plan as soon as possible. Please assist the safety production department in adjusting the best escape path.

Based on the previous problems, assume that the adjusted escape plan is issued 1 minute after the second inrush point starts. For the two mine roadway networks given in Attachments 1 and 2, provide the adjusted best escape path for each miner. Save the results in files result4-1.xlsx and result4-2.xlsx, respectively (template files are provided in Attachment 3).

# Attachment Description

Attachment_1.xlsx and Attachment_2.xlsx contain roadway network data for two mines, each with two worksheets: "Endpoints" and "Roadways". The "Endpoints" worksheet records the three-dimensional coordinates (X, Y, Z) of each endpoint in the roadway (X and Y are the horizontal plane, Z is elevation). The "Roadways" worksheet records the two endpoint numbers for each roadway.

Attachment 3: Calculation result template folder, where resulti-j.xlsx is the template file for the results of Problem i for Mine j.