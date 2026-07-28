<output>
# Image Descriptions

This document summarizes the information of the original figures in `problem.md`. Each figure has been transcribed into text descriptions, so the problem statements no longer need to rely on the `figures/` directory.

## Figure 1: PISA Architecture Diagram

This figure illustrates the overall pipeline structure of the PISA chip for processing packets. The processing order is as follows:

1. **Parser**: The incoming packet first enters the parser, which identifies the packet type and field structure.
2. **Pipeline Packet Process**: In the middle, there is a multi-stage serial packet processing pipeline. Each stage contains several table entries or processing units for performing match, action, and packet modification.
3. **Deparser**: After pipeline processing is complete, the packet enters the reassembly module, which reassembles the processed fields into an output packet.

This figure only depicts the sequential relationship of "Parsing → Multi-stage Pipeline Processing → Deparsing" and contains no additional numerical information.

## Figure 2: PISA Architecture Resource Layout Diagram

This figure consists of two parts:

1. On the left is a **P4 program flowchart**, which can be abstracted as a directed acyclic graph (DAG). Nodes represent basic blocks, and directed edges indicate successor basic blocks that may be jumped to after execution.
2. On the right is the execution structure of the PISA chip: **Parser → Multi-stage Pipeline Packet Process → Deparser**.

Dashed lines indicate that "the basic block nodes in the program flowchart need to be placed by the compiler into different stages of the pipeline." The core meaning of the figure is that the resource layout problem essentially involves mapping the basic blocks of the P4 program to the various stages of the chip pipeline.

## Figure 3: Flow Graph Example

This figure is a directed graph with four nodes:

- `1 → 2`
- `1 → 3`
- `2 → 4`
- `3 → 4`

Its meaning is: after executing basic block `1`, execution proceeds to only one of the two branches `2` or `3`, and then merges at `4`. Therefore, `2` and `3` are not on the same execution path, serving as an example in Problem 2 of "partially shareable resources."

## Figure A-2: Control Dependency Example

The control flow relationships corresponding to this figure are:

- `B0 → B1`
- `B1 → B2`
- `B1 → B5`
- `B2 → B3`
- `B5 → B6`
- `B5 → B8`
- `B6 → B7`
- `B7 → B3`
- `B8 → B7`
- `B3 → B4`

This figure is used to illustrate the definition of control dependency:

- `B1` has control dependencies with `B2`, `B5`, `B6`, `B7`, and `B8`.
- `B5` has control dependencies with `B6` and `B8`.
- `B5` does not have a control dependency with `B7`, because both subsequent paths starting from `B5` pass through `B7`.

## Figure C-1: Basic Block Flowchart Example

This figure is an example flowchart from Appendix C, with the structure:

- `0 → 1`
- `0 → 2`
- `1 → 3`
- `2 → 3`

It indicates that after executing basic block `0`, execution branches to either `1` or `2`, and finally merges at `3`. This figure is used together with the attached data to illustrate how control dependencies and data dependencies jointly restrict the number of pipeline stages in which basic blocks can be placed.

## Figure C-2: Flowchart of Actual Execution at the Chip Level

This figure describes the pipeline stage assignment result after optimal placement in Appendix C:

- Pipeline **stage 0** executes basic blocks `3` and `0`
- Pipeline **stage 1** executes basic blocks `1` and `2`

Dashed boxes in the figure represent the boundaries of pipeline stages, and arrows indicate the sequential order during equivalent execution at the chip level. This figure is used to illustrate that, under dependency and resource constraints, basic blocks can be reassigned to different stages, thereby reducing the number of pipeline stages occupied.
</output>