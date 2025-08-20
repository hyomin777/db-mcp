def register_analysis_tools(mcp, adapter):
    """Registers analysis-related tools to the MCP server."""
    
    @mcp.tool()
    def execute_query(query: str) -> dict:
        """Executes a safe, read-only query."""
        try:
            with adapter:
                result = adapter.execute_query(query)
                return {
                    "columns": list(result[0].keys()) if result else [],
                    "data": result,
                    "row_count": len(result)
                }
        except Exception as e:
            raise
    
    @mcp.tool()
    def explain_query(query: str) -> dict:
        """Analyzes the execution plan of a query."""
        try:
            with adapter:
                return adapter.explain_query(query)
        except Exception as e:
            raise
    
    @mcp.tool()
    def optimize_query(query: str) -> dict:
        """Provides query optimization suggestions."""
        try:
            with adapter:
                # Analyze the execution plan of the current query
                current_plan = adapter.explain_query(query)
                
                # Index information for the tables used
                tables = adapter.get_tables()
                table_indexes = {}
                for table in tables:
                    table_indexes[table] = adapter.get_indexes(table)
                
                # Generate optimization suggestions
                suggestions = []
                
                # Execution plan-based suggestions (differs by DB type)
                plan_str = str(current_plan).lower()
                
                if "filesort" in plan_str or "sort" in plan_str:
                    suggestions.append({
                        "type": "index",
                        "message": "A sort operation is occurring. Consider adding an index to the columns used in the ORDER BY clause."
                    })
                
                if "full" in plan_str and "scan" in plan_str:
                    suggestions.append({
                        "type": "full_scan",
                        "message": "A full table scan is occurring. Consider adding an index to the columns used in the WHERE clause."
                    })
                
                if "temporary" in plan_str or "temp" in plan_str:
                    suggestions.append({
                        "type": "temporary",
                        "message": "A temporary table is being used. Consider optimizing the GROUP BY or ORDER BY clauses."
                    })
                
                if "subquery" in plan_str or "nested" in plan_str:
                    suggestions.append({
                        "type": "subquery",
                        "message": "A subquery is being used. Consider changing it to a JOIN."
                    })
                
                return {
                    "current_plan": current_plan,
                    "suggestions": suggestions,
                    "available_indexes": table_indexes
                }
        except Exception as e:
            raise
    
    @mcp.tool()
    def get_db_status() -> dict:
        """Returns the current status information of the database."""
        try:
            with adapter:
                return adapter.get_db_status()
        except Exception as e:
            raise
    
    @mcp.tool()
    def get_table_size() -> dict:
        """Returns size information for each table."""
        try:
            with adapter:
                tables = adapter.get_tables()
                result = {}
                
                for table in tables:
                    size_info = adapter.get_table_size(table)
                    if size_info:
                        result[table] = size_info
                
                return {"tables": result}
        except Exception as e:
            raise
    
    @mcp.tool()
    def get_index_usage() -> dict:
        """Returns index usage statistics."""
        try:
            with adapter:
                indexes = adapter.get_indexes()
                return {"indexes": indexes}
        except Exception as e:
            raise
    
    @mcp.tool()
    def analyze_performance() -> dict:
        """Analyzes database performance bottlenecks."""
        try:
            with adapter:
                tables = adapter.get_tables()
                bottlenecks = []
                
                # Analyze the size and indexes of each table
                for table in tables:
                    size_info = adapter.get_table_size(table)
                    if size_info:
                        rows = size_info.get("rows", 0)
                        data_size = size_info.get("data_size_mb", 0) * 1024 * 1024
                        index_size = size_info.get("index_size_mb", 0) * 1024 * 1024
                        
                        # Analyze large tables
                        if rows > 1000000:
                            bottlenecks.append({
                                "type": "large_table",
                                "table": table,
                                "rows": rows,
                                "message": f"Table '{table}' has {rows:,} rows. Consider partitioning."
                            })
                        
                        # Case where index size is larger than data size
                        if index_size > data_size * 1.5:
                            bottlenecks.append({
                                "type": "large_index",
                                "table": table,
                                "index_size_mb": round(index_size / (1024 * 1024), 2),
                                "data_size_mb": round(data_size / (1024 * 1024), 2),
                                "message": f"The index size of table '{table}' is larger than its data size. Review for unnecessary indexes."
                            })
                
                # Analyze index cardinality
                all_indexes = adapter.get_indexes()
                for table_name, indexes in all_indexes.items():
                    for index_name, index_info in indexes.items():
                        cardinality = index_info.get("cardinality", 0)
                        if cardinality < 10:
                            bottlenecks.append({
                                "type": "low_cardinality",
                                "table": table_name,
                                "index": index_name,
                                "cardinality": cardinality,
                                "message": f"The cardinality of index '{index_name}' is very low. Review the efficiency of this index."
                            })
                
                return {
                    "slow_queries": 0,  # Implementation needed for each DB type
                    "bottlenecks": bottlenecks,
                    "recommendations": [
                        "Consider partitioning for large tables.",
                        "Remove or optimize unnecessary indexes.",
                        "Review indexes with low cardinality.",
                        "Run ANALYZE TABLE regularly."
                    ]
                }
        except Exception as e:
            raise
    
    @mcp.tool()
    def suggest_indexes(table_name: str = None) -> dict:
        """Provides suggestions for creating indexes."""
        try:
            with adapter:
                tables = [table_name] if table_name else adapter.get_tables()
                suggestions = {}
                
                for table in tables:
                    # Check foreign keys
                    foreign_keys = adapter.get_foreign_keys(table)
                    
                    # Check existing indexes
                    existing_indexes = adapter.get_indexes(table).get(table, {})
                    existing_columns = set()
                    for index_info in existing_indexes.values():
                        for col_info in index_info.get("columns", []):
                            existing_columns.add(col_info["name"])
                    
                    table_suggestions = []
                    
                    # Suggest indexes for foreign keys
                    for fk in foreign_keys:
                        if fk["column"] not in existing_columns:
                            table_suggestions.append({
                                "type": "foreign_key",
                                "column": fk["column"],
                                "reason": "No index exists for the foreign key column.",
                                "suggestion": f"CREATE INDEX idx_{table}_{fk['column']} ON {table} ({fk['column']});"
                            })
                    
                    if table_suggestions:
                        suggestions[table] = table_suggestions
                
                return {
                    "suggestions": suggestions,
                    "general_recommendations": [
                        "For composite indexes, place columns in order of their frequency of use.",
                        "Include columns with high selectivity (cardinality) first in indexes.",
                        "Be aware that unnecessary indexes can impact performance."
                    ]
                }
        except Exception as e:
            raise
    
    @mcp.tool()
    def optimize_tables() -> dict:
        """Provides table optimization suggestions."""
        try:
            with adapter:
                tables = adapter.get_tables()
                optimization_suggestions = {}
                
                for table in tables:
                    size_info = adapter.get_table_size(table)
                    table_suggestions = []
                    
                    if size_info:
                        rows = size_info.get("rows", 0)
                        free_size_mb = size_info.get("free_size_mb", 0)
                        data_size_mb = size_info.get("data_size_mb", 0)
                        
                        # Analyze data fragmentation (MySQL specific)
                        if free_size_mb > data_size_mb * 0.1:
                            table_suggestions.append({
                                "type": "fragmentation",
                                "severity": "high",
                                "message": f"Table '{table}' has {free_size_mb}MB of fragmented space.",
                                "suggestion": f"OPTIMIZE TABLE {table};"
                            })
                        
                        # Analyze large tables
                        if rows > 1000000:
                            table_suggestions.append({
                                "type": "large_table",
                                "severity": "medium",
                                "message": f"Table '{table}' has {rows:,} rows.",
                                "suggestions": [
                                    "Consider partitioning",
                                    "Consider creating an archive table",
                                    "Clean up unnecessary data"
                                ]
                            })
                    
                    if table_suggestions:
                        optimization_suggestions[table] = table_suggestions
                
                return {
                    "optimization_suggestions": optimization_suggestions,
                    "general_recommendations": [
                        "Consider running OPTIMIZE TABLE regularly.",
                        "Review partitioning for large tables.",
                        "Update outdated statistics with ANALYZE TABLE.",
                        "Archive or delete unnecessary data."
                    ]
                }
        except Exception as e:
            raise