import joblib
import json
import os
from datetime import datetime
import uuid

class ModelRegistry:
    """
    Handles saving and loading of models, preprocessors, and configurations
    """
    
    def __init__(self, artifacts_dir: str = "data/artifacts"):
        self.artifacts_dir = artifacts_dir
        os.makedirs(artifacts_dir, exist_ok=True)
    
    def save_run(self, pipeline, config: dict, metrics: dict, feature_importances: dict = None, 
                 confusion_matrix: list = None, run_id: str = None):
        """
        Save a complete training run with all artifacts
        """
        if run_id is None:
            run_id = str(uuid.uuid4())
        
        # Create run directory
        run_dir = os.path.join(self.artifacts_dir, run_id)
        os.makedirs(run_dir, exist_ok=True)
        
        # Save pipeline (includes preprocessor and model)
        pipeline_path = os.path.join(run_dir, "pipeline.pkl")
        joblib.dump(pipeline, pipeline_path)

        # Additionally persist scaler/encoder if available on preprocessor
        try:
            preprocessor = getattr(pipeline, 'named_steps', {}).get('preprocessor')
            if preprocessor is not None:
                if getattr(preprocessor, 'scaler', None) is not None:
                    scaler_path = os.path.join(run_dir, 'scaler.joblib')
                    joblib.dump(preprocessor.scaler, scaler_path)
                if getattr(preprocessor, 'encoder', None) is not None:
                    encoder_path = os.path.join(run_dir, 'encoder.joblib')
                    joblib.dump(preprocessor.encoder, encoder_path)
        except Exception:
            # Non-fatal: scaler/encoder are optional and also embedded in pipeline
            pass
        
        # Save configuration
        config_path = os.path.join(run_dir, "config.json")
        with open(config_path, 'w') as f:
            json.dump(config, f, indent=2)
        
        # Save metrics
        metrics_path = os.path.join(run_dir, "metrics.json")
        with open(metrics_path, 'w') as f:
            json.dump(metrics, f, indent=2)
        
        # Save feature importances if available
        if feature_importances:
            importance_path = os.path.join(run_dir, "feature_importances.json")
            with open(importance_path, 'w') as f:
                json.dump(feature_importances, f, indent=2)
        
        # Save confusion matrix if available
        if confusion_matrix:
            cm_path = os.path.join(run_dir, "confusion_matrix.json")
            with open(cm_path, 'w') as f:
                json.dump(confusion_matrix, f, indent=2)
        
        # Create run metadata
        base_name = os.path.basename(self.artifacts_dir.rstrip('/\\')) or 'artifacts'
        metadata = {
            "run_id": run_id,
            "created_at": datetime.now().isoformat(),
            "config": config,
            "metrics": metrics,
            "artifacts": {
                "pipeline": f"{base_name}/{run_id}/pipeline.pkl",
                "config": f"{base_name}/{run_id}/config.json",
                "metrics": f"{base_name}/{run_id}/metrics.json"
            }
        }
        
        if feature_importances:
            metadata["artifacts"]["feature_importances"] = f"{base_name}/{run_id}/feature_importances.json"
        
        if confusion_matrix:
            metadata["artifacts"]["confusion_matrix"] = f"{base_name}/{run_id}/confusion_matrix.json"

        # Attach scaler/encoder if saved
        scaler_file = os.path.join(run_dir, 'scaler.joblib')
        if os.path.exists(scaler_file):
            metadata["artifacts"]["scaler"] = f"{base_name}/{run_id}/scaler.joblib"
        encoder_file = os.path.join(run_dir, 'encoder.joblib')
        if os.path.exists(encoder_file):
            metadata["artifacts"]["encoder"] = f"{base_name}/{run_id}/encoder.joblib"
        
        # Save metadata
        metadata_path = os.path.join(run_dir, "metadata.json")
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        return run_id, metadata
    
    def load_pipeline(self, run_id: str):
        """
        Load a saved pipeline
        """
        pipeline_path = os.path.join(self.artifacts_dir, run_id, "pipeline.pkl")
        if not os.path.exists(pipeline_path):
            raise FileNotFoundError(f"Pipeline not found for run {run_id}")
        
        return joblib.load(pipeline_path)
    
    def load_metadata(self, run_id: str):
        """
        Load run metadata
        """
        metadata_path = os.path.join(self.artifacts_dir, run_id, "metadata.json")
        if not os.path.exists(metadata_path):
            raise FileNotFoundError(f"Metadata not found for run {run_id}")
        
        with open(metadata_path, 'r') as f:
            return json.load(f)
    
    def list_runs(self):
        """
        List all available runs
        """
        runs = []
        for run_dir in os.listdir(self.artifacts_dir):
            run_path = os.path.join(self.artifacts_dir, run_dir)
            if os.path.isdir(run_path):
                metadata_path = os.path.join(run_path, "metadata.json")
                if os.path.exists(metadata_path):
                    try:
                        with open(metadata_path, 'r') as f:
                            metadata = json.load(f)
                        runs.append(metadata)
                    except:
                        continue
        
        # Sort by creation date (newest first)
        runs.sort(key=lambda x: x.get('created_at', ''), reverse=True)
        return runs
    
    def get_run_artifacts(self, run_id: str):
        """
        Get list of available artifacts for a run
        """
        run_dir = os.path.join(self.artifacts_dir, run_id)
        if not os.path.exists(run_dir):
            return []
        
        artifacts = []
        for file in os.listdir(run_dir):
            if file.endswith(('.pkl', '.json')):
                artifacts.append({
                    'name': file,
                    'path': f"artifacts/{run_id}/{file}",
                    'size': os.path.getsize(os.path.join(run_dir, file))
                })
        
        return artifacts

