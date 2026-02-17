# Architecture V2: Agentic Tool-Calling System

## Core Improvements

### 1. **Weighted Scoring** (replaces binary filters)
- **Before**: "Filter out everyone with event_hosting < 0.6" → eliminates 25 people
- **Now**: "Social media is 3x more important than events" → re-ranks all 45 people

Applications are never eliminated from ranking, just re-prioritized based on dynamic weights.

### 2. **Agent with Tool Calling** (replaces JSON parsing)
- **Before**: AI generates JSON → we parse → we guess intent → we execute
- **Now**: AI calls typed tools → tools return results → AI sees results → AI continues

Tools are explicit, type-safe functions the agent can call.

### 3. **Quality Floor Detection** (smart batch removal)
- Agent proactively identifies low-quality batches
- Asks user for confirmation before removal
- Only for clear cases (empty submissions, missing contact info, statistical outliers)
- Saves compute as dataset shrinks

## New Components

### WeightedScoringEngine
```python
class WeightedScoringEngine:
    def adjust_weight(criterion_id, new_weight, reasoning)
    def get_top_candidates(n)
    def preview_weight_change(criterion_id, new_weight)
```

Manages dynamic criterion weights and re-ranking.

### QualityFloorDetector
```python
class QualityFloorDetector:
    def detect_low_quality(threshold_type, threshold_value)
    def get_statistics()
```

Identifies applications below quality thresholds.

### AgentTools
```python
class AgentTools:
    - adjust_criterion_weight
    - get_top_candidates
    - suggest_batch_removal
    - get_dataset_statistics
    - get_current_weights
    - preview_weight_change
```

All tools available to the agent with schemas.

### ConversationalAgent
```python
class ConversationalAgent:
    async def generate_response(user_message, current_stats)
```

Uses Anthropic's tool calling + extended thinking mode.

## Conversation Flow

```
User: "I care way more about Twitter followers than event hosting"

Agent (thinking): User prioritizes social media reach over events

Agent calls: adjust_criterion_weight("social_media_following", 3.5, ...)
Agent calls: adjust_criterion_weight("event_hosting", 0.4, ...)
Agent calls: get_top_candidates(10)

Agent sees results: Top candidate is now arpit0002 (100k followers, low events)

Agent calls: get_dataset_statistics()
Agent sees: 8 applications with total_score < 0.15

Agent calls: suggest_batch_removal("total_score", 0.15, ...)

Agent responds:
"I've adjusted the ranking to prioritize social media 3.5x over events.
 New top candidate: arpit0002 (100k Twitter followers).

 I also noticed 8 applications are essentially empty (score < 0.15).
 Should I remove them? [Preview] [Keep]"
```

## Key Benefits

### 1. Preserves Information
- Nobody eliminated from ranking, just re-prioritized
- Can always adjust weights and see different candidates rise
- Someone with 100k followers but no events can rank #1

### 2. Type Safety
- Tools have explicit schemas
- Input validation
- Clear error messages

### 3. Feedback Loop
- Agent sees tool results
- Can iterate and make follow-up decisions
- More intelligent behavior

### 4. Extensibility
- Add new tool = agent automatically knows how to use it
- Easy to add: compare_candidates, detect_duplicates, etc.

### 5. Transparency
- Frontend shows exactly which tools were called
- User sees weight adjustments happening
- Preview before batch removals

## UI Changes

### Tool Usage Display
Shows which tools the agent called:
```
⚡ Actions Taken:
• Social media following: 3.5x weight
• Event hosting: 0.4x weight
• Retrieved top 10 candidates
```

### Quality Floor Suggestions
```
🧹 Suggestion:
8 applications are nearly empty (score < 0.15)
Remove them? [Yes] [No] [Preview]
```

### Extended Thinking
Agent's reasoning process shown in expandable section.

## API Changes

### New Endpoints
- `POST /api/v2/initialize` - Start with weighted scoring
- `POST /api/v2/chat` - Agent responds with tool usage
- `POST /api/v2/confirm-removal` - User confirms batch removal
- `GET /api/v2/export` - Export with weight history

### Response Format
```json
{
  "question": "Agent's question...",
  "thinking": "Agent's internal reasoning...",
  "tools_used": [
    {
      "name": "adjust_criterion_weight",
      "input": {"criterion_id": "social_media", "new_weight": 3.5, ...},
      "result": {"old_weight": 1.0, "new_weight": 3.5, ...}
    }
  ],
  "current_stats": {...},
  "top_candidates": [...],
  "current_weights": {"social_media": 3.5, "event_hosting": 0.4}
}
```

## Testing

Start backend and test:
```bash
cd backend && ./run_dev.sh
```

The agent will:
1. Ask strategic questions
2. Call tools based on your responses
3. Show weight adjustments transparently
4. Suggest batch removals proactively
5. Always maintain conversational flow
