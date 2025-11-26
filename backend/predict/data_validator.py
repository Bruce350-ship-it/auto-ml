import pandas as pd
import numpy as np
from typing import List, Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)

class DataValidator:
    """Validates input data against inferred schema."""
    
    def __init__(self):
        self.schema = None
    
    def set_schema(self, schema: List[Dict[str, Any]]):
        """Set the schema to validate against."""
        self.schema = schema
    
    def validate_input_rows(self, rows: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Validate a list of input rows against the schema."""
        if not self.schema:
            return {"valid": False, "error": "No schema set for validation"}
        
        validation_result = {
            "valid": True,
            "errors": [],
            "warnings": [],
            "processed_rows": []
        }
        
        # Get required feature names from schema
        required_features = {feature["name"] for feature in self.schema}
        schema_dict = {feature["name"]: feature for feature in self.schema}
        
        for i, row in enumerate(rows):
            row_validation = self._validate_single_row(row, required_features, schema_dict, i)
            
            if not row_validation["valid"]:
                validation_result["valid"] = False
                validation_result["errors"].extend(row_validation["errors"])
            else:
                validation_result["processed_rows"].append(row_validation["processed_row"])
            
            if row_validation["warnings"]:
                validation_result["warnings"].extend(row_validation["warnings"])
        
        return validation_result
    
    def _validate_single_row(self, row: Dict[str, Any], required_features: set, 
                           schema_dict: Dict[str, Dict], row_index: int) -> Dict[str, Any]:
        """Validate a single input row."""
        result = {
            "valid": True,
            "errors": [],
            "warnings": [],
            "processed_row": {}
        }
        
        # Check for missing required features
        missing_features = required_features - set(row.keys())
        if missing_features:
            result["valid"] = False
            result["errors"].append(f"Row {row_index}: Missing required features: {', '.join(missing_features)}")
            return result
        
        # Check for extra features
        extra_features = set(row.keys()) - required_features
        if extra_features:
            result["warnings"].append(f"Row {row_index}: Extra features will be ignored: {', '.join(extra_features)}")
        
        # Validate and convert each feature
        for feature_name, feature_schema in schema_dict.items():
            if feature_name not in row:
                continue
            
            value = row[feature_name]
            feature_validation = self._validate_feature(value, feature_schema, feature_name, row_index)
            
            if not feature_validation["valid"]:
                result["valid"] = False
                result["errors"].extend(feature_validation["errors"])
            else:
                result["processed_row"][feature_name] = feature_validation["converted_value"]
            
            if feature_validation["warnings"]:
                result["warnings"].extend(feature_validation["warnings"])
        
        return result
    
    def _validate_feature(self, value: Any, feature_schema: Dict[str, Any], 
                         feature_name: str, row_index: int) -> Dict[str, Any]:
        """Validate a single feature value."""
        result = {
            "valid": True,
            "errors": [],
            "warnings": [],
            "converted_value": None
        }
        
        feature_type = feature_schema["type"]
        
        # Handle None/NaN values
        if value is None or (isinstance(value, float) and np.isnan(value)):
            result["errors"].append(f"Row {row_index}, Feature '{feature_name}': Value cannot be null")
            result["valid"] = False
            return result
        
        # Convert to string for processing
        str_value = str(value).strip()
        
        if feature_type == "numerical":
            try:
                # Try to convert to float
                converted_value = float(str_value)
                result["converted_value"] = converted_value
            except ValueError:
                result["valid"] = False
                result["errors"].append(f"Row {row_index}, Feature '{feature_name}': '{value}' is not a valid number")
        
        elif feature_type == "categorical":
            # Check if value is in allowed values (if specified)
            allowed_values = feature_schema.get("values", [])
            if allowed_values and str_value not in allowed_values:
                result["warnings"].append(f"Row {row_index}, Feature '{feature_name}': '{value}' not in known categories {allowed_values}")
            
            result["converted_value"] = str_value
        
        return result
    
    def get_schema_summary(self) -> Dict[str, Any]:
        """Get a summary of the current schema."""
        if not self.schema:
            return {"error": "No schema set"}
        
        summary = {
            "total_features": len(self.schema),
            "numerical_features": [],
            "categorical_features": [],
            "features_with_values": []
        }
        
        for feature in self.schema:
            if feature["type"] == "numerical":
                summary["numerical_features"].append(feature["name"])
            else:
                summary["categorical_features"].append(feature["name"])
                if feature.get("values"):
                    summary["features_with_values"].append({
                        "name": feature["name"],
                        "values": feature["values"]
                    })
        
        return summary


