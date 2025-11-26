import pandas as pd
import json
from typing import Dict, Any, Optional


class DataHandler:
    """Handles CSV data processing and validation"""
    
    @staticmethod
    def parse_csv(content: str, separator: str = ',') -> Dict[str, Any]:
        """
        Parse CSV content with specified separator
        
        Args:
            content: CSV file content as string
            separator: CSV separator (',' or ';')
            
        Returns:
            Dictionary containing parsed data and metadata
        """
        try:
            # Read CSV from string
            df = pd.read_csv(
                pd.io.common.StringIO(content), 
                sep=separator,
                encoding='utf-8'
            )
            
            # Convert to JSON-serializable format
            data = df.to_dict('records')
            
            # Get metadata
            shape = df.shape
            columns = df.columns.tolist()
            dtypes = df.dtypes.astype(str).to_dict()
            
            return {
                'success': True,
                'data': data,
                'shape': shape,
                'columns': columns,
                'dtypes': dtypes,
                'null_counts': df.isnull().sum().to_dict()
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    @staticmethod
    def validate_separator(separator: str) -> bool:
        """Validate that separator is supported"""
        return separator in [',', ';']


