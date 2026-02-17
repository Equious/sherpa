from pydantic import BaseModel
from typing import Dict, List, Optional, Any
from datetime import datetime


class ApplicationScore(BaseModel):
    """Individual application with scores"""
    id: str
    identifier: str  # email
    display_name: str  # discord
    scores: Dict[str, float]  # criterion_id -> score
    total_score: float
    raw_data: Dict[str, Any]
    score_explanations: Dict[str, str] = {}


class ScoreDistribution(BaseModel):
    """Score distribution for a criterion"""
    criterion_id: str
    mean: float
    median: float
    min: float
    max: float


class SampleApplication(BaseModel):
    """Simplified application for display"""
    id: str
    display_name: str
    total_score: float
    key_fields: Dict[str, str]


class DatasetStats(BaseModel):
    """Aggregated statistics about dataset"""
    total_count: int
    current_count: int
    score_distributions: List[ScoreDistribution]
    sample_applications: List[SampleApplication]
    active_filters_count: int


class FilterCondition(BaseModel):
    """A single filter condition"""
    field: str
    operator: str  # 'gt', 'lt', 'eq', 'contains', 'in'
    value: Any
    reasoning: str


class DecisionNode(BaseModel):
    """A decision point in the conversation"""
    id: str
    question: str
    user_response: str
    filters_applied: List[FilterCondition]
    reasoning: str
    data_before: int
    data_after: int
    eliminated_ids: List[str]
    timestamp: datetime
    parent_id: Optional[str] = None
    children_ids: List[str] = []


class ConversationState(BaseModel):
    """Current state of the conversation"""
    conversation_id: str
    config_name: str
    current_node_id: Optional[str] = None
    active_filters: List[FilterCondition] = []
    dataset_stats: Optional[DatasetStats] = None
    decision_history: List[DecisionNode] = []
