"""
Query endpoints for RAG retrieval
"""

import time
from typing import List , Dict
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.services.chromadb_service import chromadb_service
from app.services.embedding_service import embedding_service
from app.services.bm25_reranker_service import bm25_reranker_service
from app.api.schemas.query import QueryRequest, QueryResponse, RetrievedCase, ScoreBreakdown
from app.services.strategy_service import strategy_service
from app.services.synthesis_service import synthesis_service

router = APIRouter()

def parse_document(document: str) -> Dict[str, str]:
    """
    Parse structured document text into fields
    
    Args:
        document: Formatted document string
    
    Returns:
        Dictionary with parsed fields
    """
    fields = {
        'observation': '',
        'actual_bug': '',
        'solution': ''
    }
    
    lines = document.split('\n')
    for line in lines:
        if line.startswith('Observation:'):
            fields['observation'] = line.replace('Observation:', '').strip()
        elif line.startswith('Actual Issue:'):
            fields['actual_bug'] = line.replace('Actual Issue:', '').strip()
        elif line.startswith('Resolution:'):
            fields['solution'] = line.replace('Resolution:', '').strip()
    
    return fields

@router.post("/search", response_model=QueryResponse)
def search_knowledge_base(
    query_data: QueryRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Search knowledge base using semantic retrieval + BM25 + reranker.
    
    **Process:**
    1. Generate query embedding
    2. Vector search in ChromaDB (candidate generation)
    3. Lexical BM25 scoring on candidates
    4. Final reranker blend of semantic + lexical score
    5. Return top K ranked results
    """
    start_time = time.time()
    
    # 1. Generate query embedding
    try:
        query_embedding = embedding_service.encode_query(query_data.query)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generating query embedding: {str(e)}"
        )
    
    # 2. Search ChromaDB for semantic candidates
    try:
        candidates_count = max(query_data.top_k * 8, 40)  # broader candidate pool for BM25+rereanker
        
        search_results = chromadb_service.search(
            query_embeddings=[query_embedding],
            n_results=candidates_count,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error searching ChromaDB: {str(e)}"
        )
    
    # Check if we got results
    if not search_results['ids'] or not search_results['ids'][0]:
        # No results found
        end_time = time.time()
        response_time_ms = (end_time - start_time) * 1000
        
        return QueryResponse(
            query=query_data.query,
            results=[],
            total_results=0,
            retrieval_method="semantic_bm25_reranker",
            response_time_ms=response_time_ms
        )
    
    # 3. Apply BM25 + reranker
    try:
        ranked_results = bm25_reranker_service.rerank(
            query=query_data.query,
            search_results=search_results
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error ranking results: {str(e)}"
        )
    
    # 4. Filter by minimum semantic similarity and take top K by reranker
    filtered_results = [
        r for r in ranked_results
        if r['semantic_similarity'] >= query_data.min_similarity
    ]
    
    top_k_results = filtered_results[:query_data.top_k]
    
    # 5. Convert to response schema
    retrieved_cases: List[RetrievedCase] = []
    
    for result in top_k_results:
        metadata = result['metadata']
        document = result['document']
        
        # Parse document to extract fields
        parsed = parse_document(document)
        
        case = RetrievedCase(
            case_id=result['case_id'],
            rank=result['rank'],
            similarity=result['semantic_similarity'],
            final_score=result['reranker_score'],
            score_breakdown=ScoreBreakdown(
                semantic_similarity=result['semantic_similarity'],
                bm25_score=result['bm25_score'],
                reranker_score=result['reranker_score']
            ),
            
            # Extract from metadata and parsed document
            problem_type=metadata.get('problem_type', 'unknown'),
            problem_subtype=metadata.get('problem_subtype', ''),
            setup_environment=metadata.get('setup_environment', ''),
            observation=parsed.get('observation', ''),
            actual_bug=parsed.get('actual_bug', ''),
            solution=parsed.get('solution', ''),
            status=metadata.get('status', 'active'),
            year=metadata.get('year', 2024),
            reported_by=metadata.get('reported_by', ''),
            reporting_team=metadata.get('reporting_team', '')
        )
        
        retrieved_cases.append(case)
    
    # Calculate response time
    end_time = time.time()
    response_time_ms = (end_time - start_time) * 1000
    
    # Return response
    return QueryResponse(
        query=query_data.query,
        results=retrieved_cases,
        total_results=len(retrieved_cases),
        retrieval_method="semantic_bm25_reranker",
        response_time_ms=response_time_ms
    )

@router.post("/ask", response_model=dict)
def ask_question(
    query_data: QueryRequest,
    use_llm_strategy: bool = True,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Ask a question and get a full AI-generated response
    
    **Process:**
    1. Search semantic candidates
    2. Rerank with BM25 + reranker score
    3. Select synthesis strategy
    4. Generate answer using LLM
    
    **Args:**
    - use_llm_strategy: Use LLM for strategy selection (slower but more accurate)
    """
    start_time = time.time()
    
    # 1. Search knowledge base (reuse search logic)
    try:
        query_embedding = embedding_service.encode_query(query_data.query)
        candidates_count = max(query_data.top_k * 8, 40)
        
        search_results = chromadb_service.search(
            query_embeddings=[query_embedding],
            n_results=candidates_count
        )
        
        ranked_results = bm25_reranker_service.rerank(
            query=query_data.query,
            search_results=search_results
        )
        
        filtered_results = [
            r for r in ranked_results
            if r['semantic_similarity'] >= query_data.min_similarity
        ]
        
        top_k_results = filtered_results[:query_data.top_k]
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Search error: {str(e)}"
        )
    
    # 2. Select synthesis strategy
    try:
        strategy_results = [
            {
                **r,
                "similarity": r["semantic_similarity"],
                "final_score": r["reranker_score"],
            }
            for r in top_k_results
        ]
        strategy, confidence = strategy_service.select_strategy(
            query=query_data.query,
            results=strategy_results,
            use_llm=use_llm_strategy
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Strategy selection error: {str(e)}"
        )
    
    # 3. Generate answer
    try:
        answer = synthesis_service.synthesize(
            query=query_data.query,
            results=strategy_results,
            strategy=strategy
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Answer generation error: {str(e)}"
        )
    
    # Calculate response time
    end_time = time.time()
    response_time_ms = (end_time - start_time) * 1000
    
    # Build response
    retrieved_cases = []
    for r in top_k_results:
        metadata = r.get("metadata", {})
        parsed = parse_document(r.get("document", ""))
        retrieved_cases.append(
            {
                "case_id": r["case_id"],
                "similarity": r.get("semantic_similarity"),
                "final_score": r.get("reranker_score"),
                "bm25_score": r.get("bm25_score"),
                "reranker_score": r.get("reranker_score"),
                "rank": r.get("rank"),
                "problem_type": metadata.get("problem_type", ""),
                "problem_subtype": metadata.get("problem_subtype", ""),
                "setup_environment": metadata.get("setup_environment", ""),
                "observation": parsed.get("observation", ""),
                "actual_bug": parsed.get("actual_bug", ""),
                "solution": parsed.get("solution", ""),
                "status": metadata.get("status", "active"),
                "year": metadata.get("year", 2024),
                "reported_by": metadata.get("reported_by", "")
            }
        )

    return {
        "query": query_data.query,
        "answer": answer,
        "strategy": strategy.value,
        "strategy_confidence": confidence,
        "retrieved_cases": retrieved_cases,
        "total_results": len(top_k_results),
        "response_time_ms": response_time_ms
    }

@router.get("/stats", response_model=dict)
def get_search_stats(
    current_user: User = Depends(get_current_user)
):
    """
    Get search statistics
    """
    try:
        total_cases = chromadb_service.count()
        
        return {
            "total_cases": total_cases,
            "retrieval_method": "semantic_bm25_reranker",
            "ranking_weights": {
                "semantic_similarity": 0.65,
                "bm25": 0.35
            },
            "relevance_learning_enabled": False
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error getting stats: {str(e)}"
        )
