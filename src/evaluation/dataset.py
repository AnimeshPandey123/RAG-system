"""Evaluation dataset loader for gold evaluation set."""

import json
import os
from typing import List, Dict, Optional
from pathlib import Path


class EvaluationDataset:
    """Load and manage gold evaluation dataset."""
    
    def __init__(self, dataset_path: str = "./data/evaluation"):
        """
        Initialize evaluation dataset.
        
        Args:
            dataset_path: Path to evaluation dataset directory
        """
        self.dataset_path = Path(dataset_path)
        self.questions = []
        self.papers = {}
    
    def load_dataset(self):
        """Load evaluation dataset from JSON files."""
        questions_file = self.dataset_path / "questions.json"
        papers_file = self.dataset_path / "papers.json"
        
        if questions_file.exists():
            with open(questions_file, 'r') as f:
                self.questions = json.load(f)
        else:
            # Create sample structure if doesn't exist
            self._create_sample_dataset()
        
        if papers_file.exists():
            with open(papers_file, 'r') as f:
                self.papers = json.load(f)
    
    def _create_sample_dataset(self):
        """Create sample dataset structure."""
        sample_questions = [
            {
                "question_id": "q1",
                "paper_id": "sample_paper",
                "question": "What are the main contributions and limitations of this work?",
                "expected_dimensions": ["Contributions", "Limitations"],
                "expected_facts": {
                    "Contributions": [
                        "Novel method for X",
                        "Improved performance on Y"
                    ],
                    "Limitations": [
                        "Limited to Z domain",
                        "Requires large dataset"
                    ]
                },
                "gold_evidence": {
                    "Contributions": [
                        {"page": 1, "section": "Abstract", "text": "..."}
                    ],
                    "Limitations": [
                        {"page": 8, "section": "Discussion", "text": "..."}
                    ]
                },
                "question_type": "multi-part"
            }
        ]
        
        self.questions = sample_questions
        
        # Save sample
        os.makedirs(self.dataset_path, exist_ok=True)
        with open(self.dataset_path / "questions.json", 'w') as f:
            json.dump(sample_questions, f, indent=2)
    
    def get_questions(self, question_type: Optional[str] = None) -> List[Dict]:
        """
        Get questions, optionally filtered by type.
        
        Args:
            question_type: Filter by type (e.g., "multi-part", "single-hop")
            
        Returns:
            List of question dictionaries
        """
        if question_type:
            return [q for q in self.questions if q.get("question_type") == question_type]
        return self.questions
    
    def get_question(self, question_id: str) -> Optional[Dict]:
        """Get specific question by ID."""
        for q in self.questions:
            if q.get("question_id") == question_id:
                return q
        return None


