"""Weighted scoring engine for dynamic preference learning"""
import pandas as pd
from typing import Dict, List, Tuple
from copy import deepcopy
from .location_extractor import LocationExtractor


class WeightedScoringEngine:
    """Manages dynamic criterion weights and re-ranking"""

    def __init__(self, df: pd.DataFrame, config: Dict):
        self.df = df
        self.config = config
        self.criteria = {c['id']: c for c in config['criteria']}

        # Initialize weights to 1.0 for all criteria
        self.weights = {c['id']: 1.0 for c in config['criteria']}
        self.weight_history = []  # Track changes

        # Track active filters
        self.active_filters = []  # List of filter objects

        # Extract location data if not already present
        if 'country' not in self.df.columns:
            self._extract_locations()

        # Calculate initial weighted scores
        self._recalculate_scores()

        # NOW copy to df_full after location extraction and scoring
        self.df_full = self.df.copy()  # Keep original unfiltered data

    def _extract_locations(self):
        """Extract country information from application responses"""
        try:
            extractor = LocationExtractor()
            print(f"[LOCATION] Starting extraction for {len(self.df)} rows")

            # Find the location field (event hosting question)
            location_field = None
            for col in self.df.columns:
                if 'where' in col.lower() and 'event' in col.lower():
                    location_field = col
                    break

            if location_field:
                print(f"[LOCATION] Found field: '{location_field[:60]}...'")
                print(f"[LOCATION] Non-empty responses: {self.df[location_field].notna().sum()}")

                self.df['country_code'] = self.df[location_field].apply(
                    lambda x: extractor.extract_country(x) if pd.notna(x) else None
                )
                self.df['country'] = self.df['country_code'].apply(
                    lambda x: extractor.get_country_name(x) if pd.notna(x) else None
                )

                found = self.df['country'].notna().sum()
                print(f"[LOCATION] ✓ Extracted locations: {found}/{len(self.df)} applications")

                # Show sample
                sample = self.df[self.df['country'].notna()].head(3)
                for _, row in sample.iterrows():
                    print(f"[LOCATION]   - {row['country']}")
            else:
                print("[LOCATION] ⚠ No location field found")
                print(f"[LOCATION] Available columns: {list(self.df.columns)[:5]}...")
                self.df['country_code'] = None
                self.df['country'] = None
        except Exception as e:
            print(f"[LOCATION] ERROR during extraction: {e}")
            import traceback
            traceback.print_exc()
            self.df['country_code'] = None
            self.df['country'] = None

    def adjust_weight(self, criterion_id: str, new_weight: float, reasoning: str) -> Dict:
        """Adjust the weight of a criterion"""
        if criterion_id not in self.criteria:
            raise ValueError(f"Unknown criterion: {criterion_id}")

        if not 0.1 <= new_weight <= 5.0:
            raise ValueError(f"Weight must be between 0.1 and 5.0, got {new_weight}")

        old_weight = self.weights[criterion_id]
        self.weights[criterion_id] = new_weight

        # Track change
        self.weight_history.append({
            'criterion_id': criterion_id,
            'old_weight': old_weight,
            'new_weight': new_weight,
            'reasoning': reasoning
        })

        # Re-score with new weights
        self._recalculate_scores()

        return {
            'criterion_id': criterion_id,
            'old_weight': old_weight,
            'new_weight': new_weight,
            'ranking_changes': self._get_ranking_changes()
        }

    def _recalculate_scores(self):
        """Recalculate weighted total scores and percentiles"""
        if len(self.df) == 0:
            return  # No data to score

        self.df.loc[:, 'weighted_score'] = 0.0

        for criterion_id, weight in self.weights.items():
            col = f'score_{criterion_id}'
            if col in self.df.columns:
                self.df.loc[:, 'weighted_score'] += self.df[col] * weight

        # Normalize by sum of weights to keep scores in reasonable range
        total_weight = sum(self.weights.values())
        self.df.loc[:, 'weighted_score'] = self.df['weighted_score'] / total_weight

        # Calculate percentiles for all criteria
        self._calculate_percentiles()

    def _calculate_percentiles(self):
        """Calculate percentile ranks for all criteria"""
        if len(self.df) == 0:
            return  # No data to calculate percentiles

        for criterion_id in self.criteria.keys():
            score_col = f'score_{criterion_id}'
            percentile_col = f'percentile_{criterion_id}'

            if score_col in self.df.columns:
                # Calculate percentile rank (0-100)
                self.df.loc[:, percentile_col] = self.df[score_col].rank(pct=True) * 100

        # Also calculate percentile for weighted_score
        if 'weighted_score' in self.df.columns:
            self.df.loc[:, 'percentile_weighted'] = self.df['weighted_score'].rank(pct=True) * 100

    def _get_ranking_changes(self) -> int:
        """Count how many positions changed in top 20"""
        # This is a simplified metric
        return len(self.df)  # Placeholder

    def get_top_candidates(self, n: int = 10) -> List[Dict]:
        """Get top N candidates by weighted score"""
        if len(self.df) == 0:
            return []

        if 'weighted_score' not in self.df.columns:
            print("WARNING: weighted_score column missing, recalculating...")
            self._recalculate_scores()

        sorted_df = self.df.sort_values('weighted_score', ascending=False)

        results = []
        for _, row in sorted_df.head(n).iterrows():
            # Extract email and discord
            email = None
            discord = None
            for col in self.df.columns:
                col_lower = col.lower()
                if 'email' in col_lower and not email:
                    val = row[col]
                    if pd.notna(val) and str(val).strip():
                        email = str(val).strip()
                elif 'discord' in col_lower and not discord:
                    val = row[col]
                    if pd.notna(val) and str(val).strip():
                        discord = str(val).strip()

            scores_breakdown = {}
            for criterion_id in self.criteria.keys():
                col = f'score_{criterion_id}'
                percentile_col = f'percentile_{criterion_id}'
                if col in row:
                    scores_breakdown[criterion_id] = {
                        'raw_score': float(row[col]),
                        'percentile': float(row.get(percentile_col, 0)),
                        'weight': self.weights[criterion_id],
                        'weighted': float(row[col]) * self.weights[criterion_id]
                    }

            results.append({
                'id': str(row.get(self.config['dataset']['unique_id_field'], '')),
                'email': email,
                'discord': discord,
                'display_name': email or discord or 'No contact info',
                'weighted_score': float(row['weighted_score']),
                'scores_breakdown': scores_breakdown
            })

        return results

    def get_current_weights(self) -> Dict[str, float]:
        """Get current weight configuration"""
        return deepcopy(self.weights)

    def preview_weight_change(self, criterion_id: str, new_weight: float) -> Dict:
        """Preview what would happen if we changed this weight"""
        # Save current state
        old_weights = deepcopy(self.weights)
        old_scores = self.df['weighted_score'].copy()

        # Temporarily apply new weight
        self.weights[criterion_id] = new_weight
        self._recalculate_scores()

        # Get preview
        new_top = self.get_top_candidates(10)

        # Restore old state
        self.weights = old_weights
        self.df['weighted_score'] = old_scores

        return {
            'new_top_10': new_top,
            'estimated_changes': 'Preview of ranking changes'
        }

    def add_filter(self, filter_type: str, filter_value: any, description: str) -> Dict:
        """Add a filter and reapply all filters"""
        filter_obj = {
            'id': len(self.active_filters),
            'type': filter_type,
            'value': filter_value,
            'description': description
        }
        self.active_filters.append(filter_obj)
        self._apply_all_filters()

        return {
            'filter_added': filter_obj,
            'new_count': len(self.df),
            'active_filters': self.active_filters,
            'filtered_df': self.df  # Return filtered dataframe for stats update
        }

    def remove_filter(self, filter_id: int) -> Dict:
        """Remove a filter by ID and reapply remaining filters"""
        self.active_filters = [f for f in self.active_filters if f['id'] != filter_id]
        self._apply_all_filters()

        return {
            'filter_removed': filter_id,
            'new_count': len(self.df),
            'active_filters': self.active_filters
        }

    def clear_all_filters(self) -> Dict:
        """Remove all filters and restore original dataset"""
        self.active_filters = []
        self.df = self.df_full.copy(deep=True)
        self._recalculate_scores()

        return {
            'filters_cleared': True,
            'new_count': len(self.df),
            'active_filters': []
        }

    def update_selected_filter(self, selected_ids: List[str]) -> Dict:
        """Update the auto-filter for selected candidates"""
        # Remove existing selected filter if present
        self.active_filters = [f for f in self.active_filters if f['type'] != 'exclude_selected']

        # Add new selected filter if there are any selected IDs
        if selected_ids:
            filter_obj = {
                'id': len(self.active_filters),
                'type': 'exclude_selected',
                'value': {'selected_ids': selected_ids},
                'description': f'{len(selected_ids)} selected (hidden from view)'
            }
            self.active_filters.append(filter_obj)

        # Reapply all filters
        self._apply_all_filters()

        return {
            'selected_count': len(selected_ids),
            'new_count': len(self.df),
            'active_filters': self.active_filters
        }

    def _apply_all_filters(self):
        """Reapply all active filters to the full dataset"""
        # Start with full dataset (deep copy to avoid SettingWithCopyWarning)
        self.df = self.df_full.copy(deep=True)

        # Apply each filter
        for f in self.active_filters:
            if f['type'] == 'exclude_selected':
                # Exclude selected candidate IDs
                selected_ids = f['value']['selected_ids']
                id_field = self.config['dataset']['unique_id_field']
                if selected_ids:
                    self.df = self.df[~self.df[id_field].isin(selected_ids)].copy()

            elif f['type'] == 'country':
                if 'country' not in self.df.columns:
                    print(f"Warning: country column not found in dataframe. Columns: {list(self.df.columns)}")
                    continue

                countries = f['value']['countries']
                try:
                    if f['value'].get('exclude'):
                        self.df = self.df[~self.df['country'].isin(countries)].copy()
                    else:
                        self.df = self.df[self.df['country'].isin(countries)].copy()
                except KeyError as e:
                    print(f"KeyError filtering by country: {e}")
                    print(f"Countries: {countries}")
                    print(f"Dataframe columns: {list(self.df.columns)}")
                    raise

            elif f['type'] == 'percentile':
                criterion_id = f['value']['criterion_id']
                min_percentile = f['value']['min_percentile']
                percentile_col = f'percentile_{criterion_id}'
                if percentile_col in self.df.columns:
                    self.df = self.df[self.df[percentile_col] >= min_percentile].copy()

            elif f['type'] == 'score':
                criterion_id = f['value']['criterion_id']
                operator = f['value'].get('operator', '>=')
                threshold = f['value'].get('threshold', f['value'].get('min_score', 0))
                score_col = f'score_{criterion_id}'

                if score_col in self.df.columns:
                    if operator == '>=':
                        self.df = self.df[self.df[score_col] >= threshold].copy()
                    elif operator == '>':
                        self.df = self.df[self.df[score_col] > threshold].copy()
                    elif operator == '<=':
                        self.df = self.df[self.df[score_col] <= threshold].copy()
                    elif operator == '<':
                        self.df = self.df[self.df[score_col] < threshold].copy()

        # Recalculate scores after filtering
        self._recalculate_scores()
