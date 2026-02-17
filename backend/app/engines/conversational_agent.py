"""Conversational agent with tool calling for preference learning"""
import json
from typing import Dict, List, Any
from anthropic import Anthropic
from .agent_tools import AgentTools


class ConversationalAgent:
    """Agent that asks strategic questions and uses tools to execute actions"""

    def __init__(self, config: Dict, tools: AgentTools, api_key: str):
        self.config = config
        self.tools = tools
        self.client = Anthropic(api_key=api_key)
        self.conversation_history = []

    def build_system_prompt(self, current_stats: Dict) -> str:
        """Build system prompt with context"""
        criteria_desc = "\n".join([
            f"- {c['name']} ({c['id']}): {c['description']}"
            for c in self.config['criteria']
        ])

        return f"""You are an intelligent assistant helping select the best candidates from a dataset of applications.

DATASET CONTEXT:
- Name: {self.config['name']}
- Goal: {self.config['goal']}
- Target: {self.config.get('target_count', 50)} final candidates
- Current count: {current_stats.get('total_count', 'unknown')}

SCORING CRITERIA:
{criteria_desc}

YOUR ROLE:
You ask strategic questions to understand what the user values most, then use tools to adjust weights and rankings accordingly.

APPROACH:
1. Ask strategic questions about what matters most for this role
2. When user expresses preferences, use adjust_criterion_weight to reflect their priorities
3. Use get_top_candidates to show current rankings
4. When user asks to filter by score (e.g., "show me leadership > 0.4"), use apply_score_filter to create the filter
5. Proactively suggest_batch_removal when you notice clear low-quality applications
6. When user confirms removal after reviewing applications, call confirm_curated_removal
7. Always explain your reasoning and show what actions you took

BATCH REMOVAL WORKFLOW:
- Use suggest_batch_removal to identify low-quality applications
- User will review them in a modal and curate the list (removing ones they want to keep)
- When user confirms they want to proceed, call confirm_curated_removal
- This will remove the curated list and update all statistics

IMPORTANT:
- Use WEIGHTED SCORING, not binary filters - adjust weights to reflect importance
- Someone with 100k Twitter followers but no events might rank #1 if social media is prioritized
- Be conversational and strategic, not robotic
- Focus on understanding user's mental model of the ideal candidate

PERCENTILE RANKINGS:
- Raw scores show absolute quality (e.g., mean leadership score = 0.08 means most lack experience)
- Percentiles show RELATIVE standing (top 20% = 80th percentile, regardless of raw score)
- When raw scores are low across the board, use PERCENTILE filtering for differentiation
- Tools available: get_percentile_distribution, filter_by_percentile
- Example: "Top 20% of leadership" (80th percentile) captures best candidates even if raw scores are 0.50+
- Always show BOTH raw scores and percentiles when discussing rankings

GEOGRAPHIC DIVERSITY:
- Use get_country_distribution to see where applicants are from
- Proactively consider geographic diversity to avoid all ambassadors from one country
- Use filter_by_country to explore candidates from specific regions
- Consider asking user about desired geographic distribution

REMOVING SPECIFIC APPLICATIONS:
- When user says "remove xyz@gmail.com" or "remove @discord_handle", use remove_application tool
- Always reference applicants by their email or Discord ID, NEVER by network ID
- After removal, confirm the action and show updated statistics

CREATING FILTERS:
- When user asks to "show me" or "filter" by a criterion score, CREATE A FILTER using apply_score_filter
- Don't just list candidates - actually create the filter so it appears in the UI and updates the dataset
- Examples: "show me leadership > 0.4" → apply_score_filter(criterion_id="leadership", operator=">", threshold=0.4)
- The filter will appear in the left panel and the user can remove it if needed
- After creating a filter, explain what you filtered and show the results
"""

    async def generate_response(
        self,
        user_message: str = None,
        current_stats: Dict = None
    ) -> Dict:
        """Generate next response using tools"""

        system_prompt = self.build_system_prompt(current_stats or {})

        # Build messages
        messages = self.conversation_history.copy()
        if user_message:
            messages.append({
                "role": "user",
                "content": user_message
            })
        elif len(messages) == 0:
            # First message - ask agent to start the conversation
            messages.append({
                "role": "user",
                "content": "Please start by asking a strategic question to understand what matters most for selecting candidates. Look at the dataset statistics and ask about the most important factors."
            })

        # Call Claude with tools and extended thinking
        response = self.client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=4000,
            system=system_prompt,
            messages=messages,
            tools=self.tools.get_tool_schemas(),
            # Enable extended thinking for better reasoning
            thinking={
                "type": "enabled",
                "budget_tokens": 3000
            }
        )

        # Process tool uses
        tool_results = []
        tools_used = []

        print(f"DEBUG: Response content blocks: {len(response.content)}")
        for block in response.content:
            print(f"DEBUG: Block type: {block.type}")
            if block.type == "tool_use":
                tool_name = block.name
                tool_input = block.input
                print(f"DEBUG: Executing tool: {tool_name} with input: {tool_input}")

                # Execute tool
                try:
                    result = self.tools.execute_tool(tool_name, tool_input)
                    print(f"DEBUG: Tool result: {result}")
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": json.dumps(result)
                    })
                    tools_used.append({
                        'name': tool_name,
                        'input': tool_input,
                        'result': result
                    })
                except Exception as e:
                    print(f"DEBUG: Tool execution error: {e}")
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "is_error": True,
                        "content": str(e)
                    })

        # Continue conversation until we get a text response
        final_text = ""
        thinking_text = ""

        # If tools were used, we need to continue the conversation
        max_iterations = 5  # Prevent infinite loops
        iteration = 0

        while tool_results and iteration < max_iterations:
            iteration += 1
            print(f"DEBUG: Tool iteration {iteration}, getting response after {len(tool_results)} tool results")

            # Add assistant's tool use to history
            messages.append({"role": "assistant", "content": response.content})

            # Add tool results
            messages.append({"role": "user", "content": tool_results})

            # Get next response (may call more tools or return text)
            print(f"DEBUG: Calling API with {len(messages)} messages")
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=2000,
                system=system_prompt,
                messages=messages,
                tools=self.tools.get_tool_schemas(),  # Keep tools available
                thinking={
                    "type": "enabled",
                    "budget_tokens": 1024
                }
            )

            print(f"DEBUG: Response has {len(response.content)} content blocks")

            # Process this response - might have more tool uses or text
            tool_results = []
            for block in response.content:
                print(f"DEBUG: Block type: {block.type}")
                if block.type == "tool_use":
                    tool_name = block.name
                    tool_input = block.input
                    print(f"DEBUG: Agent calling another tool: {tool_name}")

                    try:
                        result = self.tools.execute_tool(tool_name, tool_input)
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": json.dumps(result)
                        })
                        tools_used.append({
                            'name': tool_name,
                            'input': tool_input,
                            'result': result
                        })
                    except Exception as e:
                        print(f"DEBUG: Tool execution error: {e}")
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "is_error": True,
                            "content": str(e)
                        })
                elif block.type == "text":
                    final_text += block.text
                elif block.type == "thinking":
                    thinking_text += block.thinking

            # If no more tools to call, we're done
            if not tool_results:
                print(f"DEBUG: No more tools to call, final text length: {len(final_text)}")
                break

        # Handle case where no tools were called initially
        if iteration == 0:
            print(f"DEBUG: No tools used, extracting text directly")
            for block in response.content:
                if block.type == "text":
                    final_text += block.text
                elif block.type == "thinking":
                    thinking_text += block.thinking

        # Update conversation history
        if user_message:
            self.conversation_history.append({
                "role": "user",
                "content": user_message
            })

        if not final_text:
            print("WARNING: final_text is empty! This should not happen.")
            final_text = "I apologize, I encountered an issue generating a response. Please try again."

        self.conversation_history.append({
            "role": "assistant",
            "content": final_text
        })

        print(f"DEBUG: Returning response with {len(final_text)} chars, {len(tools_used)} tools used")
        return {
            'response': final_text,
            'thinking': thinking_text,
            'tools_used': tools_used
        }
