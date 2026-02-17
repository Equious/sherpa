"""Quality floor detection for batch removals"""
import pandas as pd
from typing import Dict, List, Literal


class QualityFloorDetector:
    """Identifies low-quality applications for batch removal"""

    def __init__(self, df: pd.DataFrame, config: Dict):
        self.df = df
        self.config = config

    def detect_low_quality(
        self,
        threshold_type: Literal["total_score", "weighted_score", "completeness", "missing_critical"],
        threshold_value: float = None
    ) -> Dict:
        """Detect applications below quality threshold"""

        if threshold_type == "total_score":
            return self._by_total_score(threshold_value or 0.15)
        elif threshold_type == "weighted_score":
            return self._by_weighted_score(threshold_value or 0.15)
        elif threshold_type == "completeness":
            return self._by_completeness(threshold_value or 0.3)
        elif threshold_type == "missing_critical":
            return self._by_missing_critical()
        else:
            raise ValueError(f"Unknown threshold type: {threshold_type}")

    def _by_total_score(self, threshold: float) -> Dict:
        """Find applications with total_score below threshold"""
        low_quality = self.df[self.df['total_score'] < threshold]

        return {
            'count': len(low_quality),
            'threshold_type': 'total_score',
            'threshold_value': threshold,
            'reasoning': f'Applications with total_score < {threshold} show minimal engagement',
            'application_ids': low_quality[self.config['dataset']['unique_id_field']].tolist(),
            'preview': self._get_preview(low_quality)
        }

    def _by_weighted_score(self, threshold: float) -> Dict:
        """Find applications with weighted_score below threshold"""
        if 'weighted_score' not in self.df.columns:
            return {'count': 0, 'application_ids': []}

        low_quality = self.df[self.df['weighted_score'] < threshold]

        return {
            'count': len(low_quality),
            'threshold_type': 'weighted_score',
            'threshold_value': threshold,
            'reasoning': f'Applications with weighted_score < {threshold} after preference adjustments',
            'application_ids': low_quality[self.config['dataset']['unique_id_field']].tolist(),
            'preview': self._get_preview(low_quality)
        }

    def _by_completeness(self, threshold: float) -> Dict:
        """Find applications with < threshold% fields filled"""
        # Count non-null fields per row
        total_fields = len(self.df.columns)
        self.df['completeness'] = self.df.notna().sum(axis=1) / total_fields

        incomplete = self.df[self.df['completeness'] < threshold]

        return {
            'count': len(incomplete),
            'threshold_type': 'completeness',
            'threshold_value': threshold,
            'reasoning': f'Applications with < {threshold*100}% fields filled appear abandoned',
            'application_ids': incomplete[self.config['dataset']['unique_id_field']].tolist(),
            'preview': self._get_preview(incomplete)
        }

    def _by_missing_critical(self) -> Dict:
        """Find applications missing critical contact fields"""
        email_field = self.config['dataset']['identifier_field']
        discord_field = self.config['dataset']['display_name_field']

        missing_contact = self.df[
            (self.df[email_field].isna() | (self.df[email_field] == '')) &
            (self.df[discord_field].isna() | (self.df[discord_field] == ''))
        ]

        return {
            'count': len(missing_contact),
            'threshold_type': 'missing_critical',
            'reasoning': 'Applications missing both email and Discord handle are unreachable',
            'application_ids': missing_contact[self.config['dataset']['unique_id_field']].tolist(),
            'preview': self._get_preview(missing_contact)
        }

    def _get_preview(self, df_subset: pd.DataFrame, n: int = 5) -> List[Dict]:
        """Get preview of applications that would be removed"""
        preview = []
        for _, row in df_subset.head(n).iterrows():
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

            preview.append({
                'id': str(row.get(self.config['dataset']['unique_id_field'], '')),
                'email': email,
                'discord': discord,
                'display_name': email or discord or 'No contact info',
                'total_score': float(row.get('total_score', 0)),
                'weighted_score': float(row.get('weighted_score', 0)) if 'weighted_score' in row else None
            })
        return preview

    def get_statistics(self) -> Dict:
        """Get overall quality statistics in DatasetStats format"""

        # Calculate score distributions for each criterion
        score_distributions = []
        for criterion in self.config['criteria']:
            criterion_id = criterion['id']
            score_col = f"score_{criterion_id}"

            if score_col in self.df.columns:
                scores = self.df[score_col]
                score_distributions.append({
                    'criterion_id': criterion_id,
                    'mean': float(scores.mean()),
                    'median': float(scores.median()),
                    'min': float(scores.min()),
                    'max': float(scores.max()),
                    'percentile_thresholds': {
                        'p90': float(scores.quantile(0.90)),  # Top 10%
                        'p80': float(scores.quantile(0.80)),  # Top 20%
                        'p50': float(scores.quantile(0.50))   # Top 50%
                    }
                })

        # Get sample applications (top 10)
        sample_applications = []
        score_field = 'weighted_score' if 'weighted_score' in self.df.columns else 'total_score'
        top_apps = self.df.nlargest(10, score_field)

        for _, row in top_apps.iterrows():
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

            app = {
                'id': str(row.get(self.config['dataset']['unique_id_field'], '')),
                'display_name': email or discord or 'Anonymous',
                'total_score': float(row.get(score_field, 0)),
                'key_fields': {
                    'email': email,
                    'discord': discord
                }
            }

            sample_applications.append(app)

        stats = {
            'total_count': len(self.df),
            'current_count': len(self.df),
            'score_distributions': score_distributions,
            'sample_applications': sample_applications,
            'active_filters_count': 0,  # Will be updated by main.py with actual filter count

            # Additional quality stats
            'mean_score': float(self.df['total_score'].mean()),
            'median_score': float(self.df['total_score'].median()),
            'std_dev': float(self.df['total_score'].std()),
            'below_0_15': len(self.df[self.df['total_score'] < 0.15]),
            'below_0_25': len(self.df[self.df['total_score'] < 0.25]),
        }

        # Suggest threshold if we have outliers
        if stats['below_0_15'] > 0:
            stats['suggested_removal'] = {
                'threshold': 0.15,
                'count': stats['below_0_15'],
                'reasoning': 'Clear outliers with minimal engagement'
            }

        return stats
