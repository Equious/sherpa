import pandas as pd
import json
import re
import asyncio
from typing import Dict, List, Any
from pathlib import Path
import hashlib
from anthropic import Anthropic
from anthropic import AsyncAnthropic


class ScoringEngine:
    """LLM-based scoring with batching and caching"""

    def __init__(self, config: Dict, api_key: str):
        self.config = config
        self.client = Anthropic(api_key=api_key)
        self.async_client = AsyncAnthropic(api_key=api_key)
        self.cache_dir = Path("../data/cache")
        self.cache_dir.mkdir(parents=True, exist_ok=True)

        # Pre-build rubrics for prompt caching
        self.rubrics = self._build_rubrics()

    async def close(self):
        """Cleanup async client connections"""
        await self.async_client.close()

    def get_cache_key(self, df: pd.DataFrame) -> str:
        """Generate cache key based on data + config"""
        # Hash of config + data shape
        config_hash = hashlib.md5(
            json.dumps(self.config, sort_keys=True).encode()
        ).hexdigest()
        data_hash = hashlib.md5(
            f"{len(df)}_{df.columns.tolist()}".encode()
        ).hexdigest()
        return f"{config_hash}_{data_hash}"

    def load_from_cache(self, cache_key: str) -> pd.DataFrame:
        """Load scored data from cache"""
        cache_file = self.cache_dir / f"{cache_key}.parquet"
        if cache_file.exists():
            return pd.read_parquet(cache_file)
        return None

    def save_to_cache(self, df: pd.DataFrame, cache_key: str):
        """Save scored data to cache"""
        cache_file = self.cache_dir / f"{cache_key}.parquet"
        df.to_parquet(cache_file, index=False)

    def _build_rubrics(self) -> Dict[str, str]:
        """Build detailed scoring rubrics for each criterion"""
        rubrics = {}

        for criterion in self.config['criteria']:
            criterion_id = criterion['id']
            components = []

            for component_id, component in criterion['scoring'].items():
                weight = component.get('weight', 0.1)
                weight_pct = int(weight * 100)

                # Build component description
                desc = f"**{component_id}** ({weight_pct} points):"

                if 'condition' in component:
                    desc += f"\n  Condition: {component['condition']}"
                if 'keywords' in component:
                    kws = component['keywords']
                    if isinstance(kws, dict):
                        desc += f"\n  Should mention multiple types: {list(kws.keys())}"
                    else:
                        desc += f"\n  Should include indicators like: {', '.join(kws[:5])}"
                if 'anti_keywords' in component:
                    desc += f"\n  AVOID generic phrases: {', '.join(component['anti_keywords'][:3])}"

                components.append(desc)

            rubric = f"""# {criterion['name']} - Scoring Rubric

Description: {criterion['description']}
Importance: {criterion['importance']}

## Components

{chr(10).join(components)}

## Scoring Rules

1. **Be strict**: Only award points for concrete, specific evidence
2. **No inference**: Don't assume what's not explicitly written
3. **Partial credit**: Award proportional scores (e.g., 0.15 out of 0.30)
4. **Penalize vagueness**: Generic claims without specifics get 0 points
5. **Require proof**: Claims should be backed by details or examples

## CRITICAL: Score Scale

**RETURN SCORES AS DECIMALS BETWEEN 0 AND 1, NOT 0-100!**

- 0.0 = No evidence at all
- 0.3 = Minimal evidence
- 0.5 = Moderate evidence
- 0.7 = Strong evidence
- 1.0 = Perfect, comprehensive evidence

Examples:
- If a component is worth 30 points and they deserve 20 points → return 0.20
- If total score is 65 out of 100 → return 0.65
- If total score is 85 out of 100 → return 0.85

## Output Format

Return valid JSON:
{{
  "total_score": 0.65,
  "components": {{
    "component_id": 0.25,
    ...
  }},
  "explanation": "Brief explanation of scoring rationale"
}}
"""
            rubrics[criterion_id] = rubric

        return rubrics

    def _extract_relevant_fields(self, row: Dict, criterion: Dict) -> str:
        """Extract relevant fields for a criterion from a row"""
        relevant_fields = []

        # Check if this criterion has field-based scoring
        has_fields = False
        for component in criterion['scoring'].values():
            if 'field' in component:
                has_fields = True
                field_name = component['field']
                field_value = str(row.get(field_name, '')).strip()
                if field_value:
                    relevant_fields.append(f"**{field_name}**\n{field_value}")
            elif 'fields' in component:
                has_fields = True
                for field_name in component['fields']:
                    field_value = str(row.get(field_name, '')).strip()
                    if field_value:
                        relevant_fields.append(f"**{field_name}**\n{field_value}")

        # For criteria without specific fields (like response_quality), include ALL non-system fields
        if not has_fields:
            exclude_cols = ['Network ID', 'Response Type', 'Start Date (UTC)', 'Stage Date (UTC)',
                          'Submit Date (UTC)', 'Tags', 'Ending']
            for field_name, field_value in row.items():
                if (field_name not in exclude_cols and
                    not field_name.startswith('score_') and
                    not field_name.startswith('explain_') and
                    not field_name == 'total_score' and
                    not field_name == 'weighted_score'):
                    field_value = str(field_value).strip()
                    if field_value and field_value != 'nan':
                        relevant_fields.append(f"**{field_name}**\n{field_value[:200]}")  # Truncate long responses

        return "\n\n".join(relevant_fields) if relevant_fields else "[No responses provided]"

    async def batch_score_criterion(self, rows: List[Dict], criterion: Dict, max_retries: int = 3) -> List[Dict[str, Any]]:
        """Score multiple applications in one API call"""
        criterion_id = criterion['id']
        rubric = self.rubrics[criterion_id]

        # Build batch prompt with metadata context
        applications_text = []
        for i, row in enumerate(rows, 1):
            # Calculate application metadata for context
            metadata = self._calculate_application_metadata(row)

            # Format metadata
            metadata_text = f"""[Application Metadata]
- Completeness: {metadata['filled_fields']}/{metadata['total_fields']} fields ({metadata['completeness_pct']:.0f}%)
- Avg response length: {metadata['avg_response_length']} characters
- Total words: {metadata['total_words']}
- Generic phrases: {metadata['generic_phrase_count']} detected
"""

            app_content = self._extract_relevant_fields(row, criterion)
            applications_text.append(f"=== Application {i} ===\n{metadata_text}\n{app_content}")

        batch_prompt = "\n\n".join(applications_text)

        prompt = f"""You are evaluating {len(rows)} ambassador applications against a specific rubric.

# Applications to Score

{batch_prompt}

{rubric}

**IMPORTANT:** Return a valid JSON array with exactly {len(rows)} objects, one for each application in order.

Example format:
[
  {{"app_id": 1, "total_score": 0.65, "components": {{}}, "explanation": "..."}},
  {{"app_id": 2, "total_score": 0.42, "components": {{}}, "explanation": "..."}}
]

Score all {len(rows)} applications now."""

        try:
            # Retry with exponential backoff for rate limits
            response = None
            for attempt in range(max_retries):
                try:
                    response = await self.async_client.messages.create(
                        model="claude-sonnet-4-20250514",
                        max_tokens=4000,  # Larger for batch responses
                        system=[
                            {
                                "type": "text",
                                "text": """You are a strict, objective application evaluator. Score based ONLY on what's explicitly written. Do not infer, assume, or award points for vague claims. Be consistent and fair across all applications.

CONTEXT: Each application includes metadata showing overall completion and effort:
- Completeness: What % of fields were filled
- Response length: Average characters per response
- Generic phrases: Count of low-effort phrases detected

USE THIS CONTEXT when scoring:
- If someone hits keywords but only filled 30% of fields → likely low effort, be stricter
- If someone has detailed responses (200+ chars avg) → shows genuine engagement, be fair
- If responses are full of generic phrases → indicates low quality, penalize accordingly

Be holistic: keyword matching + application effort = final score.""",
                                "cache_control": {"type": "ephemeral"}
                            }
                        ],
                        messages=[{
                            "role": "user",
                            "content": prompt
                        }],
                        temperature=0.3
                    )
                    break  # Success, exit retry loop

                except Exception as e:
                    if "rate_limit" in str(e).lower() and attempt < max_retries - 1:
                        wait_time = (2 ** attempt) * 2  # 2s, 4s, 8s
                        print(f"    Rate limit hit, waiting {wait_time}s before retry...")
                        await asyncio.sleep(wait_time)
                        continue
                    else:
                        # Not a rate limit or final attempt - raise
                        raise

            # Parse batch response
            response_text = response.content[0].text

            # Extract JSON array from response
            json_match = re.search(r'\[\s*\{.*?\}\s*\]', response_text, re.DOTALL)
            if json_match:
                results = json.loads(json_match.group())

                # Validate we got the right number of results
                if len(results) != len(rows):
                    print(f"WARNING: Expected {len(rows)} scores but got {len(results)} for {criterion_id}")
                    # Pad with empty scores if needed
                    while len(results) < len(rows):
                        results.append({
                            'total_score': 0.0,
                            'components': {},
                            'explanation': 'Parsing error - missing score'
                        })

                # Convert to standard format
                return [
                    {
                        'score': float(r.get('total_score', 0.0)),
                        'components': r.get('components', {}),
                        'explanation': r.get('explanation', 'No explanation')
                    }
                    for r in results[:len(rows)]  # Only take what we need
                ]
            else:
                print(f"WARNING: Could not parse JSON array from batch response for {criterion_id}")
                print(f"Response: {response_text[:500]}")
                return [
                    {
                        'score': 0.0,
                        'components': {},
                        'explanation': f'Batch parsing error'
                    }
                    for _ in rows
                ]

        except Exception as e:
            print(f"ERROR in batch scoring {criterion_id}: {e}")
            return [
                {
                    'score': 0.0,
                    'components': {},
                    'explanation': f'Error: {str(e)}'
                }
                for _ in rows
            ]

    def llm_score_criterion(self, row: Dict, criterion: Dict) -> Dict[str, Any]:
        """Use LLM to score a criterion based on rubric"""
        criterion_id = criterion['id']
        rubric = self.rubrics[criterion_id]

        # Extract relevant fields for this criterion
        relevant_fields = []
        for component in criterion['scoring'].values():
            if 'field' in component:
                field_name = component['field']
                field_value = str(row.get(field_name, '')).strip()
                if field_value:
                    relevant_fields.append(f"**{field_name}**\n{field_value}")
            elif 'fields' in component:
                for field_name in component['fields']:
                    field_value = str(row.get(field_name, '')).strip()
                    if field_value:
                        relevant_fields.append(f"**{field_name}**\n{field_value}")

        if not relevant_fields:
            # No content to score
            return {
                'score': 0.0,
                'components': {},
                'explanation': 'No responses provided for this criterion'
            }

        # Build scoring prompt
        application_content = "\n\n".join(relevant_fields)

        prompt = f"""You are evaluating an ambassador application against a specific rubric.

# Application Responses

{application_content}

{rubric}

Carefully read the responses and score each component. Be strict and objective."""

        try:
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1500,
                system=[
                    {
                        "type": "text",
                        "text": "You are a strict, objective application evaluator. Score based ONLY on what's explicitly written. Do not infer, assume, or award points for vague claims. Be consistent and fair.",
                        "cache_control": {"type": "ephemeral"}
                    }
                ],
                messages=[{
                    "role": "user",
                    "content": prompt
                }],
                temperature=0.3  # Lower temperature for consistent scoring
            )

            # Parse response
            response_text = response.content[0].text

            # Extract JSON from response
            json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', response_text, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
                return {
                    'score': float(result.get('total_score', 0.0)),
                    'components': result.get('components', {}),
                    'explanation': result.get('explanation', 'No explanation provided')
                }
            else:
                print(f"WARNING: Could not parse JSON from LLM response for {criterion_id}")
                print(f"Response: {response_text[:200]}")
                return {
                    'score': 0.0,
                    'components': {},
                    'explanation': f'Parsing error: {response_text[:100]}'
                }

        except Exception as e:
            print(f"ERROR scoring {criterion_id}: {e}")
            return {
                'score': 0.0,
                'components': {},
                'explanation': f'Error: {str(e)}'
            }

    def _calculate_application_metadata(self, row: Dict) -> Dict[str, Any]:
        """Calculate objective metadata about application completeness/quality"""
        exclude_cols = ['Network ID', 'Response Type', 'Start Date (UTC)', 'Stage Date (UTC)',
                       'Submit Date (UTC)', 'Tags', 'Ending', 'total_score', 'weighted_score']

        # Get all response fields
        response_fields = []
        for field_name, field_value in row.items():
            if (field_name not in exclude_cols and
                not field_name.startswith('score_') and
                not field_name.startswith('explain_')):
                response_fields.append((field_name, str(field_value)))

        total_fields = len(response_fields)
        filled_fields = sum(1 for _, val in response_fields if val.strip() and val != 'nan')
        response_lengths = [len(val) for _, val in response_fields if val.strip() and val != 'nan']
        avg_length = sum(response_lengths) / len(response_lengths) if response_lengths else 0
        total_words = sum(len(val.split()) for _, val in response_fields if val.strip() and val != 'nan')

        # Check for generic phrases
        anti_keywords = ["i want to learn", "great opportunity", "passionate about web3",
                        "excited to", "looking forward"]
        all_text = ' '.join(val.lower() for _, val in response_fields if val.strip() and val != 'nan')
        generic_count = sum(1 for kw in anti_keywords if kw in all_text)

        return {
            'completeness_pct': (filled_fields / total_fields * 100) if total_fields > 0 else 0,
            'filled_fields': filled_fields,
            'total_fields': total_fields,
            'avg_response_length': int(avg_length),
            'total_words': total_words,
            'generic_phrase_count': generic_count
        }

    def _score_response_quality(self, row: Dict, criterion: Dict) -> Dict[str, Any]:
        """Calculate response quality: Python metrics only (LLM scores it during batching)"""
        # Get application metadata
        metadata = self._calculate_application_metadata(row)

        scores = {}
        explanations = []

        # Completeness: % of fields filled
        completeness_score = metadata['completeness_pct'] / 100.0
        completeness_weight = criterion['scoring'].get('completeness', {}).get('weight', 0.3)
        scores['completeness'] = completeness_score * completeness_weight
        explanations.append(f"completeness: {metadata['filled_fields']}/{metadata['total_fields']} fields ({metadata['completeness_pct']:.0f}%)")

        # Depth: Average response length
        depth_threshold = 150  # characters
        depth_score = min(metadata['avg_response_length'] / depth_threshold, 1.0)
        depth_weight = criterion['scoring'].get('depth', {}).get('weight', 0.4)
        scores['depth'] = depth_score * depth_weight
        explanations.append(f"depth: avg {metadata['avg_response_length']} chars")

        # Specificity: Check for generic phrases
        generic_count = metadata['generic_phrase_count']
        specificity_score = max(0, 1.0 - (generic_count * 0.2))  # -0.2 per generic phrase
        specificity_weight = criterion['scoring'].get('specificity', {}).get('weight', 0.3)
        scores['specificity'] = specificity_score * specificity_weight
        if generic_count > 0:
            explanations.append(f"specificity: {generic_count} generic phrases")
        else:
            explanations.append(f"specificity: clean responses")

        total = sum(scores.values())
        return {
            'score': total,
            'components': scores,
            'explanation': '; '.join(explanations)
        }

    def quick_heuristic_score(self, row: Dict, criterion: Dict) -> Dict[str, Any]:
        """Fast heuristic scoring without LLM"""
        scores = {}
        explanations = []

        # Special handling for response_quality (meta-criterion)
        if criterion['id'] == 'response_quality':
            return self._score_response_quality(row, criterion)

        for component_id, component in criterion['scoring'].items():
            score = 0.0
            weight = component.get('weight', 0.1)

            # Get field value(s)
            if 'field' in component:
                value = str(row.get(component['field'], ''))
            elif 'fields' in component:
                values = [str(row.get(f, '')) for f in component['fields']]
                value = ' '.join(values)
            else:
                value = ''

            # Apply condition
            if 'condition' in component:
                condition = component['condition']

                if condition.startswith('len('):
                    # Length check: "len(value) > 50"
                    threshold = int(re.search(r'\d+', condition).group())
                    if len(value) > threshold:
                        score = weight
                        explanations.append(f"{component_id}: Pass (length {len(value)})")
                    else:
                        explanations.append(f"{component_id}: Fail (length {len(value)} ≤ {threshold})")

                elif condition == 'count_non_empty':
                    # Count non-empty values
                    count = sum(1 for v in values if v.strip())
                    score = weight * (count / len(values))
                    explanations.append(f"{component_id}: {count}/{len(values)} links")

                elif condition == 'value == \'Yes\'':
                    if value.strip().lower() == 'yes':
                        score = weight
                        explanations.append(f"{component_id}: Yes")
                    else:
                        explanations.append(f"{component_id}: No")

                elif 'has_capital_letters' in condition:
                    if len(value) > 20 and any(c.isupper() for c in value):
                        score = weight
                        explanations.append(f"{component_id}: Has location details")
                    else:
                        explanations.append(f"{component_id}: Vague or missing")

            # Keyword matching
            if 'keywords' in component:
                keywords = component['keywords']

                if isinstance(keywords, dict):
                    # Multiple categories
                    matches = []
                    for category, kws in keywords.items():
                        if any(kw in value.lower() for kw in kws):
                            matches.append(category)
                    score = weight * min(len(matches) / 3, 1.0)
                    if matches:
                        explanations.append(f"{component_id}: {', '.join(matches)}")
                    else:
                        explanations.append(f"{component_id}: No specific types mentioned")

                elif isinstance(keywords, list):
                    # Single list
                    count = sum(1 for kw in keywords if kw in value.lower())
                    score = weight * min(count / 2, 1.0)
                    if count > 0:
                        explanations.append(f"{component_id}: {count} indicators found")
                    else:
                        explanations.append(f"{component_id}: Missing key indicators")

            # Anti-keywords (lower score if present)
            if 'anti_keywords' in component:
                count = sum(1 for kw in component['anti_keywords'] if kw in value.lower())
                penalty = min(count * 0.1, weight)
                score = max(0, weight - penalty)
                if count > 0:
                    explanations.append(f"{component_id}: Generic phrases detected (-{penalty:.2f})")

            scores[component_id] = score

        total = sum(scores.values())
        return {
            'score': total,
            'components': scores,
            'explanation': '; '.join(explanations)
        }

    async def _score_criterion_batched(self, df: pd.DataFrame, criterion: Dict, batch_size: int = 10) -> tuple:
        """Score a single criterion for all applications using batching"""
        criterion_id = criterion['id']
        rows = [row.to_dict() for _, row in df.iterrows()]

        # Split into batches
        batches = [rows[i:i + batch_size] for i in range(0, len(rows), batch_size)]
        num_batches = len(batches)

        print(f"  Scoring {criterion_id}... (0/{num_batches} batches)", end='', flush=True)

        # Process batches SEQUENTIALLY (no gather, no concurrency)
        all_results = []
        batch_results = []

        for batch_idx, batch in enumerate(batches):
            results = await self.batch_score_criterion(batch, criterion)
            batch_results.append(results)
            print(f"\r  Scoring {criterion_id}... ({batch_idx + 1}/{num_batches} batches)", end='', flush=True)
            await asyncio.sleep(3.0)  # 3 second delay between batches

        # Flatten results
        for batch_result in batch_results:
            all_results.extend(batch_result)

        print()  # New line after progress

        # Extract scores and explanations
        scores = [r['score'] for r in all_results]
        explanations = [r['explanation'] for r in all_results]

        return scores, explanations

    async def score_dataset_async(self, df: pd.DataFrame, use_cache: bool = True, use_llm: bool = True, batch_size: int = 20) -> pd.DataFrame:
        """Score entire dataset with batched LLM + caching (async version)"""
        cache_key = self.get_cache_key(df)

        # Try cache first
        if use_cache:
            cached = self.load_from_cache(cache_key)
            if cached is not None:
                print(f"✓ Loaded scores from cache")
                return cached

        if use_llm:
            # Separate criteria into LLM-based and heuristic-based
            llm_criteria = []
            heuristic_criteria = []

            for criterion in self.config['criteria']:
                # Check if criterion needs LLM (has specific fields) or can be calculated
                needs_llm = any('field' in comp or 'fields' in comp
                              for comp in criterion['scoring'].values())

                if needs_llm:
                    llm_criteria.append(criterion)
                else:
                    heuristic_criteria.append(criterion)

            # Score heuristic criteria first (instant)
            if heuristic_criteria:
                print(f"📊 Scoring {len(heuristic_criteria)} criteria with heuristics (instant)...")
                for criterion in heuristic_criteria:
                    criterion_id = criterion['id']
                    print(f"  Scoring {criterion_id}... ", end='', flush=True)

                    scores = []
                    explanations = []
                    for _, row in df.iterrows():
                        result = self.quick_heuristic_score(row.to_dict(), criterion)
                        scores.append(result['score'])
                        explanations.append(result['explanation'])

                    df[f'score_{criterion_id}'] = scores
                    df[f'explain_{criterion_id}'] = explanations
                    print(f"✓")

            # Score LLM criteria with batching
            if llm_criteria:
                print(f"🔍 Scoring {len(llm_criteria)} criteria with batched LLM (batch_size={batch_size})...")
                print(f"   Estimated API calls: {len(df) // batch_size * len(llm_criteria)} (vs {len(df) * len(llm_criteria)} without batching)")

                # Run async scoring directly (no event loop nesting)
                for criterion in llm_criteria:
                    scores, explanations = await self._score_criterion_batched(df, criterion, batch_size)
                    df[f'score_{criterion["id"]}'] = scores
                    df[f'explain_{criterion["id"]}'] = explanations

        else:
            print(f"🔍 Scoring {len(df)} applications with heuristics...")
            for criterion in self.config['criteria']:
                criterion_id = criterion['id']
                print(f"  Scoring {criterion_id}...")

                scores = []
                explanations = []

                for _, row in df.iterrows():
                    result = self.quick_heuristic_score(row.to_dict(), criterion)
                    scores.append(result['score'])
                    explanations.append(result['explanation'])

                df[f'score_{criterion_id}'] = scores
                df[f'explain_{criterion_id}'] = explanations

        # Calculate total score (weighted average)
        score_columns = [f'score_{c["id"]}' for c in self.config['criteria']]
        df['total_score'] = df[score_columns].mean(axis=1)

        # Save to cache
        if use_cache:
            self.save_to_cache(df, cache_key)
            print(f"✓ Scores cached")

        return df

    def score_dataset(self, df: pd.DataFrame, use_cache: bool = True, use_llm: bool = True, batch_size: int = 20) -> pd.DataFrame:
        """Score entire dataset (sync wrapper for async scoring)"""
        # Try to use existing event loop if available
        try:
            loop = asyncio.get_running_loop()
            # Already in async context - raise error
            raise RuntimeError("score_dataset() called from async context - use score_dataset_async() instead")
        except RuntimeError:
            # No running loop - create one
            return asyncio.run(self.score_dataset_async(df, use_cache, use_llm, batch_size))
