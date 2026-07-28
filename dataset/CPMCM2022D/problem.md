<output>
# Resource Allocation Problem for PISA Architecture Chips

## I. Background

Chips are the foundation of the electronics industry. In the current increasingly complex international landscape, chips have become a high-tech technology that major nations must compete for. This topic focuses on switching chips in the field of network communication. Traditional switching chips have fixed functions. When a new network protocol emerges, the chip must be redesigned, and it often takes several years from design to deployment. Therefore, fixed-function switching chips significantly reduce development efficiency. To address this issue, programmable switching chips were developed. PISA (Protocol Independent Switch Architecture) is one of the mainstream programmable switching chip architectures today. It offers processing speeds comparable to fixed-function switching chips while also being programmable, making it highly promising for future network applications [1-2].

Before further elaborating on the PISA architecture, we first clarify several basic concepts:

1. Packet: A packet is a unit of data transmitted in network communication. In network communication, user data is encapsulated into individual packets for transmission.

2. Basic Block: A basic block is a segment of a source program. Partitioning the source program into basic blocks divides it into individual basic blocks. How to partition basic blocks is itself an issue worth exploring but falls outside the scope of this question, so it will not be discussed further here.

3. Pipeline: A pipeline consists of a series of processing units connected in sequence. Packets pass through each processing unit in order within the pipeline and eventually complete processing. The pipeline stages refer to each processing unit in the pipeline.

The PISA architecture is shown in Figure 1. It consists of three components: a parser, a multi-stage pipeline packet process, and a deparser. The parser identifies packet types; the multi-stage pipeline packet process modifies packet data. In actual PISA architecture chips, different chips may have different numbers of pipeline stages. The deparser reassembles packets. This topic focuses only on the multi-stage pipeline packet process. In the PISA architecture programming model, users describe packet processing behavior using the P4 language to obtain a P4 program, which is then compiled by a compiler to generate machine code executable on the chip. When compiling a P4 program, the compiler first divides the P4 program into a series of basic blocks and then allocates these basic blocks to various pipeline stages. Since each basic block occupies a certain amount of chip resources, allocating basic blocks to pipeline stages means allocating the resources of each basic block to the pipeline stages (i.e., determining which pipeline stage each basic block should be placed in). Therefore, we refer to the basic block allocation problem as the resource allocation problem for PISA architecture chips. In the actual design of PISA architecture chips, to reduce wiring complexity, various constraints are imposed on the resources of each pipeline stage and the resources between pipeline stages. This series of complex resource constraints makes the resource allocation problem particularly challenging. However, chip resources are limited. Higher resource utilization means better utilization of the chip's capabilities, enabling the chip to support more services. Therefore, a resource allocation algorithm with high resource utilization is crucial for compiler design.

The information in Figure 1 has been transcribed into text, see [image_description.md](image_description.md) "Figure 1: PISA Architecture Diagram". This diagram is only used to illustrate the overall processing sequence: `Parser -> Multi-stage Pipeline Packet Process -> Deparser`.

## II. Problem Description

From the definition of basic blocks, a basic block is a segment of a source program. Instructions are executed within a basic block to perform computations. When an instruction is executed, it reads the source operands (i.e., reads the variables corresponding to the source operands), performs calculations, and then assigns the result to the destination operand (i.e., writes the variable corresponding to the destination operand). For the partitioned basic blocks, instructions within each basic block are executed in parallel, following a read-before-write order (determined by the chip's underlying implementation). That is, all destination operands are read first, then all instruction calculations are performed in parallel, and finally, the calculation results are simultaneously assigned to the destination operands. Since writing to the same variable multiple times in parallel causes conflicts, each basic block writes to a given variable only once (i.e., there are no multiple instructions in the same basic block assigning different values to the same variable).

A basic block can be abstracted as a node. After abstraction, the specific instructions executed within the basic block are hidden, and only the read/write variable information is retained. When basic block A finishes execution and can jump to basic block B, a directed edge is added between A and B. Thus, the P4 program can be represented as a directed acyclic graph (P4 programs contain no loops), called the P4 program flow graph, as shown in the left part of Figure 2. Resource allocation for the PISA architecture involves allocating each node (i.e., each basic block) in the P4 program flow graph to various pipeline stages while satisfying constraints. Constraints come from two aspects. One aspect comes from the P4 program itself. Each basic block writes some variables (i.e., assigns values to variables) and reads some variables. The reading and writing of variables cause data dependencies between basic blocks. Additionally, after a basic block finishes execution, it may jump to multiple basic blocks, resulting in control dependencies between basic blocks. Data dependencies and control dependencies constrain the relative ordering of the pipeline stages for basic blocks. For detailed explanations of data dependencies and control dependencies, see Appendix A. The other aspect comes from chip resource constraints. Chip resources include four types: TCAM, HASH, ALU, and QUALIFY (Appendix B explains the roles of these four resources for interested students; understanding them is not necessary for answering the questions). The pipeline has strict limits on these four types of resources (specific resource limits are stated in the problem). Resource allocation must not violate the chip's resource constraints.

In this problem, the input data provides the adjacency relationships of basic blocks in the P4 program flow graph, the number of resources of the four types occupied by each basic block, and the read/write variable information for each basic block. The problem consists of two subproblems. Students are required to perform resource allocation while satisfying the aforementioned data dependencies, control dependencies, and resource constraints specific to each subproblem, and to fully consider the optimization objectives of each subproblem to maximize chip resource utilization.

To help further understand this problem, a simple resource allocation example is given in Appendix C.

The information in Figure 2 has been transcribed into text, see [image_description.md](image_description.md) "Figure 2: Schematic of PISA Architecture Resource Allocation". This diagram illustrates that the basic blocks in the left `P4` program flow graph need to be mapped by the compiler to the right pipeline stages.

## III. Input Data Description

The input data consists of three attachments, providing the resource usage of each basic block, the read/write variable information for each basic block, and the adjacent basic blocks in the flow graph for each basic block. The formats are as follows:

(1) attachment1.csv: Resource usage information for each basic block

| BLOCK | TCAM | HASH | ALU | QUALIFY |
|-------|------|------|-----|---------|
| 0     | 0    | 0    | 2   | 0       |
| 1     | 0    | 0    | 0   | 0       |
| 2     | 0    | 0    | 0   | 0       |
| 3     | 0    | 0    | 0   | 0       |
| 4     | 0    | 0    | 10  | 3       |
| ...   | ...  | ...  | ... | ...     |

The first column is the basic block ID. Columns 2 to 5 are the numbers of the four types of resources used by each basic block. There are four types of resources: TCAM, HASH, ALU, and QUALIFY. For example, from the table above, basic block 0 requires 2 ALU resources, and basic block 4 requires 10 ALU resources and 3 QUALIFY resources.

(2) attachment2.csv: Read/write variable information for each basic block

| 0 | W | X0 | X1 | ... |
|---|----|----|----|-----|
| 0 | R |    |    | ... |
| 1 | W |    |    | ... |
| 1 | R |    |    | ... |
| 2 | W |    |    | ... |
| 2 | R |    |    | ... |
| 3 | W |    |    | ... |
| 3 | R |    |    | ... |
| 4 | W | X5 | X6 | ... |
| 4 | R | X23| X24| ... |
|... |... |... |... | ... |

The first column is the basic block ID. In the second column, "W" indicates write, and "R" indicates read. The subsequent columns list the variables written or read by this basic block. When a row has no elements from the third column onward, it means that the basic block with that ID writes (or reads) no variables (in this case, the basic block serves solely as an intermediate block connecting other basic blocks and does not perform any computation). For example, basic block 0 writes variables X0 and X1 but reads no variables; basic block 1 writes no variables and reads no variables.

(3) attachment3.csv: Adjacent basic block information in the flow graph

| 0 | 1 | 2 |   | ... |
|---|----|----|---|-----|
| 1 | 2 |    |   | ... |
| 2 |   |    |   | ... |
| 3 | 31|    |   | ... |
| 4 | 0 | 586|   | ... |
|...|...|...|...| ... |

The first column is the basic block ID. The subsequent columns are the IDs of basic blocks adjacent to the current basic block in the flow graph, i.e., in the flow graph (as shown in the left part of Figure 2), there is a directed edge from the current basic block to each of the basic blocks listed in the subsequent columns. For example, from the first row of the table above, there is a directed edge from basic block 0 to basic block 1 and basic block 2 (i.e., after basic block 0 finishes execution, it can jump to basic block 1 or basic block 2). From the third row, basic block 2 has no outgoing edges (i.e., after basic block 2 executes, the program ends and does not jump to any other basic block). This file can be used to determine the execution order of basic blocks in the source program, identify the destination basic blocks after each basic block executes, and thus construct the flow graph of basic blocks.

## IV. Problems

This topic requires establishing a mathematical model for the resource allocation problem and then addressing the two subproblems below.

**Problem 1:** Given the following resource constraints:

(1) The maximum TCAM resource per pipeline stage is 1.  
(2) The maximum HASH resource per pipeline stage is 2.  
(3) The maximum ALU resource per pipeline stage is 56.  
(4) The maximum QUALIFY resource per pipeline stage is 64.  
(5) It is agreed that pipeline stages 0 and 16, 1 and 17, ..., 15 and 31 are paired stages. For each pair, the total TCAM resource for the two stages is at most 1, and the total HASH resource for the two stages is at most 3. Note: If the number of required pipeline stages exceeds 32, stages starting from stage 32 are not subject to the paired resource constraint.  
(6) The number of even-numbered stages (starting from 0) that have TCAM resources is no more than 5.  
(7) Each basic block can only be allocated to one stage.

Perform resource allocation under the above resource constraints, with the optimization objective of minimizing the number of pipeline stages occupied. Provide a resource allocation algorithm and output the basic block allocation results in the following format:

| Pipeline Stage | Allocated Basic Block IDs |
|----------------|---------------------------|
| 0              | XXX   XXX   XXX   XXX     |
| 1              | XXX   XXX   XXX   XXX     |
| ...            | ...   ...   ...   ...     |
| N              | XXX   XXX   XXX   XXX     |

**Problem 2:** Consider the flow graph shown in Figure 3. Basic blocks 2 and 3 are not on the same execution path (because after basic block 1 executes, it either executes basic block 2 or basic block 3; basic blocks 2 and 3 cannot both be executed). More precisely, in a P4 program flow graph, if one basic block can reach another, they are on the same execution path; otherwise, they are not. For such basic blocks that are not on the same execution path, HASH and ALU resources can be shared. If the HASH and ALU resources of either basic block 2 or basic block 3 individually do not exceed the per-stage resource limits, then basic blocks 2 and 3 can be placed in the same stage. Accordingly, constraints (2), (3), and (5) in Problem 1 are modified as follows:

(2) The sum of HASH resources of basic blocks on the same execution path within a pipeline stage is at most 2.  
(3) The sum of ALU resources of basic blocks on the same execution path within a pipeline stage is at most 56.  
(5) For a pair of stages, the TCAM resource constraint remains unchanged. For HASH resources, each stage is computed separately for the HASH resources occupied by basic blocks on the same execution path, and then the two stage results are summed; the sum must not exceed 3.

Other constraints remain the same as in Problem 1. After modifying the resource constraints, reconsider Problem 1, provide an allocation algorithm, and output the basic block allocation results. The output format is the same as in Problem 1.

The information in Figure 3 has been transcribed into text, see [image_description.md](image_description.md) "Figure 3: Example of a Flow Graph". This example corresponds to a branch-merge structure `1 -> {2,3} -> 4`, illustrating that basic blocks `2` and `3` are not on the same execution path.

## References

1. Bosshart P, Daly D, Gibb G, et al. P4: Programming protocol-independent packet processors[J]. ACM SIGCOMM Computer Communication Review, 2014, 44(3): 87-95.

2. Bosshart P, Gibb G, Kim H S, et al. Forwarding metamorphosis: Fast programmable match-action processing in hardware for SDN[J]. ACM SIGCOMM Computer Communication Review, 2013, 43(4): 99-110.

## Appendix A

### 1. Data Dependency

Data dependency is a constraint caused by data flow between statements or code blocks. Specifically, it includes three types:

(1) S1 executes before S2. If S1 writes a variable and S2 reads that variable, there is a write-after-read (RAW) data dependency between S1 and S2. For example, in Figure A-1, S1 writes variable `a`, and S2 reads variable `a` (using `a` for a conditional judgment), so S1 and S2 have a RAW dependency. S3 writes variable `d`, and S4 reads variable `d` (using `d` as a source of an instruction), so S3 and S4 also have a RAW dependency.

(2) S1 executes before S2. If S1 reads a variable and S2 writes that variable, there is a read-after-write (WAR) data dependency between S1 and S2. For example, in Figure A-1, S3 reads variable `e` (using `e` as a source of an instruction), and S4 writes variable `e`, so S3 and S4 have a WAR dependency.

(3) S1 executes before S2. If both S1 and S2 write the same variable, there is a write-after-write (WAW) data dependency between S1 and S2. For example, in Figure A-1, both S3 and S5 write variable `d`, so S3 and S5 have a WAW dependency.

| S1   | a = b + c         |
|------|-------------------|
| S2   | if a > 10 goto L1 |
| S3   | d = b * e         |
| S4   | e = d + 1         |
| S5 L1:| d = e / 2         |

**Figure A-1:** Example of data dependencies

In the PISA architecture, if basic blocks A and B have a RAW or WAW data dependency, the pipeline stage number assigned to basic block A must be less than the stage number assigned to basic block B. For example, if basic block B is assigned to stage 10, basic block A can only be assigned to stages 0 through 9. If basic blocks A and B have a WAR data dependency, the stage number assigned to basic block A must be less than or equal to the stage number assigned to basic block B. For example, if basic block B is assigned to stage 10, basic block A can only be assigned to stages 0 through 10.

### 2. Control Dependency

Control dependency is a constraint caused by the control flow of the program. Control dependency is defined as: when multiple paths starting from a basic block, only some of the paths pass through a downstream basic block, then the two basic blocks have a control dependency. For example, in the control flow graph shown in Figure A-2, basic block B1 has control dependencies with B2, B5, B6, B7, and B8. Basic block B5 has control dependencies with B6 and B8, but B5 and B7 do not have a control dependency because both paths starting from B5 pass through B7 downstream. In the PISA architecture, if basic block A has a control dependency with basic block B, the pipeline stage number assigned to A must be less than or equal to the stage number assigned to B.

The information in Figure A-2 has been transcribed into text, see [image_description.md](image_description.md) "Figure A-2: Example of control dependencies". It lists the directed edge relationships among nodes and which node pairs form control dependencies.

## Appendix B

To explain the roles of the four types of resources (TCAM, HASH, ALU, QUALIFY), we need a brief understanding of the P4 language. Tables are one of the basic elements of a P4 program. A table in a P4 program has two basic attributes: key and action. At the chip level, a table consists of entries. When a P4 program executes a table, it uses the key to search the entries. If an entry is matched, the source data is retrieved from the entry, and the retrieved data is used in the action's instructions for execution. For a detailed description of tables, see the P4 language specification at: https://p4.org/p4-spec/docs/P4-16-v1.0.0-spec.html.

After a brief understanding of the P4 language, we further explain the specific roles of the four types of resources:

(1) TCAM and HASH: TCAM and HASH are both table resources in the chip. In the P4 program, a table can be defined as type TCAM or HASH. A table of type TCAM occupies TCAM resources on the chip, and a table of type HASH occupies HASH resources on the chip.

(2) ALU: As mentioned above, when executing a table, source data is retrieved from an entry and placed into the instructions of the action for execution. Instruction execution in the chip requires an ALU. Therefore, instructions in actions occupy ALU resources.

(3) QUALIFY: The P4 program includes if-else statements for conditional judgments (with the same meaning as in other high-level languages). The conditional judgment in an if-else statement is performed in the QUALIFY unit of the chip and occupies QUALIFY resources.

## Appendix C

Take the resource constraints of Problem 1 as the standard, and assume the following input data:

(1) attachment1.csv: Resource usage information for each basic block

| BLOCK | TCAM | HASH | ALU | QUALIFY |
|-------|------|------|-----|---------|
| 0     | 0    | 0    | 2   | 0       |
| 1     | 1    | 0    | 0   | 0       |
| 2     | 0    | 0    | 0   | 0       |
| 3     | 1    | 0    | 0   | 0       |

(2) attachment2.csv: Read/write variable information for each basic block

| 0 | W | X0 |   |   |
|---|----|----|---|---|
| 0 | R |    |   |   |
| 1 | W | X1 |   |   |
| 1 | R | X0 |   |   |
| 2 | W | X2 |   |   |
| 2 | R | X0 |   |   |

(3) attachment3.csv: Adjacent basic block information in the flow graph

| 0 | 1 | 2 |   | ... |
|---|----|----|---|-----|
| 1 | 3 |    |   | ... |
| 2 | 3 |    |   | ... |
| 3 |   |    |   | ... |

From attachment3.csv, the flow graph of basic block execution can be constructed, as shown in Figure C-1. According to the basic block flow graph and the definition of control dependencies, basic block 0 has control dependencies with basic block 1 and basic block 2. In the flow graph, basic blocks 1 and 2 are downstream of basic block 0. Since basic block 0 writes variable X0, and both basic blocks 1 and 2 read variable X0, there is a RAW data dependency between basic block 0 and basic block 1, and also between basic block 0 and basic block 2. Considering the dependencies, the stage numbers assigned to basic blocks 1 and 2 must be greater than the stage number assigned to basic block 0.

The information in Figure C-1 has been transcribed into text, see [image_description.md](image_description.md) "Figure C-1: Example of a basic block flow graph". The structure of this graph is `0 -> {1,2} -> 3`.

When allocating resources, suppose basic block 0 is placed in pipeline stage 0. Then basic blocks 1 and 2 must be placed in stages with numbers greater than or equal to 1. Since placing basic blocks 1 and 2 in the same stage satisfies resource constraints (both require TCAM resources, but each stage allows at most 1 TCAM? Actually, basic block 1 requires 1 TCAM, basic block 2 requires 0 TCAM, so together they use 1 TCAM, which is allowed), they can both be placed in stage 1. Basic block 3 cannot be placed in stage 1 because it would exceed the resource constraint (both basic block 1 and basic block 3 require 1 TCAM each, and the per-stage TCAM resource limit is 1). Basic block 3 can be placed in stages 0 or 2, both satisfying dependency and resource constraints. If placed in stage 0, the pipeline occupies 2 stages in total; if placed in stage 2, it occupies 3 stages. Therefore, placing basic block 3 in stage 0 is better. The optimal allocation result is as follows:

| Pipeline Stage | Allocated Basic Block IDs |
|----------------|---------------------------|
| 0              | 0    3                    |
| 1              | 1    2                    |

In fact, the optimal allocation result changes the execution flow graph at the chip level. The actual flow graph executed at the chip level is shown in Figure C-2. Basic blocks 0 and 3 are both executed in pipeline stage 0, and basic blocks 1 and 2 are both executed in pipeline stage 1. Since data and control dependencies are considered during resource allocation, the original program logic is not altered even though the final execution flow graph changes. Changing the flow graph results in fewer pipeline stages occupied, which is beneficial for fully utilizing pipeline resources.

The information in Figure C-2 has been transcribed into text, see [image_description.md](image_description.md) "Figure C-2: Actual execution flow graph at the chip level". This figure shows that after optimal allocation, stage 0 executes `3` and `0`, and stage 1 executes `1` and `2`.
</output>