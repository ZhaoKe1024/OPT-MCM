#!/user/zhao/miniconda3/envs/torch-0
# -*- coding: utf_8 -*-
# @Time : 2026/05/09 14:13
# @Author: ZhaoKe
# @File : generate_paper_samples.py
# @Software: trae

import os
import re
import pdb
import json
import random
import hashlib
import logging
from typing import List, Dict, Tuple, Optional, Callable, Any, Union
from dataclasses import dataclass, field, asdict
from enum import Enum, auto
from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
import concurrent.futures
from collections import defaultdict

from openai import OpenAI
from multithreading import multithreading_exe
with open("./private/api_config.json", 'r', encoding='utf-8') as f:
    llm_config = json.load(f)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("MMPS-Degradation")


class DegradationLevel(Enum):
    OUTSTANDING = "outstanding"     
    GOOD = "good"                  
    AVERAGE = "average"             
    POOR = "poor"                    
    UNSUCCESSFUL = "unsuccessful" 
    
    def __lt__(self, other):
        order = [
            DegradationLevel.OUTSTANDING,
            DegradationLevel.GOOD,
            DegradationLevel.AVERAGE,
            DegradationLevel.POOR,
            DegradationLevel.UNSUCCESSFUL
        ]
        return order.index(self) < order.index(other)


class ContentType(Enum):
    PROBLEM_UNDERSTANDING = "problem_understanding"
    ASSUMPTION_NOTATION = "assumption_notation"
    MODEL_DESIGN = "model_design"
    THEORETICAL_ANALYSIS = "theoretical_analysis"
    ALGORITHM_IMPLEMENTATION = "algorithm_implementation"
    EXPERIMENT_SETUP = "experiment_setup"
    RESULTS_DISCUSSION = "results_discussion"
    SENSITIVITY_VALIDATION = "sensitivity_validation"
    LIMITATION_FUTURE = "limitation_future"
    REFERENCES_APPENDIX = "references_appendix"
    UNKNOWN = "unknown"


@dataclass
class ModificationRecord:
    operator_code: str
    operator_name: str
    intensity: float
    target_section: Optional[str]
    original_snippet: str
    modified_snippet: str
    rationale: str
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class DegradedPaper:
    text: str
    original_text: str
    target_level: DegradationLevel
    title: Optional[str] = None
    modifications: List[ModificationRecord] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        return {
            "text": self.text,
            "original_text": self.original_text,
            "target_level": self.target_level.value,
            "title": self.title,
            "modifications": [asdict(m) for m in self.modifications],
            "metadata": self.metadata
        }
    
    def save(self, output_dir: str, filename: Optional[str] = None):
        out_path = Path(output_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        
        if filename is None:
            hash_id = hashlib.md5(self.text.encode()).hexdigest()[:8]
            filename = f"{self.target_level.value}_{hash_id}.json"
        
        filepath = out_path / filename
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)
        
        txt_path = out_path / f"{filepath.stem}.txt"
        with open(txt_path, 'w', encoding='utf-8') as f:
            f.write(f"=== Degradation Level: {self.target_level.value} ===\n")
            f.write(f"=== Number of Modifications: {len(self.modifications)} ===\n\n")
            f.write(self.text)
        
        logger.info(f"Saved degraded paper to {filepath}")
        return filepath

class LLMBackend(ABC):
    """Abstract base class for LLM backend"""

    @abstractmethod
    def generate(self, prompt: str, temperature: float = 0.3, max_tokens: int = 4000) -> str:
        """Generate text"""
        pass

    @abstractmethod
    def batch_generate(self, prompts: List[str], temperature: float = 0.3, max_tokens: int = 4000) -> List[str]:
        """Batch generation"""
        pass


class OpenAIBackend(LLMBackend):
    """OpenAI API backend"""
    
    def __init__(self, model: str = "gpt-4o", api_key: Optional[str] = None):
        try:
            from openai import OpenAI
        except ImportError:
            raise ImportError("Please install openai: pip install openai")
        
        self.client = OpenAI(api_key=api_key or os.getenv("OPENAI_API_KEY"))
        self.model = model
    
    def generate(self, prompt: str, temperature: float = 0.3, max_tokens: int = 4000) -> str:
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert in mathematical modeling paper evaluation and editing, please only output the modified text, don't output any explanation."},
                    {"role": "user", "content": prompt}
                ],
                temperature=temperature,
                max_tokens=max_tokens
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"LLM generation failed: {e}")
            raise
    
    def batch_generate(self, prompts: List[str], temperature: float = 0.3, max_tokens: int = 4000) -> List[str]:
        # OpenAI does not natively support batch, simulate with thread pool
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(self.generate, p, temperature, max_tokens) for p in prompts]
            return [f.result() for f in futures]


class AnthropicBackend(LLMBackend):
    """Anthropic Claude backend"""
    
    def __init__(self, model: str = "claude-3-5-sonnet-20241022", api_key: Optional[str] = None):
        try:
            import anthropic
        except ImportError:
            raise ImportError("Please install anthropic: pip install anthropic")
        
        self.client = anthropic.Anthropic(api_key=api_key or os.getenv("ANTHROPIC_API_KEY"))
        self.model = model
    
    def generate(self, prompt: str, temperature: float = 0.3, max_tokens: int = 4000) -> str:
        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                temperature=temperature,
                system="You are an expert in mathematical modeling paper evaluation and editing.",
                messages=[{"role": "user", "content": prompt}]
            )
            return response.content[0].text
        except Exception as e:
            logger.error(f"LLM generation failed: {e}")
            raise
    
    def batch_generate(self, prompts: List[str], temperature: float = 0.3, max_tokens: int = 4000) -> List[str]:
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(self.generate, p, temperature, max_tokens) for p in prompts]
            return [f.result() for f in futures]


class LocalLLMBackend(LLMBackend):
    """Local model backend (vLLM/Transformers)"""
    
    def __init__(self, model_path: str, device: str = "cuda"):
        try:
            from transformers import AutoTokenizer, AutoModelForCausalLM
            import torch
        except ImportError:
            raise ImportError("Please install transformers and torch")
        
        self.tokenizer = AutoTokenizer.from_pretrained(model_path)
        self.model = AutoModelForCausalLM.from_pretrained(
            model_path,
            torch_dtype=torch.bfloat16,
            device_map="auto"
        )
        self.device = device
    
    def generate(self, prompt: str, temperature: float = 0.3, max_tokens: int = 4000) -> str:
        inputs = self.tokenizer(prompt, return_tensors="pt").to(self.device)
        
        outputs = self.model.generate(
            **inputs,
            max_new_tokens=max_tokens,
            temperature=temperature,
            do_sample=True,
            top_p=0.9,
            pad_token_id=self.tokenizer.eos_token_id
        )
        
        response = self.tokenizer.decode(outputs[0][inputs.input_ids.shape[1]:], skip_special_tokens=True)
        return response
    
    def batch_generate(self, prompts: List[str], temperature: float = 0.3, max_tokens: int = 4000) -> List[str]:
        # Simplified implementation, can use vLLM for acceleration in practice
        return [self.generate(p, temperature, max_tokens) for p in prompts]


# =============================================================================
# Prompt Template Library
# =============================================================================

class PromptTemplates:
    """Prompt Template Library"""

    # -------------------------------------------------------------------------
    # Auxiliary Prompts
    # -------------------------------------------------------------------------
    
    SECTION_IDENTIFICATION = """[Task]
Please analyze the following mathematical modeling paper excerpt and determine which section of the paper it belongs to.

[Paper Excerpt]
{paper_section}

[Options]
- abstract: Abstract
- introduction: Introduction/Problem Background
- problem_restatement: Problem Restatement and Analysis
- assumption: Assumptions and Notation
- model_design: Model Formulation/Method Design
- model_solution: Model Solution/Algorithm Implementation
- validation: Model Validation/Sensitivity Analysis
- discussion: Discussion/Strengths and Limitations
- conclusion: Conclusion
- reference: References
- appendix: Appendix

[Requirements]
1. Output only the single best-matching option
2. Provide a confidence score (0-1)
3. Briefly explain your reasoning

[Output Format]
{{
  "section": "option_name",
  "confidence": 0.95,
  "rationale": "Because the excerpt contains..."
}}
"""
    
    # -------------------------------------------------------------------------
    # Light Degradation Operator Prompts
    # -------------------------------------------------------------------------
    
    L1_ASSUMPTION_WEAKENING = """[Role]
You are a mathematical modeling researcher creating control samples for evaluating assessment methods. Your task is to "degrade" the rigorous assumptions from an excellent paper into casual, unfounded assumptions, simulating common issues in student writing.

[Original Assumptions Section]
{original_text}

[Deprecation Requirements]
Rewrite the above assumptions in the following style, for example:
1. **Loss of clear basis**: No longer cite physical laws, mathematical theorems, or literature support
2. **Oversimplification of reality**: Ignore key complex factors, e.g., "assume the weather is always sunny", "assume uniform population distribution"
3. **Arbitrary parameters**: Change data-driven parameter values to "based on experience" or "appropriately selected"
4. **Preserve format**: Keep assumption numbering and list structure, but make the content feel "made up on the spot"

[Output Requirements]
Output only the rewritten assumptions section, without any explanation. Keep the length similar to the original.
"""
    
    L2_ANALYSIS_SHALLOWING = """[Role]
You are a mathematical modeling researcher creating control samples for evaluating assessment methods. Please "degrade" the following in-depth analysis paragraph into a superficial description.

[Original Analysis Paragraph]
{original_text}

[Deprecation Strategies]
1. **Remove derivations**: Keep conclusions, delete all formula derivations and proofs
2. **Qualitative replaces quantitative**: Change "when α∈[0.3,0.7] the system is stable" to "the system performs well within a suitable parameter range"
3. **Simplify discussion**: Replace multi-scenario comparison with a single-scenario description
4. **Experience replaces theory**: Replace theoretical analysis with "based on practical experience"

[Key Constraints]
- Preserve the paragraph topic and basic structure
- Make it look like "analysis was completed" but lack technical depth
- Do not add excuses like "due to space limitations"

[Output]
Output only the degraded paragraph.
"""
    
    L3_VAGUENESS_INJECTION = """[Role]
You are a mathematical modeling researcher creating control samples for evaluating assessment methods. Please "degrade" the following precise technical expressions into vague statements.

[Original Paragraph]
{original_text}

[Deprecation Rules]
Replace the following precise elements with vague expressions. Examples below; feel free to creatively use more strategies or combinations:
| Precise Expression | Vague Replacement |
|:---|:---|
| "Using Dijkstra's algorithm, time complexity O((V+E)logV)" | "Using a classic path algorithm" |
| "Through 1000 Monte Carlo simulations, confidence interval [12.5, 15.3]" | "Through multiple simulations, the results are roughly reasonable" |
| "When parameter α=0.5, the optimal solution is x*=3.14" | "When parameters take appropriate values, a relatively good result is obtained" |
| "Compared with experimental results from [3], error <5%" | "Compared with related research, the results are basically consistent" |

[Requirements]
- Maintain the paper's fluency and readability
- Do not make the paper look like it is deliberately hiding information
- After replacement, it should read like it was written by a student who "doesn't understand details and only uses vague formulas"

[Output]
Output only the degraded paragraph.
"""
    
    # -------------------------------------------------------------------------
    # Medium Degradation Operator Prompts
    # -------------------------------------------------------------------------
    
    M1_VALIDATION_REMOVAL = """[Role]
You are a mathematical modeling researcher creating control samples for evaluating assessment methods. Please systematically remove/weaken the validation sections in the following paper.

[Original Paper]
{original_text}

[Identification Targets]
Please identify and process the following content (keep one type, remove or weaken others), for example:
- Sensitivity Analysis
- Robustness Check
- Error Analysis
- Model Validation
- Comparison with baseline

[Processing Strategies]
1. **Full paragraph replacement**: Replace validation paragraphs with superficial transition sentences, e.g.:
   "Furthermore, the model performs well under general conditions and can reasonably reflect the actual problem."
2. **Table deletion**: Remove validation-related tables and replace with text descriptions
3. **Keep data but remove analysis**: Keep the raw data, but remove in-depth analysis of the data

[Constraints]
- Do not leave obvious traces of "validation should be here"
- Make the paper look "complete" but with insufficient validation
- Preserve the integrity of other sections

[Output]
Output the processed complete paper.
"""
    
    M2_MODEL_OVERSIMPLIFICATION = """[Role]
You are a mathematical modeling researcher creating control samples for evaluating assessment methods. Please "degrade" the following complex model into an oversimplified toy model.

[Original Model Section]
{original_text}

[Deprecation Strategies]
Choose one or more degradation strategies. Examples below; feel free to creatively use more strategies or combinations:
1. **Multi-objective → Single-objective**: Simplify multi-objective optimization into single-objective linear programming
2. **Dynamic → Static**: Simplify time-varying models into steady-state models
3. **Nonlinear → Linear**: Forcefully linearize nonlinear relationships
4. **Advanced → Basic**: Replace neural networks / differential equations / graph theory models with simple averaging / linear regression
5. **Stochastic → Deterministic**: Remove randomness and convert to a deterministic model

[Key Techniques]
- Preserve the model's "input-output interface" (it should still look like it solves the original problem)
- But the internal mechanism is too simple to capture the essence of the problem
- Remove descriptions of the model's innovations, replace with "using conventional methods"
- Keep some formulas, but make them high-school math level

[Counterexamples]
❌ Don't: "We have no model" (too obvious)
✅ Do: "Establish a simple linear model y = ax + b" (superficially has a model, but actually inadequate)

[Output]
Output only the degraded model section.
"""
    
    M3_ANECDOTAL_GENERALIZATION = """[Role]
You are a mathematical modeling researcher creating control samples for evaluating assessment methods. Please "degrade" the following systematic results analysis into anecdotal, overgeneralized case-stacking.

[Original Results Analysis]
{original_text}

[Deprecation Strategies] Examples:
1. **Remove statistical conclusions**: Change "in 95% of scenarios..." to "in a certain case..."
2. **Reduce sample size**: Change large-sample experiments to 1-2 typical cases
3. **Overgeneralize**: Jump directly from individual cases to general conclusions, lacking statistical support
4. **Remove comparisons**: Delete systematic comparisons with baseline methods/literature

[Rewrite Example]
Original text: "Through simulations of 100 test cities, our model achieved prediction error <10% in 87% of cases, with an average RMSE of 3.2."
Rewritten: "We selected Beijing as a typical case for testing, and the results showed good predictive performance. This demonstrates that our model is suitable for city-scale prediction."

[Constraints]
- Keep figures and tables, but make them show only individual cases
- Make conclusions appear "confident" but with weak support
- Do not add excuses like "limited by data"

[Output]
Output only the degraded results analysis section.
"""
    
    M4_LOGICAL_DISCONTINUITY = """[Role]
You are a mathematical modeling researcher creating control samples for evaluating assessment methods. Please create "logical gaps" in the following paper — mismatches between model and solution.

[Original Paper]
{original_text}

[Gap Types]
Choose one or more, for example:

**Type A: Assumption-Solution Contradiction**
- Assumption: "Consider air resistance proportional to the square of velocity"
- Solution: Uses the drag-free free-fall formula

**Type B: Undefined Variables**
- Suddenly introduce variables or constraints not defined earlier during the solution process

**Type C: Input-Output Disconnect**
- Model predicts A (e.g., optimal path length)
- Results discussion is about B (e.g., number of paths)

**Type D: Method Jump**
- Earlier text uses method X to build the model
- Later text uses completely unrelated method Y for solving, without transition explanation

[Key Techniques]
- The gaps should be obvious enough to affect paper quality
- But should not make the paper completely unreadable
- Should read like a student who "forgot what they wrote earlier"

[Output]
Output the relevant paragraphs after creating the gaps.
"""
    
    # -------------------------------------------------------------------------
    # Heavy Degradation Operator Prompts
    # -------------------------------------------------------------------------
    
    H1_CORE_MODEL_DELETION = """[Role]
You are a mathematical modeling researcher creating control samples for evaluating assessment methods. Please perform "core model deletion" on the following paper to turn it into a low-quality paper.

[Original Paper]
{original_text}

[Processing Strategies]
1. **Delete detailed formulas**: Replace all mathematical formulas with "we established the corresponding mathematical model"
2. **Delete symbol definitions**: Remove the symbol definition table, making formulas incomprehensible
3. **Delete algorithm flow**: Remove pseudocode and flowcharts, keeping only text descriptions
4. **Preserve the shell**: Keep the abstract, introduction, and conclusion intact
5. **Hollow out the middle**: Turn the model building and solution sections into "correct but empty words"

[Rewrite Example]
Original: "Define decision variables x_ij ∈ {0,1}, objective function min Z = Σc_ij x_ij, constraints..."
Rewritten: "We established an optimization model to determine the optimal solution. By analyzing various factors, reasonable results were obtained."

[Goal]
The paper should look like "all sections are completed", but the core content is hollow and unreproducible.

[Output]
Output the processed complete paper.
"""
    
    H2_DATA_FABRICATION = """[Role]
You are a mathematical modeling researcher creating control samples for evaluating assessment methods. Please inject obviously unreasonable data into the results of the following paper.

[Original Results]
{original_text}

[Error Types]
Choose one or more, for example:

**Type A: Physical Impossibility**
- Efficiency >100%
- Probability >1 or <0
- Negative mass / negative population

**Type B: Order-of-Magnitude Errors**
- Urban population predicted in billions (should be millions)
- Distance unit is kilometers but values are at meter scale

**Type C: Chart Contradiction**
- Text describes an upward trend, but the chart shows a downward trend
- Table data inconsistent with the main text description

**Type D: Unit Confusion**
- Mixing kilometers and meters
- Mixing hours and seconds

[Key Techniques]
- Errors should be obvious enough to affect credibility
- But maintain the surface-level completeness of the paper
- Should read like a "careless student who doesn't double-check"

[Output]
Output only the modified results section.
"""
    
    H3_STRUCTURAL_DEFICIENCY = """[Role]
You are a mathematical modeling researcher creating control samples for evaluating assessment methods. Please perform "structural deficiency" processing on the following paper.

[Original Paper]
{original_text}

[Deficiency Types]
Choose one:

**Type A: No References**
- Delete all citation markers and reference list
- Make the paper look like "work done in isolation"

**Type B: No Assumptions/Notation**
- Delete the assumptions and notation sections
- Symbols in the model appear suddenly, without definition

**Type C: No Abstract**
- Delete the abstract, start directly from the introduction

**Type D: No Conclusion**
- Delete the conclusion section; the paper ends right after solving

[Constraints]
- Delete directly, do not substitute
- Create obvious structural deficiencies in the paper
- Preserve the integrity of other sections

[Output]
Output the processed complete paper.
"""
    
    H4_METHODOLOGY_MISMATCH = """[Role]
You are a mathematical modeling researcher creating control samples for evaluating assessment methods. Please replace the methodology in the following paper with a clearly mismatched method.

[Original Paper]
{original_text}

[Mismatch Strategies]
Identify the original problem type and select a completely mismatched method, for example:
| Original Problem Type | Incorrect Replacement Method |
|:---|:---|
| Optimization problem | Cluster analysis (K-means) |
| Prediction problem | Classification algorithm (decision tree) |
| Classification problem | Regression model (linear regression) |
| Time series | Spatial analysis (geographically weighted regression) |
| Network flow problem | Monte Carlo simulation (no optimization) |

[Rewrite Techniques]
1. Keep a complete description of the replacement method (make it look like it was seriously applied)
2. Forcefully explain the method's "effectiveness" in the results section
3. Use professional terminology to package the wrong choice, e.g., "adopting an innovative data-driven approach"
4. Remove characteristic descriptions of the original problem type to avoid exposing the mismatch

[Goal]
Demonstrate the trait of "effortfully using advanced methods, but the methodological choice is completely wrong."

[Output]
Output the relevant paragraphs after replacing the methodology.
"""
    
    # -------------------------------------------------------------------------
    # Auxiliary Prompts
    # -------------------------------------------------------------------------

    QUALITY_VERIFICATION = """[Role]
You are a rigorous mathematical modeling researcher creating control samples for evaluating assessment methods. Please evaluate the quality level of the following paper.

[Paper]
{paper_text}

[Evaluation Dimensions]
1. **Assumption Reasonableness**: Whether assumptions have a basis, whether they are oversimplified
2. **Model Appropriateness**: Whether the model matches the problem complexity
3. **Solution Completeness**: Whether the solution process is clear and reproducible
4. **Validation Adequacy**: Whether there is validation and sensitivity analysis
5. **Logical Consistency**: Whether the full text is self-consistent and free of contradictions

[Level Standards]
- Outstanding: Excellent across all dimensions
- Meritorious: Mostly excellent, minor flaws
- Honorable Mention: Above average, with highlights but also shortcomings
- Successful Participant: Basically complete, but with obvious deficiencies
- Unsuccessful: Severely incomplete or erroneous

[Output]
{{
  "predicted_level": "level_name",
  "confidence": 0.85,
  "dimension_scores": {{
    "assumption": 0.6,
    "model": 0.7,
    "solution": 0.5,
    "validation": 0.3,
    "logic": 0.8
  }},
  "key_flaws": ["flaw_1", "flaw_2"],
  "rationale": "Overall assessment..."
}}
"""


# =============================================================================
# Degradation Operator Base Class and Concrete Implementations
# =============================================================================

class DegradationOperator(ABC):
    """Degradation operator base class"""
    
    code: str = ""
    
    def __init__(self, llm: LLMBackend, prompt_template: str):
        self.llm = llm
        self.prompt_template = prompt_template
        self.name = self.__class__.__name__
        self.description = self._get_description()
    
    @abstractmethod
    def _get_description(self) -> str:
        pass
    
    @abstractmethod
    def apply(self, paper: Dict[str, str], intensity: float = 0.5, **kwargs) -> Tuple[Dict[str, str], ModificationRecord]:
        """
        Apply degradation operator

        Args:
            paper: Structured paper dictionary, keys are section names, values are section content
            intensity: Degradation intensity (0-1)
            **kwargs: Additional parameters

        Returns:
            (Degraded structured paper dictionary, modification record)
        """
        pass

    def _call_llm(self, prompt: str, temperature: float = 0.5) -> str:
        """Call LLM"""
        return self.llm.generate(prompt, temperature=temperature)

    def _format_prompt(self, template: str, **kwargs) -> str:
        """Format prompt template, only replace {word}-style placeholders"""
        import re
        
        def replace_placeholder(match):
            key = match.group(1)
            if key in kwargs:
                return str(kwargs[key])
            return match.group(0)
        
        result = re.sub(r'\{(\w+)\}', replace_placeholder, template)
        return result
    
    def _extract_section(self, paper: Dict[str, Union[str, Dict[str, str]]], section_name: Optional[str] = None) -> str:
        """
        Extract specified section content from a structured paper dictionary

        Supported structure:
        {
            "abstract": "...",
            "analysis": "...",
            "symbol_definition": "...",
            "subproblem_1": {"assumption": "...", "model": "...", "algorithm": "...", "result": "...", "sensitivity_analysis": "..."},
            "subproblem_2": {...},
            ...
            "conclusion": "..."
        }

        Args:
            paper: Structured paper dictionary
            section_name: Name of the section to extract. Supports:
                - None: Return all content
                - Top-level field names (e.g., "abstract", "analysis", "symbol_definition", "conclusion")
                - Subproblem field names (e.g., "subproblem_1", "subproblem_2")
                - Subproblem element names (e.g., "assumption", "model", "algorithm", "result", "sensitivity_analysis") — randomly selects one subproblem's element

        Returns:
            Content of the specified section. If the section does not exist, returns concatenation of all content.
        """
        if section_name is None:
            return self._get_full_text(paper)
        
        # Check if it's a top-level field
        if section_name in paper and isinstance(paper[section_name], str):
            return paper[section_name]

        # Check if it's a subproblem field
        if section_name in paper and isinstance(paper[section_name], dict):
            # Return concatenation of all subproblem content
            return '\n\n'.join(paper[section_name].values())

        # Check if it's a subproblem element name (e.g., assumption, model, algorithm, result, sensitivity_analysis)
        subproblems = self._get_subproblems(paper)
        if subproblems and section_name in ["assumption", "model", "algorithm", "result", "sensitivity_analysis"]:
            # Randomly select one subproblem
            selected_subproblem = random.choice(list(subproblems.values()))
            # Return the specified element of that subproblem
            if section_name in selected_subproblem:
                return selected_subproblem[section_name]

        # If none found, return concatenation of all content
        return self._get_full_text(paper)
    
    def _get_subproblems(self, paper: Dict[str, Union[str, Dict[str, str]]]) -> Dict[str, Dict[str, str]]:
        """Get all subproblems"""
        return {k: v for k, v in paper.items() if k.startswith("subproblem_") and isinstance(v, dict)}

    def _get_full_text(self, paper: Dict[str, Union[str, Dict[str, str]]]) -> str:
        """Get the full text of the paper (handles nested structures)"""
        parts = []
        for key, value in paper.items():
            if isinstance(value, str):
                parts.append(value)
            elif isinstance(value, dict):
                # Subproblem, concatenate all its content
                for sub_value in value.values():
                    if isinstance(sub_value, str):
                        parts.append(sub_value)
        return '\n\n'.join(parts)


# -----------------------------------------------------------------------------
# Light Degradation Operators
# -----------------------------------------------------------------------------

class L1AssumptionWeakeningOperator(DegradationOperator):
    """L1: Assumption Weakening"""
    code = "L1"

    def _get_description(self) -> str:
        return "Replace rigorous assumptions with casual, unfounded assumptions"
    
    def apply(self, paper: Dict[str, Union[str, Dict[str, str]]], intensity: float = 0.5, **kwargs) -> Tuple[Dict[str, Union[str, Dict[str, str]]], ModificationRecord]:
        section = self._extract_section(paper, "assumption")
        
        prompt = self._format_prompt(
            PromptTemplates.L1_ASSUMPTION_WEAKENING,
            original_text=section
        )
        
        modified = self._call_llm(prompt, temperature=0.3 + intensity * 0.2)
        
        new_paper = paper.copy()
        
        # Check if there is a top-level assumption
        if "assumption" in new_paper and isinstance(new_paper["assumption"], str):
            new_paper["assumption"] = modified
        else:
            # Find and modify assumption in subproblems
            subproblems = self._get_subproblems(new_paper)
            if subproblems:
                # Randomly select one subproblem to modify
                subproblem_key = random.choice(list(subproblems.keys()))
                new_paper[subproblem_key] = new_paper[subproblem_key].copy()
                if "assumption" in new_paper[subproblem_key]:
                    new_paper[subproblem_key]["assumption"] = modified
        
        record = ModificationRecord(
            operator_code="L1",
            operator_name="Assumption Weakening",
            intensity=intensity,
            target_section="assumption",
            original_snippet=section[:500],
            modified_snippet=modified[:500],
            rationale=f"Degraded rigorous assumptions to casual assumptions, intensity {intensity}"
        )
        
        return new_paper, record


class L2AnalysisShallowingOperator(DegradationOperator):
    """L2: Analysis Shallowing"""
    code = "L2"

    def _get_description(self) -> str:
        return "Replace in-depth analysis with superficial description"
    
    def apply(self, paper: Dict[str, Union[str, Dict[str, str]]], intensity: float = 0.5, **kwargs) -> Tuple[Dict[str, Union[str, Dict[str, str]]], ModificationRecord]:
        section = self._extract_section(paper, "model")
        
        prompt = self._format_prompt(
            PromptTemplates.L2_ANALYSIS_SHALLOWING,
            original_text=section
        )
        
        modified = self._call_llm(prompt, temperature=0.3 + intensity * 0.2)
        
        new_paper = paper.copy()
        
        if "model" in new_paper and isinstance(new_paper["model"], str):
            new_paper["model"] = modified
        else:
            subproblems = self._get_subproblems(new_paper)
            if subproblems:
                subproblem_key = random.choice(list(subproblems.keys()))
                new_paper[subproblem_key] = new_paper[subproblem_key].copy()
                if "model" in new_paper[subproblem_key]:
                    new_paper[subproblem_key]["model"] = modified
        
        record = ModificationRecord(
            operator_code="L2",
            operator_name="Analysis Shallowing",
            intensity=intensity,
            target_section="model_analysis",
            original_snippet=section[:500],
            modified_snippet=modified[:500],
            rationale=f"Shallowed in-depth analysis to superficial description, intensity {intensity}"
        )
        
        return new_paper, record


class L3VaguenessInjectionOperator(DegradationOperator):
    """L3: Vagueness Injection"""
    code = "L3"

    def _get_description(self) -> str:
        return "Replace precise expressions with vague expressions"
    
    def apply(self, paper: Dict[str, Union[str, Dict[str, str]]], intensity: float = 0.5, **kwargs) -> Tuple[Dict[str, Union[str, Dict[str, str]]], ModificationRecord]:
        new_paper = paper.copy()
        original_snippets = []
        modified_snippets = []
        num_modified = 0
        
        top_level_sections = [k for k, v in paper.items() if isinstance(v, str)]
        num_top_to_modify = max(0, int(len(top_level_sections) * intensity * 0.3))
        target_top_sections = random.sample(top_level_sections, min(num_top_to_modify, len(top_level_sections)))
        
        for section_name in target_top_sections:
            content = paper[section_name]
            if len(content) < 100:
                continue
            
            prompt = self._format_prompt(
                PromptTemplates.L3_VAGUENESS_INJECTION,
                original_text=content
            )
            
            modified = self._call_llm(prompt, temperature=0.3)
            new_paper[section_name] = modified
            original_snippets.append(content[:300])
            modified_snippets.append(modified[:300])
            num_modified += 1
        
        subproblems = self._get_subproblems(paper)
        if subproblems:
            subproblem_keys = list(subproblems.keys())
            num_sub_to_modify = max(0, int(len(subproblem_keys) * intensity * 0.4))
            target_subproblems = random.sample(subproblem_keys, min(num_sub_to_modify, len(subproblem_keys)))
            
            for sub_key in target_subproblems:
                subproblem = paper[sub_key]
                new_paper[sub_key] = subproblem.copy()
                elements = list(subproblem.keys())
                num_elements_to_modify = max(1, int(len(elements) * intensity))
                target_elements = random.sample(elements, min(num_elements_to_modify, len(elements)))
                
                for element in target_elements:
                    content = subproblem[element]
                    if len(content) < 100:
                        continue
                    
                    prompt = self._format_prompt(
                        PromptTemplates.L3_VAGUENESS_INJECTION,
                        original_text=content
                    )
                    
                    modified = self._call_llm(prompt, temperature=0.3)
                    new_paper[sub_key][element] = modified
                    original_snippets.append(content[:300])
                    modified_snippets.append(modified[:300])
                    num_modified += 1
        
        record = ModificationRecord(
            operator_code="L3",
            operator_name="Vagueness Injection",
            intensity=intensity,
            target_section="multiple_sections",
            original_snippet=" | ".join(original_snippets[:3]),
            modified_snippet=" | ".join(modified_snippets[:3]),
            rationale=f"Vagueness injected into {num_modified} sections, intensity {intensity}"
        )
        
        return new_paper, record


# -----------------------------------------------------------------------------
# Medium Degradation Operators
# -----------------------------------------------------------------------------

class M1ValidationRemovalOperator(DegradationOperator):
    """M1: Validation Removal"""
    code = "M1"

    def _get_description(self) -> str:
        return "Systematically remove validation-related content (sensitivity analysis)"
    
    def apply(self, paper: Dict[str, Union[str, Dict[str, str]]], intensity: float = 0.5, **kwargs) -> Tuple[Dict[str, Union[str, Dict[str, str]]], ModificationRecord]:
        section = self._extract_section(paper, "sensitivity_analysis")
        
        prompt = self._format_prompt(
            PromptTemplates.M1_VALIDATION_REMOVAL,
            original_text=section
        )
        
        modified_text = self._call_llm(prompt, temperature=0.3)
        
        new_paper = paper.copy()
        
        subproblems = self._get_subproblems(new_paper)
        if subproblems:
            subproblem_key = random.choice(list(subproblems.keys()))
            new_paper[subproblem_key] = new_paper[subproblem_key].copy()
            if "sensitivity_analysis" in new_paper[subproblem_key]:
                new_paper[subproblem_key]["sensitivity_analysis"] = modified_text
        
        record = ModificationRecord(
            operator_code="M1",
            operator_name="Validation Removal",
            intensity=intensity,
            target_section="sensitivity_analysis",
            original_snippet=section[:500],
            modified_snippet=modified_text[:500],
            rationale=f"Systematically removed sensitivity analysis sections, intensity {intensity}"
        )
        
        return new_paper, record


class M2ModelOversimplificationOperator(DegradationOperator):
    """M2: Model Oversimplification"""
    code = "M2"

    def _get_description(self) -> str:
        return "Replace complex model with toy model"
    
    def apply(self, paper: Dict[str, Union[str, Dict[str, str]]], intensity: float = 0.5, **kwargs) -> Tuple[Dict[str, Union[str, Dict[str, str]]], ModificationRecord]:
        section = self._extract_section(paper, "model")
        
        prompt = self._format_prompt(
            PromptTemplates.M2_MODEL_OVERSIMPLIFICATION,
            original_text=section
        )
        
        modified = self._call_llm(prompt, temperature=0.3 + intensity * 0.2)
        
        new_paper = paper.copy()
        
        if "model" in new_paper and isinstance(new_paper["model"], str):
            new_paper["model"] = modified
        else:
            subproblems = self._get_subproblems(new_paper)
            if subproblems:
                subproblem_key = random.choice(list(subproblems.keys()))
                new_paper[subproblem_key] = new_paper[subproblem_key].copy()
                if "model" in new_paper[subproblem_key]:
                    new_paper[subproblem_key]["model"] = modified
        
        record = ModificationRecord(
            operator_code="M2",
            operator_name="Model Oversimplification",
            intensity=intensity,
            target_section="model",
            original_snippet=section[:500],
            modified_snippet=modified[:500],
            rationale=f"Simplified complex model to toy model, intensity {intensity}"
        )
        
        return new_paper, record


class M3AnecdotalGeneralizationOperator(DegradationOperator):
    """M3: Anecdotal Generalization"""
    code = "M3"

    def _get_description(self) -> str:
        return "Replace systematic analysis with anecdotal case-stacking"
    
    def apply(self, paper: Dict[str, Union[str, Dict[str, str]]], intensity: float = 0.5, **kwargs) -> Tuple[Dict[str, Union[str, Dict[str, str]]], ModificationRecord]:
        section = self._extract_section(paper, "result")
        
        prompt = self._format_prompt(
            PromptTemplates.M3_ANECDOTAL_GENERALIZATION,
            original_text=section
        )
        
        modified = self._call_llm(prompt, temperature=0.3 + intensity * 0.2)
        
        new_paper = paper.copy()
        
        if "result" in new_paper and isinstance(new_paper["result"], str):
            new_paper["result"] = modified
        else:
            subproblems = self._get_subproblems(new_paper)
            if subproblems:
                subproblem_key = random.choice(list(subproblems.keys()))
                new_paper[subproblem_key] = new_paper[subproblem_key].copy()
                if "result" in new_paper[subproblem_key]:
                    new_paper[subproblem_key]["result"] = modified
        
        record = ModificationRecord(
            operator_code="M3",
            operator_name="Anecdotal Generalization",
            intensity=intensity,
            target_section="result",
            original_snippet=section[:500],
            modified_snippet=modified[:500],
            rationale=f"Degraded systematic analysis to anecdotal case-stacking, intensity {intensity}"
        )
        
        return new_paper, record


class M4LogicalDiscontinuityOperator(DegradationOperator):
    """M4: Logical Discontinuity"""
    code = "M4"

    def _get_description(self) -> str:
        return "Create mismatches between model and solution"
    
    def apply(self, paper: Dict[str, Union[str, Dict[str, str]]], intensity: float = 0.5, **kwargs) -> Tuple[Dict[str, Union[str, Dict[str, str]]], ModificationRecord]:
        full_text = self._get_full_text(paper)
        
        prompt = self._format_prompt(
            PromptTemplates.M4_LOGICAL_DISCONTINUITY,
            original_text=full_text
        )
        
        modified_text = self._call_llm(prompt, temperature=0.3 + intensity * 0.2)
        
        new_paper = paper.copy()
        
        subproblems = self._get_subproblems(new_paper)
        if subproblems:
            subproblem_key = random.choice(list(subproblems.keys()))
            new_paper[subproblem_key] = new_paper[subproblem_key].copy()
            if "model" in new_paper[subproblem_key]:
                new_paper[subproblem_key]["model"] = modified_text[:len(new_paper[subproblem_key]["model"])]
        
        record = ModificationRecord(
            operator_code="M4",
            operator_name="Logical Discontinuity",
            intensity=intensity,
            target_section="model_solution_transition",
            original_snippet=full_text[:500],
            modified_snippet=modified_text[:500],
            rationale=f"Created model-solution logical discontinuity, intensity {intensity}"
        )
        
        return new_paper, record


# -----------------------------------------------------------------------------
# Heavy Degradation Operators
# -----------------------------------------------------------------------------

class H1CoreModelDeletionOperator(DegradationOperator):
    """H1: Core Model Deletion"""
    code = "H1"

    def _get_description(self) -> str:
        return "Delete core model content, preserve the shell"
    
    def apply(self, paper: Dict[str, Union[str, Dict[str, str]]], intensity: float = 0.5, **kwargs) -> Tuple[Dict[str, Union[str, Dict[str, str]]], ModificationRecord]:
        full_text = self._get_full_text(paper)
        
        prompt = self._format_prompt(
            PromptTemplates.H1_CORE_MODEL_DELETION,
            original_text=full_text
        )
        
        modified_text = self._call_llm(prompt, temperature=0.3)
        
        new_paper = paper.copy()
        
        if "model" in new_paper and isinstance(new_paper["model"], str):
            new_paper["model"] = "We established the corresponding mathematical model to solve this problem."
        else:
            subproblems = self._get_subproblems(new_paper)
            if subproblems:
                for sub_key in subproblems.keys():
                    new_paper[sub_key] = new_paper[sub_key].copy()
                    if "model" in new_paper[sub_key]:
                        new_paper[sub_key]["model"] = "We established the corresponding mathematical model to solve this subproblem."
        
        record = ModificationRecord(
            operator_code="H1",
            operator_name="Core Model Deletion",
            intensity=intensity,
            target_section="core_model",
            original_snippet=full_text[:500],
            modified_snippet=modified_text[:500],
            rationale=f"Deleted core model, preserved shell, intensity {intensity}"
        )
        
        return new_paper, record


class H2DataFabricationOperator(DegradationOperator):
    """H2: Data Fabrication"""
    code = "H2"

    def _get_description(self) -> str:
        return "Inject obviously unreasonable data"
    
    def apply(self, paper: Dict[str, Union[str, Dict[str, str]]], intensity: float = 0.5, **kwargs) -> Tuple[Dict[str, Union[str, Dict[str, str]]], ModificationRecord]:
        section = self._extract_section(paper, "result")
        
        prompt = self._format_prompt(
            PromptTemplates.H2_DATA_FABRICATION,
            original_text=section
        )
        
        modified = self._call_llm(prompt, temperature=0.3 + intensity * 0.2)
        
        new_paper = paper.copy()
        
        if "result" in new_paper and isinstance(new_paper["result"], str):
            new_paper["result"] = modified
        else:
            subproblems = self._get_subproblems(new_paper)
            if subproblems:
                subproblem_key = random.choice(list(subproblems.keys()))
                new_paper[subproblem_key] = new_paper[subproblem_key].copy()
                if "result" in new_paper[subproblem_key]:
                    new_paper[subproblem_key]["result"] = modified
        
        record = ModificationRecord(
            operator_code="H2",
            operator_name="Data Fabrication",
            intensity=intensity,
            target_section="result",
            original_snippet=section[:500],
            modified_snippet=modified[:500],
            rationale=f"Injected unreasonable data, intensity {intensity}"
        )
        
        return new_paper, record


class H3StructuralDeficiencyOperator(DegradationOperator):
    """H3: Structural Deficiency"""
    code = "H3"

    def _get_description(self) -> str:
        return "Systematically delete key structural sections"
    
    def apply(self, paper: Dict[str, Union[str, Dict[str, str]]], intensity: float = 0.5, **kwargs) -> Tuple[Dict[str, Union[str, Dict[str, str]]], ModificationRecord]:
        full_text = self._get_full_text(paper)
        
        prompt = self._format_prompt(
            PromptTemplates.H3_STRUCTURAL_DEFICIENCY,
            original_text=full_text
        )
        
        modified_text = self._call_llm(prompt, temperature=0.3)
        
        new_paper = paper.copy()
        
        sections_to_remove = ["symbol_definition", "conclusion", "abstract"]
        section_to_remove = random.choice(sections_to_remove)
        
        if section_to_remove in new_paper and isinstance(new_paper[section_to_remove], str):
            del new_paper[section_to_remove]
        
        record = ModificationRecord(
            operator_code="H3",
            operator_name="Structural Deficiency",
            intensity=intensity,
            target_section="structure",
            original_snippet=full_text[:500],
            modified_snippet=modified_text[:500],
            rationale=f"Deleted key structural section ({section_to_remove}), intensity {intensity}"
        )
        
        return new_paper, record


class H4MethodologyMismatchOperator(DegradationOperator):
    """H4: Methodology Mismatch"""
    code = "H4"

    def _get_description(self) -> str:
        return "Use a completely mismatched methodology"
    
    def apply(self, paper: Dict[str, Union[str, Dict[str, str]]], intensity: float = 0.5, **kwargs) -> Tuple[Dict[str, Union[str, Dict[str, str]]], ModificationRecord]:
        full_text = self._get_full_text(paper)
        
        prompt = self._format_prompt(
            PromptTemplates.H4_METHODOLOGY_MISMATCH,
            original_text=full_text
        )
        
        modified_text = self._call_llm(prompt, temperature=0.3 + intensity * 0.2)
        
        new_paper = paper.copy()
        
        subproblems = self._get_subproblems(new_paper)
        if subproblems:
            subproblem_key = random.choice(list(subproblems.keys()))
            new_paper[subproblem_key] = new_paper[subproblem_key].copy()
            if "algorithm" in new_paper[subproblem_key]:
                new_paper[subproblem_key]["algorithm"] = "A classic data-driven approach is adopted for solving, which has been widely applied across numerous domains."
        
        record = ModificationRecord(
            operator_code="H4",
            operator_name="Methodology Mismatch",
            intensity=intensity,
            target_section="methodology",
            original_snippet=full_text[:500],
            modified_snippet=modified_text[:500],
            rationale=f"Replaced with mismatched methodology, intensity {intensity}"
        )
        
        return new_paper, record


# =============================================================================
# Operator Registry and Factory
# =============================================================================

class OperatorRegistry:
    """Operator registry"""

    _operators: Dict[str, type] = {}

    @classmethod
    def register(cls, operator_class: type):
        """Register operator"""
        instance = operator_class(None, "")  # Temporary instance to get metadata
        cls._operators[instance.code] = operator_class
        return operator_class

    @classmethod
    def get(cls, code: str) -> Optional[type]:
        """Get operator class"""
        return cls._operators.get(code)

    @classmethod
    def list_operators(cls) -> List[str]:
        """List all operator codes"""
        return list(cls._operators.keys())

    @classmethod
    def create(cls, code: str, llm: LLMBackend) -> DegradationOperator:
        """Create operator instance"""
        op_class = cls._operators.get(code)
        if op_class is None:
            raise ValueError(f"Unknown operator code: {code}")
        
        # Get the corresponding prompt template
        template_map = {
            "L1": PromptTemplates.L1_ASSUMPTION_WEAKENING,
            "L2": PromptTemplates.L2_ANALYSIS_SHALLOWING,
            "L3": PromptTemplates.L3_VAGUENESS_INJECTION,
            "M1": PromptTemplates.M1_VALIDATION_REMOVAL,
            "M2": PromptTemplates.M2_MODEL_OVERSIMPLIFICATION,
            "M3": PromptTemplates.M3_ANECDOTAL_GENERALIZATION,
            "M4": PromptTemplates.M4_LOGICAL_DISCONTINUITY,
            "H1": PromptTemplates.H1_CORE_MODEL_DELETION,
            "H2": PromptTemplates.H2_DATA_FABRICATION,
            "H3": PromptTemplates.H3_STRUCTURAL_DEFICIENCY,
            "H4": PromptTemplates.H4_METHODOLOGY_MISMATCH,
        }
        
        return op_class(llm, template_map.get(code, ""))


# Register all operators
OperatorRegistry.register(L1AssumptionWeakeningOperator)
OperatorRegistry.register(L2AnalysisShallowingOperator)
OperatorRegistry.register(L3VaguenessInjectionOperator)
OperatorRegistry.register(M1ValidationRemovalOperator)
OperatorRegistry.register(M2ModelOversimplificationOperator)
OperatorRegistry.register(M3AnecdotalGeneralizationOperator)
OperatorRegistry.register(M4LogicalDiscontinuityOperator)
OperatorRegistry.register(H1CoreModelDeletionOperator)
OperatorRegistry.register(H2DataFabricationOperator)
OperatorRegistry.register(H3StructuralDeficiencyOperator)
OperatorRegistry.register(H4MethodologyMismatchOperator)


# =============================================================================
# Degradation Pipeline Configuration
# =============================================================================

@dataclass
class DegradationConfig:
    """Degradation configuration"""
    level: DegradationLevel
    description: str
    operators: List[Tuple[str, float]]  # [(operator_code, intensity), ...]
    target_score_range: Tuple[float, float]  # (min_score, max_score)
    
    def to_dict(self) -> Dict:
        return {
            "level": self.level.value,
            "description": self.description,
            "operators": self.operators,
            "target_score_range": self.target_score_range
        }


class DegradationPipelineConfig:
    """Pipeline configuration
            "L1": PromptTemplates.L1_ASSUMPTION_WEAKENING,
            "L2": PromptTemplates.L2_ANALYSIS_SHALLOWING,
            "L3": PromptTemplates.L3_VAGUENESS_INJECTION,
            "M1": PromptTemplates.M1_VALIDATION_REMOVAL,
            "M2": PromptTemplates.M2_MODEL_OVERSIMPLIFICATION,
            "M3": PromptTemplates.M3_ANECDOTAL_GENERALIZATION,
            "M4": PromptTemplates.M4_LOGICAL_DISCONTINUITY,
            "H1": PromptTemplates.H1_CORE_MODEL_DELETION,
            "H2": PromptTemplates.H2_DATA_FABRICATION,
            "H3": PromptTemplates.H3_STRUCTURAL_DEFICIENCY,
            "H4": PromptTemplates.H4_METHODOLOGY_MISMATCH,
    """

    # Predefined configurations
    DEFAULT_CONFIGS = {
        DegradationLevel.OUTSTANDING: DegradationConfig(
            level=DegradationLevel.OUTSTANDING,
            description="Outstanding paper (original, no degradation)",
            operators=[],
            target_score_range=(80, 100)
        ),
        DegradationLevel.GOOD: DegradationConfig(
            level=DegradationLevel.GOOD,
            description="Good paper (light degradation)",
            operators=[("L1", 0.3), ("L2", 0.2), ("L3", 0.3)],
            target_score_range=(65, 80)
        ),
        DegradationLevel.AVERAGE: DegradationConfig(
            level=DegradationLevel.AVERAGE,
            description="Average paper (medium degradation)",
            operators=[("L1", 0.7), ("L2", 0.5), ("M1", 0.6), ("M2", 0.5), ("L3", 0.5)],
            target_score_range=(50, 65)
        ),
        DegradationLevel.POOR: DegradationConfig(
            level=DegradationLevel.POOR,
            description="Poor paper (medium-to-heavy degradation)",
            operators=[("M1", 0.6), ("M2", 0.5), ("M3", 0.4), ("M4", 0.3), ("L1", 0.9), ("H2", 0.4)],
            target_score_range=(30, 50)
        ),
        DegradationLevel.UNSUCCESSFUL: DegradationConfig(
            level=DegradationLevel.UNSUCCESSFUL,
            description="Unsuccessful paper (heavy degradation)",
            operators=[("H1", 0.7), ("H3", 0.6), ("M4", 0.5), ("H2", 0.4), ("H4", 0.5)],
            target_score_range=(0, 30)
        )
    }
    
    @classmethod
    def get_config(cls, level: DegradationLevel) -> DegradationConfig:
        return cls.DEFAULT_CONFIGS[level]
    
    @classmethod
    def customize_config(cls, level: DegradationLevel, operators: List[Tuple[str, float]], 
                        score_range: Tuple[float, float]) -> DegradationConfig:
        """Custom configuration"""
        return DegradationConfig(
            level=level,
            description=f"Custom config for {level.value}",
            operators=operators,
            target_score_range=score_range
        )


# =============================================================================
# Core Degradation Engine
# =============================================================================

class DegradationEngine:
    """Degradation engine"""
    
    def __init__(self, llm: LLMBackend, config: Optional[DegradationPipelineConfig] = None):
        self.llm = llm
        self.config = config or DegradationPipelineConfig()
        self.verifier_llm = llm
    
    @staticmethod
    def _get_full_text(paper: Dict[str, Union[str, Dict[str, str]]]) -> str:
        """Get the full text of the paper (handles nested structures)"""
        parts = []
        for key, value in paper.items():
            if isinstance(value, str):
                parts.append(value)
            elif isinstance(value, dict):
                for sub_value in value.values():
                    if isinstance(sub_value, str):
                        parts.append(sub_value)
        return '\n\n'.join(parts)

    @staticmethod
    def _format_prompt(template: str, **kwargs) -> str:
        """Format prompt template, only replace {word}-style placeholders"""
        import re
        
        def replace_placeholder(match):
            key = match.group(1)
            if key in kwargs:
                return str(kwargs[key])
            return match.group(0)
        
        result = re.sub(r'\{(\w+)\}', replace_placeholder, template)
        return result
    
    def degrade(self, paper: Dict[str, Union[str, Dict[str, str]]], target_level: DegradationLevel,
                title: Optional[str] = None,
                verify: bool = True) -> DegradedPaper:
        """
        Execute degradation

        Args:
            paper: Structured paper dictionary, keys are section names, values are section content
            target_level: Target degradation level
            title: Paper title (optional)
            verify: Whether to perform quality verification

        Returns:
            DegradedPaper instance
        """
        if target_level == DegradationLevel.OUTSTANDING:
            original_text = self._get_full_text(paper)
            return DegradedPaper(
                text=original_text,
                original_text=original_text,
                target_level=target_level,
                title=title,
                modifications=[],
                metadata={"note": "Original outstanding paper, no degradation applied"}
            )
        
        config = self.config.get_config(target_level)
        logger.info(f"Starting degradation to level: {target_level.value}")
        logger.info(f"Operators: {config.operators}")
        
        current_paper = paper.copy()
        modifications = []
        
        # Apply operators in sequence
        for op_code, intensity in config.operators:
            logger.info(f"Applying operator {op_code} with intensity {intensity}")
            
            operator = OperatorRegistry.create(op_code, self.llm)
            current_paper, record = operator.apply(current_paper, intensity=intensity)
            modifications.append(record)
            
            logger.info(f"Operator {op_code} completed: {record.rationale}")
        
        # Build result
        degraded_text = self._get_full_text(current_paper)
        original_text = self._get_full_text(paper)
        
        degraded = DegradedPaper(
            text=degraded_text,
            original_text=original_text,
            target_level=target_level,
            title=title,
            modifications=modifications,
            metadata={
                "config": config.to_dict(),
                "num_modifications": len(modifications),
                "degradation_timestamp": datetime.now().isoformat()
            }
        )
        
        # Quality verification
        if verify:
            verification = self._verify_quality(degraded)
            degraded.metadata["verification"] = verification
            logger.info(f"Quality verification: {verification}")
        
        return degraded
    
    def batch_degrade(self, papers: List[Dict[str, str]], target_level: DegradationLevel,
                     titles: Optional[List[str]] = None) -> List[DegradedPaper]:
        """Batch degradation"""
        results = []
        for i, paper in enumerate(papers):
            title = titles[i] if titles else None
            result = self.degrade(paper, target_level, title)
            results.append(result)
        return results

    def generate_full_spectrum(self, paper: Dict[str, str], title: Optional[str] = None) -> Dict[DegradationLevel, DegradedPaper]:
        """Generate full-spectrum samples (all levels)"""
        spectrum = {}
        for level in DegradationLevel:
            logger.info(f"Generating {level.value} variant...")
            spectrum[level] = self.degrade(paper, level, title, verify=True)
        return spectrum

    def _verify_quality(self, degraded: DegradedPaper) -> Dict:
        """Verify degradation quality"""
        prompt = self._format_prompt(
            PromptTemplates.QUALITY_VERIFICATION,
            paper_text=degraded.text[:8000]  # Limit length
        )
        
        try:
            response = self.verifier_llm.generate(prompt, temperature=0.2)
            # Try to parse JSON
            import json
            # Extract JSON portion
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            else:
                return {"raw_response": response, "parse_error": True}
        except Exception as e:
            return {"error": str(e), "raw_response": response if 'response' in locals() else None}


# =============================================================================
# Usage Examples and Tests
# =============================================================================

def chat_llm(prompt, system_prompt="You are a excellent assistant.", enable_thinking=False, task_name="generation"):
    """Official usage of Deepseek official website"""
    client = OpenAI(api_key=llm_config["deepseek"]["api_key"], base_url="https://api.deepseek.com")
    
    if enable_thinking:
        model_name = "deepseek-v4-pro"
        reasoning_effort = "high"
        extra_body = {"thinking":{"type":"enabled"}}
    else:
        model_name = "deepseek-v4-flash"
        reasoning_effort = "medium"
        extra_body = {"thinking":{"type":"disabled"}}
    if task_name == "generation":
        temperature = 0.7
    else:
        temperature = 0.0
    print(f"calling {model_name} (enable thinking:{enable_thinking}) with mode {reasoning_effort}, task {task_name}, and temperature {temperature}.")
    chat_completion = client.chat.completions.create(
        messages=[
            {
                "role": "system",
                "content": system_prompt,
            },
            {
                "role": "user",
                "content": prompt,
            }
        ],
        model=model_name,
        stream=False,
        reasoning_effort=reasoning_effort,
        temperature=temperature,
        extra_body=extra_body,
    )
    result = chat_completion.choices[0].message.content
    return result

def demo():
    """Demonstration usage"""

    # Initialize LLM backend (choose one)
    # llm = OpenAIBackend(model="gpt-4o")
    # llm = AnthropicBackend(model="claude-3-5-sonnet-20241022")
    # llm = LocalLLMBackend(model_path="/path/to/local/model")

    # Sample paper (structured dictionary format, supports nested subproblem structure)
    sample_paper = {}
    # origin_text_input_file = "E:/MathModeling/CUMCM_2020-2024_v20251216/高教社杯2025A/优秀论文/A196.md"
    # with open(origin_text_input_file, "r", encoding="utf-8") as f:
    #     origin_text = f.read()
    
    # ("D:/MyMMProject/CUMCM_2020-2024_WyL_Labelled_v20251217/CUMCM_2020-2025_Labelled/高教社杯2021B/优秀论文/B007.md",),
    # ("D:/MyMMProject/CUMCM_2020-2024_WyL_Labelled_v20251217/CUMCM_2020-2025_Labelled/高教社杯2021B/优秀论文/B026.md",),
    # ("D:/MyMMProject/CUMCM_2020-2024_WyL_Labelled_v20251217/CUMCM_2020-2025_Labelled/高教社杯2021B/优秀论文/B050.md",),
    # ("D:/MyMMProject/CUMCM_2020-2024_WyL_Labelled_v20251217/CUMCM_2020-2025_Labelled/高教社杯2021B/优秀论文/B106.md",),


    json_input_file = "D:/MyMMProject/CUMCM_2020-2024_WyL_Labelled_v20251217/CUMCM_2020-2025_Labelled/高教社杯2021B/优秀论文/B007.json"
    output_dir = "./degraded_samples/CUMCM2021B_B007_20260517/"
    with open(json_input_file, "r", encoding="utf-8") as f:
        sample_paper = json.load(f)
    
    # Use mock backend for demonstration here
    class MockLLM(LLMBackend):
        def __init__(self, enable_thinking: bool = False, task_name="generation"):
            self.enable_thinking = enable_thinking
            self.task_name = task_name

        def generate(self, prompt: str, temperature: float = 0.3, max_tokens: int = 4000) -> str:
            # Mock LLM response: return a "degraded"-tagged text
            return chat_llm(prompt, enable_thinking=self.enable_thinking, task_name=self.task_name)
        
        def batch_generate(self, prompts: List[str], temperature: float = 0.3, max_tokens: int = 4000) -> List[str]:
            mt_params = []
            for prompt in prompts:
                mt_params.append((prompt,))
            result_dict = multithreading_exe(mt_params, thread_num=8, max_retries=3, timeout=480, desc="Multi-Threading Task.", process_func=chat_llm)
            return [result for result in result_dict.values()]
    
    llm = MockLLM(enable_thinking=True, task_name="generation")
    
    # Initialize engine
    engine = DegradationEngine(llm)
    
    # Generate full-spectrum samples
    print("=" * 60)
    print("Generating Full-Spectrum Degradation Samples")
    print("=" * 60)
    
    spectrum = engine.generate_full_spectrum(sample_paper, title="Modeling and Optimization of UAV Smoke Screen Coverage Strategy Under Multiple Scenarios")
    
    for level, paper in spectrum.items():
        print(f"\n{'='*40}")
        print(f"Level: {level.value}")
        print(f"Number of Modifications: {len(paper.modifications)}")
        print(f"Text Length: {len(paper.text)}")
        if paper.modifications:
            print("Modification Records:")
            for mod in paper.modifications:
                print(f"  - {mod.operator_code}: {mod.rationale}")
        print(f"Text Preview: {paper.text[:200]}...")
    
    # Save results
    for level, paper in spectrum.items():
        filepath = paper.save(output_dir)
        print(f"\nSaved to: {filepath}")
    
    # # Generate specific level separately
    # print("\n" + "=" * 60)
    # print("Generate 'AVERAGE' Level Sample Separately")
    # print("=" * 60)
    
    # average_paper = engine.degrade(sample_paper, DegradationLevel.AVERAGE, verify=False)
    # print(f"Result: {average_paper.target_level.value}")
    # print(f"Modifications: {len(average_paper.modifications)}")
    
    return spectrum

def get_full_spectrum_single_paper(json_input_file, output_dir):
    sample_paper = {}

    # ("D:/MyMMProject/CUMCM_2020-2024_WyL_Labelled_v20251217/CUMCM_2020-2025_Labelled/高教社杯2021B/优秀论文/B007.md",),
    # ("D:/MyMMProject/CUMCM_2020-2024_WyL_Labelled_v20251217/CUMCM_2020-2025_Labelled/高教社杯2021B/优秀论文/B026.md",),
    # ("D:/MyMMProject/CUMCM_2020-2024_WyL_Labelled_v20251217/CUMCM_2020-2025_Labelled/高教社杯2021B/优秀论文/B050.md",),
    # ("D:/MyMMProject/CUMCM_2020-2024_WyL_Labelled_v20251217/CUMCM_2020-2025_Labelled/高教社杯2021B/优秀论文/B106.md",),


    # json_input_file = "D:/MyMMProject/CUMCM_2020-2024_WyL_Labelled_v20251217/CUMCM_2020-2025_Labelled/高教社杯2021B/优秀论文/B007.json"
    # output_dir = "./degraded_samples/CUMCM2021B_B007_20260517/"
    if not os.path.exists(json_input_file):
        print(f"Error: JSON file not found at {json_input_file}")
        return None
    with open(json_input_file, "r", encoding="utf-8") as f:
        sample_paper = json.load(f)
    
    # Use mock backend for demonstration here
    class MockLLM(LLMBackend):
        def __init__(self, enable_thinking: bool = False, task_name="generation"):
            self.enable_thinking = enable_thinking
            self.task_name = task_name

        def generate(self, prompt: str, temperature: float = 0.3, max_tokens: int = 4000) -> str:
            # Mock LLM response: return a "degraded"-tagged text
            return chat_llm(prompt, enable_thinking=self.enable_thinking, task_name=self.task_name)
        
        def batch_generate(self, prompts: List[str], temperature: float = 0.3, max_tokens: int = 4000) -> List[str]:
            mt_params = []
            for prompt in prompts:
                mt_params.append((prompt,))
            result_dict = multithreading_exe(mt_params, thread_num=8, max_retries=3, timeout=480, desc="Multi-Threading Task.", process_func=chat_llm)
            return [result for result in result_dict.values()]
    
    llm = MockLLM(enable_thinking=True, task_name="generation")
    
    # Initialize engine
    engine = DegradationEngine(llm)
    
    # Generate full-spectrum samples
    print("=" * 60)
    print("Generating Full-Spectrum Degradation Samples")
    print("=" * 60)
    
    spectrum = engine.generate_full_spectrum(sample_paper, title="Modeling and Optimization of UAV Smoke Screen Coverage Strategy Under Multiple Scenarios")
    
    for level, paper in spectrum.items():
        print(f"\n{'='*40}")
        print(f"Level: {level.value}")
        print(f"Number of Modifications: {len(paper.modifications)}")
        print(f"Text Length: {len(paper.text)}")
        if paper.modifications:
            print("Modification Records:")
            for mod in paper.modifications:
                print(f"  - {mod.operator_code}: {mod.rationale}")
        print(f"Text Preview: {paper.text[:200]}...")
    
    # Save results
    for level, paper in spectrum.items():
        filepath = paper.save(output_dir)
        print(f"\nSaved to: {filepath}")


def create_evaluation_dataset(
    outstanding_papers: List[Dict[str, str]],
    output_dir: str = "./mm_eval_dataset",
    llm_backend: Optional[LLMBackend] = None,
    samples_per_level: int = 5
) -> Dict[str, List[DegradedPaper]]:
    """
    Create a complete evaluation dataset

    Args:
        outstanding_papers: List of outstanding papers (structured dictionary format)
        output_dir: Output directory
        llm_backend: LLM backend
        samples_per_level: Number of samples per level (diversity achieved through different operator combinations)

    Returns:
        Dataset organized by level
    """
    if llm_backend is None:
        raise ValueError("Please provide an LLM backend")
    
    engine = DegradationEngine(llm_backend)
    dataset = defaultdict(list)
    
    for i, paper in enumerate(outstanding_papers):
        logger.info(f"Processing paper {i+1}/{len(outstanding_papers)}")
        
        # Generate multiple variants for each original paper
        for level in [DegradationLevel.GOOD, DegradationLevel.AVERAGE, 
                      DegradationLevel.POOR, DegradationLevel.UNSUCCESSFUL]:
            
            for j in range(samples_per_level):
                # Randomize operator intensity to increase diversity
                config = DegradationPipelineConfig.DEFAULT_CONFIGS[level]
                randomized_ops = [
                    (code, min(1.0, max(0.1, intensity + random.uniform(-0.2, 0.2))))
                    for code, intensity in config.operators
                ]
                
                custom_config = DegradationPipelineConfig.customize_config(
                    level, randomized_ops, config.target_score_range
                )
                
                # Temporarily replace configuration
                engine.config.DEFAULT_CONFIGS[level] = custom_config
                degraded = engine.degrade(paper, level, verify=False)
                
                # Restore configuration
                engine.config.DEFAULT_CONFIGS[level] = config
                
                dataset[level.value].append(degraded)
                degraded.save(output_dir, f"paper{i}_{level.value}_{j}.json")
    
    # Also save original outstanding papers
    for i, paper in enumerate(outstanding_papers):
        paper_text = '\n\n'.join(paper.values())
        original = DegradedPaper(
            text=paper_text,
            original_text=paper_text,
            target_level=DegradationLevel.OUTSTANDING,
            title=f"original_paper_{i}"
        )
        dataset[DegradationLevel.OUTSTANDING.value].append(original)
        original.save(output_dir, f"paper{i}_outstanding.json")
    
    # Save dataset metadata
    meta = {
        "total_papers": len(outstanding_papers),
        "samples_per_level": samples_per_level,
        "levels": list(dataset.keys()),
        "counts": {k: len(v) for k, v in dataset.items()}
    }
    
    with open(f"{output_dir}/dataset_meta.json", 'w') as f:
        json.dump(meta, f, indent=2)
    
    logger.info(f"Dataset created: {meta}")
    return dict(dataset)


if __name__ == "__main__":
    # Run demo
    # demo()
    mt_params = []
    root_dir = "D:/MyMMProject/国赛研赛新题目11题/"
    for problem_dir in os.listdir(root_dir):
        problem_dir = os.path.join(root_dir, problem_dir)
        if not os.path.isdir(problem_dir):
            continue
        paper_dir = os.path.join(problem_dir, "获奖论文/")
        for file_name in os.listdir(paper_dir):
            if file_name.endswith(".json") and (not "line_numbers" in file_name):
                save_name = file_name.split(".")[0]
                mt_params.append((os.path.join(paper_dir, file_name), os.path.join("./degraded_samples", f"{problem_dir}_{save_name}_20260518_thinking_t07/")))
    for item in mt_params:
        print(item)
    pdb.set_trace()
    multithreading_exe(mt_params, thread_num=8, max_retries=1, timeout=480, desc="Multi-Threading Task.", process_func=get_full_spectrum_single_paper)

    # candidates = ["2020E", "2021B"]
    # mt_params = []
    # for problem_name in os.listdir("D:/MyMMProject/CUMCM_2020-2024_WyL_Labelled_v20251217/CUMCM_2020-2025_Labelled/"):
    #     if not any(cand in problem_name for cand in candidates):
    #         continue
    #     problem_dir = os.path.join("D:/MyMMProject/CUMCM_2020-2024_WyL_Labelled_v20251217/CUMCM_2020-2025_Labelled/", problem_name)
    #     if not os.path.isdir(problem_dir):
    #         continue
    #     problem_dir = os.path.join(problem_dir, "优秀论文/")
    #     for file_name in os.listdir(problem_dir):
    #         if file_name.endswith(".json") and (not "line_numbers" in file_name):
    #             save_name = file_name.split(".")[0]
    #             mt_params.append((os.path.join(problem_dir, file_name), os.path.join("./degraded_samples", f"{problem_name}_{save_name}_20260518_thinking_t07/")))

    # mt_params = [
    #     ("D:/MyMMProject/CUMCM_2020-2024_WyL_Labelled_v20251217/CUMCM_2020-2025_Labelled/高教社杯2021B/优秀论文/B026.json","./degraded_samples/CUMCM2021B_B026_20260517/"),
    #     ("D:/MyMMProject/CUMCM_2020-2024_WyL_Labelled_v20251217/CUMCM_2020-2025_Labelled/高教社杯2021B/优秀论文/B007.json", "./degraded_samples/CUMCM2021B_B007_20260517/"),
    #     # ("D:/MyMMProject/CUMCM_2020-2024_WyL_Labelled_v20251217/CUMCM_2020-2025_Labelled/高教社杯2021B/优秀论文/B050.json","./degraded_samples/CUMCM2021B_B050_20260517/"),
    #     # ("D:/MyMMProject/CUMCM_2020-2024_WyL_Labelled_v20251217/CUMCM_2020-2025_Labelled/高教社杯2021B/优秀论文/B106.json","./degraded_samples/CUMCM2021B_B106_20260517/"),
    # ]

    # multithreading_exe(mt_params, thread_num=8, max_retries=1, timeout=480, desc="Multi-Threading Task.", process_func=get_full_spectrum_single_paper)
