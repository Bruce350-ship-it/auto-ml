import pandas as pd
import numpy as np
from typing import List, Dict, Any, Optional, Union
import logging
from .schema_inferer import SchemaInferer

logger = logging.getLogger(__name__)

class Predictor:
    """Handles preprocessing and model prediction."""
    
    def __init__(self, model_manager):
        self.model_manager = model_manager
        self._schema_inferer: Optional[SchemaInferer] = None

    def _get_schema_inferer(self) -> SchemaInferer:
        if self._schema_inferer is None:
            self._schema_inferer = SchemaInferer(self.model_manager)
        return self._schema_inferer

    def _align_to_expected_order(self, df: pd.DataFrame, is_pipeline: bool) -> pd.DataFrame:
        """Align DataFrame column order to what the model expects."""
        aligned = df
        model = self.model_manager.active_model
        if is_pipeline:
            # Prefer preprocessor.feature_names_ collapse to base order
            try:
                if hasattr(model, 'steps'):
                    for name, step in model.steps:
                        if name == 'preprocessor' and hasattr(step, 'feature_names_') and step.feature_names_ is not None:
                            transformed = [str(n) for n in list(step.feature_names_)]
                            base_order: List[str] = []
                            seen = set()
                            for n in transformed:
                                base = n.split('_')[0] if ('_' in n) else n
                                if base not in seen:
                                    seen.add(base)
                                    base_order.append(base)
                            present = [c for c in base_order if c in aligned.columns]
                            if present:
                                aligned = aligned[present]
                            return aligned
            except Exception:
                pass
            # Fallback to schema order if available
            try:
                schema = self._get_schema_inferer().infer_schema()
                names = [f.get('name') for f in schema.get('features', []) if isinstance(f, dict) and 'name' in f]
                present = [c for c in names if c in aligned.columns]
                if present:
                    aligned = aligned[present]
            except Exception:
                pass
        else:
            if hasattr(model, 'feature_names_in_'):
                expected = list(model.feature_names_in_)
                missing = [c for c in expected if c not in aligned.columns]
                if missing:
                    raise ValueError(f"Missing required features: {missing}")
                aligned = aligned[expected]
        return aligned
    
    def predict(self, input_rows: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Make predictions on input rows."""
        if not self.model_manager.is_model_loaded():
            return {"error": "No model loaded"}
        
        try:
            # Convert input to DataFrame
            df = pd.DataFrame(input_rows)

            # Collapse one-hot-like inputs to base categorical columns for Pipeline models
            model = self.model_manager.active_model
            if hasattr(model, 'steps') and isinstance(getattr(model, 'steps'), list):
                encoded_cols = [c for c in df.columns if isinstance(c, str) and ('_' in c)]
                if encoded_cols:
                    base_to_cols: Dict[str, List[str]] = {}
                    for col in encoded_cols:
                        base = col.split('_')[0]
                        base_to_cols.setdefault(base, []).append(col)
                    collapsed = df.copy()
                    for base, cols in base_to_cols.items():
                        chosen: List[Optional[str]] = []
                        sub = collapsed[cols].astype(str).fillna('')
                        for _, row in sub.iterrows():
                            selected: Optional[str] = None
                            for col in cols:
                                raw = str(row[col]).strip().lower()
                                suffix = col.split('_', 1)[1] if '_' in col else col
                                if raw in ('1', 'true', 'yes'):
                                    selected = suffix
                                    break
                                if raw and raw not in ('0', 'false', 'no', 'nan', 'none', 'null'):
                                    selected = suffix
                                    break
                            chosen.append(selected)
                        collapsed[base] = chosen
                        collapsed.drop(columns=cols, inplace=True, errors='ignore')
                    df = collapsed
            
            # Apply preprocessing if available
            processed_df = self._apply_preprocessing(df)

            # Align column order to expected training order
            is_pipeline = hasattr(self.model_manager.active_model, 'steps') and isinstance(getattr(self.model_manager.active_model, 'steps'), list)
            processed_df = self._align_to_expected_order(processed_df, is_pipeline=is_pipeline)
            
            # Make predictions
            predictions = self._make_predictions(processed_df)
            
            # Get probabilities if available
            probabilities = self._get_probabilities(processed_df)
            
            # Get class labels if available
            class_labels = self._get_class_labels()
            
            result = {
                "predictions": predictions.tolist() if hasattr(predictions, 'tolist') else predictions,
                "probabilities": probabilities,
                "classes": class_labels,
                "n_samples": len(input_rows)
            }
            
            logger.info(f"Successfully made predictions for {len(input_rows)} samples")
            return result
            
        except Exception as e:
            logger.error(f"Prediction failed: {str(e)}")
            return {"error": f"Prediction failed: {str(e)}"}
    
    def _apply_preprocessing(self, df: pd.DataFrame) -> pd.DataFrame:
        """Apply scaling and encoding if available."""
        processed_df = df.copy()
        model = self.model_manager.active_model

        # If active model is an sklearn Pipeline, it will handle preprocessing internally.
        # In that case, skip applying external scaler/encoder to avoid double-transforming.
        if hasattr(model, 'steps') and isinstance(getattr(model, 'steps'), list):
            return processed_df
        
        # Apply scaling if scaler is available (only for bare estimators)
        if self.model_manager.active_scaler is not None:
            try:
                # Handle different scaler types
                if hasattr(self.model_manager.active_scaler, 'transform'):
                    processed_df = pd.DataFrame(
                        self.model_manager.active_scaler.transform(processed_df),
                        columns=processed_df.columns,
                        index=processed_df.index
                    )
                    logger.info("Applied scaling transformation")
                else:
                    logger.warning("Scaler does not have transform method")
            except Exception as e:
                logger.error(f"Scaling failed: {e}")
                raise
        
        # Apply encoding if encoder is available (only for bare estimators)
        if self.model_manager.active_encoder is not None:
            try:
                # Handle different encoder types
                if hasattr(self.model_manager.active_encoder, 'transform'):
                    processed_df = pd.DataFrame(
                        self.model_manager.active_encoder.transform(processed_df),
                        columns=processed_df.columns,
                        index=processed_df.index
                    )
                    logger.info("Applied encoding transformation")
                else:
                    logger.warning("Encoder does not have transform method")
            except Exception as e:
                logger.error(f"Encoding failed: {e}")
                raise
        
        return processed_df
    
    def _make_predictions(self, df: pd.DataFrame) -> np.ndarray:
        """Make predictions using the loaded model."""
        model = self.model_manager.active_model
        
        # Handle LightGBM models
        if hasattr(model, 'predict') and hasattr(model, 'num_trees'):
            # LightGBM Booster
            predictions = model.predict(df.values)
            # Convert probabilities to class predictions for classification
            if len(predictions.shape) > 1 and predictions.shape[1] > 1:
                predictions = np.argmax(predictions, axis=1)
            return predictions
        elif hasattr(model, 'predict'):
            # For sklearn Pipeline, the pipeline will handle preprocessing internally
            # For bare estimators, align columns to training order if available
            aligned_df = df
            if not (hasattr(model, 'steps') and isinstance(getattr(model, 'steps'), list)):
                # Bare estimator: reorder/align columns to feature_names_in_ if present
                if hasattr(model, 'feature_names_in_'):
                    expected = list(model.feature_names_in_)
                    missing = [c for c in expected if c not in aligned_df.columns]
                    if missing:
                        raise ValueError(f"Missing required features: {missing}")
                    # Extra columns are ignored by selecting only expected
                    aligned_df = aligned_df[expected]
            predictions = model.predict(aligned_df)
            return predictions
        else:
            raise ValueError("Model does not have predict method")
    
    def _get_probabilities(self, df: pd.DataFrame) -> Optional[List[List[float]]]:
        """Get prediction probabilities if available."""
        model = self.model_manager.active_model
        
        # Handle LightGBM models
        if hasattr(model, 'predict') and hasattr(model, 'num_trees'):
            try:
                # LightGBM Booster - predict returns probabilities for classification
                probabilities = model.predict(df.values)
                # Ensure it's 2D array
                if len(probabilities.shape) == 1:
                    # Binary classification - convert to 2D
                    probabilities = np.column_stack([1 - probabilities, probabilities])
                return probabilities.tolist()
            except Exception as e:
                logger.warning(f"Could not get LightGBM probabilities: {e}")
                return None
        elif hasattr(model, 'predict_proba'):
            try:
                aligned_df = df
                if not (hasattr(model, 'steps') and isinstance(getattr(model, 'steps'), list)):
                    if hasattr(model, 'feature_names_in_'):
                        expected = list(model.feature_names_in_)
                        missing = [c for c in aligned_df.columns if c not in expected]
                        # Only reorder/select expected columns; ignore extras
                        aligned_df = aligned_df[[c for c in expected if c in aligned_df.columns]]
                probabilities = model.predict_proba(aligned_df)
                # Convert to list of lists for JSON serialization
                if hasattr(probabilities, 'tolist'):
                    return probabilities.tolist()
                else:
                    return probabilities
            except Exception as e:
                logger.warning(f"Could not get probabilities: {e}")
                return None
        else:
            logger.info("Model does not support probability predictions")
            return None
    
    def _get_class_labels(self) -> Optional[List[str]]:
        """Get class labels if available."""
        model = self.model_manager.active_model
        
        # Handle LightGBM models
        if hasattr(model, 'predict') and hasattr(model, 'num_trees'):
            # LightGBM Booster - try to get class labels from model
            if hasattr(model, 'class_name_'):
                return model.class_name_
            elif hasattr(model, 'label'):
                return model.label
            else:
                # Default class labels for binary/multiclass
                num_classes = getattr(model, 'num_class', 2)
                if num_classes == 2:
                    return ['class_0', 'class_1']
                else:
                    return [f'class_{i}' for i in range(num_classes)]
        
        # Try different ways to get class labels for sklearn models
        if hasattr(model, 'classes_'):
            return model.classes_.tolist() if hasattr(model.classes_, 'tolist') else list(model.classes_)
        elif hasattr(model, 'classes'):
            return model.classes.tolist() if hasattr(model.classes, 'tolist') else list(model.classes)
        else:
            # For regression models or models without explicit classes
            return None
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the current model's prediction capabilities."""
        if not self.model_manager.is_model_loaded():
            return {"error": "No model loaded"}
        
        model = self.model_manager.active_model
        info = {
            "model_type": type(model).__name__,
            "has_predict": hasattr(model, 'predict'),
            "has_predict_proba": hasattr(model, 'predict_proba'),
            "has_scaler": self.model_manager.active_scaler is not None,
            "has_encoder": self.model_manager.active_encoder is not None
        }
        
        # Get feature information
        if hasattr(model, 'feature_names_in_'):
            info["feature_names"] = model.feature_names_in_.tolist()
        elif hasattr(model, 'n_features_in_'):
            info["n_features"] = model.n_features_in_
        elif hasattr(model, 'feature_name') and hasattr(model, 'num_trees'):
            # LightGBM Booster
            if model.feature_name():
                info["feature_names"] = model.feature_name()
            if hasattr(model, 'num_feature'):
                info["n_features"] = model.num_feature()
        
        # Get class information
        class_labels = self._get_class_labels()
        if class_labels:
            info["classes"] = class_labels
            info["n_classes"] = len(class_labels)
        
        return info

