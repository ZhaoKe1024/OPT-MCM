<output>
# Painting Workshop Process Flow Description

Figure 1 belongs to `process_schematic`, which retains the main flow and rework logic relevant to modeling, without relying on the original image.

## Main Flow

After the body-in-white enters the painting workshop from the welding workshop, the surface treatment and painting are completed in the following sequence:

1. Sheet metal inspection
2. Skid change
3. Jig installation / manual pre-cleaning
4. Pretreatment
5. Electrodeposition (ED)
6. ED drying
7. Drying storage
8. Intermediate coat related processes
9. Base coat related processes
10. Clear coat related processes
11. Two-tone line related processes (planned according to product requirements)
12. Wax spraying
13. Skid change
14. Film application / final inspection / jig change
15. To general assembly

## Key Content of Each Stage

- Pretreatment and electrodeposition line: pretreatment, electrodeposition, ED drying.
- Intermediate coat stage: includes intermediate coat inspection and sanding / anti-rust paint touch-up, intermediate coat drying storage, intermediate coat drying, intermediate coat flash-off, as well as inspection and touch-up, automatic outer panel spraying of intermediate coat, automatic wiping, manual blowing, and other spraying processes.
- Base coat stage: includes color grouping, manual blowing, automatic wiping, base coat inner panel spraying, first base coat outer panel spraying, second base coat outer panel spraying, inspection and touch-up, water pre-drying and forced cooling.
- Clear coat stage: includes clear coat inner panel spraying, clear coat outer panel spraying, inspection and touch-up, flash-off, topcoat drying, topcoat drying storage.
- Two-tone line: includes topcoat drying, flash-off, inspection and touch-up, two-tone clear coat spraying, flash dry, inspection and touch-up, two-tone base coat spraying, manual blowing and wiping, masking, pre-masking storage.

## Rework and Branch Line Information

- The diagram also includes parallel or auxiliary processes such as ED offline sanding, ED inspection sanding / anti-rust paint touch-up, underbody sealing line, and floor sealing line.
- Before final inspection, there is a rework loop: after topcoat inspection and refinement, the body enters the selection line.
- If judged as `OK`, it proceeds directly to the subsequent exit path.
- If judged as `NOK`, it may enter rework processes such as spot repair, re-sanding, storage, etc., then return to relevant spraying or inspection nodes.

## Role in Modeling

- For the scheduling modeling of this problem, the core role of Figure 1 is to indicate that the painting workshop completes the full vehicle painting before PBS, and outputs a sequence of painted bodies to PBS.
- The figure does not provide numerical parameters that need to be extracted separately, so it is not converted into a table or JSON.
</output>