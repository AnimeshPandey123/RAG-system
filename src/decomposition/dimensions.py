"""Academic dimensions schema for query decomposition."""

from enum import Enum
from typing import List


class AcademicDimension(str, Enum):
    """Academic paper dimensions for query decomposition."""
    CONTRIBUTIONS = "Contributions"
    PROBLEM_MOTIVATION = "Problem and Motivation"
    METHODOLOGY = "Methodology"
    EXPERIMENTAL_SETUP = "Experimental Setup"
    RESULTS = "Results"
    LIMITATIONS = "Limitations"
    FUTURE_WORK = "Future Work"
    RELATED_WORK = "Related Work"
    ABSTRACT = "Abstract"
    GENERAL = "General"


# Dimension descriptions for LLM prompts
DIMENSION_DESCRIPTIONS = {
    AcademicDimension.CONTRIBUTIONS: "Main contributions and novel aspects of the work",
    AcademicDimension.PROBLEM_MOTIVATION: "Problem statement, motivation, and research questions",
    AcademicDimension.METHODOLOGY: "Methods, algorithms, and approaches used",
    AcademicDimension.EXPERIMENTAL_SETUP: "Datasets, metrics, baselines, and experimental design",
    AcademicDimension.RESULTS: "Experimental results, performance metrics, and findings",
    AcademicDimension.LIMITATIONS: "Limitations, weaknesses, and constraints of the work",
    AcademicDimension.FUTURE_WORK: "Future directions and open questions",
    AcademicDimension.RELATED_WORK: "Related research and comparisons to prior work",
    AcademicDimension.ABSTRACT: "Summary and overview from abstract",
    AcademicDimension.GENERAL: "General information not fitting other categories"
}

# Expected evidence types per dimension
DIMENSION_EVIDENCE_TYPES = {
    AcademicDimension.CONTRIBUTIONS: ["abstract intro", "introduction", "contributions section"],
    AcademicDimension.PROBLEM_MOTIVATION: ["abstract intro", "introduction", "problem statement"],
    AcademicDimension.METHODOLOGY: ["methodology section", "methods section", "algorithm description"],
    AcademicDimension.EXPERIMENTAL_SETUP: ["experiment table", "dataset description", "baseline comparison"],
    AcademicDimension.RESULTS: ["results section", "experimental results", "performance metrics"],
    AcademicDimension.LIMITATIONS: ["limitations section", "discussion", "future work"],
    AcademicDimension.FUTURE_WORK: ["future work", "discussion", "conclusion"],
    AcademicDimension.RELATED_WORK: ["related work", "background", "literature review"],
    AcademicDimension.ABSTRACT: ["abstract"],
    AcademicDimension.GENERAL: ["any section"]
}


def get_dimension_for_keyword(keyword: str) -> AcademicDimension:
    """Map keyword to dimension (for rule-based fallback)."""
    keyword_lower = keyword.lower()
    
    keyword_to_dimension = {
        "contribution": AcademicDimension.CONTRIBUTIONS,
        "contribute": AcademicDimension.CONTRIBUTIONS,
        "novel": AcademicDimension.CONTRIBUTIONS,
        "problem": AcademicDimension.PROBLEM_MOTIVATION,
        "motivation": AcademicDimension.PROBLEM_MOTIVATION,
        "method": AcademicDimension.METHODOLOGY,
        "methodology": AcademicDimension.METHODOLOGY,
        "algorithm": AcademicDimension.METHODOLOGY,
        "experiment": AcademicDimension.EXPERIMENTAL_SETUP,
        "dataset": AcademicDimension.EXPERIMENTAL_SETUP,
        "baseline": AcademicDimension.EXPERIMENTAL_SETUP,
        "result": AcademicDimension.RESULTS,
        "performance": AcademicDimension.RESULTS,
        "limitation": AcademicDimension.LIMITATIONS,
        "weakness": AcademicDimension.LIMITATIONS,
        "constraint": AcademicDimension.LIMITATIONS,
        "future": AcademicDimension.FUTURE_WORK,
        "related": AcademicDimension.RELATED_WORK,
        "background": AcademicDimension.RELATED_WORK
    }
    
    for key, dimension in keyword_to_dimension.items():
        if key in keyword_lower:
            return dimension
    
    return AcademicDimension.GENERAL


def get_expected_evidence_type(dimension: AcademicDimension) -> str:
    """Get expected evidence type for dimension."""
    evidence_types = DIMENSION_EVIDENCE_TYPES.get(dimension, ["any section"])
    return evidence_types[0]  # Return primary evidence type


