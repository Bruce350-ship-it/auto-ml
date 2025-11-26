import os
import joblib
import pickle
from typing import Dict, List, Optional, Any
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

class ModelManager:
    """Manages model loading, storage, and switching functionality."""
    
    def __init__(self, upload_dir: str = "data"):
        self.upload_dir = Path(upload_dir)
        self.models_dir = self.upload_dir / "models"
        self.scalers_dir = self.upload_dir / "scalers"
        self.encoders_dir = self.upload_dir / "encoders"
        
        # Ensure directories exist
        self.models_dir.mkdir(parents=True, exist_ok=True)
        self.scalers_dir.mkdir(parents=True, exist_ok=True)
        self.encoders_dir.mkdir(parents=True, exist_ok=True)
        
        # Active model state
        self.active_model = None
        self.active_scaler = None
        self.active_encoder = None
        self.active_model_name = None
        
    def save_model_file(self, file_content: bytes, filename: str, file_type: str) -> str:
        """Save uploaded model file to appropriate directory."""
        if file_type == "model":
            save_path = self.models_dir / filename
        elif file_type == "scaler":
            save_path = self.scalers_dir / filename
        elif file_type == "encoder":
            save_path = self.encoders_dir / filename
        else:
            raise ValueError(f"Invalid file type: {file_type}")
        
        with open(save_path, 'wb') as f:
            f.write(file_content)
        
        logger.info(f"Saved {file_type} file: {filename}")
        return str(save_path)
    
    def load_model(self, model_name: str) -> bool:
        """Load a model and its associated scaler/encoder if available."""
        try:
            model_path = self.models_dir / model_name
            if not model_path.exists():
                raise FileNotFoundError(f"Model file not found: {model_name}")
            
            # Load model
            if model_name.endswith('.joblib'):
                self.active_model = joblib.load(model_path)
            elif model_name.endswith('.lgb'):
                # Load LightGBM model with enhanced feature name handling
                import lightgbm as lgb
                self.active_model = lgb.Booster(model_file=str(model_path))
                
                # Ensure feature names are available
                try:
                    feature_names = self.active_model.feature_name()
                    if not feature_names or len(feature_names) == 0:
                        # Fallback: create feature names from num_feature
                        n_features = self.active_model.num_feature()
                        feature_names = [f"feature_{i}" for i in range(n_features)]
                        logger.warning(f"LightGBM model has no feature names, using fallback: {feature_names}")
                    else:
                        logger.info(f"LightGBM model loaded with feature names: {feature_names}")
                except Exception as e:
                    logger.warning(f"Could not get LightGBM feature names: {e}")
                    # Fallback: create feature names from num_feature
                    n_features = self.active_model.num_feature()
                    feature_names = [f"feature_{i}" for i in range(n_features)]
                    logger.info(f"Using fallback feature names: {feature_names}")
            else:
                # Try joblib first (for sklearn models), then pickle
                try:
                    self.active_model = joblib.load(model_path)
                except Exception as e:
                    logger.warning(f"Joblib load failed, trying pickle: {e}")
                    with open(model_path, 'rb') as f:
                        self.active_model = pickle.load(f)
            
            self.active_model_name = model_name
            
            # Try to load associated scaler
            scaler_name = model_name.replace('.pkl', '_scaler.pkl').replace('.joblib', '_scaler.joblib').replace('.lgb', '_scaler.joblib')
            scaler_path = self.scalers_dir / scaler_name
            if scaler_path.exists():
                if scaler_name.endswith('.joblib'):
                    self.active_scaler = joblib.load(scaler_path)
                else:
                    with open(scaler_path, 'rb') as f:
                        self.active_scaler = pickle.load(f)
                logger.info(f"Loaded scaler: {scaler_name}")
            else:
                self.active_scaler = None
            
            # Try to load associated encoder
            encoder_name = model_name.replace('.pkl', '_encoder.pkl').replace('.joblib', '_encoder.joblib').replace('.lgb', '_encoder.joblib')
            encoder_path = self.encoders_dir / encoder_name
            if encoder_path.exists():
                if encoder_name.endswith('.joblib'):
                    self.active_encoder = joblib.load(encoder_path)
                else:
                    with open(encoder_path, 'rb') as f:
                        self.active_encoder = pickle.load(f)
                logger.info(f"Loaded encoder: {encoder_name}")
            else:
                self.active_encoder = None
            
            logger.info(f"Successfully loaded model: {model_name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to load model {model_name}: {str(e)}")
            self.active_model = None
            self.active_scaler = None
            self.active_encoder = None
            self.active_model_name = None
            return False
    
    def get_available_models(self) -> List[str]:
        """Get list of available model files."""
        models = []
        for ext in ['.pkl', '.joblib', '.pickle', '.lgb']:
            models.extend([f.name for f in self.models_dir.glob(f'*{ext}')])
        return sorted(models)
    
    def get_active_model_info(self) -> Dict[str, Any]:
        """Get information about the currently active model."""
        if not self.active_model:
            return {"active": False}
        
        info = {
            "active": True,
            "model_name": self.active_model_name,
            "has_scaler": self.active_scaler is not None,
            "has_encoder": self.active_encoder is not None,
            "model_type": type(self.active_model).__name__
        }
        
        # Try to get feature names if available
        if hasattr(self.active_model, 'feature_names_in_'):
            info["feature_names"] = self.active_model.feature_names_in_.tolist()
        elif hasattr(self.active_model, 'feature_importances_'):
            info["n_features"] = len(self.active_model.feature_importances_)
        elif hasattr(self.active_model, 'feature_name') and hasattr(self.active_model, 'num_trees'):
            # LightGBM Booster
            if self.active_model.feature_name():
                info["feature_names"] = self.active_model.feature_name()
            if hasattr(self.active_model, 'num_feature'):
                info["n_features"] = self.active_model.num_feature()
        
        return info
    
    def is_model_loaded(self) -> bool:
        """Check if a model is currently loaded."""
        return self.active_model is not None

