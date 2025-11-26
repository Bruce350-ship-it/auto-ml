from sklearn.preprocessing import StandardScaler, MinMaxScaler, RobustScaler, LabelEncoder, OneHotEncoder, OrdinalEncoder
from sklearn.impute import SimpleImputer
import pandas as pd
import numpy as np

class PreprocessorFactory:
    """
    Factory class for creating preprocessing components
    """
    
    @staticmethod
    def create_imputer(strategy: str, **kwargs):
        """
        Create an imputer based on strategy
        """
        strategies = {
            'mean': 'mean',
            'median': 'median',
            'mode': 'most_frequent',
            'most_frequent': 'most_frequent',
            'constant': 'constant',
            'none': None
        }
        
        if strategy == 'none' or strategy is None:
            return None
            
        sklearn_strategy = strategies.get(strategy, 'median')
        return SimpleImputer(strategy=sklearn_strategy, **kwargs)
    
    @staticmethod
    def create_scaler(scaler_type: str, **kwargs):
        """
        Create a scaler based on type
        """
        scalers = {
            'standard': StandardScaler,
            'minmax': MinMaxScaler,
            'robust': RobustScaler,
            'none': None
        }
        
        if scaler_type == 'none' or scaler_type is None:
            return None
            
        scaler_class = scalers.get(scaler_type, StandardScaler)
        return scaler_class(**kwargs)
    
    @staticmethod
    def create_encoder(encoder_type: str, **kwargs):
        """
        Create an encoder based on type
        """
        encoders = {
            'onehot': OneHotEncoder,
            'label': LabelEncoder,
            'ordinal': OrdinalEncoder,
            'none': None
        }
        
        if encoder_type == 'none' or encoder_type is None:
            return None
            
        encoder_class = encoders.get(encoder_type, OneHotEncoder)
        
        # Set default parameters for OneHotEncoder to handle unknown categories
        if encoder_type == 'onehot':
            kwargs.setdefault('handle_unknown', 'ignore')
            kwargs.setdefault('sparse_output', False)
        
        return encoder_class(**kwargs)

class DataPreprocessor:
    """
    Main preprocessing class that handles data transformation
    """
    
    def __init__(self, config: dict):
        self.config = config
        self.numeric_imputer = None
        self.categorical_imputer = None
        self.scaler = None
        self.encoder = None
        self.feature_names_ = None
        self.numeric_cols_ = None
        self.categorical_cols_ = None
        
    def fit(self, X: pd.DataFrame, y=None):
        """
        Fit preprocessing components
        """
        # Separate numeric and categorical columns and persist their order from fit
        numeric_cols = X.select_dtypes(include=[np.number]).columns.tolist()
        categorical_cols = X.select_dtypes(include=['object', 'category']).columns.tolist()
        self.numeric_cols_ = list(numeric_cols)
        self.categorical_cols_ = list(categorical_cols)
        
        # Create and fit imputers
        if self.config.get('imputation', {}).get('numeric') != 'none':
            self.numeric_imputer = PreprocessorFactory.create_imputer(
                self.config['imputation']['numeric']
            )
            if self.numeric_imputer:
                self.numeric_imputer.fit(X[numeric_cols])
        
        if self.config.get('imputation', {}).get('categorical', 'most_frequent') != 'none':
            self.categorical_imputer = PreprocessorFactory.create_imputer(
                self.config['imputation'].get('categorical', 'most_frequent')
            )
            if self.categorical_imputer:
                self.categorical_imputer.fit(X[categorical_cols])
        
        # Create and fit scaler
        if self.config.get('scaling') != 'none':
            self.scaler = PreprocessorFactory.create_scaler(
                self.config['scaling']
            )
            if self.scaler:
                # Apply imputation first if needed
                X_processed = X.copy()
                if self.numeric_imputer:
                    X_processed[numeric_cols] = self.numeric_imputer.transform(X[numeric_cols])
                self.scaler.fit(X_processed[numeric_cols])
        
        # Create and fit encoder
        if self.config.get('encoding') != 'none' and categorical_cols:
            self.encoder = PreprocessorFactory.create_encoder(
                self.config['encoding']
            )
            if self.encoder:
                # Apply imputation first if needed
                X_processed = X.copy()
                if self.categorical_imputer:
                    X_processed[categorical_cols] = self.categorical_imputer.transform(X[categorical_cols])
                self.encoder.fit(X_processed[categorical_cols])
        
        return self
    
    def transform(self, X: pd.DataFrame):
        """
        Transform data using fitted components
        """
        X_processed = X.copy()
        
        # Apply imputation
        # Use the exact training-time column order; intersect with provided X to avoid KeyErrors
        numeric_cols = [c for c in (self.numeric_cols_ or []) if c in X.columns]
        categorical_cols = [c for c in (self.categorical_cols_ or []) if c in X.columns]
        
        if self.numeric_imputer:
            X_processed[numeric_cols] = self.numeric_imputer.transform(X[numeric_cols])
        
        if self.categorical_imputer:
            X_processed[categorical_cols] = self.categorical_imputer.transform(X[categorical_cols])
        
        # Apply scaling
        if self.scaler:
            X_processed[numeric_cols] = self.scaler.transform(X_processed[numeric_cols])
        
        # Apply encoding
        if self.encoder and categorical_cols:
            try:
                print(f"Encoding categorical columns: {categorical_cols}")
                print(f"Encoder type: {type(self.encoder)}")
                print(f"Encoder handle_unknown: {getattr(self.encoder, 'handle_unknown', 'Not set')}")
                
                encoded_cats = self.encoder.transform(X_processed[categorical_cols])
                print(f"Encoded shape: {encoded_cats.shape}")
                
                # Handle different encoder outputs
                if hasattr(self.encoder, 'get_feature_names_out'):
                    # OneHotEncoder - convert sparse matrix to dense if needed
                    if hasattr(encoded_cats, 'toarray'):
                        encoded_cats = encoded_cats.toarray()
                    elif hasattr(encoded_cats, 'todense'):
                        encoded_cats = encoded_cats.todense()
                    
                    cat_feature_names = self.encoder.get_feature_names_out(categorical_cols)
                    print(f"Feature names: {cat_feature_names[:5]}...")
                    encoded_df = pd.DataFrame(encoded_cats, columns=cat_feature_names, index=X_processed.index)
                else:
                    # LabelEncoder or OrdinalEncoder
                    encoded_df = pd.DataFrame(encoded_cats, columns=categorical_cols, index=X_processed.index)
                
                # Replace categorical columns with encoded versions
                X_processed = X_processed.drop(columns=categorical_cols)
                # Ensure final column order is stable: numeric (fit-order) then encoded (fit-order)
                X_processed = pd.concat([X_processed[self.numeric_cols_], encoded_df], axis=1)
                print(f"Final processed shape: {X_processed.shape}")
                
            except Exception as e:
                print(f"Encoding error: {e}")
                import traceback
                traceback.print_exc()
                # If encoding fails, drop categorical columns
                X_processed = X_processed.drop(columns=categorical_cols)
        
        self.feature_names_ = X_processed.columns.tolist()
        return X_processed
    
    def fit_transform(self, X: pd.DataFrame, y=None):
        """
        Fit and transform in one step
        """
        self.fit(X, y)
        return self.transform(X)

