from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression, LinearRegression
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor, GradientBoostingClassifier, GradientBoostingRegressor
from sklearn.model_selection import train_test_split
from core.preprocessor import DataPreprocessor
import pandas as pd
import numpy as np

class PipelineBuilder:
    """
    Builds sklearn pipelines based on user configuration
    """
    
    def __init__(self):
        self.models = {
            'classification': {
                'LogisticRegression': LogisticRegression,
                'RandomForestClassifier': RandomForestClassifier,
                'GradientBoostingClassifier': GradientBoostingClassifier
            },
            'regression': {
                'LinearRegression': LinearRegression,
                'RandomForestRegressor': RandomForestRegressor,
                'GradientBoostingRegressor': GradientBoostingRegressor
            }
        }
    
    def build_pipeline(self, config: dict, problem_type: str, feature_types: dict):
        """
        Build a complete sklearn pipeline
        """
        # Get model class
        model_name = config.get('model', 'RandomForestClassifier')
        model_class = self._get_model_class(model_name, problem_type)
        
        # Create preprocessor
        preprocessor = DataPreprocessor(config)
        
        # Build pipeline
        pipeline = Pipeline([
            ('preprocessor', preprocessor),
            ('model', model_class())
        ])
        
        return pipeline
    
    def _get_model_class(self, model_name: str, problem_type: str):
        """
        Get the appropriate model class
        """
        if problem_type not in self.models:
            raise ValueError(f"Unknown problem type: {problem_type}")
        
        if model_name not in self.models[problem_type]:
            # Default to first available model for the problem type
            model_name = list(self.models[problem_type].keys())[0]
        
        return self.models[problem_type][model_name]
    
    def prepare_data(self, df: pd.DataFrame, target_column: str, test_size: float = 0.2, random_state: int = 42):
        """
        Prepare data for training by splitting into X, y and train/test sets
        """
        # Separate features and target
        X = df.drop(columns=[target_column])
        y = df[target_column]
        
        # Split into train/test
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=random_state, stratify=y if self._is_classification(y) else None
        )
        
        return X_train, X_test, y_train, y_test
    
    def _is_classification(self, y: pd.Series) -> bool:
        """
        Determine if target is for classification
        """
        if pd.api.types.is_numeric_dtype(y):
            unique_count = y.nunique()
            total_count = len(y)
            return unique_count < total_count * 0.2
        else:
            return True

