from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import pandas as pd
import json
import os
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

from .engines.scoring import ScoringEngine
from .engines.weighted_scoring import WeightedScoringEngine
from .engines.quality_floor import QualityFloorDetector
from .engines.agent_tools import AgentTools
from .engines.conversational_agent import ConversationalAgent

load_dotenv()

app = FastAPI(title="Conversational Filter API v2")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global state
conversations: Dict[str, Any] = {}

# Session persistence
SESSIONS_DIR = Path(__file__).parent.parent / "sessions"
SESSIONS_DIR.mkdir(exist_ok=True)
CURRENT_SESSION_FILE = SESSIONS_DIR / "current_session.json"

def save_session(conversation_id: str):
    """Save current session state to disk"""
    if conversation_id not in conversations:
        return

    conv = conversations[conversation_id]
    agent = conv['agent']
    weighted_engine = conv['weighted_engine']

    session_data = {
        'conversation_id': conversation_id,
        'config_path': conv.get('config_path'),
        'dataset_path': conv.get('dataset_path'),
        'conversation_history': agent.conversation_history,
        'weight_history': weighted_engine.weight_history,
        'current_weights': weighted_engine.get_current_weights(),
        'active_filters': weighted_engine.active_filters,
        'removed_ids': conv['removed_ids'],
        'pending_removal': conv.get('pending_removal', []),
        'selected_ids': conv.get('selected_ids', []),
        'timestamp': datetime.now().isoformat()
    }

    with open(CURRENT_SESSION_FILE, 'w') as f:
        json.dump(session_data, f, indent=2)
    print(f"[SESSION] Saved session: {conversation_id}")

def load_session() -> Optional[Dict]:
    """Load saved session from disk"""
    if not CURRENT_SESSION_FILE.exists():
        return None

    try:
        with open(CURRENT_SESSION_FILE, 'r') as f:
            data = json.load(f)
        print(f"[SESSION] Loaded session: {data['conversation_id']}")
        return data
    except Exception as e:
        print(f"[SESSION] Error loading session: {e}")
        return None

def clear_session():
    """Delete saved session"""
    if CURRENT_SESSION_FILE.exists():
        CURRENT_SESSION_FILE.unlink()
        print("[SESSION] Cleared session")


class InitializeRequest(BaseModel):
    config_path: str
    dataset_path: str


class ChatRequest(BaseModel):
    conversation_id: str
    message: str


class BatchRemovalRequest(BaseModel):
    conversation_id: str
    application_ids: List[str]
    reason: str


class GetApplicationsRequest(BaseModel):
    conversation_id: str
    application_ids: List[str]


class UpdatePendingRemovalRequest(BaseModel):
    conversation_id: str
    application_ids: List[str]


@app.post("/api/v2/initialize")
async def initialize_dataset(req: InitializeRequest):
    """Initialize a new conversation with weighted scoring"""
    try:
        # Convert paths to absolute paths for session persistence
        config_path = os.path.abspath(req.config_path)
        dataset_path = os.path.abspath(req.dataset_path)

        # Load config
        with open(config_path, 'r') as f:
            config = json.load(f)

        # Load dataset
        df = pd.read_csv(dataset_path)

        # Initialize scoring engine
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise HTTPException(status_code=500, detail="ANTHROPIC_API_KEY not set")

        scoring_engine = ScoringEngine(config, api_key)

        # Score dataset (with caching) - use async version
        print(f"Loading dataset: {len(df)} applications")
        scored_df = await scoring_engine.score_dataset_async(df, use_cache=True)
        print(f"✓ Dataset scored")

        # Initialize weighted scoring engine
        weighted_engine = WeightedScoringEngine(scored_df, config)

        # Initialize quality floor detector
        quality_detector = QualityFloorDetector(scored_df, config)

        # Initialize agent tools
        tools = AgentTools(weighted_engine, quality_detector, None)

        # Initialize conversational agent
        agent = ConversationalAgent(config, tools, api_key)

        # Create conversation state
        conv_id = f"conv_{len(conversations)}"
        conversations[conv_id] = {
            'config': config,
            'config_path': config_path,
            'dataset_path': dataset_path,
            'weighted_engine': weighted_engine,
            'quality_detector': quality_detector,
            'tools': tools,
            'agent': agent,
            'removed_ids': [],
            'pending_removal': [],
            'selected_ids': []
        }

        # Get initial stats
        stats = quality_detector.get_statistics()

        # Generate first question
        first_response = await agent.generate_response(
            user_message=None,
            current_stats=stats
        )

        # Save session after first question is generated
        save_session(conv_id)

        return {
            'conversation_id': conv_id,
            'first_question': {
                'question': first_response['response'],
                'thinking': first_response.get('thinking', ''),
                'tools_used': first_response.get('tools_used', []),
                'current_stats': stats
            }
        }

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v2/chat")
async def chat(req: ChatRequest):
    """Send a message in the conversation"""
    if req.conversation_id not in conversations:
        raise HTTPException(status_code=404, detail="Conversation not found")

    try:
        conv = conversations[req.conversation_id]
        agent: ConversationalAgent = conv['agent']
        quality_detector: QualityFloorDetector = conv['quality_detector']
        tools: AgentTools = conv['tools']

        # Update tools with current conversation state for removal operations
        pending_removal = conv.get('pending_removal', [])
        tools.update_conversation_state(
            pending_removal=pending_removal,
            removed_ids=conv['removed_ids'],
            config=conv['config']
        )

        # Get current stats
        stats = quality_detector.get_statistics()

        # Generate response with tools
        response = await agent.generate_response(
            user_message=req.message,
            current_stats=stats
        )

        # Get updated top candidates
        weighted_engine: WeightedScoringEngine = conv['weighted_engine']
        top_candidates = weighted_engine.get_top_candidates(10)

        # Update conversation state (quality_detector may have been updated by tools)
        conv['quality_detector'] = tools.quality_detector
        conv['removed_ids'] = tools._removed_ids
        conv['pending_removal'] = tools._pending_removal

        # Get updated stats from the potentially updated quality_detector
        stats = conv['quality_detector'].get_statistics()
        stats['active_filters_count'] = len(weighted_engine.active_filters)

        # IMPORTANT: Update current_count to reflect filtered dataframe
        stats['current_count'] = len(weighted_engine.df)

        # Check if goal reached
        target_count = conv['config'].get('target_count', 50)
        current_count = len(weighted_engine.df)
        goal_reached = current_count <= target_count

        # Save session after each message
        save_session(req.conversation_id)

        # Clean NaN values for JSON serialization
        import math
        def clean_for_json(obj):
            if isinstance(obj, dict):
                return {k: clean_for_json(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [clean_for_json(item) for item in obj]
            elif isinstance(obj, float) and (math.isnan(obj) or math.isinf(obj)):
                return None
            return obj

        return clean_for_json({
            'question': response['response'],
            'thinking': response.get('thinking', ''),
            'tools_used': response.get('tools_used', []),
            'current_stats': stats,
            'top_candidates': top_candidates,
            'current_weights': weighted_engine.get_current_weights(),
            'goal_reached': goal_reached,
            'filters_applied': weighted_engine.active_filters
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v2/confirm-removal")
async def confirm_batch_removal(req: BatchRemovalRequest):
    """User confirms batch removal of applications"""
    if req.conversation_id not in conversations:
        raise HTTPException(status_code=404, detail="Conversation not found")

    try:
        conv = conversations[req.conversation_id]
        weighted_engine: WeightedScoringEngine = conv['weighted_engine']
        id_field = conv['config']['dataset']['unique_id_field']

        # Remove applications from dataframe
        weighted_engine.df = weighted_engine.df[
            ~weighted_engine.df[id_field].isin(req.application_ids)
        ]

        # Track removed IDs
        conv['removed_ids'].extend(req.application_ids)

        # Recalculate scores
        weighted_engine._recalculate_scores()

        # Get new stats
        quality_detector = QualityFloorDetector(weighted_engine.df, conv['config'])
        conv['quality_detector'] = quality_detector
        stats = quality_detector.get_statistics()

        # Save session after removal
        save_session(req.conversation_id)

        return {
            'success': True,
            'removed_count': len(req.application_ids),
            'current_count': len(weighted_engine.df),
            'current_stats': stats
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v2/get-applications")
async def get_applications(req: GetApplicationsRequest):
    """Get detailed information for specific applications"""
    if req.conversation_id not in conversations:
        raise HTTPException(status_code=404, detail="Conversation not found")

    try:
        conv = conversations[req.conversation_id]
        weighted_engine: WeightedScoringEngine = conv['weighted_engine']
        id_field = conv['config']['dataset']['unique_id_field']

        # Debug: log request
        print(f"\n=== GET APPLICATIONS DEBUG ===")
        print(f"Requested IDs count: {len(req.application_ids)}")
        print(f"ID field: {id_field}")
        print(f"First 5 requested IDs: {req.application_ids[:5]}")
        print(f"Requested ID types: {[type(x).__name__ for x in req.application_ids[:5]]}")
        print(f"ID field type in df: {weighted_engine.df[id_field].dtype}")
        print(f"First 5 df IDs: {weighted_engine.df[id_field].head().tolist()}")

        # Convert IDs to match dataframe type
        # Use df_full (unfiltered) to get applications even if they're filtered out
        df_id_type = weighted_engine.df_full[id_field].dtype
        if pd.api.types.is_string_dtype(df_id_type):
            requested_ids = [str(x) for x in req.application_ids]
        elif pd.api.types.is_integer_dtype(df_id_type):
            requested_ids = [int(x) if isinstance(x, str) and x.isdigit() else x for x in req.application_ids]
        else:
            requested_ids = req.application_ids

        # Get applications matching the IDs from FULL dataset (ignores filters)
        apps_df = weighted_engine.df_full[
            weighted_engine.df_full[id_field].isin(requested_ids)
        ].copy()

        print(f"Matched applications: {len(apps_df)}")
        print(f"Unique IDs in matched: {apps_df[id_field].nunique()}")
        print(f"Duplicates found: {len(apps_df) - apps_df[id_field].nunique()}")
        print(f"Score range: {apps_df['weighted_score'].min():.3f} - {apps_df['weighted_score'].max():.3f}")

        # Deduplicate - keep first occurrence of each ID
        apps_df = apps_df.drop_duplicates(subset=[id_field], keep='first')
        print(f"After deduplication: {len(apps_df)} applications")
        print(f"=== END DEBUG ===\n")

        # Sort by weighted_score descending (highest first)
        score_col = 'weighted_score' if 'weighted_score' in apps_df.columns else 'total_score'
        apps_df = apps_df.sort_values(score_col, ascending=False)

        # Build detailed application info
        applications = []
        for _, row in apps_df.iterrows():
            # Extract email and discord for display name
            email = None
            discord = None
            for col in apps_df.columns:
                col_lower = col.lower()
                if 'email' in col_lower and not email:
                    val = row[col]
                    if not pd.isna(val) and str(val).strip():
                        email = str(val).strip()
                elif 'discord' in col_lower and not discord:
                    val = row[col]
                    if not pd.isna(val) and str(val).strip():
                        discord = str(val).strip()

            app_data = {
                'id': str(row[id_field]),
                'email': email,
                'discord': discord,
                'weighted_score': float(row.get('weighted_score', 0)),
                'total_score': float(row.get('total_score', 0)),
                'scores': {},
                'fields': {}
            }

            # Add criterion scores
            for criterion in conv['config']['criteria']:
                cid = criterion['id']
                score_col = f"score_{cid}"
                if score_col in row:
                    app_data['scores'][cid] = float(row[score_col])

            # Add all non-score fields as application data
            exclude_cols = {'total_score', 'weighted_score'}
            for col in apps_df.columns:
                if not col.startswith('score_') and not col.startswith('explain_') and col not in exclude_cols:
                    val = row[col]
                    # Convert to string and handle NaN
                    if pd.isna(val):
                        app_data['fields'][col] = ''
                    else:
                        app_data['fields'][col] = str(val)

            applications.append(app_data)

        return {'applications': applications}

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v2/update-pending-removal")
async def update_pending_removal(req: UpdatePendingRemovalRequest):
    """Update the pending removal list after user curation"""
    if req.conversation_id not in conversations:
        raise HTTPException(status_code=404, detail="Conversation not found")

    # Store the curated removal list in the conversation state
    conversations[req.conversation_id]['pending_removal'] = req.application_ids

    # Save session after updating pending removal
    save_session(req.conversation_id)

    return {
        'success': True,
        'pending_count': len(req.application_ids)
    }


class RemoveFilterRequest(BaseModel):
    conversation_id: str
    filter_id: int


@app.post("/api/v2/remove-filter")
async def remove_filter(req: RemoveFilterRequest):
    """Remove a filter by ID"""
    if req.conversation_id not in conversations:
        raise HTTPException(status_code=404, detail="Conversation not found")

    try:
        conv = conversations[req.conversation_id]
        weighted_engine = conv['weighted_engine']

        result = weighted_engine.remove_filter(req.filter_id)

        # Recreate quality_detector with updated dataframe
        from app.engines.quality_floor import QualityFloorDetector
        quality_detector = QualityFloorDetector(weighted_engine.df, conv['config'])
        conv['quality_detector'] = quality_detector

        stats = quality_detector.get_statistics()
        stats['active_filters_count'] = len(weighted_engine.active_filters)
        stats['current_count'] = len(weighted_engine.df)

        # Save session after filter change
        save_session(req.conversation_id)

        return {
            'success': True,
            'removed_filter_id': req.filter_id,
            'current_count': result['new_count'],
            'active_filters': result['active_filters'],
            'current_stats': stats
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class ClearFiltersRequest(BaseModel):
    conversation_id: str


class UpdateSelectedRequest(BaseModel):
    conversation_id: str
    selected_ids: List[str]


@app.post("/api/v2/update-selected")
async def update_selected(req: UpdateSelectedRequest):
    """Update the exclusion filter for selected candidates"""
    if req.conversation_id not in conversations:
        raise HTTPException(status_code=404, detail="Conversation not found")

    try:
        conv = conversations[req.conversation_id]
        weighted_engine = conv['weighted_engine']

        # Store selected_ids in conversation state
        conv['selected_ids'] = req.selected_ids

        result = weighted_engine.update_selected_filter(req.selected_ids)

        # Recreate quality_detector with filtered dataframe
        from app.engines.quality_floor import QualityFloorDetector
        quality_detector = QualityFloorDetector(weighted_engine.df, conv['config'])
        conv['quality_detector'] = quality_detector

        stats = quality_detector.get_statistics()
        stats['active_filters_count'] = len(weighted_engine.active_filters)
        stats['current_count'] = len(weighted_engine.df)

        # Save session after selection change
        save_session(req.conversation_id)

        return {
            'success': True,
            'selected_count': result['selected_count'],
            'current_count': result['new_count'],
            'active_filters': result['active_filters'],
            'current_stats': stats
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v2/clear-all-filters")
async def clear_all_filters(req: ClearFiltersRequest):
    """Clear all active filters"""
    if req.conversation_id not in conversations:
        raise HTTPException(status_code=404, detail="Conversation not found")

    try:
        conv = conversations[req.conversation_id]
        weighted_engine = conv['weighted_engine']

        result = weighted_engine.clear_all_filters()

        # Recreate quality_detector with full unfiltered dataframe
        from app.engines.quality_floor import QualityFloorDetector
        quality_detector = QualityFloorDetector(weighted_engine.df, conv['config'])
        conv['quality_detector'] = quality_detector

        stats = quality_detector.get_statistics()
        stats['active_filters_count'] = 0
        stats['current_count'] = len(weighted_engine.df)

        # Save session after clearing filters
        save_session(req.conversation_id)

        return {
            'success': True,
            'current_count': result['new_count'],
            'active_filters': [],
            'current_stats': stats
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v2/emergency-dump/{conversation_id}")
async def emergency_dump_scores(conversation_id: str):
    """Emergency endpoint to dump scored dataframe"""
    if conversation_id not in conversations:
        raise HTTPException(status_code=404, detail="Conversation not found")

    conv = conversations[conversation_id]
    weighted_engine: WeightedScoringEngine = conv['weighted_engine']

    # Save scored dataframe to CSV
    output_path = '/home/equious/ambassadors/conversational-filter/data/scored_backup.csv'
    weighted_engine.df.to_csv(output_path, index=False)

    return {
        'success': True,
        'rows': len(weighted_engine.df),
        'path': output_path
    }


@app.get("/api/v2/export/{conversation_id}")
async def export_conversation(conversation_id: str):
    """Export full conversation history"""
    if conversation_id not in conversations:
        raise HTTPException(status_code=404, detail="Conversation not found")

    conv = conversations[conversation_id]
    agent: ConversationalAgent = conv['agent']
    weighted_engine: WeightedScoringEngine = conv['weighted_engine']

    export_data = {
        'conversation_id': conversation_id,
        'config_name': conv['config']['name'],
        'export_timestamp': datetime.now().isoformat(),
        'conversation_history': agent.conversation_history,
        'weight_history': weighted_engine.weight_history,
        'current_weights': weighted_engine.get_current_weights(),
        'removed_ids': conv['removed_ids'],
        'final_candidates': weighted_engine.get_top_candidates(50)
    }

    return export_data


@app.get("/api/v2/session/check")
async def check_session():
    """Check if a saved session exists"""
    session_data = load_session()
    return {
        'has_session': session_data is not None,
        'timestamp': session_data.get('timestamp') if session_data else None
    }


@app.post("/api/v2/session/restore")
async def restore_session():
    """Restore a saved session"""
    session_data = load_session()
    if not session_data:
        raise HTTPException(status_code=404, detail="No saved session found")

    try:
        # Reinitialize with saved config and dataset
        config_path = session_data['config_path']
        dataset_path = session_data['dataset_path']

        # Get API key
        api_key = os.getenv('ANTHROPIC_API_KEY')
        if not api_key:
            raise HTTPException(status_code=500, detail="ANTHROPIC_API_KEY not set")

        # Load config and dataset
        with open(config_path) as f:
            config = json.load(f)

        df = pd.read_csv(dataset_path)
        scoring_engine = ScoringEngine(config, api_key)

        # Use cached scores if available (should be fast on restore)
        scored_df = await scoring_engine.score_dataset_async(df, use_cache=True)

        # Initialize engines
        weighted_engine = WeightedScoringEngine(scored_df, config)
        quality_detector = QualityFloorDetector(weighted_engine.df, config)

        tools = AgentTools(weighted_engine, quality_detector, None)
        agent = ConversationalAgent(config, tools, api_key)

        # Restore conversation state
        conv_id = session_data['conversation_id']
        agent.conversation_history = session_data['conversation_history']
        weighted_engine.weight_history = session_data['weight_history']
        weighted_engine.weights = session_data['current_weights']
        weighted_engine.active_filters = session_data['active_filters']

        # Apply filters to restore filtered state
        weighted_engine._apply_all_filters()

        # Recreate quality_detector with filtered data
        quality_detector = QualityFloorDetector(weighted_engine.df, config)

        conversations[conv_id] = {
            'config': config,
            'config_path': config_path,
            'dataset_path': dataset_path,
            'weighted_engine': weighted_engine,
            'quality_detector': quality_detector,
            'tools': tools,
            'agent': agent,
            'removed_ids': session_data['removed_ids'],
            'pending_removal': session_data.get('pending_removal', []),
            'selected_ids': session_data.get('selected_ids', [])
        }

        # Update tools with conversation state
        tools.update_conversation_state(
            pending_removal=conversations[conv_id]['pending_removal'],
            removed_ids=conversations[conv_id]['removed_ids'],
            config=config
        )

        # Get current stats
        stats = quality_detector.get_statistics()
        stats['active_filters_count'] = len(weighted_engine.active_filters)
        stats['current_count'] = len(weighted_engine.df)

        # If conversation history is empty, generate first question
        if not agent.conversation_history:
            first_response = await agent.generate_response(
                user_message=None,
                current_stats=stats
            )
            # Save the session with the first question
            save_session(conv_id)

        print(f"[SESSION] Restored session: {conv_id}")

        return {
            'conversation_id': conv_id,
            'current_stats': stats,
            'active_filters': weighted_engine.active_filters,
            'conversation_history': agent.conversation_history,
            'selected_ids': session_data.get('selected_ids', [])
        }

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v2/session/clear")
async def clear_session_endpoint():
    """Clear saved session and start fresh"""
    clear_session()
    # Clear in-memory conversations too
    conversations.clear()
    return {'success': True, 'message': 'Session cleared'}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
