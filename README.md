# Cloud-Native Workflow Scheduling Optimization

Research code for the Master's thesis:
**"Exploratory Research of Lagrangian Relaxation for Cloud Workflow Scheduling"**
Yoonhwan Kang — University of Illinois Urbana-Champaign, 2024
Advisor: Professor Rakesh Nagi

---

## Overview

Cloud workflow scheduling determines the optimal assignment and ordering of tasks across parallel executors (compute resources) in a cloud environment. As dataset scales grow, the exact MILP formulation becomes computationally expensive. This repository explores **Lagrangian Relaxation (LR)** as a fast lower-bound method and **Column Generation (CG)** as a heuristic, benchmarked against the MILP baseline.

A key novelty of this model is the explicit inclusion of **moving costs** — the data transfer overhead incurred when a child task is assigned to a different executor than its parent.

---

## Problem Formulation

### Setting

- **Executors** `{E₁, E₂, …, Eₑ}`: parallel compute resources
- **Workflows**: multiple DAG-structured task sets with tree-shape precedence constraints
- **Objective**: minimize the weighted sum of workflow completion times (leaf-node finish times)

### Decision Variables

| Variable | Type | Meaning |
|----------|------|---------|
| `Ψᵢⱼ` | Binary | 1 if task j precedes task i on the same executor |
| `ΦⱼY` | Binary | 1 if task j is assigned to executor Y |
| `zᵢⱼ` | Binary | 1 if parent-child pair (i, j) are on different executors |
| `Sⱼ`, `Fⱼ` | Continuous | Start / finish time of task j |

### MILP Model

**Minimize** `Σ Wⱼ · Fⱼ` for all leaf nodes j

**Subject to:**

| # | Constraint | Description |
|---|-----------|-------------|
| (1) | `Sⱼ ≥ Fᵢ + Cⱼ·zᵢⱼ` | Precedence with moving cost |
| (2) | `Fⱼ ≤ Z` | All tasks finish within makespan |
| (3) | `Fⱼ = Sⱼ + tⱼ` | Finish time definition |
| (4) | `Ψᵢⱼ + Ψⱼᵢ = 1` | Binary ordering on same executor |
| (5) | `Sᵢ − Fⱼ ≥ (Ψᵢⱼ + ΦᵢY + ΦⱼY − 3)·M + Cⱼ·zᵢⱼ` | Scheduling (Big-M) |
| (6) | `Σ ΦⱼY = 1` | Each task on exactly one executor |
| (7–8) | `zᵢⱼ ≥ ΦᵢY − ΦⱼY`, `zᵢⱼ ≥ ΦⱼY − ΦᵢY` | Moving cost activation |

---

## Approaches

### 1. MILP (Baseline)

Solved with Gurobi. Optimal but computationally expensive for large instances (280–700 s for large-scale datasets).

### 2. Lagrangian Relaxation (LR)

Two relaxation variants:

| Variant | Relaxed Constraint | Lagrangian Penalty Term |
|---------|-------------------|------------------------|
| **LRP** | (1) Precedence | `αᵢⱼ · (Fᵢ − Sⱼ + Cⱼ·zᵢⱼ)` |
| **LRS** | (5) Scheduling | `βᵢⱼY · (−Sᵢ + Fⱼ + (Ψᵢⱼ + ΦᵢY + ΦⱼY − 3)·M + Cⱼ·zᵢⱼ)` |

**Subgradient method** updates multipliers over 50 iterations:

```
αᵢⱼ⁽ᵏ⁺¹⁾ = max(0, αᵢⱼ⁽ᵏ⁾ + r⁽ᵏ⁾ · gᵢⱼ⁽ᵏ⁾)
where gᵢⱼ = Fᵢ + Cⱼ·zᵢⱼ − Sⱼ  (subgradient of precedence constraint)
```

**Step size methods compared:**

| Method | Rule |
|--------|------|
| Constant | `r⁽ᵏ⁾ = c` |
| Diminishing | Decreases by schedule |
| Square Root | `r⁽ᵏ⁾ ∝ 1/√k` |
| Polyak | Based on distance to optimal |
| Momentum | Incorporates past gradients |
| Adaptive | Performance-based adjustment |

**Initial multiplier strategies:**
- `0` or `0.1` (simple)
- Dual variables from LP relaxation (best convergence)

**Gap closure extensions:**

| Variant | Added Constraint | Effect |
|---------|----------------|--------|
| RLSR | Ready time: `Sⱼ ≥ Rⱼ` for head nodes | Tightest gap (recommended) |
| RLSD | Due date: `dⱼ ≥ Fⱼ − Dⱼ` for leaf nodes | Moderate improvement |

### 3. Column Generation (CG)

Decomposes the problem into a master problem and pricing subproblem. Iteratively adds improving columns (schedules) to tighten the LP bound.

---

## Experimental Results

### Dataset Sizes

| Scale | DAG Structure (W×H×C) | MILP Solve Time |
|-------|----------------------|-----------------|
| Small | 3×3×3 | < 100 s |
| Medium | 3×4×3 | 100–280 s |
| Large | 5×4×3 | 280–700 s |

10 instances per scale, 50 subgradient iterations each.

### Constraint Selection (LRP vs LRS vs LP)

- **Gap quality**: LRP ≈ LRS (insignificant difference)
- **Computation time**: LRS is significantly faster for medium/large scale
- **Conclusion**: LRS preferred for large-scale problems

### Step Size Comparison

| Scale | Best Gap | Fastest |
|-------|----------|---------|
| Small | Momentum / Diminishing | Constant / Polyak |
| Medium | Momentum (5.4%) | Constant (16.0 s) |
| Large | Momentum (12.4%) | Diminishing (7.2 s) |

### Gap Closure

LRSR (+ Ready Time constraint) consistently provides the tightest gap across all scales with negligible added computation time.

---

## Repository Structure

```
Cloud native scheduling Problem/
│
├── Python Scripts
│   ├── milp.py                   # MILP model utility functions
│   ├── parameter_set.py          # Problem parameter definitions
│   └── WFgenerator_tree.py       # Workflow DAG generator (tree structure)
│
├── MILP
│   ├── MILP Final.ipynb          # Baseline MILP solver (Gurobi)
│   └── MILP_LP_Comparison.ipynb  # MILP vs LP relaxation comparison
│
├── Lagrangian Relaxation — Core
│   ├── LR_FINAL.ipynb            # Main LR implementation (LRP & LRS)
│   ├── Lagrangian Relaxation -subgradient check-obj val check-obj still not increasing.ipynb
│   └── LR Constr1 using MILP as UB-Comparing.ipynb
│
├── LR — Constraint Relaxation Studies
│   ├── LR_FINAL-relaxing scheduling constraint -FINAL Version-upload.ipynb
│   ├── LR_FINAL-relaxing warm up cost constraint-New.ipynb
│   ├── LR_FINAL-relaxing finish time constraint .ipynb
│   ├── LR_FINAL-relaxing task assignment constraint.ipynb
│   └── LR_FINAL-milp LR _ CONSTR1-setting bound,.ipynb
│
├── LR — Step Size & Multiplier Studies
│   ├── LR-relaxing constraint 1  - step size method comparison-704.ipynb
│   ├── LR-relaxing constraint 5  - step size method comparison.ipynb
│   ├── LR FINAL STEP SIZE COMPARSION CONSTRAINT 5.ipynb
│   └── LR FINAL INITIAL MULTIPLIER COMPARSION.ipynb
│
├── LR — Constraint Comparison
│   ├── LR_Constr Comparison OF CONSTR 1  5 WITH UB.ipynb
│   ├── LR_Constr Comparison one lp milp cal-test set_0704 422.ipynb
│   ├── LR_Constr 1,5,6 on same data comparison.ipynb
│   ├── LR_FINAL-comparing btw constraint (relaxing, 5 constraint without binary psi constraint) .ipynb
│   └── LR-comparing between constraint (Constraint 1, 2 ,5 ) - result from Constraint 1 is infeasible  (1).ipynb
│
├── LR — Gap Closure (Large Scale)
│   ├── LR FINAL BIGBIG HUGE-experiment iteration-add cconstraint.ipynb
│   └── LR_FINAL-let's setup multiplier update even problem is infeasible -subgradinet in milp function.ipynb
│
├── Column Generation
│   ├── Final CG code.ipynb
│   ├── Column Generation_MILP.ipynb
│   ├── CG PSI PHI- ALMOST FINAL, WITH ITERATION _ two more dual var.ipynb
│   ├── CG only psi, 6.13_new initial column generator.ipynb
│   └── Test for CG_Dual okay.ipynb
│
└── Utilities & Experiments
    ├── WFgenerator_tree1.ipynb   # Workflow generator notebook
    ├── parameter_set.ipynb       # Parameter sweep notebook
    └── mip_solution_notebook.ipynb
```

---

## Requirements

- **Python** 3.9+
- **Gurobi Optimizer** 10.0+ with valid license ([academic license available](https://www.gurobi.com/academia/academic-program-and-licenses/))
- **NetworkX** (DAG generation)
- **NumPy**, **Pandas** (data handling)

```bash
pip install networkx numpy pandas gurobipy
```

---

## Quick Start

1. Generate a workflow dataset:
```python
# WFgenerator_tree.py / WFgenerator_tree1.ipynb
# Parameters: width, height, max_children, num_workflows, num_executors
```

2. Set parameters in `parameter_set.py`

3. Run solver:
   - **MILP**: `MILP Final.ipynb`
   - **LR**: `LR_FINAL.ipynb` → configure step size method and initial multiplier
   - **CG**: `Final CG code.ipynb`

---

## Citation

```bibtex
@mastersthesis{kang2024lr,
  author  = {Yoonhwan Kang},
  title   = {Exploratory Research of Lagrangian Relaxation for Cloud Workflow Scheduling},
  school  = {University of Illinois Urbana-Champaign},
  year    = {2024},
  advisor = {Rakesh Nagi}
}
```

**Keywords:** Cloud Workflow Scheduling, Lagrangian Relaxation, MILP, Subgradient Method, Gap Closure, Column Generation
