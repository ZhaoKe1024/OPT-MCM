Problem B: Decision-Making Problems in Production Processes

A certain enterprise produces a popular electronic product and needs to purchase two types of components (Component 1 and Component 2) separately. The enterprise assembles the two components into a finished product. In the assembled finished product, if any one of the components is defective, the finished product is definitely defective; if both components are non-defective, the assembled finished product may still be defective. For defective finished products, the enterprise can choose to scrap them or disassemble them. The disassembly process will not damage the components, but incurs a disassembly cost.

Please establish a mathematical model to solve the following problems:

**Problem 1**  
A supplier claims that the defective rate of a batch of components (Component 1 or Component 2) will not exceed a certain nominal value. The enterprise plans to use a sampling inspection method to decide whether to accept the batch of components purchased from the supplier, and the inspection cost is borne by the enterprise itself. Please design a sampling inspection plan for the enterprise that minimizes the number of inspections.

If the nominal value is \(10\%\), based on your sampling inspection plan, provide specific results for the following two scenarios:

(1) Reject the batch of components if the defective rate is determined to exceed the nominal value at a \(95\%\) confidence level;  
(2) Accept the batch of components if the defective rate is determined not to exceed the nominal value at a \(90\%\) confidence level.

**Problem 2**  
Given the defective rates of the two components and the finished product, make decisions for each stage of the enterprise's production process:

(1) Whether to inspect the components (Component 1 and/or Component 2). If a component is not inspected, it will go directly into the assembly stage; otherwise, the detected defective components will be discarded;  
(2) Whether to inspect each assembled finished product. If not inspected, the assembled finished product goes directly to the market; otherwise, only inspected qualified finished products go to the market;  
(3) Whether to disassemble the detected defective finished products. If not disassembled, the defective finished products are directly discarded; otherwise, for the disassembled components, repeat steps (1) and (2);  
(4) For defective products purchased by customers, the enterprise unconditionally replaces them, incurring a certain replacement loss (e.g., logistics costs, corporate reputation, etc.). For returned defective products, repeat step (3).

Based on your decisions, provide specific decision plans for the cases in Table 1, along with the basis for the decisions and the corresponding indicator results.

**Table 1: Situations encountered by the enterprise in production (Problem 2)**

| Case | Component 1 | Component 1 | Component 1 | Component 2 | Component 2 | Component 2 | Finished Product | Finished Product | Finished Product | Finished Product | Defective Finished Product | Defective Finished Product |
|------|-------------|-------------|-------------|-------------|-------------|-------------|-----------------|-----------------|-----------------|-----------------|---------------------------|---------------------------|
|      | Defective Rate | Purchase Unit Price | Inspection Cost | Defective Rate | Purchase Unit Price | Inspection Cost | Defective Rate | Assembly Cost | Inspection Cost | Market Selling Price | Replacement Loss | Disassembly Cost |
| 1    | 10% | 4 | 2 | 10% | 18 | 3 | 10% | 6 | 3 | 56 | 6 | 5 |
| 2    | 20% | 4 | 2 | 20% | 18 | 3 | 20% | 6 | 3 | 56 | 6 | 5 |
| 3    | 10% | 4 | 2 | 10% | 18 | 3 | 10% | 6 | 3 | 56 | 30 | 5 |
| 4    | 20% | 4 | 1 | 20% | 18 | 1 | 20% | 6 | 2 | 56 | 30 | 5 |
| 5    | 10% | 4 | 8 | 20% | 18 | 1 | 10% | 6 | 2 | 56 | 10 | 5 |
| 6    | 5% | 4 | 2 | 5% | 18 | 3 | 5% | 6 | 3 | 56 | 10 | 40 |

**Problem 3**  
For \(m\) processes and \(n\) components, given the defective rates of components, semi-finished products, and finished products, repeat Problem 2 to provide a decision plan for the production process. Figure 1 shows a case with 2 processes and 8 components, with specific values given in Table 2.

Figure 1 is a tree diagram describing the assembly of 2 processes and 8 components as follows:  
The finished product consists of: Semi-finished Product 1, Semi-finished Product 2, Semi-finished Product 3.  
Semi-finished Product 1: Component 1, Component 2, Component 3.  
Semi-finished Product 2: Component 4, Component 5, Component 6.  
Semi-finished Product 3: Component 7, Component 8.

**Table 2: Situations encountered by the enterprise in production (Problem 3)**

| Component | Defective Rate | Purchase Unit Price | Inspection Cost | Semi-finished Product | Defective Rate | Assembly Cost | Inspection Cost | Disassembly Cost |
|-----------|----------------|---------------------|-----------------|-----------------------|----------------|---------------|-----------------|------------------|
| 1         | 10%            | 2                   | 1               | 1                     | 10%            | 8             | 4               | 6                |
| 2         | 10%            | 8                   | 1               | 2                     | 10%            | 8             | 4               | 6                |
| 3         | 10%            | 12                  | 2               | 3                     | 10%            | 8             | 4               | 6                |
| 4         | 10%            | 2                   | 1               |                       |                |               |                 |                  |
| 5         | 10%            | 8                   | 1               | Finished Product      | Defective Rate | Assembly Cost | Inspection Cost | Disassembly Cost |
| 6         | 10%            | 12                  | 2               |                       | 10%            | 8             | 6               | 10               |
| 7         | 10%            | 8                   | 1               |                       |                |               |                 |                  |
| 8         | 10%            | 12                  | 2               | Finished Product      | Market Selling Price | Replacement Loss |                 |                  |
|           |                |                     |                 |                       | 200            | 40            |                 |                  |

For the above situation, provide a specific decision plan, along with the basis for the decision and the corresponding indicators.

**Problem 4**  
Assume that the defective rates of components, semi-finished products, and finished products in Problems 2 and 3 are all obtained through the sampling inspection method (e.g., the method you used in Problem 1). Redo Problems 2 and 3.

# Appendix: Notes

(1) The defective rates of semi-finished products and finished products refer to the defective rates of products assembled from non-defective components (or semi-finished products);  
(2) The replacement loss for defective finished products refers to losses other than the replacement of defective products (e.g., logistics costs, corporate reputation, etc.).  
(3) The unit prices for purchase, inspection cost, assembly cost, market selling price, replacement loss, and disassembly cost are all in yuan/piece.