"""
Pydantic schemas for query operations
"""

from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime


# ============================================
# REQUEST SCHEMAS
# ============================================

class QueryRequest(BaseModel):
    """Query request"""
    query: str = Field(..., min_length=3, max_length=1000, description="User's troubleshooting query")
    top_k: int = Field(5, ge=1, le=20, description="Number of results to return")
    min_similarity: float = Field(0.0, ge=0.0, le=1.0, description="Minimum similarity threshold")
    
    class Config:
        json_schema_extra = {
            "example": {
                "query": "Bus 3 signal flickering intermittently",
                "top_k": 5,
                "min_similarity": 0.0
            }
        }


# ============================================
# RESPONSE SCHEMAS
# ============================================

class ScoreBreakdown(BaseModel):
    """Detailed score breakdown for BM25 + reranker retrieval."""
    semantic_similarity: float = Field(..., description="Vector similarity score (0-1)")
    bm25_score: float = Field(..., description="Lexical BM25 score")
    reranker_score: float = Field(..., description="Final reranker score")


class RetrievedCase(BaseModel):
    """Single retrieved case with all details"""
    case_id: str
    rank: int = Field(..., description="Rank in results (1 is best)")
    similarity: float = Field(..., description="Vector similarity to query")
    final_score: float = Field(..., description="Final reranker score")
    score_breakdown: ScoreBreakdown
    
    # Case details
    problem_type: str
    problem_subtype: str
    setup_environment: str
    observation: str
    actual_bug: str
    solution: str
    status: str
    year: int
    
    # Metadata
    reported_by: str
    reporting_team: str
    
    class Config:
        json_schema_extra = {
            "example": {
                "case_id": "RIG-2024-00001",
                "rank": 1,
                "similarity": 0.87,
                "final_score": 0.781,
                "score_breakdown": {
                    "semantic_similarity": 0.87,
                    "bm25_score": 4.21,
                    "reranker_score": 0.81
                },
                "problem_type": "h/w bug",
                "problem_subtype": "ARINC 429",
                "observation": "Bus 3 signal flickering",
                "actual_bug": "Termination resistor incorrect",
                "solution": "Replaced with 78-ohm resistor",
                "status": "resolved",
                "year": 2024
            }
        }


class QueryResponse(BaseModel):
    """Query response with ranked results"""
    query: str = Field(..., description="Original query")
    results: List[RetrievedCase] = Field(..., description="Ranked results")
    total_results: int = Field(..., description="Total number of results")
    retrieval_method: str = Field("semantic_bm25_reranker", description="Retrieval method used")
    response_time_ms: float = Field(..., description="Response time in milliseconds")
    
    class Config:
        json_schema_extra = {
            "example": {
                "query": "Bus 3 signal flickering",
                "results": [
                    {
                        "case_id": "RIG-2024-00001",
                        "rank": 1,
                        "similarity": 0.87,
                        "final_score": 0.781,
                        "problem_type": "h/w bug",
                        "observation": "Bus 3 signal flickering",
                        "solution": "Replaced termination resistor"
                    }
                ],
                "total_results": 1,
                "retrieval_method": "semantic_bm25_reranker",
                "response_time_ms": 234.5
            }
        }
