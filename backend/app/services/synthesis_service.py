"""
Answer synthesis service
Generates troubleshooting responses using different strategies
"""

import logging
from typing import List, Dict, Any

from app.services.ollama_service import ollama_service
from app.services.strategy_service import SynthesisStrategy

logger = logging.getLogger(__name__)


class SynthesisService:
    """Service for synthesizing answers from search results"""
    
    def __init__(self):
        logger.info("SynthesisService initialized")
    
    def synthesize_single_best(
        self,
        query: str,
        results: List[Dict[str, Any]]
    ) -> str:
        """
        SINGLE_BEST strategy: Use the top result
        """
        top_result = results[0]
        metadata = top_result['metadata']
        
        system_prompt = """You are an expert aircraft RIG (Real Interface Gateway) troubleshooting assistant.
Your responses must be:
- Technical and precise
- Safety-focused (this is aviation/defense)
- Step-by-step and actionable
- Based ONLY on the provided case information

Format your response as:
1. PROBLEM ANALYSIS
2. DIAGNOSTIC STEPS
3. SOLUTION
4. SAFETY CONSIDERATIONS
5. REFERENCE"""
        
        user_prompt = f"""User Query: {query}

Most Relevant Historical Case:
- Case ID: {top_result['case_id']}
- Match Quality: {top_result['similarity']:.1%}
- Problem Type: {metadata.get('problem_type')}
- Environment: {metadata.get('setup_environment')}
- Year: {metadata.get('year')}

Case Details:
{top_result['document']}

Provide a detailed troubleshooting response based on this case."""
        
        response = ollama_service.generate(
            prompt=user_prompt,
            system=system_prompt,
            temperature=0.3,
            max_tokens=1500
        )
        
        return response
    
    def synthesize_multiple(
        self,
        query: str,
        results: List[Dict[str, Any]]
    ) -> str:
        """
        SYNTHESIZE strategy: Combine multiple compatible results
        """
        system_prompt = """You are an expert aircraft RIG troubleshooting assistant.

Synthesize information from MULTIPLE historical cases to provide comprehensive guidance.
Your response must:
- Combine insights from all provided cases
- Present diagnostic steps in order of likelihood
- Mention multiple possible solutions
- Be safety-focused and technical
- Reference which cases support each point

Format:
1. PROBLEM ANALYSIS
2. DIAGNOSTIC STEPS (ranked by likelihood)
3. SOLUTIONS (from most to least common)
4. SAFETY CONSIDERATIONS
5. REFERENCES"""
        
        # Build context from multiple cases
        cases_context = []
        for i, result in enumerate(results[:3], 1):
            metadata = result['metadata']
            cases_context.append(f"""
Case {i} (ID: {result['case_id']}, Match: {result['similarity']:.1%}):
- Type: {metadata.get('problem_type')}
- Environment: {metadata.get('setup_environment')}
- Year: {metadata.get('year')}

Details:
{result['document']}
            """.strip())
        
        context = "\n\n" + "\n\n".join(cases_context)
        
        user_prompt = f"""User Query: {query}

Multiple Relevant Historical Cases:
{context}

Synthesize a comprehensive troubleshooting guide from these cases."""
        
        response = ollama_service.generate(
            prompt=user_prompt,
            system=system_prompt,
            temperature=0.4,
            max_tokens=2000
        )
        
        return response
    
    def synthesize_compare(
        self,
        query: str,
        results: List[Dict[str, Any]]
    ) -> str:
        """
        COMPARE strategy: Present conflicting solutions
        """
        system_prompt = """You are an expert aircraft RIG troubleshooting assistant.

Multiple historical cases show DIFFERENT approaches to similar problems.
Your response must:
- Present each approach clearly
- Explain when each approach is appropriate
- Help user decide which fits their situation
- Be safety-focused

Format:
1. PROBLEM ANALYSIS
2. APPROACH A (from Case X)
3. APPROACH B (from Case Y)
4. COMPARISON & GUIDANCE
5. SAFETY CONSIDERATIONS
6. REFERENCES"""
        
        # Build context
        cases_context = []
        for i, result in enumerate(results[:2], 1):
            metadata = result['metadata']
            cases_context.append(f"""
Approach {i} (Case {result['case_id']}, Year {metadata.get('year')}):
{result['document']}
            """.strip())
        
        context = "\n\n".join(cases_context)
        
        user_prompt = f"""User Query: {query}

Different Historical Approaches:
{context}

Present both approaches and help the user choose."""
        
        response = ollama_service.generate(
            prompt=user_prompt,
            system=system_prompt,
            temperature=0.3,
            max_tokens=1800
        )
        
        return response
    
    def synthesize_escalate(
        self,
        query: str,
        results: List[Dict[str, Any]]
    ) -> str:
        """
        ESCALATE strategy: No good matches, recommend escalation
        """
        if results:
            best_match = results[0]
            similarity = best_match['similarity']
        else:
            similarity = 0.0
        
        response = f"""**ESCALATION RECOMMENDED**

**Issue:** No sufficiently similar historical cases found in the knowledge base.

**Query:** {query}

**Best Match:** {similarity:.1%} similarity (threshold: 60%)

**Recommended Actions:**
1. **Escalate to Administrator** - This appears to be a new or uncommon issue
2. **Provide detailed information:**
   - RIG identification and configuration
   - Complete symptom description
   - When the issue started
   - Any recent changes to system
   - Environmental conditions

3. **Document for future reference** - Once resolved, this case should be added to the knowledge base

**Why Escalation:**
- Low similarity to historical cases suggests novel issue
- Requires expert analysis to avoid misdiagnosis
- Safety-critical system requires verified solution

**Temporary Actions:**
- Document all symptoms thoroughly
- Check basic connections and power supplies
- Review recent configuration changes
- Do NOT attempt unverified solutions on safety-critical systems

**Contact:** Submit escalation through admin dashboard for expert review."""
        
        return response
    
    def synthesize(
        self,
        query: str,
        results: List[Dict[str, Any]],
        strategy: SynthesisStrategy
    ) -> str:
        """
        Main synthesis method - routes to appropriate strategy
        
        Args:
            query: User query
            results: Ranked search results
            strategy: Selected synthesis strategy
        
        Returns:
            Generated response text
        """
        logger.info(f"Synthesizing answer using strategy: {strategy.value}")
        
        try:
            if strategy == SynthesisStrategy.SINGLE_BEST:
                return self.synthesize_single_best(query, results)
            
            elif strategy == SynthesisStrategy.SYNTHESIZE:
                return self.synthesize_multiple(query, results)
            
            elif strategy == SynthesisStrategy.COMPARE:
                return self.synthesize_compare(query, results)
            
            elif strategy == SynthesisStrategy.ESCALATE:
                return self.synthesize_escalate(query, results)
            
            elif strategy == SynthesisStrategy.TEMPORAL:
                # Temporal uses synthesize with time awareness
                return self.synthesize_multiple(query, results)
            
            elif strategy == SynthesisStrategy.HIERARCHICAL:
                # Hierarchical uses synthesize with structure
                return self.synthesize_multiple(query, results)
            
            else:
                # Fallback
                return self.synthesize_multiple(query, results)
        
        except Exception as e:
            logger.error(f"Error during synthesis: {e}")
            return f"**Error generating response:** {str(e)}\n\nPlease try again or contact administrator."


# Global instance
synthesis_service = SynthesisService()