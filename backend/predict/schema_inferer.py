import pandas as pd
import numpy as np
from typing import List, Dict, Any, Optional
import json
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

class SchemaInferer:
    """Infers feature schema from various sources."""
    
    def __init__(self, model_manager):
        self.model_manager = model_manager
    
    def infer_schema(self) -> Dict[str, Any]:
        """Main method to infer schema with fallback hierarchy."""
        schema_result = {
            "features": [],
            "needs_manual_input": False,
            "inference_method": None
        }
        
        logger.info("Starting schema inference...")
        
        # Try metadata file first
        try:
            metadata_schema = self._infer_from_metadata()
            if metadata_schema:
                schema_result["features"] = metadata_schema
                schema_result["inference_method"] = "metadata"
                logger.info(f"Schema inferred from metadata: {len(metadata_schema)} features")
                return schema_result
        except Exception as e:
            logger.warning(f"Metadata inference failed: {e}")
        
        # Try pipeline introspection
        try:
            pipeline_schema = self._infer_from_pipeline()
            if pipeline_schema:
                schema_result["features"] = pipeline_schema
                schema_result["inference_method"] = "pipeline"
                logger.info(f"Schema inferred from pipeline: {len(pipeline_schema)} features")
                return schema_result
        except Exception as e:
            logger.warning(f"Pipeline inference failed: {e}")
        
        # Try heuristics
        try:
            heuristic_schema = self._infer_from_heuristics()
            if heuristic_schema:
                schema_result["features"] = heuristic_schema
                schema_result["inference_method"] = "heuristics"
                logger.info(f"Schema inferred from heuristics: {len(heuristic_schema)} features")
                return schema_result
        except Exception as e:
            logger.warning(f"Heuristic inference failed: {e}")
        
        # If all methods fail, require manual input
        logger.warning("All schema inference methods failed, requiring manual input")
        schema_result["needs_manual_input"] = True
        schema_result["inference_method"] = "manual_required"
        return schema_result
    
    def _infer_from_metadata(self) -> Optional[List[Dict[str, Any]]]:
        """Try to infer schema from uploaded metadata file."""
        if not self.model_manager.active_model_name:
            return None
        
        # Look for metadata files
        model_name = self.model_manager.active_model_name
        base_name = model_name.replace('.pkl', '').replace('.joblib', '').replace('.lgb', '')
        
        # Check multiple possible locations and names
        metadata_files = [
            f"{base_name}_metadata.csv",
            f"{base_name}_metadata.json",
            "metadata.csv",
            "metadata.json"
        ]
        
        # Also check in the upload directory root
        for metadata_file in metadata_files:
            metadata_path = self.model_manager.upload_dir / metadata_file
            if metadata_path.exists():
                logger.info(f"Found metadata file: {metadata_path}")
                try:
                    if metadata_file.endswith('.csv'):
                        parsed = self._parse_csv_metadata(metadata_path)
                    else:
                        parsed = self._parse_json_metadata(metadata_path)
                    if parsed:
                        return parsed
                except Exception as e:
                    logger.warning(f"Failed to parse metadata at {metadata_path}: {e}")
        
        # Check in the backend directory as well
        backend_dir = self.model_manager.upload_dir.parent
        for metadata_file in metadata_files:
            metadata_path = backend_dir / metadata_file
            if metadata_path.exists():
                logger.info(f"Found metadata file in backend dir: {metadata_path}")
                try:
                    if metadata_file.endswith('.csv'):
                        parsed = self._parse_csv_metadata(metadata_path)
                    else:
                        parsed = self._parse_json_metadata(metadata_path)
                    if parsed:
                        return parsed
                except Exception as e:
                    logger.warning(f"Failed to parse backend metadata at {metadata_path}: {e}")

        # NEW: Check in data/artifacts/<run_id>/metadata.json derived from model name
        try:
            # Extract run_id from filenames like automl_<run_id>_pipeline.pkl
            # Fallback: take the middle segment between first '_' and last '_'
            name_wo_ext = Path(model_name).stem
            run_id = None
            if name_wo_ext.startswith('automl_') and name_wo_ext.endswith('_pipeline'):
                run_id = name_wo_ext[len('automl_'):-len('_pipeline')]
            # If pattern didn't match, try to split and take the longest uuid-like token
            if not run_id:
                parts = name_wo_ext.split('_')
                if len(parts) >= 2:
                    run_id = parts[1]
            if run_id:
                artifacts_dir = Path('data') / 'artifacts' / run_id
                # Prefer metadata.json inside the run directory
                artifacts_metadata = artifacts_dir / 'metadata.json'
                if artifacts_metadata.exists():
                    logger.info(f"Found artifacts metadata: {artifacts_metadata}")
                    try:
                        parsed = self._parse_json_metadata(artifacts_metadata)
                        if parsed:
                            return parsed
                    except Exception as e:
                        logger.warning(f"Failed to parse artifacts metadata {artifacts_metadata}: {e}")
                # Some runs may store a config with feature info
                artifacts_config = artifacts_dir / 'config.json'
                if artifacts_config.exists():
                    logger.info(f"Found artifacts config: {artifacts_config}")
                    try:
                        parsed = self._parse_json_metadata(artifacts_config)
                        if parsed:
                            return parsed
                    except Exception as e:
                        logger.warning(f"Failed to parse artifacts config {artifacts_config}: {e}")
                # Fallback: use feature_importances.json to extract feature names
                feat_imp = artifacts_dir / 'feature_importances.json'
                if feat_imp.exists():
                    try:
                        with open(feat_imp, 'r') as f:
                            fi = json.load(f)
                        names = fi.get('features') or fi.get('feature_names') or []
                        if isinstance(names, list) and names:
                            # If the active model is a Pipeline, prefer original/base feature names
                            model = self.model_manager.active_model
                            if hasattr(model, 'steps') and isinstance(model.steps, list):
                                seen = set()
                                base_names: List[str] = []
                                for raw in names:
                                    n = str(raw)
                                    # collapse one-hot names like "foo_bar" -> "foo"
                                    base = n.split('_')[0] if ('_' in n) else n
                                    if base not in seen:
                                        seen.add(base)
                                        base_names.append(base)
                                names_to_use = base_names
                            else:
                                names_to_use = [str(n) for n in names]

                            features: List[Dict[str, Any]] = []
                            for n in names_to_use:
                                # Treat collapsed names as categorical if they originally appeared with one-hot variants
                                is_categorical = any(str(x).startswith(f"{n}_") for x in names) if '_' not in n else True
                                ftype = 'categorical' if is_categorical else 'numerical'
                                features.append({'name': n, 'type': ftype, 'values': []})
                            return features
                    except Exception as e:
                        logger.warning(f"Failed to parse feature_importances.json: {e}")
        except Exception as e:
            logger.warning(f"Artifacts metadata lookup failed: {e}")
        
        logger.info(f"No metadata files found for model: {model_name}")
        return None
    
    def _parse_csv_metadata(self, file_path: Path) -> List[Dict[str, Any]]:
        """Parse CSV metadata file."""
        df = pd.read_csv(file_path)
        features = []
        
        for _, row in df.iterrows():
            feature = {
                "name": str(row.get('feature_name', row.get('name', ''))),
                "type": str(row.get('feature_type', row.get('type', 'numerical'))).lower(),
                "values": []
            }
            
            # Parse categorical values if provided
            if 'values' in row and pd.notna(row['values']):
                values_str = str(row['values'])
                if values_str:
                    feature["values"] = [v.strip() for v in values_str.split(',')]
            
            features.append(feature)
        
        return features
    
    def _parse_json_metadata(self, file_path: Path) -> List[Dict[str, Any]]:
        """Parse JSON metadata file."""
        with open(file_path, 'r') as f:
            data = json.load(f)
        
        # Accept multiple shapes commonly used across runs
        # 1) Direct list of feature dicts
        if isinstance(data, list):
            return [
                {
                    "name": str(item.get('name') if isinstance(item, dict) else item),
                    "type": str(item.get('type', 'numerical') if isinstance(item, dict) else 'numerical').lower(),
                    "values": (item.get('values', []) if isinstance(item, dict) else [])
                }
                for item in data
            ]

        if isinstance(data, dict):
            # 2) { "features": [ { name, type, values? } ] }
            if 'features' in data and isinstance(data['features'], list):
                return [
                    {
                        "name": str(item.get('name', '')),
                        "type": str(item.get('type', 'numerical')).lower(),
                        "values": item.get('values', []) or []
                    }
                    for item in data['features']
                ]

            # 3) { "columns": [ { name, dtype? } ] } or similar
            if 'columns' in data and isinstance(data['columns'], list):
                return [
                    {
                        "name": str(col.get('name', '')),
                        "type": ('numerical' if str(col.get('dtype', '')).lower() in ['int', 'int64', 'float', 'float64', 'number'] else 'categorical'),
                        "values": []
                    }
                    for col in data['columns']
                ]

            # 4) { "dtypes": { col: dtype, ... } }
            if 'dtypes' in data and isinstance(data['dtypes'], dict):
                return [
                    {
                        "name": str(name),
                        "type": ('numerical' if str(dtype).lower() in ['int', 'int64', 'float', 'float64', 'number'] else 'categorical'),
                        "values": []
                    }
                    for name, dtype in data['dtypes'].items()
                ]

            # 5) { "input_features": [ "col1", ... ] }
            if 'input_features' in data and isinstance(data['input_features'], list):
                return [
                    {
                        "name": str(name),
                        "type": 'numerical',
                        "values": []
                    }
                    for name in data['input_features']
                ]

        raise ValueError("Invalid JSON metadata format")
    
    def _infer_from_pipeline(self) -> Optional[List[Dict[str, Any]]]:
        """Try to infer schema from sklearn pipeline or ColumnTransformer."""
        model = self.model_manager.active_model
        
        if hasattr(model, 'steps') and isinstance(model.steps, list):
            # Pipeline with steps - look for preprocessor step
            for name, step in model.steps:
                if name == 'preprocessor':
                    # Check if it's our custom DataPreprocessor
                    if hasattr(step, 'feature_names_') and step.feature_names_ is not None:
                        return self._extract_features_from_custom_preprocessor(step)
                    elif hasattr(step, 'get_feature_names_out'):
                        return self._extract_features_from_transformer(step)
                elif hasattr(step, 'get_feature_names_out'):
                    return self._extract_features_from_transformer(step)

            # Fallback: try to read feature names from the final estimator in the pipeline
            try:
                # Prefer a step explicitly named 'model', else take the last step
                named_steps = {n: s for n, s in model.steps}
                final_estimator = named_steps.get('model', model.steps[-1][1] if model.steps else None)
                if final_estimator is not None and hasattr(final_estimator, 'feature_names_in_'):
                    fn = [str(x) for x in list(final_estimator.feature_names_in_)]
                    features: List[Dict[str, Any]] = []
                    for name in fn:
                        if any(indicator in name.lower() for indicator in ['cat', 'category', 'label', 'type', 'class']):
                            feature_type = "categorical"
                        else:
                            feature_type = "numerical"
                        features.append({
                            "name": name,
                            "type": feature_type,
                            "values": []
                        })
                    return features
            except Exception as e:
                logger.warning(f"Failed pipeline estimator feature inference: {e}")
        
        elif hasattr(model, 'transformers_') and hasattr(model, 'get_feature_names_out'):
            # ColumnTransformer
            return self._extract_features_from_transformer(model)
        
        # If pipeline has get_feature_names_out directly
        elif hasattr(model, 'get_feature_names_out'):
            return self._extract_features_from_transformer(model)
        
        return None
    
    def _extract_features_from_custom_preprocessor(self, preprocessor) -> List[Dict[str, Any]]:
        """Extract original input feature order by collapsing transformed names."""
        try:
            transformed_names = list(preprocessor.feature_names_ or [])
            base_order: List[str] = []
            seen = set()
            for n in transformed_names:
                n = str(n)
                base = n.split('_')[0] if ('_' in n) else n
                if base not in seen:
                    seen.add(base)
                    base_order.append(base)
            features: List[Dict[str, Any]] = []
            for name in base_order:
                # Treat names that had one-hot expansions as categorical; numerical otherwise
                had_expansion = any(str(t).startswith(f"{name}_") for t in transformed_names)
                feature_type = 'categorical' if had_expansion else 'numerical'
                features.append({
                    'name': name,
                    'type': feature_type,
                    'values': []
                })
            return features
        except Exception as e:
            logger.warning(f"Failed to extract features from custom preprocessor: {e}")
            return None
    
    def _infer_original_features_from_preprocessor(self, preprocessor) -> List[str]:
        """Deprecated: replaced by _extract_features_from_custom_preprocessor collapsing order."""
        try:
            transformed_names = list(preprocessor.feature_names_ or [])
            base_order: List[str] = []
            seen = set()
            for n in transformed_names:
                n = str(n)
                base = n.split('_')[0] if ('_' in n) else n
                if base not in seen:
                    seen.add(base)
                    base_order.append(base)
            return base_order
        except Exception:
            return []
    
    def _extract_features_from_transformer(self, transformer) -> List[Dict[str, Any]]:
        """Extract feature information from sklearn transformer."""
        try:
            feature_names = transformer.get_feature_names_out()
            features = []
            
            for name in feature_names:
                # Basic heuristic: if name contains categorical indicators
                if any(indicator in name.lower() for indicator in ['cat', 'category', 'label']):
                    feature_type = "categorical"
                else:
                    feature_type = "numerical"
                
                features.append({
                    "name": name,
                    "type": feature_type,
                    "values": []
                })
            
            return features
        except Exception as e:
            logger.warning(f"Failed to extract features from transformer: {e}")
            return None
    
    def _infer_from_heuristics(self) -> Optional[List[Dict[str, Any]]]:
        """Use heuristics to infer feature types."""
        model = self.model_manager.active_model
        
        # Try to get feature names from model
        feature_names = None
        
        # Handle LightGBM models
        if hasattr(model, 'predict') and hasattr(model, 'num_trees'):
            # LightGBM Booster
            try:
                feature_names = model.feature_name()
                logger.info(f"LightGBM feature_name() returned: {feature_names}")
                
                if not feature_names or len(feature_names) == 0:
                    # Fallback to num_feature
                    n_features = model.num_feature()
                    feature_names = [f"feature_{i}" for i in range(n_features)]
                    logger.info(f"Using fallback feature names: {feature_names}")
                else:
                    logger.info(f"Using LightGBM feature names: {feature_names}")
            except Exception as e:
                logger.warning(f"Failed to get LightGBM feature names: {e}")
                # Fallback to num_feature
                try:
                    n_features = model.num_feature()
                    feature_names = [f"feature_{i}" for i in range(n_features)]
                    logger.info(f"Using fallback feature names after error: {feature_names}")
                except Exception as e2:
                    logger.error(f"Failed to get num_feature as well: {e2}")
                    return None
        
        # Handle sklearn-style models
        elif hasattr(model, 'feature_names_in_'):
            feature_names = model.feature_names_in_.tolist()
        elif hasattr(model, 'feature_importances_'):
            n_features = len(model.feature_importances_)
            feature_names = [f"feature_{i}" for i in range(n_features)]
        
        if not feature_names:
            return None
        
        features = []
        for name in feature_names:
            # Heuristic: if feature name suggests categorical
            if any(indicator in name.lower() for indicator in ['cat', 'category', 'label', 'type', 'class']):
                feature_type = "categorical"
            else:
                feature_type = "numerical"
            
            features.append({
                "name": name,
                "type": feature_type,
                "values": []
            })
        
        return features
    
    def update_schema_manual(self, manual_schema: List[Dict[str, Any]]) -> bool:
        """Update schema with manual input from user."""
        try:
            # Validate schema format
            for feature in manual_schema:
                if not all(key in feature for key in ['name', 'type']):
                    raise ValueError("Each feature must have 'name' and 'type'")
                if feature['type'] not in ['categorical', 'numerical']:
                    raise ValueError("Feature type must be 'categorical' or 'numerical'")
            
            # Store the manual schema (could be saved to file or kept in memory)
            self._manual_schema = manual_schema
            return True
        except Exception as e:
            logger.error(f"Failed to update manual schema: {e}")
            return False
    
    def get_manual_schema(self) -> Optional[List[Dict[str, Any]]]:
        """Get manually provided schema if available."""
        return getattr(self, '_manual_schema', None)

