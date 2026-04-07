"""
Strategy selection service for answer synthesis
Implements Approach 2: LLM-Based Meta-Reasoning (simplified)
"""

import logging
from typing import List, Dict, Any, Tuple
from enum import Enum

from app.services.ollama_service import ollama_service

logger = logging.getLogger(__name__)


class SynthesisStrategy(str, Enum):
    """Answer synthesis strategies"""
    SINGLE_BEST = "single_best"
    SYNTHESIZE = "synthesize"
    COMPARE = "compare"
    HIERARCHICAL = "hierarchical"
    TEMPORAL = "temporal"
    ESCALATE = "escalate"


class StrategyService:
    """Service for selecting answer synthesis strategy"""
    
    def __init__(self):
        logger.info("StrategyService initialized")
    
    def select_strategy_rule_based(
        self,
        results: List[Dict[str, Any]]
    ) -> Tuple[SynthesisStrategy, float]:
        """
        Select strategy using rule-based logic (fast, no LLM call)
        
        Args:
            results: Ranked search results
        
        Returns:
            Tuple of (strategy, confidence)
        """
        if not results:
            return SynthesisStrategy.ESCALATE, 0.0
        
        top_sim = results[0]['similarity']
        top_score = results[0]['final_score']
        
        # Rule 1: Very low similarity - escalate
        if top_sim < 0.60:
            return SynthesisStrategy.ESCALATE, 0.90
        
        # Rule 2: Single dominant result (high similarity, clear winner)
        if top_sim > 0.90 and (len(results) == 1 or results[0]['final_score'] > results[1]['final_score'] * 1.3):
            return SynthesisStrategy.SINGLE_BEST, 0.95
        
        # Rule 3: Multiple high-quality results (synthesize)
        high_quality_count = sum(1 for r in results if r['similarity'] > 0.70)
        if high_quality_count >= 2:
            # Check if they're compatible (same problem type)
            problem_types = [r['metadata'].get('problem_type') for r in results[:3]]
            if len(set(problem_types)) == 1:
                return SynthesisStrategy.SYNTHESIZE, 0.85
            else:
                return SynthesisStrategy.COMPARE, 0.80
        
        # Rule 4: Temporal pattern (different years)
        if len(results) >= 2:
            years = [r['metadata'].get('year', 2024) for r in results[:3]]
            if max(years) - min(years) >= 2:
                return SynthesisStrategy.TEMPORAL, 0.75
        
        # Rule 5: Medium similarity - synthesize
        if top_sim >= 0.70:
            return SynthesisStrategy.SYNTHESIZE, 0.75
        
        # Default: escalate
        return SynthesisStrategy.ESCALATE, 0.65
    
    def select_strategy_llm_based(
        self,
        query: str,
        results: List[Dict[str, Any]]
    ) -> Tuple[SynthesisStrategy, float]:
        """
        Select strategy using LLM meta-reasoning (slower, more accurate)
        
        Args:
            query: User query
            results: Ranked search results
        
        Returns:
            Tuple of (strategy, confidence)
        """
        # Build context about results
        context_parts = []
        for i, result in enumerate(results[:3], 1):
            context_parts.append(f"""
Result {i}:
- Case ID: {result['case_id']}
- Similarity: {result['similarity']:.2f}
- Problem Type: {result['metadata'].get('problem_type')}
- Year: {result['metadata'].get('year')}
            """.strip())
        
        context = "\n\n".join(context_parts)
        
        # Build prompt for strategy selection
        system_prompt = """You are an expert at analyzing technical troubleshooting results and selecting the best response strategy.

Your task: Analyze the query and search results, then select ONE strategy from:
1. SINGLE_BEST - Use when one result clearly dominates (>85% similarity, clear winner)
2. SYNTHESIZE - Use when multiple compatible results exist (can combine solutions)
3. COMPARE - Use when results have conflicting solutions
4. HIERARCHICAL - Use when results show general + specific patterns
5. TEMPORAL - Use when solutions evolved over time (different years)
6. ESCALATE - Use when results are poor (<60% similarity) or unclear

Respond with ONLY the strategy name and confidence (0-1) in this format:
STRATEGY: <strategy_name>
CONFIDENCE: <0.XX>"""
        
        user_prompt = f"""Query: {query}

Top Search Results:
{context}

Select the best synthesis strategy."""
        
        try:
            response = ollama_service.generate(
                prompt=user_prompt,
                system=system_prompt,
                temperature=0.1,  # Low temperature for deterministic selection
                max_tokens=100
            )
            
            # Parse response
            strategy_line = None
            confidence_line = None
            
            for line in response.split('\n'):
                if 'STRATEGY:' in line.upper():
                    strategy_line = line.split(':', 1)[1].strip().lower()
                elif 'CONFIDENCE:' in line.upper():
                    confidence_line = line.split(':', 1)[1].strip()
            
            # Map to enum
            strategy_map = {
                'single_best': SynthesisStrategy.SINGLE_BEST,
                'synthesize': SynthesisStrategy.SYNTHESIZE,
                'compare': SynthesisStrategy.COMPARE,
                'hierarchical': SynthesisStrategy.HIERARCHICAL,
                'temporal': SynthesisStrategy.TEMPORAL,
                'escalate': SynthesisStrategy.ESCALATE
            }
            
            if strategy_line in strategy_map:
                strategy = strategy_map[strategy_line]
                confidence = float(confidence_line) if confidence_line else 0.75
                
                logger.info(f"LLM selected strategy: {strategy.value} (confidence: {confidence})")
                return strategy, confidence
            else:
                logger.warning(f"Could not parse LLM response, using rule-based fallback")
                return self.select_strategy_rule_based(results)
        
        except Exception as e:
            logger.error(f"Error in LLM strategy selection: {e}")
            logger.info("Falling back to rule-based strategy selection")
            return self.select_strategy_rule_based(results)
    
    def select_strategy(
        self,
        query: str,
        results: List[Dict[str, Any]],
        use_llm: bool = False
    ) -> Tuple[SynthesisStrategy, float]:
        """
        Select synthesis strategy (main method)
        
        Args:
            query: User query
            results: Ranked search results
            use_llm: Whether to use LLM-based selection (slower but more accurate)
        
        Returns:
            Tuple of (strategy, confidence)
        """
        if use_llm:
            return self.select_strategy_llm_based(query, results)
        else:
            return self.select_strategy_rule_based(results)


# Global instance
strategy_service = StrategyService()