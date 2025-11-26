from fastapi import FastAPI, UploadFile, File, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import os
import uuid
import pandas as pd
import json
import asyncio
import sys
from io import StringIO
import traceback
from contextlib import redirect_stdout
import matplotlib

import helpers.date_helper
import helpers.file_helper
import helpers.string_helper
import helpers.validation_helper
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
import io
import base64


# Base directories
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')
UPLOADS_DIR = os.path.join(DATA_DIR, 'uploads')
PROCESSED_DIR = os.path.join(DATA_DIR, 'processed')
MODELS_DIR = os.path.join(DATA_DIR, 'models')
SCALERS_DIR = os.path.join(DATA_DIR, 'scalers')
ENCODERS_DIR = os.path.join(DATA_DIR, 'encoders')

os.makedirs(UPLOADS_DIR, exist_ok=True)
os.makedirs(PROCESSED_DIR, exist_ok=True)
os.makedirs(MODELS_DIR, exist_ok=True)
os.makedirs(SCALERS_DIR, exist_ok=True)
os.makedirs(ENCODERS_DIR, exist_ok=True)


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


def _build_dataset_metadata(df: pd.DataFrame, file_path: str, filename: str):
    numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()
    categorical_cols = [c for c in df.columns if c not in numeric_cols]
    preview = df.head(20).to_dict(orient='records')
    potential_targets = df.columns.tolist()
    return {
        "file_id": str(uuid.uuid4()),
        "filename": filename,
        "file_path": file_path,
        "upload_time": "",
        "shape": {"rows": int(df.shape[0]), "columns": int(df.shape[1])},
        "columns": df.columns.tolist(),
        "column_types": {"numeric": numeric_cols, "categorical": categorical_cols},
        "potential_targets": potential_targets,
        "preview": preview,
    }


API_PREFIX = "/api"


@app.get(f"{API_PREFIX}/uploads")
def list_uploads():
    uploads = []
    if os.path.isdir(UPLOADS_DIR):
        for name in os.listdir(UPLOADS_DIR):
            if name.lower().endswith('.csv'):
                uploads.append({
                    "filename": name,
                    "path": os.path.join(UPLOADS_DIR, name).replace('\\', '/'),
                })
    return {"uploads": uploads}


@app.get(f"{API_PREFIX}/datasets/processed")
def list_processed():
    processed = []
    if os.path.isdir(PROCESSED_DIR):
        for name in os.listdir(PROCESSED_DIR):
            if name.lower().endswith('.csv'):
                processed.append({
                    "filename": name,
                    "path": os.path.join(PROCESSED_DIR, name).replace('\\', '/'),
                })
    return {"processed": processed}


@app.get(f"{API_PREFIX}/datasets/metadata")
def get_dataset_metadata(file_path: str = Query(..., alias="file_path")):
    norm = os.path.normpath(file_path)
    if not (norm.startswith(UPLOADS_DIR) or norm.startswith(PROCESSED_DIR)):
        norm = os.path.join(UPLOADS_DIR, os.path.basename(norm))

    if not os.path.isfile(norm):
        raise HTTPException(status_code=404, detail="File not found")

    try:
        df = pd.read_csv(norm)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read CSV: {e}")

    return _build_dataset_metadata(df, norm.replace('\\', '/'), os.path.basename(norm))


@app.post(f"{API_PREFIX}/automl/upload")
async def upload_dataset(file: UploadFile = File(...)):
    if not file.filename.lower().endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files are supported")

    safe_name = f"{uuid.uuid4()}_{os.path.basename(file.filename)}"
    dest_path = os.path.join(UPLOADS_DIR, safe_name)
    try:
        content = await file.read()
        with open(dest_path, 'wb') as f:
            f.write(content)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {e}")

    try:
        df = pd.read_csv(dest_path)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read CSV after upload: {e}")

    return _build_dataset_metadata(df, dest_path.replace('\\', '/'), os.path.basename(dest_path))


@app.post(f"{API_PREFIX}/automl/analyze")
async def analyze_dataset_endpoint(request: dict):
    """
    Analyze dataset and return problem type, recommendations, etc.
    """
    file_path = request.get('file_path')
    target_column = request.get('target_column')
    
    if not file_path or not target_column:
        raise HTTPException(status_code=400, detail="Missing file_path or target_column")
    
    # Normalize path
    norm = os.path.normpath(file_path)
    if not (norm.startswith(UPLOADS_DIR) or norm.startswith(PROCESSED_DIR)):
        norm = os.path.join(UPLOADS_DIR, os.path.basename(norm))
    
    if not os.path.isfile(norm):
        raise HTTPException(status_code=404, detail=f"File not found: {file_path}")
    
    try:
        from core.automl import AutoMLAnalyzer
        analyzer = AutoMLAnalyzer()
        analysis = analyzer.analyze_dataset(norm, target_column)
        return analysis
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@app.post(f"{API_PREFIX}/automl/export/{{run_id}}")
async def export_model_to_prediction(run_id: str):
    """
    Export a trained model to the prediction module
    """
    import shutil
    
    # Source model path - handle both filename and UUID
    # If run_id already ends with .pkl, use it as is; otherwise append .pkl
    if run_id.endswith('.pkl'):
        source_path = os.path.join(MODELS_DIR, run_id)
    else:
        source_path = os.path.join(MODELS_DIR, f"{run_id}.pkl")
    
    if not os.path.isfile(source_path):
        raise HTTPException(status_code=404, detail=f"Model not found: {run_id}")
    
    try:
        # The prediction module expects models in the same MODELS_DIR
        # Since they're already there, we just need to confirm the model exists
        # and return the path for the frontend to load
        
        return {
            "status": "success",
            "message": "Model ready for prediction",
            "model_path": source_path.replace('\\', '/'),
            "run_id": run_id
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}")


# WebSocket endpoint for notebook execution
@app.websocket("/ws/notebook")
async def notebook_websocket(websocket: WebSocket):
    print(f"[WS] Incoming notebook WebSocket connection from {websocket.client}")
    print(f"[WS] Headers: {websocket.headers}")
    
    try:
        await websocket.accept()
        print("[WS] ✅ Notebook WebSocket accepted and connected")
    except Exception as e:
        print(f"[WS] ❌ Failed to accept WebSocket: {e}")
        return
    
    try:
        while True:
            # Receive message from client
            print("[WS] Waiting for message...")
            data = await websocket.receive_text()
            message = json.loads(data)
            
            msg_type = message.get('type')
            
            # Handle different message types
            if msg_type == 'load_dataset':
                # Load dataset into notebook session as 'df'
                file_path = message.get('file_path')
                print(f"[WS] Loading dataset into session: {file_path}")
                
                try:
                    # Normalize path
                    norm_path = os.path.normpath(file_path)
                    if not os.path.isabs(norm_path):
                        norm_path = os.path.join(UPLOADS_DIR, os.path.basename(file_path))
                    
                    if os.path.isfile(norm_path):
                        # Load CSV into the notebook session as 'df'
                        df_data = pd.read_csv(norm_path)
                        notebook_session['df'] = df_data
                        print(f"[WS] ✅ Dataset loaded as 'df': {df_data.shape}")
                        
                        # Send confirmation
                        await websocket.send_json({
                            "type": "dataset_loaded",
                            "message": f"Dataset loaded as 'df' ({df_data.shape[0]} rows, {df_data.shape[1]} columns)"
                        })
                    else:
                        print(f"[WS] ❌ File not found: {norm_path}")
                        await websocket.send_json({
                            "type": "dataset_load_error",
                            "error": f"File not found: {file_path}"
                        })
                except Exception as e:
                    print(f"[WS] ❌ Error loading dataset: {e}")
                    await websocket.send_json({
                        "type": "dataset_load_error",
                        "error": str(e)
                    })
            else:
                # Regular code execution
                cell_id = message.get('cellId')
                code = message.get('code', '')
                
                print(f"[WS] Executing code for cell {cell_id}: {code[:50]}...")
                
                # Execute the code and capture output
                result = await execute_code(code, cell_id)
                
                # Send result back to client
                await websocket.send_json(result)
                print(f"[WS] Sent result for cell {cell_id}")
            
    except WebSocketDisconnect:
        print("[WS] Notebook WebSocket disconnected normally")
    except Exception as e:
        print(f"[WS] Notebook WebSocket error: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        try:
            await websocket.send_json({
                "type": "code_error",
                "cellId": cell_id if 'cell_id' in locals() else None,
                "error": str(e)
            })
        except:
            pass


# Global notebook session namespace (persists across cell executions)
# This allows variables to be shared between cells like in Jupyter
notebook_session = {
    'pd': pd,
    'np': __import__('numpy'),
    'plt': plt,
}


async def execute_code(code: str, cell_id: str):
    """Execute Python code and return results with plots"""
    
    # Use the persistent session namespace instead of creating a new one each time
    # This allows variables to persist across cells
    global notebook_session
    
    # Capture stdout
    stdout_capture = StringIO()
    plot_images = []
    
    try:
        # Clear any existing plots
        plt.clf()
        plt.close('all')
        
        # Try to evaluate as expression first (for Jupyter-like behavior)
        # If it's a simple expression like "df" or "df.head()", evaluate and display it
        last_expr_value = None
        
        with redirect_stdout(stdout_capture):
            # Split code into lines to check if last line is an expression
            code_lines = code.strip().split('\n')
            
            if code_lines:
                # Try to compile the last line as an expression
                last_line = code_lines[-1].strip()
                preceding_lines = '\n'.join(code_lines[:-1]) if len(code_lines) > 1 else ''
                
                # Execute all preceding lines first
                if preceding_lines:
                    exec(preceding_lines, notebook_session)
                
                # Try to evaluate the last line as an expression
                try:
                    # Try to compile as eval (single expression)
                    compile(last_line, '<string>', 'eval')
                    # If successful, evaluate it and capture the result
                    last_expr_value = eval(last_line, notebook_session)
                except SyntaxError:
                    # It's a statement, not an expression, so just execute it
                    exec(last_line, notebook_session)
            
            # Check if any plots were created
            if plt.get_fignums():
                for fig_num in plt.get_fignums():
                    fig = plt.figure(fig_num)
                    
                    # Save plot to base64
                    buf = io.BytesIO()
                    fig.savefig(buf, format='png', bbox_inches='tight', dpi=100)
                    buf.seek(0)
                    img_base64 = base64.b64encode(buf.read()).decode('utf-8')
                    plot_images.append(f"data:image/png;base64,{img_base64}")
                    buf.close()
                
                plt.close('all')
        
        # Get the output
        output = stdout_capture.getvalue()
        
        # If there's no printed output but there's a last expression value, display it
        if not output and last_expr_value is not None:
            output = repr(last_expr_value)
        
        return {
            "type": "code_result",
            "cellId": cell_id,
            "result": output if output else "Code executed successfully (no output)",
            "plot_images": plot_images
        }
        
    except Exception as e:
        return {
            "type": "code_error",
            "cellId": cell_id,
            "error": f"{type(e).__name__}: {str(e)}\n{traceback.format_exc()}"
        }


# WebSocket endpoint for AutoML training
@app.websocket("/ws/train")
async def train_websocket(websocket: WebSocket):
    await websocket.accept()
    print("AutoML WebSocket connected")
    
    try:
        # Wait for training configuration
        data = await websocket.receive_text()
        config = json.loads(data)
        
        print(f"Received training config: {config}")
        
        # Extract configuration
        file_path = config.get('file_path')
        target_column = config.get('target_column')
        models = config.get('models', [])
        
        if not file_path or not target_column:
            await websocket.send_json({
                "status": "error",
                "message": "Missing file_path or target_column"
            })
            return
        
        # Send initial progress
        await websocket.send_json({
            "step": "initialization",
            "message": "Starting AutoML training...",
            "progress": 10
        })
        
        await asyncio.sleep(0.5)
        
        # Load dataset
        await websocket.send_json({
            "step": "loading_data",
            "message": f"Loading dataset from {os.path.basename(file_path)}...",
            "progress": 20
        })
        
        try:
            # Import AutoML analyzer
            from core.automl import AutoMLAnalyzer
            from core.trainer import ModelTrainer
            from core.preprocessor import DataPreprocessor
            
            df = pd.read_csv(file_path)
            
            await websocket.send_json({
                "step": "analyzing",
                "message": "Analyzing dataset...",
                "progress": 30
            })
            
            # Analyze dataset
            analyzer = AutoMLAnalyzer()
            analysis = analyzer.analyze_dataset(file_path, target_column)
            
            await websocket.send_json({
                "step": "analyzing",
                "message": "Analyzing dataset...",
                "progress": 30,
                "analysis": analysis
            })
            
            # Prepare config from recommended strategies
            config = {
                'imputation': analysis['recommended_strategies'].get('imputation', {'numeric': 'median', 'categorical': 'most_frequent'}),
                'scaling': analysis['recommended_strategies'].get('scaling', 'standard'),
                'encoding': analysis['recommended_strategies'].get('encoding', 'onehot')
            }
            
            await websocket.send_json({
                "step": "splitting",
                "message": "Splitting data...",
                "progress": 40
            })
            
            # Split data using PipelineBuilder (no preprocessing yet - that's in the pipeline)
            from core.pipeline_builder import PipelineBuilder
            pipeline_builder = PipelineBuilder()
            X_train, X_test, y_train, y_test = pipeline_builder.prepare_data(df, target_column)
            
            # If no models specified, use recommended models
            if not models:
                models = analysis['recommended_strategies'].get('models', ['RandomForestClassifier'])
            
            await websocket.send_json({
                "step": "training",
                "message": f"Training {len(models)} model(s)...",
                "progress": 50
            })
            
            # Train each model
            all_results = []
            best_score = -float('inf')
            best_result = None
            
            for idx, model_name in enumerate(models):
                try:
                    # Update progress
                    progress = 50 + (idx / len(models)) * 30
                    await websocket.send_json({
                        "step": "training",
                        "message": f"Training {model_name}...",
                        "progress": int(progress)
                    })
                    
                    # Build pipeline for this model
                    model_config = {**config, 'model': model_name}
                    pipeline = pipeline_builder.build_pipeline(
                        model_config, 
                        analysis['problem_type'],
                        analysis['feature_types']
                    )
                    
                    # Train and evaluate
                    trainer = ModelTrainer()
                    result = trainer.train_and_evaluate(
                        pipeline,
                        X_train, X_test, y_train, y_test,
                        analysis['problem_type']
                    )
                    
                    # Add model name to result
                    result['model_name'] = model_name
                    all_results.append(result)
                    
                    # Track best model
                    # For classification, use accuracy; for regression, use r2_score
                    if analysis['problem_type'] == 'classification':
                        score = result['metrics'].get('accuracy', 0)
                    else:
                        score = result['metrics'].get('r2_score', 0)
                    
                    if score > best_score:
                        best_score = score
                        best_result = {**result, 'pipeline': pipeline}
                    
                except Exception as e:
                    print(f"Error training {model_name}: {e}")
                    import traceback
                    traceback.print_exc()
                    all_results.append({
                        'model_name': model_name,
                        'error': str(e)
                    })
            
            await websocket.send_json({
                "step": "saving",
                "message": "Saving best model...",
                "progress": 85
            })
            
            # Save the best model if we have one
            run_id = None
            if best_result:
                try:
                    import joblib
                    from datetime import datetime
                    
                    # Create a descriptive model name
                    dataset_name = os.path.basename(file_path).replace('.csv', '')
                    model_type = best_result.get('model_name', 'model')
                    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                    target = target_column.replace(' ', '_')
                    
                    # Format: dataset_target_modeltype_timestamp
                    base_name = f"{dataset_name}_{target}_{model_type}_{timestamp}"
                    model_filename = f"{base_name}.pkl"
                    
                    # Save the complete pipeline
                    model_path = os.path.join(MODELS_DIR, model_filename)
                    joblib.dump(best_result['pipeline'], model_path)
                    print(f"Saved best model to {model_path}")
                    
                    # Extract and save scaler and encoder from the pipeline separately
                    pipeline = best_result['pipeline']
                    
                    # The pipeline has a preprocessor step that contains scaler and encoder
                    if hasattr(pipeline, 'named_steps') and 'preprocessor' in pipeline.named_steps:
                        preprocessor = pipeline.named_steps['preprocessor']
                        
                        # Save scaler if it exists
                        if hasattr(preprocessor, 'scaler') and preprocessor.scaler is not None:
                            scaler_filename = f"{base_name}_scaler.pkl"
                            scaler_path = os.path.join(SCALERS_DIR, scaler_filename)
                            joblib.dump(preprocessor.scaler, scaler_path)
                            print(f"Saved scaler to {scaler_path}")
                        
                        # Save encoder if it exists
                        if hasattr(preprocessor, 'encoder') and preprocessor.encoder is not None:
                            encoder_filename = f"{base_name}_encoder.pkl"
                            encoder_path = os.path.join(ENCODERS_DIR, encoder_filename)
                            joblib.dump(preprocessor.encoder, encoder_path)
                            print(f"Saved encoder to {encoder_path}")
                    
                    # Use the model filename as run_id so export can find it
                    run_id = model_filename
                except Exception as e:
                    print(f"Error saving model: {e}")
            
            # Send final results
            # Format results to match frontend expectations
            final_response = {
                "status": "completed",
                "message": "Training completed successfully!",
                "progress": 100,
                "run_id": run_id,
            }
            
            # Include best model's results as main result fields
            if best_result:
                # Remove the pipeline from best_result before sending
                best_result_clean = {k: v for k, v in best_result.items() if k != 'pipeline'}
                final_response.update(best_result_clean)
            
            # Add all results for comparison
            final_response["all_results"] = all_results
            
            await websocket.send_json(final_response)
            
        except Exception as e:
            error_msg = f"{type(e).__name__}: {str(e)}"
            print(f"Training error: {error_msg}")
            await websocket.send_json({
                "status": "error",
                "message": error_msg,
                "traceback": traceback.format_exc()
            })
        
    except WebSocketDisconnect:
        print("AutoML WebSocket disconnected")
    except Exception as e:
        print(f"AutoML WebSocket error: {e}")
        try:
            await websocket.send_json({
                "status": "error",
                "message": str(e)
            })
        except:
            pass


# ========================================
# Prediction Module Endpoints
# ========================================

from predict.model_manager import ModelManager
from predict.predictor import Predictor

model_manager = ModelManager(upload_dir=DATA_DIR)
predictor = Predictor(model_manager)


@app.get(f"{API_PREFIX}/predict/available")
def list_available_models():
    """List all available models, scalers, and encoders"""
    try:
        models = model_manager.get_available_models()
        scalers = []
        encoders = []
        
        scalers_dir = os.path.join(DATA_DIR, 'scalers')
        encoders_dir = os.path.join(DATA_DIR, 'encoders')
        
        if os.path.isdir(scalers_dir):
            scalers = [f for f in os.listdir(scalers_dir) if f.endswith(('.pkl', '.joblib'))]
        
        if os.path.isdir(encoders_dir):
            encoders = [f for f in os.listdir(encoders_dir) if f.endswith(('.pkl', '.joblib'))]
        
        return {
            "models": models,
            "scalers": scalers,
            "encoders": encoders
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post(f"{API_PREFIX}/predict/use_model")
async def use_model(request: dict):
    """Load and use a specific model"""
    model_name = request.get('model_name')
    if not model_name:
        raise HTTPException(status_code=400, detail="model_name required")
    
    try:
        success = model_manager.load_model(model_name)
        if not success:
            raise HTTPException(status_code=404, detail=f"Failed to load model: {model_name}")
        
        return {
            "status": "success",
            "message": f"Model {model_name} loaded successfully",
            "active_model": model_manager.get_active_model_info()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get(f"{API_PREFIX}/predict/schema")
def get_prediction_schema():
    """Get the schema for the active model"""
    if not model_manager.is_model_loaded():
        raise HTTPException(status_code=400, detail="No model loaded")
    
    try:
        from predict.schema_inferer import SchemaInferer
        inferer = SchemaInferer(model_manager)
        schema = inferer.infer_schema()
        return schema
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post(f"{API_PREFIX}/predict/predict")
async def make_prediction(request: dict):
    """Make predictions using the active model"""
    rows = request.get('rows', [])
    
    if not rows:
        raise HTTPException(status_code=400, detail="No input rows provided")
    
    if not model_manager.is_model_loaded():
        raise HTTPException(status_code=400, detail="No model loaded")
    
    try:
        result = predictor.predict(rows)
        
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])
        
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post(f"{API_PREFIX}/predict/reset")
async def reset_prediction():
    """Reset the prediction module"""
    global model_manager, predictor
    model_manager = ModelManager(upload_dir=DATA_DIR)
    predictor = Predictor(model_manager)
    return {"status": "success", "message": "Prediction module reset"}


@app.get(f"{API_PREFIX}/predict/model_info")
def get_model_info():
    """Get information about the active model"""
    return model_manager.get_active_model_info()


@app.get(f"{API_PREFIX}/predict/models")
def get_models():
    """Get list of available models"""
    try:
        models = model_manager.get_available_models()
        return {"models": models}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post(f"{API_PREFIX}/predict/upload_model")
async def upload_model_files(
    model_file: UploadFile = File(None),
    scaler_file: UploadFile = File(None),
    encoder_file: UploadFile = File(None),
    metadata_file: UploadFile = File(None)
):
    """Upload model, scaler, encoder, and metadata files"""
    if not model_file:
        raise HTTPException(status_code=400, detail="model_file is required")
    
    try:
        # Save model file
        model_content = await model_file.read()
        model_path = model_manager.save_model_file(model_content, model_file.filename, "model")
        
        # Save scaler if provided
        if scaler_file:
            scaler_content = await scaler_file.read()
            model_manager.save_model_file(scaler_content, scaler_file.filename, "scaler")
        
        # Save encoder if provided
        if encoder_file:
            encoder_content = await encoder_file.read()
            model_manager.save_model_file(encoder_content, encoder_file.filename, "encoder")
        
        # Load the model automatically
        success = model_manager.load_model(model_file.filename)
        if not success:
            raise HTTPException(status_code=500, detail="Model uploaded but failed to load")
        
        return {
            "status": "success",
            "message": "Model uploaded and loaded successfully",
            "model_path": model_path,
            "active_model": model_manager.get_active_model_info()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
