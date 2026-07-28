# Problem D: Configuration of Automobile Assembly Line

## I. Problem Background

An automobile company produces multiple models of cars, each defined by five attributes: brand, configuration, power type, drive type, and color. There are two brands: A1 and A2; six configurations: B1, B2, B3, B4, B5, and B6; two power types: gasoline and diesel; two drive types: two-wheel drive and four-wheel drive; and nine colors: black, white, blue, yellow, red, silver, brown, gray, and gold.

The company assembles 460 cars per day, with 230 cars per shift (day shift and night shift, each lasting 12 hours). The specific number of each model produced daily is determined by market demand and sales conditions. The attachment provides the production plan for the week from September 17 to September 23, 2018.

The assembly process was originally illustrated in a figure but has now been rewritten as text and no longer relies on the original image. The vehicles to be assembled are arranged in a sequence and first pass through the main assembly line at a constant speed for assembly work. They are then divided into lines C1 and C2 for painting. The corresponding description is provided in [assembly_process.md](assembly_process.md).

## II. Assembly Requirements

Due to process constraints, quality control needs, and cost considerations, the assembly and painting operations impose several requirements on the vehicle models passing through the production line:

(1) Both the day and night shifts follow the brand order of A1 first, then A2, assembling half of the daily total for each brand per shift. For example, if on September 17 the required numbers of A1 and A2 vehicles are 364 and 96 respectively, then each shift will first assemble 182 A1 vehicles, followed by 48 A2 vehicles.  
(2) The number of consecutive four-wheel-drive vehicles must not exceed 2, and the interval between two batches of four-wheel-drive vehicles must be at least 10 two-wheel-drive vehicles. The number of consecutive diesel vehicles must not exceed 2, and the interval between two batches of diesel vehicles must be at least 10 gasoline vehicles. If the required interval cannot be met, it is preferable to have as large an interval as possible. An interval of 5–9 vehicles is still acceptable but at a high cost.  
(3) Vehicles of the same configuration under the same brand should be arranged consecutively as much as possible to reduce the number of switches between different configurations.

(4) Requirements for colors:

1) Blue, yellow, and red vehicles can only be painted on line C1; gold vehicles can only be painted on line C2; other colors can be painted on either line C1 or C2.  
2) Except for black and white, vehicles of the same color should be painted consecutively on the same painting line as much as possible.  
3) The number of color switches on a painting line should be minimized; in particular, switching from black to another color incurs a high cost.  
4) Specific requirements for the arrangement of different colors on the assembly line are as follows:

(a) Black vehicles should be arranged consecutively in batches of 50–70 vehicles, and there should be an interval of at least 20 vehicles between two batches of black vehicles on the assembly line.  
(b) White vehicles can be arranged consecutively or interleaved with blue or brown vehicles.  
(c) Yellow or red vehicles must be interleaved with vehicles of silver, gray, brown, or gold.  
(d) Blue vehicles must be interleaved with white vehicles.  
(e) Gold vehicles should be interleaved with yellow or red vehicles; if this requirement cannot be met, they may also be interleaved with gray, brown, or silver vehicles.  
(f) Gray or silver vehicles can be arranged consecutively or interleaved with yellow, red, or gold vehicles.  
(g) Brown vehicles can be arranged consecutively or interleaved with yellow, red, gold, or white vehicles.  
(h) For other color combinations, the principle "if not allowed, then forbidden" applies.

Since the company's production line operates 24 hours a day, all the above requirements for the assembly line and painting line also apply to vehicles in adjacent shifts (including the night shift of the current day and the day shift of the next day).

## III. Problems to Be Solved

(1) Based on the problem background, assembly requirements, and the data in the attachment, establish a mathematical model or design an algorithm that can provide an assembly sequence that meets the requirements and has relatively low production costs.  
(2) Using the mathematical model or algorithm from (1) and the data in the attachment, provide your calculation results:

(a) Fill in the assembly sequence for September 20 in the specified table format and include this table in the appendix of the paper. The table format is described in [schedule_template.md](schedule_template.md).

Assembly sequence for September 20

(b) Provide the daily assembly sequence from September 17 to September 23 in the same format as the above table. Save the file as "schedule.xlsx" and submit it as supporting material along with the paper.
