"""Reproducible evaluation script."""

import sys
import os
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from src.evaluation.evaluator import Evaluator
from src.evaluation.attribution_checker import AttributionChecker
import yaml


def load_config():
    """Load configuration."""
    config_path = Path(__file__).parent.parent / "config.yaml"
    if config_path.exists():
        with open(config_path, 'r') as f:
            return yaml.safe_load(f)
    return {}


def main():
    """Run evaluation."""
    config = load_config()
    
    # Initialize evaluator
    evaluator = Evaluator(
        dataset_path=config.get('evaluation', {}).get('dataset_path', './data/evaluation'),
        attribution_method=config.get('evaluation', {}).get('attribution_checker', {}).get('method', 'llm-based')
    )
    
    # Define variants (implement generator functions)
    # This is a template - actual implementation depends on your setup
    variants = {
        "baseline": None,  # Implement baseline generator
        "decomposed": None,  # Implement decomposed generator
    }
    
    # Run comparison
    results = evaluator.compare_variants(variants)
    
    # Save results
    output_path = Path(__file__).parent.parent / "data" / "evaluation" / "results.json"
    evaluator.save_results(results, str(output_path))
    
    print("Evaluation complete!")


if __name__ == "__main__":
    main()

