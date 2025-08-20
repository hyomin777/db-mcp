import pymysql
import logging
from typing import Dict, List
from .base import DatabaseAdapter

logger = logging.getLogger(__name__)

class MySQLAdapter(DatabaseAdapter):
    """MySQL/MariaDB adapter."""
    
    def __init__(self, config: dict):
        super().__init__(config)
        
    def connect(self):
        """Connect to the MySQL database."""
        try:
            self.connection = pymysql.connect(**self.config)
            logger.info("Successfully connected to the MySQL database.")
        except Exception as e:
            logger.error(f"MySQL connection failed: {str(e)}")
            raise
            
    def disconnect(self):
        """Disconnect from the MySQL database."""
        if self.connection:
            self.connection.close()
            self.connection = None
            
    def _quote_identifier(self, identifier: str) -> str:
        """Handle MySQL identifier quoting."""
        return f"`{identifier}`"
        
    def execute_query(self, query: str, params: tuple = None) -> List[Dict]:
        """Execute a MySQL query."""
        if not query.strip().upper().startswith('SELECT'):
            raise ValueError("Only read-only queries (SELECT) can be executed.")
            
        with self.connection.cursor() as cursor:
            cursor.execute(query, params or ())
            columns = [desc[0] for desc in cursor.description]
            rows = cursor.fetchall()
            
            return [dict(zip(columns, row)) for row in rows]
            
    def get_tables(self) -> List[str]:
        """Get a list of tables."""
        with self.connection.cursor() as cursor:
            cursor.execute("SHOW TABLES")
            return [row[0] for row in cursor.fetchall()]
            
    def get_table_schema(self, table_name: str) -> List[Dict]:
        """Get the schema of a table."""
        with self.connection.cursor() as cursor:
            cursor.execute(f"DESCRIBE `{table_name}`")
            columns = cursor.fetchall()
            
            return [
                {
                    "name": col[0],
                    "type": col[1],
                    "nullable": col[2] == "YES",
                    "key": col[3],
                    "default": col[4],
                    "extra": col[5]
                } for col in columns
            ]
            
    def get_foreign_keys(self, table_name: str) -> List[Dict]:
        """Get foreign key information."""
        with self.connection.cursor() as cursor:
            cursor.execute("""
                SELECT COLUMN_NAME, REFERENCED_TABLE_NAME, REFERENCED_COLUMN_NAME
                FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE
                WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s AND REFERENCED_TABLE_NAME IS NOT NULL
            """, (self.config["db"], table_name))
            
            foreign_keys = cursor.fetchall()
            return [
                {
                    "column": fk[0],
                    "referenced_table": fk[1],
                    "referenced_column": fk[2]
                } for fk in foreign_keys
            ]
            
    def get_table_stats(self, table_name: str) -> Dict:
        """Get statistical information for a table."""
        with self.connection.cursor() as cursor:
            # Get total row count
            cursor.execute(f"SELECT COUNT(*) FROM `{table_name}`")
            total_rows = cursor.fetchone()[0]
            
            # Column-wise statistics
            schema = self.get_table_schema(table_name)
            column_stats = {}
            
            for col in schema:
                col_name = col['name']
                # NULL value ratio
                cursor.execute(f"SELECT COUNT(*) FROM `{table_name}` WHERE `{col_name}` IS NULL")
                null_count = cursor.fetchone()[0]
                null_ratio = (null_count / total_rows * 100) if total_rows > 0 else 0
                
                # Number of unique values
                cursor.execute(f"SELECT COUNT(DISTINCT `{col_name}`) FROM `{table_name}`")
                unique_count = cursor.fetchone()[0]
                
                column_stats[col_name] = {
                    "total_rows": total_rows,
                    "null_count": null_count,
                    "null_ratio": round(null_ratio, 2),
                    "unique_values": unique_count
                }
            
            return {
                "table_name": table_name,
                "total_rows": total_rows,
                "column_stats": column_stats
            }
            
    def get_table_size(self, table_name: str) -> Dict:
        """Get size information for a table."""
        with self.connection.cursor() as cursor:
            cursor.execute("""
                SELECT 
                    table_rows,
                    data_length,
                    index_length,
                    data_free
                FROM information_schema.tables
                WHERE table_schema = %s AND table_name = %s
            """, (self.config["db"], table_name))
            
            result = cursor.fetchone()
            if result:
                rows, data_size, index_size, free_size = result
                return {
                    "rows": rows or 0,
                    "data_size_mb": round((data_size or 0) / (1024 * 1024), 2),
                    "index_size_mb": round((index_size or 0) / (1024 * 1024), 2),
                    "free_size_mb": round((free_size or 0) / (1024 * 1024), 2),
                    "total_size_mb": round(((data_size or 0) + (index_size or 0)) / (1024 * 1024), 2)
                }
            return {}
            
    def get_indexes(self, table_name: str = None) -> Dict:
        """Get index information."""
        with self.connection.cursor() as cursor:
            if table_name:
                cursor.execute("""
                    SELECT 
                        index_name,
                        column_name,
                        cardinality,
                        nullable,
                        index_type
                    FROM information_schema.statistics
                    WHERE table_schema = %s AND table_name = %s
                    ORDER BY index_name, seq_in_index
                """, (self.config["db"], table_name))
                
                indexes = cursor.fetchall()
                result = {}
                
                for idx in indexes:
                    index_name = idx[0]
                    if index_name not in result:
                        result[index_name] = {
                            "columns": [],
                            "cardinality": idx[2],
                            "type": idx[4]
                        }
                    
                    result[index_name]["columns"].append({
                        "name": idx[1],
                        "nullable": idx[3]
                    })
                
                return {table_name: result}
            else:
                # Index information for all tables
                cursor.execute("""
                    SELECT 
                        table_name,
                        index_name,
                        column_name,
                        cardinality,
                        nullable,
                        index_type
                    FROM information_schema.statistics
                    WHERE table_schema = %s
                    ORDER BY table_name, index_name, seq_in_index
                """, (self.config["db"],))
                
                indexes = cursor.fetchall()
                result = {}
                
                for idx in indexes:
                    table_name, index_name = idx[0], idx[1]
                    
                    if table_name not in result:
                        result[table_name] = {}
                    
                    if index_name not in result[table_name]:
                        result[table_name][index_name] = {
                            "columns": [],
                            "cardinality": idx[3],
                            "type": idx[5]
                        }
                    
                    result[table_name][index_name]["columns"].append({
                        "name": idx[2],
                        "nullable": idx[4]
                    })
                
                return result
                
    def explain_query(self, query: str) -> Dict:
        """Analyze the query execution plan."""
        with self.connection.cursor() as cursor:
            # Execute EXPLAIN
            cursor.execute(f"EXPLAIN FORMAT=JSON {query}")
            explain_result = cursor.fetchone()[0]
            
            # Collect additional performance information
            cursor.execute("SHOW SESSION STATUS LIKE 'Handler%'")
            handler_stats = dict(cursor.fetchall())
            
            return {
                "explain_plan": explain_result,
                "handler_stats": handler_stats
            }
            
    def get_db_status(self) -> Dict:
        """Get database status information."""
        with self.connection.cursor() as cursor:
            # Server status information
            cursor.execute("SHOW GLOBAL STATUS")
            global_status = dict(cursor.fetchall())
            
            # Variable information
            cursor.execute("SHOW GLOBAL VARIABLES")
            global_variables = dict(cursor.fetchall())
            
            # Process list
            cursor.execute("SHOW PROCESSLIST")
            processes = cursor.fetchall()
            
            # Connection information
            cursor.execute("""
                SELECT 
                    COUNT(*) as total_connections,
                    COUNT(CASE WHEN command = 'Sleep' THEN 1 END) as sleeping_connections,
                    COUNT(CASE WHEN command != 'Sleep' THEN 1 END) as active_connections
                FROM information_schema.processlist
                WHERE db = %s
            """, (self.config["db"],))
            connection_stats = dict(zip(['total', 'sleeping', 'active'], cursor.fetchone()))
            
            return {
                "global_status": {
                    "queries": global_status.get("Questions", 0),
                    "slow_queries": global_status.get("Slow_queries", 0),
                    "threads_connected": global_status.get("Threads_connected", 0),
                    "threads_running": global_status.get("Threads_running", 0),
                    "bytes_received": global_status.get("Bytes_received", 0),
                    "bytes_sent": global_status.get("Bytes_sent", 0)
                },
                "global_variables": {
                    "max_connections": global_variables.get("max_connections", 0),
                    "version": global_variables.get("version", ""),
                    "character_set": global_variables.get("character_set_server", ""),
                    "collation": global_variables.get("collation_server", "")
                },
                "connection_stats": connection_stats,
                "processes": [
                    {
                        "id": p[0],
                        "user": p[1],
                        "host": p[2],
                        "db": p[3],
                        "command": p[4],
                        "time": p[5],
                        "state": p[6],
                        "info": p[7]
                    } for p in processes
                ]
            }