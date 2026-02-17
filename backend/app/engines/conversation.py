import json
from typing import Dict, List, Any
from anthropic import Anthropic
from ..models.dataset import ConversationState, DecisionNode, FilterCondition, DatasetStats
from .data import DataEngine
from datetime import datetime
import uuid


class ConversationEngine:
    """LLM-powered conversation for filtering"""

    def __init__(self, config: Dict, data_engine: DataEngine, api_key: str):
        self.config = config
        self.data_engine = data_engine
        self.client = Anthropic(api_key=api_key)
        self.conversation_history = []

    def build_context_prompt(self, stats: Dict, user_goal: str) -> str:
        """Build prompt with dataset context (stats only, not raw data)"""
        criteria_desc = "\n".join([
            f"- {c['name']} ({c['importance']} importance): {c['description']}"
            for c in self.config['criteria']
        ])

        score_dist_str = ""
        for dist in stats['score_distributions']:
            score_dist_str += f"\n  {dist['criterion_id']}: mean={dist['mean']:.2f}, range={dist['min']:.2f}-{dist['max']:.2f}"

        return f"""You are helping select candidates from a dataset.

DATASET INFO:
- Name: {self.config['name']}
- Goal: {self.config['goal']}
- Total applications: {stats['total_count']}
- Currently filtered to: {stats['current_count']}

CRITERIA:
{criteria_desc}

CURRENT SCORE DISTRIBUTIONS:{score_dist_str}

SAMPLE APPLICATIONS (top 5):
{json.dumps(stats['sample_applications'], indent=2)}

USER GOAL: {user_goal}

YOUR ROLE: {self.config['system_prompts']['role']}

STRATEGY: {self.config['system_prompts']['strategy']}

Note: Respond with strategic questions that help narrow down to the target count ({stats['current_count']} currently, target ~{self.config.get('target_count', 50)})."""

    async def generate_next_question(
        self,
        state: ConversationState,
        user_message: str = None
    ) -> Dict[str, Any]:
        """Generate next strategic question"""
        stats = self.data_engine.get_stats()
        context = self.build_context_prompt(stats, self.config['goal'])

        # Build conversation history
        messages = []
        for msg in self.conversation_history:
            messages.append(msg)

        if user_message:
            messages.append({
                "role": "user",
                "content": user_message
            })

        # System prompt with caching
        system_prompt = [{
            "type": "text",
            "text": context,
            "cache_control": {"type": "ephemeral"}  # Cache this!
        }]

        # Ask LLM for next question
        response = self.client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1500,
            system=system_prompt,
            messages=messages + [{
                "role": "user",
                "content": """Based on the current state, what is the most strategic question to ask next?

Provide your response in this JSON format:
{
    "question": "The question to ask the user",
    "reasoning": "Why this question is strategic",
    "suggested_filters": [
        {
            "option": "Description of filter option 1",
            "field": "field_name",
            "operator": "gt|lt|eq|contains",
            "value": "value",
            "impact": "Keeps X, eliminates Y"
        }
    ]
}"""
            }]
        )

        # Parse response
        response_text = response.content[0].text

        # Try to extract JSON
        try:
            # Find JSON in response
            start = response_text.find('{')
            end = response_text.rfind('}') + 1
            json_str = response_text[start:end]
            result = json.loads(json_str)
        except:
            # Fallback if JSON parsing fails
            result = {
                "question": response_text,
                "reasoning": "Strategic question",
                "suggested_filters": []
            }

        # Add to conversation history
        self.conversation_history.append({
            "role": "assistant",
            "content": response_text
        })

        return result

    async def process_user_response(
        self,
        state,
        user_response: str,
        question_context: Dict
    ):
        """Process user response and generate filter logic"""
        stats = self.data_engine.get_stats()
        context = self.build_context_prompt(stats, self.config['goal'])

        # Build messages
        messages = self.conversation_history + [
            {"role": "user", "content": user_response}
        ]

        # Ask LLM to interpret response and build filter
        system_prompt = [{
            "type": "text",
            "text": context,
            "cache_control": {"type": "ephemeral"}
        }]

        response = self.client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1500,
            system=system_prompt,
            messages=messages + [{
                "role": "user",
                "content": f"""The user was asked: "{question_context['question']}"
They responded: "{user_response}"

Create filter logic based on their response. Return JSON:
{{
    "filters": [
        {{
            "field": "field_name or score_criterion_id",
            "operator": "gt|gte|lt|lte|eq|contains",
            "value": value,
            "reasoning": "Why this filter"
        }}
    ],
    "reasoning": "Overall explanation of the filtering decision",
    "alternatives": ["Alternative approach 1", "Alternative approach 2"]
}}"""
            }]
        )

        # Parse response
        response_text = response.content[0].text
        try:
            start = response_text.find('{')
            end = response_text.rfind('}') + 1
            json_str = response_text[start:end]
            filter_result = json.loads(json_str)
        except:
            filter_result = {
                "filters": [],
                "reasoning": response_text,
                "alternatives": []
            }

        # Build FilterConditions
        conditions = [
            FilterCondition(
                field=f['field'],
                operator=f['operator'],
                value=f['value'],
                reasoning=f['reasoning']
            )
            for f in filter_result['filters']
        ]

        # Apply filters and track impact
        data_before = stats['current_count']
        for condition in conditions:
            self.data_engine.filtered_df = self.data_engine.apply_filter(condition)
        new_stats = self.data_engine.get_stats()
        data_after = new_stats['current_count']

        # Create decision node
        node = DecisionNode(
            id=str(uuid.uuid4()),
            question=question_context['question'],
            user_response=user_response,
            filters_applied=conditions,
            reasoning=filter_result['reasoning'],
            data_before=data_before,
            data_after=data_after,
            eliminated_ids=[],  # TODO: track actual IDs
            timestamp=datetime.now(),
            parent_id=state.get('current_node_id')
        )

        # Update conversation history
        self.conversation_history.append({
            "role": "user",
            "content": user_response
        })
        self.conversation_history.append({
            "role": "assistant",
            "content": response_text
        })

        return node

    async def explain_decision(self, node: DecisionNode) -> str:
        """Generate detailed explanation of a decision"""
        explanation_prompt = f"""Explain this filtering decision in detail:

Question: {node.question}
User Response: {node.user_response}
Filters Applied: {json.dumps([f.dict() for f in node.filters_applied], indent=2)}
Reasoning: {node.reasoning}
Impact: {node.data_before} → {node.data_after} ({node.data_before - node.data_after} eliminated)

Provide a clear explanation of:
1. Why these specific filters were chosen
2. What the filters actually do
3. Alternative approaches that could have been used
4. How to adjust if the user wants different results"""

        response = self.client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1000,
            messages=[{
                "role": "user",
                "content": explanation_prompt
            }]
        )

        return response.content[0].text
