from abc import ABC, abstractmethod
from typing import Dict, List
import logging

logger = logging.getLogger(__name__)

class DatabaseAdapter(ABC):
    """Base class for database adapters."""
    
    def __init__(self, config: dict):
        self.config = config
        self.connection = None
        
    @abstractmethod
    def connect(self):
        """Connect to the database."""
        pass
        
    @abstractmethod
    def disconnect(self):
        """Disconnect from the database."""
        pass
        
    @abstractmethod
    def execute_query(self, query: str, params: tuple = None) -> List[Dict]:
        """Execute a query (SELECT)."""
        pass
        
    @abstractmethod
    def get_tables(self) -> List[str]:
        """Get a list of tables."""
        pass
        
    @abstractmethod
    def get_table_schema(self, table_name: str) -> List[Dict]:
        """Get the schema of a table."""
        pass
        
    @abstractmethod
    def get_foreign_keys(self, table_name: str) -> List[Dict]:
        """Get foreign key information."""
        pass
        
    @abstractmethod
    def get_table_stats(self, table_name: str) -> Dict:
        """Get statistical information for a table."""
        pass
        
    @abstractmethod
    def get_table_size(self, table_name: str) -> Dict:
        """Get size information for a table."""
        pass
        
    @abstractmethod
    def get_indexes(self, table_name: str = None) -> Dict:
        """Get index information."""
        pass
        
    @abstractmethod
    def explain_query(self, query: str) -> Dict:
        """Get the query execution plan."""
        pass
        
    @abstractmethod
    def get_db_status(self) -> Dict:
        """Get database status information."""
        pass
        
    def __enter__(self):
        """Enter the context manager."""
        self.connect()
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Exit the context manager."""
        self.disconnect()
        
    def get_sample_data(self, table_name: str, limit: int = 5) -> Dict:
        """Get sample data (common implementation)."""
        try:
            # First, get column information
            schema = self.get_table_schema(table_name)
            columns = [col['name'] for col in schema]
            
            # Get sample data
            query = f"SELECT * FROM {self._quote_identifier(table_name)} LIMIT {limit}"
            rows = self.execute_query(query)
            
            return {
                "table_name": table_name,
                "columns": columns,
                "data": rows
            }
        except Exception as e:
            logger.error(f"An error occurred while fetching sample data: {str(e)}")
            raise
            
    @abstractmethod
    def _quote_identifier(self, identifier: str) -> str:
        """Handle identifier quoting (differs by DB)."""
        pass
