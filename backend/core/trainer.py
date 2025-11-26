from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
import pandas as pd
import numpy as np
import json
from datetime import datetime
import uuid

class ModelTrainer:
    """
    Handles model training and evaluation
    """
    
    def __init__(self):
        self.metrics = {}
        self.feature_importances = None
        self.confusion_matrix = None
    
    def train_and_evaluate(self, pipeline, X_train, X_test, y_train, y_test, problem_type: str):
        """
        Train model and evaluate performance
        """
        # Train the pipeline
        pipeline.fit(X_train, y_train)
        
        # Make predictions
        y_pred = pipeline.predict(X_test)
        y_pred_proba = None
        
        # Get prediction probabilities for classification using the full pipeline
        if problem_type == 'classification':
            try:
                if hasattr(pipeline, 'predict_proba'):
                    y_pred_proba = pipeline.predict_proba(X_test)
                elif hasattr(pipeline.named_steps['model'], 'predict_proba'):
                    # Fallback shouldn't normally be used; included for safety
                    y_pred_proba = pipeline.named_steps['model'].predict_proba(
                        pipeline.named_steps['preprocessor'].transform(X_test)
                    )
            except Exception:
                y_pred_proba = None
        
        # Calculate metrics
        self.metrics = self._calculate_metrics(y_test, y_pred, problem_type)
        
        # Get feature importances if available
        self.feature_importances = self._get_feature_importances(pipeline, problem_type)
        
        # Generate confusion matrix for classification
        if problem_type == 'classification':
            self.confusion_matrix = confusion_matrix(y_test, y_pred).tolist()
        
        return {
            'metrics': self.metrics,
            'feature_importances': self.feature_importances,
            'confusion_matrix': self.confusion_matrix,
            'predictions': {
                'y_test': y_test.tolist(),
                'y_pred': y_pred.tolist(),
                'y_pred_proba': y_pred_proba.tolist() if y_pred_proba is not None else None
            }
        }
    
    def _calculate_metrics(self, y_true, y_pred, problem_type: str):
        """
        Calculate appropriate metrics based on problem type
        """
        if problem_type == 'classification':
            return {
                'accuracy': round(accuracy_score(y_true, y_pred), 4),
                'precision': round(precision_score(y_true, y_pred, average='weighted', zero_division=0), 4),
                'recall': round(recall_score(y_true, y_pred, average='weighted', zero_division=0), 4),
                'f1_score': round(f1_score(y_true, y_pred, average='weighted', zero_division=0), 4)
            }
        else:  # regression
            return {
                'rmse': round(np.sqrt(mean_squared_error(y_true, y_pred)), 4),
                'mae': round(mean_absolute_error(y_true, y_pred), 4),
                'r2_score': round(r2_score(y_true, y_pred), 4)
            }
    
    def _get_feature_importances(self, pipeline, problem_type: str):
        """
        Extract feature importances if available
        """
        model = pipeline.named_steps['model']
        
        if hasattr(model, 'feature_importances_'):
            importances = model.feature_importances_
            feature_names = pipeline.named_steps['preprocessor'].feature_names_
            
            # Create feature importance dictionary
            importance_dict = dict(zip(feature_names, importances))
            
            # Sort by importance
            sorted_importances = sorted(importance_dict.items(), key=lambda x: x[1], reverse=True)
            
            return {
                'features': [item[0] for item in sorted_importances],
                'importances': [item[1] for item in sorted_importances]
            }
        
        return None

class TrainingProgress:
    """
    Handles training progress updates
    """
    
    def __init__(self):
        self.steps = [
            "Initializing training...",
            "Preprocessing data...",
            "Splitting data...",
            "Training model...",
            "Evaluating model...",
            "Calculating metrics...",
            "Saving artifacts...",
            "Training completed!"
        ]
        self.current_step = 0
    
    def get_next_progress(self):
        """
        Get the next progress update
        """
        if self.current_step < len(self.steps):
            progress = {
                'step': self.current_step + 1,
                'total_steps': len(self.steps),
                'message': self.steps[self.current_step],
                'percentage': round((self.current_step + 1) / len(self.steps) * 100, 1)
            }
            self.current_step += 1
            return progress
        return None
    
    def reset(self):
        """
        Reset progress tracker
        """
        self.current_step = 0

