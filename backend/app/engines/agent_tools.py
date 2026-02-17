"""Tool definitions for the conversational agent"""
from typing import Dict, List, Any, Literal
from .weighted_scoring import WeightedScoringEngine
from .quality_floor import QualityFloorDetector
from .data import DataEngine


class AgentTools:
    """All tools available to the conversational agent"""

    def __init__(
        self,
        weighted_engine: WeightedScoringEngine,
        quality_detector: QualityFloorDetector,
        data_engine: DataEngine
    ):
        self.weighted_engine = weighted_engine
        self.quality_detector = quality_detector
        self.data_engine = data_engine
        self._pending_removal = []
        self._removed_ids = []
        self._config = None

    def update_conversation_state(self, pending_removal: List[str], removed_ids: List[str], config: Dict):
        """Update conversation state references for tools that need it"""
        self._pending_removal = pending_removal
        self._removed_ids = removed_ids
        self._config = config

    def get_tool_schemas(self) -> List[Dict]:
        """Return Anthropic tool schemas"""
        return [
            {
                "name": "adjust_criterion_weight",
                "description": "Adjust the importance weight of a scoring criterion based on user preferences. Use this when user expresses what they care about.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "criterion_id": {
                            "type": "string",
                            "description": "ID of the criterion to adjust (e.g., 'event_hosting', 'social_media_following')"
                        },
                        "new_weight": {
                            "type": "number",
                            "description": "New weight multiplier (0.1 = very unimportant, 1.0 = default, 3.0+ = very important)"
                        },
                        "reasoning": {
                            "type": "string",
                            "description": "Why this weight is being adjusted based on user's stated preferences"
                        }
                    },
                    "required": ["criterion_id", "new_weight", "reasoning"]
                }
            },
            {
                "name": "get_top_candidates",
                "description": "Get the current top N candidates based on weighted scores. Use this to show user the current rankings.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "n": {
                            "type": "integer",
                            "description": "Number of top candidates to return (default 10)"
                        }
                    },
                    "required": []
                }
            },
            {
                "name": "suggest_batch_removal",
                "description": "Identify low-quality applications for potential batch removal. Use this when you notice clear quality issues.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "threshold_type": {
                            "type": "string",
                            "enum": ["total_score", "weighted_score", "completeness", "missing_critical"],
                            "description": "Type of quality threshold to check"
                        },
                        "threshold_value": {
                            "type": "number",
                            "description": "Threshold value (e.g., 0.15 for scores, 0.3 for completeness)"
                        },
                        "reasoning": {
                            "type": "string",
                            "description": "Why these applications should be considered for removal"
                        }
                    },
                    "required": ["threshold_type", "reasoning"]
                }
            },
            {
                "name": "get_dataset_statistics",
                "description": "Get current dataset statistics including counts, score distributions, and quality metrics.",
                "input_schema": {
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            },
            {
                "name": "get_current_weights",
                "description": "Get the current weight configuration for all criteria.",
                "input_schema": {
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            },
            {
                "name": "preview_weight_change",
                "description": "Preview how rankings would change if a weight was adjusted, without actually applying it.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "criterion_id": {
                            "type": "string",
                            "description": "Criterion to preview"
                        },
                        "new_weight": {
                            "type": "number",
                            "description": "Weight to preview"
                        }
                    },
                    "required": ["criterion_id", "new_weight"]
                }
            },
            {
                "name": "get_percentile_distribution",
                "description": "Get distribution and percentile information for criteria. Useful for understanding relative rankings when raw scores are low.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "criterion_id": {
                            "type": "string",
                            "description": "Criterion to analyze (e.g., 'leadership', 'event_hosting')"
                        }
                    },
                    "required": ["criterion_id"]
                }
            },
            {
                "name": "filter_by_percentile",
                "description": "Find candidates above a percentile threshold for a criterion. Use this when raw scores are low but you need to differentiate top performers.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "criterion_id": {
                            "type": "string",
                            "description": "Criterion to filter by"
                        },
                        "min_percentile": {
                            "type": "number",
                            "description": "Minimum percentile (0-100, e.g., 80 for top 20%)"
                        }
                    },
                    "required": ["criterion_id", "min_percentile"]
                }
            },
            {
                "name": "confirm_curated_removal",
                "description": "Remove applications that user has curated in the review modal. Call this when user confirms they want to proceed with removal after reviewing the list.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "confirmation": {
                            "type": "string",
                            "description": "Confirmation message acknowledging the action"
                        }
                    },
                    "required": ["confirmation"]
                }
            },
            {
                "name": "get_country_distribution",
                "description": "Get distribution of applicants by country. Use this to understand geographic diversity and ensure ambassadors aren't all from the same region.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "top_n": {
                            "type": "integer",
                            "description": "Number of top countries to return (default 10)"
                        }
                    },
                    "required": []
                }
            },
            {
                "name": "filter_by_country",
                "description": "Filter candidates by country. Use this when user wants to see applicants from specific countries or ensure geographic diversity.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "countries": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "List of country codes (e.g., ['NG', 'CA', 'US']) or country names (e.g., ['Nigeria', 'Canada'])"
                        },
                        "exclude": {
                            "type": "boolean",
                            "description": "If true, exclude these countries instead of including them"
                        }
                    },
                    "required": ["countries"]
                }
            },
            {
                "name": "remove_application",
                "description": "Remove a specific application by email or discord handle. Use when user says 'remove xyz@gmail.com' or 'remove @username'.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "identifier": {
                            "type": "string",
                            "description": "Email address or discord handle of the applicant to remove"
                        },
                        "reason": {
                            "type": "string",
                            "description": "Brief reason for removal"
                        }
                    },
                    "required": ["identifier"]
                }
            },
            {
                "name": "apply_score_filter",
                "description": "Create a filter based on a criterion score threshold. Use when user asks to see applicants with specific score criteria (e.g., 'leadership > 0.4', 'event_hosting >= 0.8').",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "criterion_id": {
                            "type": "string",
                            "description": "The criterion to filter by (e.g., 'leadership', 'event_hosting', 'activities')"
                        },
                        "operator": {
                            "type": "string",
                            "enum": [">=", ">", "<=", "<"],
                            "description": "Comparison operator"
                        },
                        "threshold": {
                            "type": "number",
                            "description": "Score threshold value (0.0 to 1.0)"
                        }
                    },
                    "required": ["criterion_id", "operator", "threshold"]
                }
            }
        ]

    def execute_tool(self, tool_name: str, tool_input: Dict) -> Any:
        """Execute a tool and return results"""

        if tool_name == "adjust_criterion_weight":
            return self.weighted_engine.adjust_weight(
                criterion_id=tool_input['criterion_id'],
                new_weight=tool_input['new_weight'],
                reasoning=tool_input['reasoning']
            )

        elif tool_name == "get_top_candidates":
            n = tool_input.get('n', 10)
            return {
                'candidates': self.weighted_engine.get_top_candidates(n),
                'total_count': len(self.weighted_engine.df)
            }

        elif tool_name == "suggest_batch_removal":
            threshold_value = tool_input.get('threshold_value')
            return self.quality_detector.detect_low_quality(
                threshold_type=tool_input['threshold_type'],
                threshold_value=threshold_value
            )

        elif tool_name == "get_dataset_statistics":
            return self.quality_detector.get_statistics()

        elif tool_name == "get_current_weights":
            return {
                'weights': self.weighted_engine.get_current_weights(),
                'history': self.weighted_engine.weight_history
            }

        elif tool_name == "preview_weight_change":
            return self.weighted_engine.preview_weight_change(
                criterion_id=tool_input['criterion_id'],
                new_weight=tool_input['new_weight']
            )

        elif tool_name == "get_percentile_distribution":
            criterion_id = tool_input['criterion_id']
            score_col = f'score_{criterion_id}'
            percentile_col = f'percentile_{criterion_id}'

            if score_col not in self.weighted_engine.df.columns:
                return {'error': f'Criterion {criterion_id} not found'}

            scores = self.weighted_engine.df[score_col]
            percentiles = self.weighted_engine.df[percentile_col]

            return {
                'criterion_id': criterion_id,
                'raw_score_stats': {
                    'mean': float(scores.mean()),
                    'median': float(scores.median()),
                    'min': float(scores.min()),
                    'max': float(scores.max()),
                    'std': float(scores.std())
                },
                'percentile_thresholds': {
                    'top_5_percent': float(scores.quantile(0.95)),
                    'top_10_percent': float(scores.quantile(0.90)),
                    'top_20_percent': float(scores.quantile(0.80)),
                    'top_50_percent': float(scores.quantile(0.50))
                },
                'count_by_range': {
                    'zero_score': int((scores == 0).sum()),
                    'low_0_to_25': int(((scores > 0) & (scores <= 0.25)).sum()),
                    'mid_25_to_50': int(((scores > 0.25) & (scores <= 0.50)).sum()),
                    'high_50_to_75': int(((scores > 0.50) & (scores <= 0.75)).sum()),
                    'top_75_to_100': int((scores > 0.75).sum())
                }
            }

        elif tool_name == "filter_by_percentile":
            criterion_id = tool_input['criterion_id']
            min_percentile = tool_input['min_percentile']
            percentile_col = f'percentile_{criterion_id}'

            if percentile_col not in self.weighted_engine.df.columns:
                return {'error': f'Criterion {criterion_id} not found'}

            id_field = self.weighted_engine.config['dataset']['unique_id_field']
            filtered_df = self.weighted_engine.df[
                self.weighted_engine.df[percentile_col] >= min_percentile
            ]

            return {
                'criterion_id': criterion_id,
                'min_percentile': min_percentile,
                'count': len(filtered_df),
                'application_ids': filtered_df[id_field].tolist(),
                'score_range': {
                    'min': float(filtered_df[f'score_{criterion_id}'].min()),
                    'max': float(filtered_df[f'score_{criterion_id}'].max())
                }
            }

        elif tool_name == "get_country_distribution":
            top_n = tool_input.get('top_n', 10)

            if 'country' not in self.weighted_engine.df.columns:
                return {'error': 'Country data not available'}

            # Count by country
            country_counts = self.weighted_engine.df['country'].value_counts()

            # Get top N
            top_countries = country_counts.head(top_n)

            return {
                'total_with_location': int(self.weighted_engine.df['country'].notna().sum()),
                'total_without_location': int(self.weighted_engine.df['country'].isna().sum()),
                'unique_countries': int(country_counts.count()),
                'top_countries': [
                    {
                        'country': country,
                        'count': int(count),
                        'percentage': round(count / len(self.weighted_engine.df) * 100, 1)
                    }
                    for country, count in top_countries.items()
                ]
            }

        elif tool_name == "filter_by_country":
            try:
                countries = tool_input['countries']
                exclude = tool_input.get('exclude', False)

                if 'country' not in self.weighted_engine.df.columns:
                    return {
                        'error': 'Country data not available',
                        'available_columns': list(self.weighted_engine.df.columns)
                    }

                # Normalize country names to match what's in the dataframe
                from .location_extractor import LocationExtractor
                extractor = LocationExtractor()

                # Convert country codes to names if needed
                normalized_countries = []
                for c in countries:
                    if len(c) == 2:  # Looks like a country code
                        name = extractor.get_country_name(c)
                        normalized_countries.append(name)
                    else:
                        # Check if it's a known alias first
                        c_lower = c.lower()
                        if c_lower in extractor.country_aliases:
                            code = extractor.country_aliases[c_lower]
                            name = extractor.get_country_name(code)
                            normalized_countries.append(name)
                        else:
                            normalized_countries.append(c)

                # Create filter description
                if exclude:
                    description = f"Exclude {', '.join(normalized_countries)}"
                else:
                    description = f"Only {', '.join(normalized_countries)}"

                # Add filter to the engine
                result = self.weighted_engine.add_filter(
                    filter_type='country',
                    filter_value={'countries': normalized_countries, 'exclude': exclude},
                    description=description
                )

                # Update quality_detector to use filtered dataframe
                from .quality_floor import QualityFloorDetector
                self.quality_detector = QualityFloorDetector(
                    self.weighted_engine.df,
                    self.weighted_engine.config
                )

                # Get top candidates from filtered set
                id_field = self.weighted_engine.config['dataset']['unique_id_field']
                top_candidates = self.weighted_engine.get_top_candidates(10)

                return {
                    'filter_added': result['filter_added'],
                    'countries': normalized_countries,
                    'exclude_mode': exclude,
                    'total_count': result['new_count'],
                    'top_candidates': top_candidates,
                    'updated_stats': self.quality_detector.get_statistics()
                }
            except Exception as e:
                import traceback
                return {
                    'error': str(e),
                    'traceback': traceback.format_exc()
                }

        elif tool_name == "remove_application":
            identifier = tool_input['identifier'].strip()
            reason = tool_input.get('reason', 'User requested removal')

            # Find the application by email or discord
            email_matches = []
            discord_matches = []

            for col in self.weighted_engine.df.columns:
                col_lower = col.lower()
                if 'email' in col_lower:
                    matches = self.weighted_engine.df[
                        self.weighted_engine.df[col].str.lower() == identifier.lower()
                    ]
                    if len(matches) > 0:
                        email_matches.extend(matches.index.tolist())

                elif 'discord' in col_lower:
                    matches = self.weighted_engine.df[
                        self.weighted_engine.df[col].str.contains(identifier, case=False, na=False)
                    ]
                    if len(matches) > 0:
                        discord_matches.extend(matches.index.tolist())

            # Combine matches
            all_matches = list(set(email_matches + discord_matches))

            if not all_matches:
                return {
                    'success': False,
                    'error': f'No application found matching "{identifier}"',
                    'removed_count': 0
                }

            if len(all_matches) > 1:
                return {
                    'success': False,
                    'error': f'Multiple applications match "{identifier}". Please be more specific.',
                    'removed_count': 0,
                    'matches': len(all_matches)
                }

            # Remove the application
            id_field = self._config['dataset']['unique_id_field']
            app_id = self.weighted_engine.df.loc[all_matches[0], id_field]

            # Remove from both full and filtered dataframes
            self.weighted_engine.df_full = self.weighted_engine.df_full[
                self.weighted_engine.df_full[id_field] != app_id
            ]
            self.weighted_engine.df = self.weighted_engine.df[
                self.weighted_engine.df[id_field] != app_id
            ]

            # Track removal
            self._removed_ids.append(app_id)

            # Recalculate
            self.weighted_engine._recalculate_scores()
            from .quality_floor import QualityFloorDetector
            self.quality_detector = QualityFloorDetector(self.weighted_engine.df, self._config)

            return {
                'success': True,
                'removed_count': 1,
                'identifier': identifier,
                'reason': reason,
                'current_count': len(self.weighted_engine.df),
                'current_stats': self.quality_detector.get_statistics()
            }

        elif tool_name == "apply_score_filter":
            criterion_id = tool_input['criterion_id']
            operator = tool_input['operator']
            threshold = tool_input['threshold']

            # Create filter description
            criterion_name = self.weighted_engine.criteria.get(criterion_id, {}).get('name', criterion_id)
            description = f"{criterion_name} {operator} {threshold}"

            # Add filter to the engine
            result = self.weighted_engine.add_filter(
                filter_type='score',
                filter_value={
                    'criterion_id': criterion_id,
                    'operator': operator,
                    'threshold': threshold
                },
                description=description
            )

            # Update quality_detector to use filtered dataframe
            from .quality_floor import QualityFloorDetector
            self.quality_detector = QualityFloorDetector(
                self.weighted_engine.df,
                self.weighted_engine.config
            )

            # Get top candidates from filtered set
            top_candidates = self.weighted_engine.get_top_candidates(10)

            return {
                'filter_added': result['filter_added'],
                'criterion': criterion_name,
                'operator': operator,
                'threshold': threshold,
                'total_count': result['new_count'],
                'top_candidates': top_candidates,
                'updated_stats': self.quality_detector.get_statistics()
            }

        elif tool_name == "confirm_curated_removal":
            # Remove applications from pending_removal list
            if not self._pending_removal:
                return {
                    'success': False,
                    'error': 'No applications in pending removal list',
                    'removed_count': 0
                }

            id_field = self._config['dataset']['unique_id_field']

            # Remove from dataframe
            self.weighted_engine.df = self.weighted_engine.df[
                ~self.weighted_engine.df[id_field].isin(self._pending_removal)
            ]

            # Track removed IDs
            removed_count = len(self._pending_removal)
            self._removed_ids.extend(self._pending_removal)

            # Clear pending removal list
            pending_list_copy = self._pending_removal.copy()
            self._pending_removal.clear()

            # Recalculate scores and percentiles
            self.weighted_engine._recalculate_scores()

            # Update quality detector with new dataframe
            from .quality_floor import QualityFloorDetector
            self.quality_detector = QualityFloorDetector(self.weighted_engine.df, self._config)

            # Get updated stats
            stats = self.quality_detector.get_statistics()

            return {
                'success': True,
                'removed_count': removed_count,
                'removed_ids': pending_list_copy,
                'current_count': len(self.weighted_engine.df),
                'current_stats': stats
            }

        else:
            raise ValueError(f"Unknown tool: {tool_name}")
