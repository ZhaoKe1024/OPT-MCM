Output a purely objective solution report strictly following the Markdown sections below.  
- The report must contain only the problem-solving process, methods, results, and verification data. Subjective evaluations such as self-scoring, rubric prejudgment, or statements of strengths/weaknesses are not permitted.  
- All formulas must be written in LaTeX.  
- All sub-items under each section must be completed; none may be omitted.

---
{{Problem Description}}
---

# Problem Solving Report

## 1. Problem Restatement and Understanding
### 1.1 Optimization Objectives (List all metrics that require optimization)
- (e.g., Maximize …… / Minimize ……)

### 1.2 Known Conditions and Constraints (Number each item; fully state numerical ranges)
- `[C1]` Constraint description (with specific values, ranges, or conditions)
- `[C2]` Constraint description
- ...

### 1.3 Constraint Satisfaction Checklist (Status must be given for each constraint)
| Constraint ID | Constraint Content | Satisfied in Results? | Evidence / Explanation |
|---------------|--------------------|-----------------------|------------------------|
| C1            | …                  | ✅ / ❌               | …                      |
| C2            | …                  | ✅ / ❌               | …                      |

### 1.4 Key Assumptions and Quantified Impact (If estimable, numerical impact must be provided)
- `[A1]` Assumption description → Quantified or interval estimate of impact on results
- `[A2]` Assumption description → Quantified or interval estimate of impact on results
- ...

## 2. Model Formulation
### 2.1 Notation and Variable Ranges
| Symbol | Meaning | Unit | Value / Range | Notes |
|--------|---------|------|---------------|-------|
| …      | …       | …    | …             | …     |

### 2.2 Mathematical Model
#### Objective Function
$$ \max \text{ (or } \min \text{)} \quad J = \dots $$

#### Constraints (Formalized)
$$ \text{s.t.} \quad \dots $$

#### Key Physical / Logical Relationships
- Mathematical description of important relationships (e.g., occlusion detection, equations of motion, cost calculations, etc.)

### 2.3 Sub-Problem Decomposition (Omit if the original problem contains no sub-problems)
- **Sub-problem P1**: …… (task summary)
- **Sub-problem P2**: ……
- **Decomposition Rationale**: ……
- **Alternative Approaches Considered**: ……

## 3. Solution Method
### 3.1 Algorithm Design
- **Core Algorithm**: e.g., "Grid Search + Differential Evolution"
- **Selection Rationale**: (Explain why this method is suitable for the problem's characteristics)

### 3.2 Full Disclosure of Algorithm Parameters (to ensure reproducibility)
- Search / optimization parameters (e.g., grid resolution, population size, generations, etc.)
- Simulation / computation step size (if applicable)
- Random seed (if used)
- Other key settings

### 3.3 Solution Procedure
This section must be written as a **"reproducible detailed procedure log"**, not merely 3–5 high-level summary sentences. It must concretely describe, in actual execution order: what inputs were read, what preprocessing was performed, what models were built, what algorithms or scripts were invoked, how key parameters were set, what intermediate results were produced at each step, how intermediate results guided progression to the next step, and what errors or failed attempts were encountered and how they were corrected. If the problem contains multiple sub-problems, the connections and reuse relationships between sub-problems must be explained. Each step must be written in the following format:
What was the input → What operation was performed (with parameters) → What was the output → How to proceed to the next step
1. ……
2. ……
3. ……

## 4. Results
### 4.1 Final Objective Values per Sub-Problem (Table)
| Sub-Problem | Objective Value | Unit | Notes |
|-------------|-----------------|------|-------|
| P1          | …               | …    |       |
| P2          | …               | …    |       |
| …           | …               | …    |       |

### 4.2 Optimal Decision Variable Table (List separately for each sub-problem)
**Sub-problem Px**
| Variable | Optimal Value | Unit | Distance from Constraint Boundary (absolute) | Notes |
|----------|---------------|------|---------------------------------------------|-------|
| …        | …             | …    | …                                           | …     |

### 4.3 Key Time Periods / Event Details (If time series or stages are involved)
| Period / Event | Start | End | Duration / Quantity | Key State Description |
|----------------|-------|-----|---------------------|-----------------------|
| …              | …     | …   | …                   | …                     |

### 4.4 Physical Analysis of Anomalous / Zero Results (If a sub-problem result is 0 or clearly anomalous)
- **Phenomenon**: ……
- **Root Cause Analysis**: ……
- **Alternative Approaches Attempted and Their Results**: ……
- **Conclusion**: ……

## 5. Verification
### 5.1 Consistency Check (Comparison of hand-calculated / analytical solution vs. numerical solution)
- Hand-calculated value: ……, Simulated value: ……, Error: ……
- Detailed steps (with key formulas)

### 5.2 Convergence Analysis (Observe objective value changes by varying step size / resolution)
| Step Size / Resolution | Objective Value | Change |
|------------------------|-----------------|--------|
| …                      | …               | —      |
| …                      | …               | …      |
- **Judgment**: ……

### 5.3 Sensitivity Analysis (At least 3 parameters; must list nominal and perturbed values)
| Parameter | Nominal Value | Perturbation Magnitude | Perturbed Value | Objective Change | Direction of Change |
|-----------|---------------|------------------------|-----------------|------------------|---------------------|
| …         | …             | …                      | …               | …                | …                   |

## 6. Conclusions and Limitations
### 6.1 Main Conclusions (State only objective facts derived from the model)
- ……
- ……

### 6.2 Model Limitations (Must quantify impact; if exact values are unavailable, provide estimated intervals)
- Limitation 1 → Estimated to cause results to be higher/lower by approximately ……
- Limitation 2 → Estimated impact magnitude is ……
- ……

## 7. Evidence and Reproducibility Information
### 7.1 Core Judgment Code / Formula Snippets
```python (or LaTeX)
(Paste key computation logic)
```

### 7.2 Key Conclusion–Evidence Mapping Table (Each conclusion must cite the log or code line supporting it)
| Conclusion | Evidence Source | Evidence Content Summary |
|------------|-----------------|--------------------------|
| …          | …               | …                        |

### 7.3 Representative Simulation Logs (Paste complete state for at least 3 key moments)
```
t=…: variable values → state
```

### 7.4 Output File Inventory (Paths and checksums, if available)
- Result file 1
- Log file 1
```
