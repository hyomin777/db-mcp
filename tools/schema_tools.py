def register_schema_tools(mcp, adapter):
    """Registers schema-related tools to the MCP server."""
    
    @mcp.tool()
    def get_schema() -> dict:
        """Returns the database schema."""
        try:
            with adapter:
                tables = adapter.get_tables()
                schema = {}
                
                for table in tables:
                    columns = adapter.get_table_schema(table)
                    schema[table] = {"columns": columns}
                    
                    # Add foreign key information
                    foreign_keys = adapter.get_foreign_keys(table)
                    if foreign_keys:
                        schema[table]["foreign_keys"] = foreign_keys
                
                return {"schema": schema}
        except Exception as e:
            raise
    
    @mcp.tool()
    def get_table_stats(table_name: str) -> dict:
        """Returns basic statistical information for a table."""
        try:
            with adapter:
                return adapter.get_table_stats(table_name)
        except Exception as e:
            raise
    
    @mcp.tool()
    def get_sample_data(table_name: str, limit: int = 5) -> dict:
        """Returns sample data from a table."""
        try:
            with adapter:
                return adapter.get_sample_data(table_name, limit)
        except Exception as e:
            raise
    
    @mcp.tool()
    def get_column_stats(table_name: str, column_name: str) -> dict:
        """Returns detailed statistical information for a specific column."""
        try:
            with adapter:
                # Detailed column statistics are either implemented in the adapter or handled here
                # First, extract only the relevant column from the basic statistics
                table_stats = adapter.get_table_stats(table_name)
                
                if column_name in table_stats.get("column_stats", {}):
                    col_stats = table_stats["column_stats"][column_name]
                    
                    # Add column type information
                    schema = adapter.get_table_schema(table_name)
                    col_type = None
                    for col in schema:
                        if col["name"] == column_name:
                            col_type = col["type"]
                            break
                    
                    return {
                        "table_name": table_name,
                        "column_name": column_name,
                        "column_type": col_type,
                        "stats": col_stats
                    }
                else:
                    raise ValueError(f"Column '{column_name}' does not exist in table '{table_name}'.")
        except Exception as e:
            raise