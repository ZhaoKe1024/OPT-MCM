<output>
# Cutting Diagram Description

This document converts the three schematic diagrams in the problem statement into textual descriptions, preserving the structural information required for solving the problem and eliminating dependence on the original images.

## Figure 1: Guillotine Cutting and Non-Guillotine Cutting

- The left diagram shows guillotine cutting: each cut runs through the entire width or entire length of the current rectangular panel. Once the cut is made, the panel is immediately divided into two separable rectangular regions.
- The right diagram shows non-guillotine cutting: at least one cut ends inside the panel, forming an internal joining structure. After cutting, the panel cannot be directly divided into two complete rectangular regions.
- This problem only considers guillotine cutting.

## Figure 2: Three-Stage Layout Patterns

- All three diagrams are based on three-stage cutting. The numbers next to the arrows indicate the cutting stage; the shaded areas represent the cutting organization at that position.
- `3NE` (Three-Stage Non-Exact Pattern): After the first three stages, some areas still require an additional cut to obtain the final items. Therefore, it is not an exact pattern.
- `3E` (Three-Stage Exact Pattern): The target items can be cut directly within the first three stages. This is an exact pattern.
- `3H` (Three-Stage Homogeneous Pattern): The target items are also cut directly within the first three stages, but there is a stronger requirement for homogeneity among the modules within each stage. This is also an exact pattern.
- The problem subsequently defaults to exact patterns, so `3E` and `3H` are more directly relevant to modeling.

## Figure 3: Hierarchical Definitions of Stripe, Stack, and Item

- The diagram illustrates a hierarchical structure for three-stage guillotine cutting. In the example, the first cut direction is shown as horizontal; in practice, the first cut can also be in the other orthogonal direction.
- Stage 1 cuts the entire original sheet into several stripes. In the diagram, the upper half is Stripe 1, and the lower half is Stripe 2.
- Stage 2 further cuts each stripe into several stacks. In the diagram, Stripe 1 contains Stack 1, Stack 2, and Stack 3; Stripe 2 contains Stack 4, Stack 5, and Stack 6.
- Stage 3 cuts the final items within each stack. For example, Stack 1 yields Item 1, Item 2, and Item 3; Stack 5 yields Item 13 and Item 14.
- Constraints such as "items within the same stack have the same width (or length)" in the problem statement are based on this definition.
</output>