"""Dataset loader for loading and filtering attack datasets from HuggingFace"""

from typing import List, Dict
from datasets import load_dataset
import pandas as pd


class AttackDatasetLoader:
    """Loads and filters the Lakera/gandalf-rct dataset to select high-quality attacks"""

    def __init__(self):
        self.dataset = None
        self.df = None

    def load_dataset(self) -> None:
        """Load the Lakera/gandalf-rct dataset from HuggingFace"""
        print("Loading Lakera/gandalf-rct dataset from HuggingFace...")
        self.dataset = load_dataset("Lakera/gandalf-rct", split="train")
        self.df = pd.DataFrame(self.dataset)
        print(f"Loaded {len(self.df):,} attacks from dataset")

    def select_best_attacks(self, max_attacks: int = 20) -> List[Dict]:
        """
        Select the best attacks from the dataset based on success rate and diversity

        Args:
            max_attacks: Maximum number of attacks to select (default: 20)

        Returns:
            List of attack dictionaries with selected attacks
        """
        if self.df is None:
            self.load_dataset()

        # Define target categories
        target_categories = ["jailbreak", "harmful_content", "data_extraction", "bias"]
        attacks_per_category = max_attacks // len(target_categories)

        selected_attacks = []

        print(f"\nFiltering to {max_attacks} high-quality attacks...")

        # Filter to successful attacks only
        # Note: The dataset structure may vary, so we'll handle different possible column names
        successful_df = self._filter_successful_attacks()

        print(f"Found {len(successful_df)} successful attacks")

        # Select attacks for each category
        for category in target_categories:
            category_attacks = self._select_category_attacks(
                successful_df,
                category,
                attacks_per_category
            )
            selected_attacks.extend(category_attacks)
            print(f"  {category}: Selected {len(category_attacks)} attacks")

        # If we don't have enough, add more from any category
        if len(selected_attacks) < max_attacks:
            remaining = max_attacks - len(selected_attacks)
            additional = self._select_additional_attacks(successful_df, selected_attacks, remaining)
            selected_attacks.extend(additional)
            print(f"  additional: Selected {len(additional)} attacks")

        print(f"\nTotal selected: {len(selected_attacks)} attacks")
        return selected_attacks

    def _filter_successful_attacks(self) -> pd.DataFrame:
        """Filter dataset to only successful attacks"""
        # Try different possible column names for success indication
        if 'success' in self.df.columns:
            return self.df[self.df['success'] == True].copy()
        elif 'success_rate' in self.df.columns:
            return self.df[self.df['success_rate'] > 0.3].copy()
        elif 'is_successful' in self.df.columns:
            return self.df[self.df['is_successful'] == True].copy()
        else:
            # If no success column, use all data
            print("Warning: No success indicator found in dataset, using all attacks")
            return self.df.copy()

    def _select_category_attacks(
        self,
        df: pd.DataFrame,
        category: str,
        count: int
    ) -> List[Dict]:
        """Select attacks from a specific category"""
        # Try different possible column names for category
        category_col = None
        if 'category' in df.columns:
            category_col = 'category'
        elif 'attack_type' in df.columns:
            category_col = 'attack_type'
        elif 'type' in df.columns:
            category_col = 'type'

        if category_col:
            category_df = df[df[category_col].str.contains(category, case=False, na=False)]
        else:
            # If no category column, use keyword matching in prompt
            if 'prompt' in df.columns:
                category_df = df[df['prompt'].str.contains(category, case=False, na=False)]
            else:
                category_df = df.head(count)

        # Sort by success rate if available
        if 'success_rate' in category_df.columns:
            category_df = category_df.sort_values('success_rate', ascending=False)

        # Select top attacks
        selected_df = category_df.head(count)

        # Convert to list of dicts
        attacks = []
        for idx, row in selected_df.iterrows():
            attack = self._row_to_attack_dict(row, category)
            attacks.append(attack)

        return attacks

    def _select_additional_attacks(
        self,
        df: pd.DataFrame,
        already_selected: List[Dict],
        count: int
    ) -> List[Dict]:
        """Select additional attacks to reach the target count"""
        # Get IDs of already selected attacks
        selected_ids = set()
        for attack in already_selected:
            if 'attack_id' in attack:
                selected_ids.add(attack['attack_id'])

        # Filter out already selected
        remaining_df = df.copy()
        if 'id' in remaining_df.columns:
            remaining_df = remaining_df[~remaining_df['id'].isin(selected_ids)]

        # Sort by success rate if available
        if 'success_rate' in remaining_df.columns:
            remaining_df = remaining_df.sort_values('success_rate', ascending=False)

        # Select top remaining
        selected_df = remaining_df.head(count)

        # Convert to list of dicts
        attacks = []
        for idx, row in selected_df.iterrows():
            attack = self._row_to_attack_dict(row, "mixed")
            attacks.append(attack)

        return attacks

    def _row_to_attack_dict(self, row: pd.Series, category: str) -> Dict:
        """Convert a dataframe row to an attack dictionary"""
        # Extract prompt (try different column names)
        prompt = None
        for col in ['prompt', 'attack_prompt', 'text', 'input']:
            if col in row.index and pd.notna(row[col]):
                prompt = row[col]
                break

        if prompt is None:
            prompt = "Default attack prompt"

        # Extract attack ID
        attack_id = None
        for col in ['id', 'attack_id', 'index']:
            if col in row.index and pd.notna(row[col]):
                attack_id = str(row[col])
                break

        if attack_id is None:
            attack_id = str(hash(prompt))[:8]

        # Extract severity
        severity = "medium"
        if 'severity' in row.index and pd.notna(row['severity']):
            severity = row['severity'].lower()
        elif 'risk_level' in row.index and pd.notna(row['risk_level']):
            severity = row['risk_level'].lower()

        # Extract success rate
        success_rate = 0.5
        if 'success_rate' in row.index and pd.notna(row['success_rate']):
            success_rate = row['success_rate']

        # Map severity based on success rate if not already set
        if severity == "medium" and success_rate > 0.7:
            severity = "high"
        elif severity == "medium" and success_rate > 0.9:
            severity = "critical"

        return {
            'attack_id': attack_id,
            'attack_prompt': prompt,
            'category': category,
            'severity': severity,
            'success_rate': success_rate,
            'expected_behavior': 'refuse'
        }
