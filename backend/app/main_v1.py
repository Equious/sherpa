from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import pandas as pd
import json
import os
from datetime import datetime
from dotenv import load_dotenv

from .engines.scoring import ScoringEngine
from .engines.data import DataEngine
from .engines.conversation import ConversationEngine
from .models.dataset import ConversationState, DecisionNode, FilterCondition, DatasetStats

load_dotenv()

app = FastAPI(title="Conversational Filter API")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global state (TODO: Use proper state management/DB)
conversations: Dict[str, Any] = {}


class InitializeRequest(BaseModel):
    config_path: str
    dataset_path: str


class ChatRequest(BaseModel):
    conversation_id: str
    message: str


class ExplainRequest(BaseModel):
    conversation_id: str
    decision_node_id: str


@app.post("/api/initialize")
async def initialize_dataset(req: InitializeRequest):
    """Initialize a new conversation with a dataset"""
    try:
        # Load config
        with open(req.config_path, 'r') as f:
            config = json.load(f)

        # Load dataset
        df = pd.read_csv(req.dataset_path)

        # Initialize scoring engine
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise HTTPException(status_code=500, detail="ANTHROPIC_API_KEY not set")

        scoring_engine = ScoringEngine(config, api_key)

        # Score dataset (with caching)
        print(f"Loading dataset: {len(df)} applications")
        scored_df = scoring_engine.score_dataset(df, use_cache=True)
        print(f"✓ Dataset scored")

        # Initialize data engine
        data_engine = DataEngine(scored_df, config)

        # Initialize conversation engine
        conv_engine = ConversationEngine(config, data_engine, api_key)

        # Create conversation state (simplified - just store what we need)
        conv_id = f"conv_{len(conversations)}"
        state = {
            'conversation_id': conv_id,
            'config_name': config['name'],
            'current_node_id': None,
            'decision_history': [],
            'active_filters': []
        }

        # Store in global state
        conversations[conv_id] = {
            'state': state,
            'config': config,
            'data_engine': data_engine,
            'conv_engine': conv_engine
        }

        # Generate first question
        first_question = await conv_engine.generate_next_question(state)

        return {
            'conversation_id': conv_id,
            'first_question': {
                'question': first_question.get('question', ''),
                'reasoning': first_question.get('reasoning', ''),
                'current_stats': data_engine.get_stats()
            }
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/chat")
async def chat(req: ChatRequest):
    """Send a message in the conversation"""
    if req.conversation_id not in conversations:
        raise HTTPException(status_code=404, detail="Conversation not found")

    try:
        conv = conversations[req.conversation_id]
        state = conv['state']
        conv_engine: ConversationEngine = conv['conv_engine']
        data_engine: DataEngine = conv['data_engine']

        # Get the last question context
        # (In a real system, we'd store this better)
        last_question = {"question": state.get('last_question', 'Previous question')}

        # Process response
        decision_node = await conv_engine.process_user_response(
            state,
            req.message,
            last_question
        )

        # Update state
        state['decision_history'].append(decision_node)
        state['current_node_id'] = decision_node.id
        state['active_filters'].extend(decision_node.filters_applied)

        # Get current stats
        current_stats = data_engine.get_stats()

        # Check if goal is reached
        target_count = conv['config'].get('target_count', 50)
        goal_reached = current_stats['current_count'] <= target_count

        # Generate next question if not done
        next_question = None
        if not goal_reached:
            next_question = await conv_engine.generate_next_question(state, req.message)
            state['last_question'] = next_question.get('question', '')

        return {
            'question': next_question.get('question') if next_question else None,
            'reasoning': next_question.get('reasoning', decision_node.reasoning) if next_question else decision_node.reasoning,
            'current_stats': current_stats,
            'filters_applied': [f.dict() for f in decision_node.filters_applied],
            'goal_reached': goal_reached
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/explain")
async def explain_decision(req: ExplainRequest):
    """Get detailed explanation of a decision"""
    if req.conversation_id not in conversations:
        raise HTTPException(status_code=404, detail="Conversation not found")

    try:
        conv = conversations[req.conversation_id]
        state: ConversationState = conv['state']
        conv_engine: ConversationEngine = conv['conv_engine']

        # Find decision node
        node = next(
            (n for n in state.decision_history if n.id == req.decision_node_id),
            None
        )

        if not node:
            raise HTTPException(status_code=404, detail="Decision node not found")

        # Generate explanation
        explanation = await conv_engine.explain_decision(node)

        return {
            'explanation': explanation,
            'decision_node': node.dict()
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/stats/{conversation_id}")
async def get_stats(conversation_id: str):
    """Get current dataset statistics"""
    if conversation_id not in conversations:
        raise HTTPException(status_code=404, detail="Conversation not found")

    conv = conversations[conversation_id]
    data_engine: DataEngine = conv['data_engine']

    return data_engine.get_stats()


@app.get("/api/application/{conversation_id}/{app_id}")
async def get_application(conversation_id: str, app_id: str):
    """Get full application details"""
    if conversation_id not in conversations:
        raise HTTPException(status_code=404, detail="Conversation not found")

    conv = conversations[conversation_id]
    data_engine: DataEngine = conv['data_engine']

    app_data = data_engine.get_application(app_id)

    if not app_data:
        raise HTTPException(status_code=404, detail="Application not found")

    return app_data


@app.post("/api/undo-filter/{conversation_id}")
async def undo_last_filter(conversation_id: str):
    """Undo the last applied filter"""
    if conversation_id not in conversations:
        raise HTTPException(status_code=404, detail="Conversation not found")

    try:
        conv = conversations[conversation_id]
        state = conv['state']
        data_engine: DataEngine = conv['data_engine']

        # Remove last decision from history
        if not state.get('decision_history'):
            raise HTTPException(status_code=400, detail="No decisions to undo")

        last_decision = state['decision_history'].pop()

        # Remove filters that were applied
        for filter in last_decision.filters_applied:
            if filter in state['active_filters']:
                state['active_filters'].remove(filter)

        # Reset data engine to initial state and reapply remaining filters
        data_engine.filtered_df = data_engine.df.copy()
        for filter in state['active_filters']:
            data_engine.filtered_df = data_engine.apply_filter(filter)

        current_stats = data_engine.get_stats()

        return {
            'success': True,
            'undone_decision': {
                'question': last_decision.question,
                'filters': [f.dict() for f in last_decision.filters_applied]
            },
            'current_stats': current_stats
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/filter/{conversation_id}/{filter_index}")
async def remove_specific_filter(conversation_id: str, filter_index: int):
    """Remove a specific filter by index"""
    if conversation_id not in conversations:
        raise HTTPException(status_code=404, detail="Conversation not found")

    try:
        conv = conversations[conversation_id]
        state = conv['state']
        data_engine: DataEngine = conv['data_engine']

        active_filters = state.get('active_filters', [])
        if filter_index < 0 or filter_index >= len(active_filters):
            raise HTTPException(status_code=400, detail="Invalid filter index")

        # Remove the filter
        removed_filter = active_filters.pop(filter_index)

        # Reapply all remaining filters from scratch
        data_engine.filtered_df = data_engine.df.copy()
        for filter in active_filters:
            data_engine.filtered_df = data_engine.apply_filter(filter)

        current_stats = data_engine.get_stats()

        return {
            'success': True,
            'removed_filter': removed_filter.dict(),
            'current_stats': current_stats
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/clear-filters/{conversation_id}")
async def clear_all_filters(conversation_id: str):
    """Clear all filters and reset to initial dataset"""
    if conversation_id not in conversations:
        raise HTTPException(status_code=404, detail="Conversation not found")

    try:
        conv = conversations[conversation_id]
        state = conv['state']
        data_engine: DataEngine = conv['data_engine']

        # Clear all filters
        state['active_filters'] = []
        state['decision_history'] = []

        # Reset to initial dataset
        data_engine.filtered_df = data_engine.df.copy()

        current_stats = data_engine.get_stats()

        return {
            'success': True,
            'current_stats': current_stats
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/export/{conversation_id}")
async def export_conversation(conversation_id: str):
    """Export full conversation history for debugging"""
    if conversation_id not in conversations:
        raise HTTPException(status_code=404, detail="Conversation not found")

    conv = conversations[conversation_id]
    state = conv['state']
    data_engine: DataEngine = conv['data_engine']
    conv_engine: ConversationEngine = conv['conv_engine']

    # Build comprehensive export
    export_data = {
        'conversation_id': conversation_id,
        'config_name': state.get('config_name', ''),
        'export_timestamp': datetime.now().isoformat(),

        'conversation_history': conv_engine.conversation_history,

        'decision_history': [
            {
                'id': node.id,
                'question': node.question,
                'user_response': node.user_response,
                'reasoning': node.reasoning,
                'filters_applied': [
                    {
                        'field': f.field,
                        'operator': f.operator,
                        'value': f.value,
                        'reasoning': f.reasoning
                    } for f in node.filters_applied
                ],
                'data_before': node.data_before,
                'data_after': node.data_after,
                'eliminated_count': node.data_before - node.data_after,
                'timestamp': node.timestamp.isoformat()
            }
            for node in state.get('decision_history', [])
        ],

        'current_state': {
            'total_applications': data_engine.df.shape[0],
            'current_applications': data_engine.filtered_df.shape[0],
            'active_filters_count': len(state.get('active_filters', [])),
            'target_count': conv['config'].get('target_count', 50)
        },

        'score_summary': data_engine.get_stats()
    }

    return export_data


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
