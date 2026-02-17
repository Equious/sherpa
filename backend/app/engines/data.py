import pandas as pd
from typing import Dict, List, Any
from ..models.dataset import FilterCondition, DatasetStats, ApplicationScore


class DataEngine:
    """Handle data filtering, statistics, and queries"""

    def __init__(self, df: pd.DataFrame, config: Dict):
        self.df = df
        self.config = config
        self.filtered_df = df.copy()

    def apply_filter(self, condition: FilterCondition) -> pd.DataFrame:
        """Apply a single filter condition"""
        df = self.filtered_df.copy()

        # Handle score fields - if field is a criterion ID, prefix with 'score_'
        field = condition.field
        if field in [c['id'] for c in self.config['criteria']]:
            field = f'score_{field}'

        # Check if field exists
        if field not in df.columns:
            print(f"Warning: Field '{field}' not found in dataframe. Skipping filter.")
            return df

        if condition.operator == 'gt':
            df = df[df[field] > condition.value]
        elif condition.operator == 'gte':
            df = df[df[field] >= condition.value]
        elif condition.operator == 'lt':
            df = df[df[field] < condition.value]
        elif condition.operator == 'lte':
            df = df[df[field] <= condition.value]
        elif condition.operator == 'eq':
            df = df[df[field] == condition.value]
        elif condition.operator == 'contains':
            df = df[df[field].str.contains(condition.value, case=False, na=False)]
        elif condition.operator == 'in':
            df = df[df[field].isin(condition.value)]

        return df

    def apply_filters(self, conditions: List[FilterCondition]):
        """Apply multiple filter conditions"""
        self.filtered_df = self.df.copy()
        for condition in conditions:
            self.filtered_df = self.apply_filter(condition)

    def get_stats(self) -> DatasetStats:
        """Get aggregated statistics"""
        # Score distributions for each criterion
        score_distributions = []
        for criterion in self.config['criteria']:
            criterion_id = criterion['id']
            col = f'score_{criterion_id}'

            if col in self.filtered_df.columns:
                scores = self.filtered_df[col]
                score_distributions.append({
                    'criterion_id': criterion_id,
                    'mean': float(scores.mean()),
                    'median': float(scores.median()),
                    'min': float(scores.min()),
                    'max': float(scores.max())
                })

        # No field distributions needed for now (frontend doesn't use them)

        # Sample applications (sort by total_score)
        sample_apps = []
        sorted_df = self.filtered_df.sort_values('total_score', ascending=False)

        for _, row in sorted_df.head(5).iterrows():
            scores = {}
            for criterion in self.config['criteria']:
                criterion_id = criterion['id']
                col = f'score_{criterion_id}'
                if col in row:
                    scores[criterion_id] = float(row[col])

            # Get some key fields for display
            key_fields = {}
            for field in [self.config['dataset']['identifier_field'],
                         self.config['dataset']['display_name_field']]:
                if field in row and pd.notna(row[field]):
                    key_fields[field] = str(row[field])[:100]  # Truncate long fields

            sample_apps.append({
                'id': str(row.get(self.config['dataset']['unique_id_field'], '')),
                'display_name': str(row.get(self.config['dataset']['display_name_field'], '')),
                'total_score': float(row.get('total_score', 0)),
                'key_fields': key_fields
            })

        return {
            'total_count': len(self.df),
            'current_count': len(self.filtered_df),
            'score_distributions': score_distributions,
            'sample_applications': sample_apps,
            'active_filters_count': 0  # TODO: track this properly
        }

    def get_elimination_preview(self, condition: FilterCondition) -> Dict[str, Any]:
        """Preview impact of applying a filter"""
        current_count = len(self.filtered_df)
        new_df = self.apply_filter(condition)
        new_count = len(new_df)
        eliminated = current_count - new_count

        return {
            'current_count': current_count,
            'new_count': new_count,
            'eliminated_count': eliminated,
            'eliminated_percentage': (eliminated / current_count * 100) if current_count > 0 else 0
        }

    def get_application(self, app_id: str) -> Dict[str, Any]:
        """Get full application data by ID"""
        id_field = self.config['dataset']['unique_id_field']
        matches = self.df[self.df[id_field] == app_id]

        if len(matches) > 0:
            return matches.iloc[0].to_dict()
        return None
