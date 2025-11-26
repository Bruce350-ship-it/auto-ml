import pandas as pd
import numpy as np
from typing import Dict, List, Any, Tuple
import json

class AutoMLAnalyzer:
    """
    Automated analysis engine for data profiling and recommendations
    """
    
    def __init__(self):
        self.problem_types = {
            'classification': ['LogisticRegression', 'RandomForestClassifier', 'GradientBoostingClassifier'],
            'regression': ['LinearRegression', 'RandomForestRegressor', 'GradientBoostingRegressor']
        }
    
    def analyze_dataset(self, file_path: str, target_column: str) -> Dict[str, Any]:
        """
        Perform comprehensive analysis on the dataset
        """
        try:
            df = pd.read_csv(file_path)
            
            # Basic info
            analysis = {
                "file_path": file_path,
                "target_column": target_column,
                "shape": df.shape,
                "problem_type": self._detect_problem_type(df, target_column),
                "missing_values": self._analyze_missing_values(df),
                "feature_types": self._categorize_features(df, target_column),
                "data_quality": self._assess_data_quality(df),
                "recommended_strategies": {}
            }
            
            # Generate recommendations based on analysis
            analysis["recommended_strategies"] = self._generate_recommendations(
                analysis["feature_types"],
                analysis["missing_values"],
                analysis["problem_type"]
            )
            
            return analysis
            
        except Exception as e:
            raise Exception(f"Analysis failed: {str(e)}")
    
    def _detect_problem_type(self, df: pd.DataFrame, target_column: str) -> str:
        """
        Detect if this is a classification or regression problem
        """
        if target_column not in df.columns:
            raise ValueError(f"Target column '{target_column}' not found in dataset")
        
        target_data = df[target_column]
        
        # Check if target is numeric
        if pd.api.types.is_numeric_dtype(target_data):
            # For numeric targets, check if it's discrete (classification) or continuous (regression)
            unique_count = target_data.nunique()
            total_count = len(target_data)
            
            # If unique values are <= 20% of total OR if unique count is small (<= 10), likely classification
            if unique_count <= total_count * 0.2 or unique_count <= 10:
                return "classification"
            else:
                return "regression"
        else:
            # Non-numeric targets are typically classification
            return "classification"
    
    def _analyze_missing_values(self, df: pd.DataFrame) -> Dict[str, float]:
        """
        Calculate missing value percentages for each column
        """
        missing_data = df.isnull().sum()
        missing_percentages = (missing_data / len(df)) * 100
        
        return {
            col: round(percentage, 2) 
            for col, percentage in missing_percentages.items() 
            if percentage > 0
        }
    
    def _categorize_features(self, df: pd.DataFrame, target_column: str) -> Dict[str, List[str]]:
        """
        Categorize features into numeric, categorical, and datetime
        """
        features = df.drop(columns=[target_column])
        
        numeric_cols = features.select_dtypes(include=[np.number]).columns.tolist()
        categorical_cols = features.select_dtypes(include=['object', 'category']).columns.tolist()
        datetime_cols = features.select_dtypes(include=['datetime64']).columns.tolist()
        
        return {
            "numeric": numeric_cols,
            "categorical": categorical_cols,
            "datetime": datetime_cols
        }
    
    def _assess_data_quality(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Assess overall data quality metrics
        """
        total_cells = df.size
        missing_cells = df.isnull().sum().sum()
        missing_percentage = (missing_cells / total_cells) * 100
        
        # Check for duplicate rows
        duplicate_rows = df.duplicated().sum()
        duplicate_percentage = (duplicate_rows / len(df)) * 100
        
        return {
            "missing_percentage": round(missing_percentage, 2),
            "duplicate_rows": int(duplicate_rows),
            "duplicate_percentage": round(duplicate_percentage, 2),
            "total_rows": len(df),
            "total_columns": len(df.columns)
        }
    
    def _generate_recommendations(self, feature_types: Dict[str, List[str]], 
                                missing_values: Dict[str, float], 
                                problem_type: str) -> Dict[str, Any]:
        """
        Generate preprocessing and modeling recommendations
        """
        recommendations = {
            "imputation": {},
            "scaling": "standard",
            "encoding": "onehot",
            "models": self.problem_types.get(problem_type, []),
            "feature_engineering": []
        }
        
        # Imputation recommendations
        recommendations["imputation"] = {}
        
        if feature_types["numeric"]:
            # Check if any numeric columns have missing values
            numeric_missing = any(col in missing_values for col in feature_types["numeric"])
            if numeric_missing:
                recommendations["imputation"]["numeric"] = "median"
            else:
                recommendations["imputation"]["numeric"] = "none"
        else:
            recommendations["imputation"]["numeric"] = "none"
        
        if feature_types["categorical"]:
            # Check if any categorical columns have missing values
            cat_missing = any(col in missing_values for col in feature_types["categorical"])
            if cat_missing:
                recommendations["imputation"]["categorical"] = "most_frequent"
            else:
                recommendations["imputation"]["categorical"] = "none"
        else:
            recommendations["imputation"]["categorical"] = "none"
        
        # Scaling recommendations
        if problem_type == "regression":
            recommendations["scaling"] = "standard"
        else:
            recommendations["scaling"] = "standard"
        
        # Encoding recommendations
        if feature_types["categorical"]:
            # Use onehot for low cardinality, label for high cardinality
            high_cardinality_cols = []
            for col in feature_types["categorical"]:
                # This would need the actual dataframe to count unique values
                # For now, default to onehot
                pass
            recommendations["encoding"] = "onehot"
        
        # Feature engineering suggestions
        if feature_types["datetime"]:
            recommendations["feature_engineering"].append("extract_datetime_features")
        
        # Check for potential log transformation candidates
        if feature_types["numeric"]:
            recommendations["feature_engineering"].append("log_transform_skewed")
        
        return recommendations

