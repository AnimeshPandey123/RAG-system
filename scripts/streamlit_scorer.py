"""Streamlit app for manual scoring of evaluation results.

Run with: streamlit run scripts/streamlit_scorer.py
"""

import streamlit as st
import json
from pathlib import Path
from typing import Dict, List
import sys

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent))


def load_evaluation_results(results_path: Path) -> Dict:
    """Load evaluation results JSON."""
    with open(results_path, 'r') as f:
        return json.load(f)


def load_gold_answers(questions_path: Path) -> Dict:
    """Load questions JSON to get gold answers."""
    if questions_path.exists():
        with open(questions_path, 'r') as f:
            data = json.load(f)
            return {q['question_id']: q for q in data.get('questions', [])}
    return {}


def save_scores(scores: List[Dict], output_path: Path):
    """Save manual scores to JSON."""
    output = {
        'scoring_info': {
            'version': '1.0',
            'rubric': 'See docs/EVALUATION_RUBRIC.md',
            'scorer': 'Streamlit Manual Scorer',
            'date': '2025-12-30',
            'notes': 'Manual scoring using Streamlit interface'
        },
        'questions': scores
    }
    
    with open(output_path, 'w') as f:
        json.dump(output, f, indent=2)


def init_session_state():
    """Initialize session state variables."""
    if 'current_question_idx' not in st.session_state:
        st.session_state.current_question_idx = 0
    if 'scores' not in st.session_state:
        st.session_state.scores = {}
    if 'eval_results' not in st.session_state:
        st.session_state.eval_results = None
    if 'gold_answers' not in st.session_state:
        st.session_state.gold_answers = {}


def get_baseline_display_name(baseline: str) -> str:
    """Get descriptive display name for baseline."""
    names = {
        'B0': 'B0: Standard RAG',
        'B1': 'B1: Parallel Decomposition',
        'B2': 'B2: Executable Decomposition (with State)',
        'B2-NoState': 'B2-NoState: Sequential (no State)'
    }
    return names.get(baseline, baseline)


def get_baseline_description(baseline: str) -> str:
    """Get detailed description of baseline system."""
    descriptions = {
        'B0': '📄 **Standard RAG** - Direct retrieval without decomposition',
        'B1': '🔀 **Parallel Decomposition** - Decomposes question into sub-questions, retrieves for each in parallel, then synthesizes',
        'B2': '⚡ **Executable Decomposition (with State)** - Sequential execution where later sub-questions can see previous answers',
        'B2-NoState': '🔄 **Sequential (no State)** - Executes sub-questions in order but without state passing'
    }
    return descriptions.get(baseline, '')


def format_answer_for_copy(baseline: str, answer_data: Dict) -> str:
    """Format answer data into copyable text format."""
    lines = []
    
    # Header
    display_name = get_baseline_display_name(baseline).replace(f"{baseline}: ", "")
    emoji_map = {
        'B0': '📄',
        'B1': '🔀',
        'B2': '⚡',
        'B2-NoState': '🔄'
    }
    emoji = emoji_map.get(baseline, '📝')
    
    description_map = {
        'B0': 'Direct retrieval without decomposition',
        'B1': 'Decomposes question into sub-questions, retrieves for each in parallel, then synthesizes',
        'B2': 'Sequential execution where later sub-questions can see previous answers',
        'B2-NoState': 'Executes sub-questions in order but without state passing'
    }
    
    lines.append(f"{baseline}: {display_name}")
    lines.append(f"{emoji} {display_name} - {description_map.get(baseline, '')}")
    lines.append("")
    
    # Answer
    answer = answer_data.get('answer', 'N/A')
    lines.append(answer)
    lines.append("")
    
    # Sub-questions with answers
    if answer_data.get('sub_questions'):
        lines.append(f" Sub-questions ({len(answer_data['sub_questions'])})")
        lines.append("")
        
        # Create a mapping from dimension to answer using execution_trace or dimensions
        answer_map = {}
        
        # Try execution_trace first (most reliable for B2, B2-NoState)
        if answer_data.get('execution_trace'):
            for step in answer_data['execution_trace']:
                dimension = step.get('dimension', '')
                sub_answer = step.get('answer', '')
                if dimension and sub_answer:
                    answer_map[dimension] = sub_answer
        
        # Try dimensions object (for B1)
        elif answer_data.get('dimensions'):
            for dimension, dim_data in answer_data['dimensions'].items():
                sub_answer = dim_data.get('answer', '')
                if sub_answer:
                    answer_map[dimension] = sub_answer
        
        # Output sub-questions with their answers
        for i, sq in enumerate(answer_data['sub_questions'], 1):
            dimension = sq.get('dimension', 'N/A')
            question = sq.get('sub_question', 'N/A')
            
            lines.append(f"{i}. {dimension}")
            lines.append("")
            lines.append(question)
            lines.append("")
            
            # Add answer if available
            if dimension in answer_map:
                lines.append(f"Answer: {answer_map[dimension]}")
                lines.append("")
    
    return '\n'.join(lines)


def render_answer_card(baseline: str, answer_data: Dict, col):
    """Render a single baseline answer in a column."""
    with col:
        # Header with copy button
        col1, col2 = st.columns([4, 1])
        with col1:
            st.markdown(f"### {get_baseline_display_name(baseline)}")
        with col2:
            # Copy button
            copy_key = f"copy_{baseline}_{hash(str(answer_data.get('answer', '')))}"
            if st.button("📋 Copy", key=copy_key, help="Copy answer in formatted style"):
                formatted_text = format_answer_for_copy(baseline, answer_data)
                st.session_state[f"show_copy_{baseline}"] = True
                st.session_state[f"copy_text_{baseline}"] = formatted_text
        
        st.caption(get_baseline_description(baseline))
        
        # Error indicator
        if answer_data.get('error'):
            st.error(f"❌ ERROR: {answer_data['error']}")
            return
        
        # Show copyable text if copy button was clicked
        if st.session_state.get(f"show_copy_{baseline}", False):
            st.markdown("**📋 Formatted for copying:**")
            copy_text = st.session_state.get(f"copy_text_{baseline}", "")
            st.text_area(
                "Copy this text",
                copy_text,
                height=300,
                key=f"copyable_{baseline}",
                label_visibility="collapsed"
            )
            if st.button("✕ Hide", key=f"hide_copy_{baseline}"):
                st.session_state[f"show_copy_{baseline}"] = False
                st.rerun()
            st.divider()
        
        # Answer
        st.markdown("**Answer:**")
        answer = answer_data.get('answer', 'N/A')
        st.text_area(
            f"{baseline}_answer", 
            answer, 
            height=200, 
            key=f"display_{baseline}_answer",
            disabled=True,
            label_visibility="collapsed"
        )
        
        # Sub-questions
        if answer_data.get('sub_questions'):
            with st.expander(f"📋 Sub-questions ({len(answer_data['sub_questions'])})"):
                for i, sq in enumerate(answer_data['sub_questions'], 1):
                    st.markdown(f"**{i}.** `{sq.get('dimension', 'N/A')}`")
                    st.caption(sq.get('sub_question', 'N/A'))
        
        # Execution trace
        if answer_data.get('execution_trace'):
            with st.expander(f"🔄 Execution trace ({len(answer_data['execution_trace'])} steps)"):
                for i, step in enumerate(answer_data['execution_trace'], 1):
                    st.markdown(f"**Step {i}:** `{step.get('dimension', 'N/A')}`")
                    st.caption(f"Q: {step.get('sub_question', 'N/A')[:100]}...")
                    st.caption(f"A: {step.get('answer', 'N/A')[:100]}...")
        
        # Sources
        if answer_data.get('sources'):
            pages = sorted(set(s.get('page') for s in answer_data['sources'] if s.get('page')))
            st.caption(f"📚 Sources: Pages {pages}")


def render_scoring_form(question_id: str, baseline: str, question_type: str, answer_data: Dict):
    """Render scoring form for a single baseline."""
    st.markdown(f"#### Score {get_baseline_display_name(baseline)}")
    
    # Create unique keys for this question/baseline combo
    key_prefix = f"{question_id}_{baseline}"
    
    # Initialize score in session state if not exists
    if question_id not in st.session_state.scores:
        st.session_state.scores[question_id] = {}
    if baseline not in st.session_state.scores[question_id]:
        st.session_state.scores[question_id][baseline] = {
            'completeness': 2,
            'correctness': 'Correct',
            'citation_coverage': 100,
            'compositionality_failure': False,
            'sub_question_scores': [],
            'notes': ''
        }
    
    current_score = st.session_state.scores[question_id][baseline]
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        completeness = st.radio(
            "Completeness",
            [0, 1, 2],
            index=current_score['completeness'],
            key=f"{key_prefix}_completeness",
            help="0=Incomplete, 1=Partial, 2=Complete"
        )
        current_score['completeness'] = completeness
    
    with col2:
        correctness = st.radio(
            "Correctness",
            ["Correct", "Partially Correct", "Incorrect"],
            index=["Correct", "Partially Correct", "Incorrect"].index(current_score['correctness']),
            key=f"{key_prefix}_correctness",
            help="Accuracy of claims"
        )
        current_score['correctness'] = correctness
    
    with col3:
        citation_coverage = st.radio(
            "Citation Coverage",
            [0, 50, 100],
            index=[0, 50, 100].index(current_score['citation_coverage']),
            key=f"{key_prefix}_citation",
            help="0=None, 50=<2 sections, 100=≥2 sections"
        )
        current_score['citation_coverage'] = citation_coverage
    
    # Compositionality failure (only for decomposed systems)
    if baseline in ['B1', 'B2', 'B2-NoState']:
        comp_failure = st.checkbox(
            "Compositionality Failure?",
            value=current_score['compositionality_failure'],
            key=f"{key_prefix}_comp_failure",
            help="Sub-questions scored ≥1 but final = 0"
        )
        current_score['compositionality_failure'] = comp_failure
        
        # Sub-question scores
        if answer_data.get('sub_questions'):
            num_subs = len(answer_data['sub_questions'])
            st.markdown("**Sub-question scores:**")
            
            if not current_score['sub_question_scores']:
                current_score['sub_question_scores'] = [2] * num_subs
            
            sub_cols = st.columns(min(num_subs, 4))
            for i in range(num_subs):
                with sub_cols[i % 4]:
                    score = st.selectbox(
                        f"Sub-Q {i+1}",
                        [0, 1, 2],
                        index=current_score['sub_question_scores'][i] if i < len(current_score['sub_question_scores']) else 2,
                        key=f"{key_prefix}_subq_{i}"
                    )
                    if i < len(current_score['sub_question_scores']):
                        current_score['sub_question_scores'][i] = score
    
    # Notes
    notes = st.text_area(
        "Notes (optional)",
        value=current_score['notes'],
        key=f"{key_prefix}_notes",
        height=80
    )
    current_score['notes'] = notes
    
    st.divider()


def main():
    """Main Streamlit app."""
    st.set_page_config(
        page_title="RAG Evaluation Scorer",
        page_icon="📊",
        layout="wide"
    )
    
    init_session_state()
    
    # Sidebar - File selection
    st.sidebar.title("📊 RAG Evaluation Scorer")
    
    # Find available result files
    results_dir = Path(__file__).parent.parent / "data" / "evaluation" / "results"
    results_files = list(results_dir.glob("evaluation_results_*.json"))
    
    if not results_files:
        st.error("No evaluation results found in data/evaluation/results/")
        st.stop()
    
    # File selector
    selected_file = st.sidebar.selectbox(
        "Select evaluation results",
        results_files,
        format_func=lambda x: x.name
    )
    
    # Load data
    if st.session_state.eval_results is None or st.sidebar.button("🔄 Reload Data"):
        st.session_state.eval_results = load_evaluation_results(selected_file)
        questions_path = Path(__file__).parent.parent / "data" / "evaluation" / "questions.json"
        st.session_state.gold_answers = load_gold_answers(questions_path)
    
    eval_results = st.session_state.eval_results
    questions = eval_results.get('results', [])
    gold_answers = st.session_state.gold_answers
    
    # Sidebar - Progress and navigation
    st.sidebar.markdown("---")
    st.sidebar.markdown("### Progress")
    
    total_questions = len(questions)
    scored_questions = len([q for q in questions if q['question_id'] in st.session_state.scores])
    
    progress = scored_questions / total_questions if total_questions > 0 else 0
    st.sidebar.progress(progress)
    st.sidebar.caption(f"{scored_questions}/{total_questions} questions scored")
    
    # Question navigation
    st.sidebar.markdown("### Navigation")
    current_idx = st.session_state.current_question_idx
    
    col1, col2 = st.sidebar.columns(2)
    with col1:
        if st.button("⬅️ Previous", disabled=(current_idx == 0)):
            st.session_state.current_question_idx = max(0, current_idx - 1)
            st.rerun()
    
    with col2:
        if st.button("Next ➡️", disabled=(current_idx >= total_questions - 1)):
            st.session_state.current_question_idx = min(total_questions - 1, current_idx + 1)
            st.rerun()
    
    # Jump to question
    question_ids = [q['question_id'] for q in questions]
    selected_q = st.sidebar.selectbox(
        "Jump to question",
        range(len(questions)),
        format_func=lambda i: f"{i+1}. {question_ids[i]}",
        index=current_idx
    )
    if selected_q != current_idx:
        st.session_state.current_question_idx = selected_q
        st.rerun()
    
    st.sidebar.markdown("---")
    
    # Save button
    if st.sidebar.button("💾 Save Scores", type="primary"):
        # Convert scores to format expected by compute_metrics
        scores_list = []
        for q in questions:
            if q['question_id'] in st.session_state.scores:
                scores_list.append({
                    'question_id': q['question_id'],
                    'question_text': q['question'],
                    'type': q['type'],
                    'baselines': st.session_state.scores[q['question_id']]
                })
        
        timestamp = selected_file.stem.replace('evaluation_results_', '')
        output_path = results_dir / f"manual_scores_{timestamp}.json"
        save_scores(scores_list, output_path)
        st.sidebar.success(f"✅ Saved to {output_path.name}")
    
    # Export as JSON (download)
    if st.session_state.scores:
        scores_list = []
        for q in questions:
            if q['question_id'] in st.session_state.scores:
                scores_list.append({
                    'question_id': q['question_id'],
                    'question_text': q['question'],
                    'type': q['type'],
                    'baselines': st.session_state.scores[q['question_id']]
                })
        
        scores_json = json.dumps({
            'scoring_info': {
                'version': '1.0',
                'rubric': 'See docs/EVALUATION_RUBRIC.md',
                'scorer': 'Streamlit Manual Scorer',
                'date': '2025-12-30',
                'notes': 'Manual scoring using Streamlit interface'
            },
            'questions': scores_list
        }, indent=2)
        
        st.sidebar.download_button(
            "⬇️ Download JSON",
            scores_json,
            file_name=f"manual_scores_{selected_file.stem.replace('evaluation_results_', '')}.json",
            mime="application/json"
        )
    
    # Scoring guide in sidebar
    with st.sidebar.expander("📖 Scoring Guide"):
        st.markdown("""
        **Completeness (0-2):**
        - 0 = Incomplete/"Not stated"
        - 1 = Partial (50-80%)
        - 2 = Complete
        
        **Correctness:**
        - Correct = All accurate
        - Partially = Mix
        - Incorrect = Wrong
        
        **Citation Coverage:**
        - 0 = No citations
        - 50 = <2 sections (argumentative)
        - 100 = ≥2 sections (argumentative)
        
        **Compositionality Failure:**
        - Only for B1, B2, B2-NoState
        - ✓ if Sub-Qs scored ≥1 BUT final = 0
        - This is the KEY metric!
        
        **What to Look For:**
        - B0: May say "not stated"
        - B1: Watch for comp. failures
        - B2: Should build arguments
        - B2-NoState: Between B1 and B2
        """)
    
    # Main content
    if not questions:
        st.warning("No questions found in evaluation results.")
        st.stop()
    
    current_question = questions[current_idx]
    question_id = current_question['question_id']
    question_text = current_question['question']
    question_type = current_question['type']
    
    # Header
    st.title(f"Question {current_idx + 1}/{total_questions}: {question_id}")
    st.markdown(f"**Type:** `{question_type}` | **Paper:** `{current_question.get('paper_id', 'N/A')}`")
    
    # Question
    st.markdown("### 📋 Question")
    st.info(question_text)
    
    # Baseline explanation
    with st.expander("ℹ️ What are these baselines?", expanded=False):
        st.markdown("""
        You're comparing **4 different RAG systems**:
        
        - **B0 (Standard RAG)**: Traditional approach - retrieves documents and generates answer directly
        - **B1 (Parallel Decomposition)**: Breaks question into sub-questions, retrieves for each in parallel, then combines
        - **B2 (Executable Decomposition)**: Like B1 but executes sub-questions **sequentially** with **state passing** - later questions can see earlier answers
        - **B2-NoState (Sequential without State)**: Sequential execution but sub-questions DON'T see previous answers
        
        **Key hypothesis:** B2 should outperform B1 on argumentative questions that require reasoning across sections.
        """)

    
    # Gold answer
    if question_id in gold_answers:
        with st.expander("✨ Show Gold Answer", expanded=False):
            st.success(gold_answers[question_id].get('gold_answer', 'N/A'))
    
    st.divider()
    
    # Baseline answers in tabs
    st.markdown("### 📝 Baseline Answers")
    
    baselines = ['B0', 'B1', 'B2', 'B2-NoState']
    tab_names = [get_baseline_display_name(b) for b in baselines]
    tabs = st.tabs(tab_names)
    
    for i, baseline in enumerate(baselines):
        if baseline in current_question['baselines']:
            with tabs[i]:
                answer_data = current_question['baselines'][baseline]
                render_answer_card(baseline, answer_data, st.container())
    
    st.divider()
    
    # Scoring section
    st.markdown("### 🎯 Score Answers")
    
    score_tabs = st.tabs(tab_names)
    
    for i, baseline in enumerate(baselines):
        if baseline in current_question['baselines']:
            with score_tabs[i]:
                answer_data = current_question['baselines'][baseline]
                render_scoring_form(question_id, baseline, question_type, answer_data)
    
    # Status indicator
    if question_id in st.session_state.scores:
        st.success(f"✅ Question {question_id} has been scored")
    else:
        st.warning(f"⚠️ Question {question_id} not scored yet")


if __name__ == "__main__":
    main()

