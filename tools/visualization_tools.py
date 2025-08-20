def register_visualization_tools(mcp, adapter):
    """Registers visualization-related tools to the MCP server."""
    
    @mcp.tool()
    def generate_schema_mermaid() -> dict:
        """Generates the database schema as a Mermaid ERD diagram."""
        try:
            with adapter:
                tables = adapter.get_tables()
                
                # Start of Mermaid ERD syntax
                mermaid_lines = ["erDiagram"]
                
                # Collect column information for each table
                for table in tables:
                    columns = adapter.get_table_schema(table)
                    
                    # Add table definition
                    mermaid_lines.append(f"    {table} {{")
                    
                    for col in columns:
                        field_name = col["name"]
                        field_type = col["type"]
                        is_nullable = col["nullable"]
                        key_type = col["key"]
                        
                        # Display based on key type
                        key_indicator = ""
                        if key_type == "PRI":
                            key_indicator = " PK"
                        elif key_type == "UNI":
                            key_indicator = " UK"
                        elif key_type == "MUL":
                            key_indicator = " FK"
                        
                        # Nullability
                        null_indicator = "" if is_nullable else " NOT NULL"
                        
                        mermaid_lines.append(f"        {field_type} {field_name}{key_indicator}{null_indicator}")
                    
                    mermaid_lines.append("    }")
                
                # Add foreign key relationships
                for table in tables:
                    foreign_keys = adapter.get_foreign_keys(table)
                    for fk in foreign_keys:
                        ref_table = fk["referenced_table"]
                        # Mermaid relationship syntax: table1 ||--o{ table2 : relationship_name
                        mermaid_lines.append(f"    {ref_table} ||--o{{ {table} : has")
                
                mermaid_diagram = "\n".join(mermaid_lines)
                
                return {
                    "mermaid_code": mermaid_diagram,
                    "tables_count": len(tables),
                    "description": f"ERD diagram for {len(tables)} tables has been generated."
                }
        except Exception as e:
            raise
    
    @mcp.tool()
    def generate_tables_summary() -> dict:
        """Summarizes table information into a clean markdown table."""
        try:
            with adapter:
                tables = adapter.get_tables()
                
                # Markdown table header
                markdown_lines = [
                    "# 📊 Database Table Summary",
                    "",
                    "| Table Name | Row Count | Column Count | Data Size | Index Size | Total Size | Description |",
                    "|------------|-----------|--------------|-----------|------------|------------|-------------|"
                ]
                
                total_rows = 0
                total_data_size = 0
                total_index_size = 0
                tables_data = []
                
                for table in tables:
                    # Table size information
                    size_info = adapter.get_table_size(table)
                    rows = size_info.get("rows", 0)
                    data_size_mb = size_info.get("data_size_mb", 0)
                    index_size_mb = size_info.get("index_size_mb", 0)
                    total_size_mb = size_info.get("total_size_mb", 0)
                    
                    # Column count
                    schema = adapter.get_table_schema(table)
                    col_count = len(schema)
                    
                    # Format row count
                    rows_formatted = f"{rows:,}" if rows > 0 else "0"
                    
                    # Add markdown row
                    markdown_lines.append(
                        f"| `{table}` | {rows_formatted} | {col_count} | {data_size_mb}MB | {index_size_mb}MB | {total_size_mb}MB | |"
                    )
                    
                    # Calculate totals (convert MB to bytes)
                    total_rows += rows
                    total_data_size += data_size_mb * 1024 * 1024
                    total_index_size += index_size_mb * 1024 * 1024
                    
                    tables_data.append((table, rows, data_size_mb, index_size_mb, total_size_mb))
                
                # Sort (descending by row count)
                tables_data.sort(key=lambda x: x[1], reverse=True)
                
                # Add summary statistics
                markdown_lines.extend([
                    "",
                    "## 📈 Overall Statistics",
                    "",
                    f"- **Total Tables**: {len(tables)}",
                    f"- **Total Rows**: {total_rows:,}",
                    f"- **Total Data Size**: {round(total_data_size / (1024 * 1024), 2)}MB",
                    f"- **Total Index Size**: {round(total_index_size / (1024 * 1024), 2)}MB",
                    f"- **Total Database Size**: {round((total_data_size + total_index_size) / (1024 * 1024), 2)}MB"
                ])
                
                # Top 5 tables (by row count)
                if tables_data:
                    markdown_lines.extend([
                        "",
                        "## 🔝 Top Tables (by Row Count)",
                        ""
                    ])
                    
                    for i, table_data in enumerate(tables_data[:5]):
                        table_name, rows, _, _, _ = table_data
                        markdown_lines.append(f"{i+1}. **{table_name}**: {rows:,} rows")
                
                markdown_summary = "\n".join(markdown_lines)
                
                return {
                    "markdown_summary": markdown_summary,
                    "tables_count": len(tables),
                    "total_rows": total_rows,
                    "total_size_mb": round((total_data_size + total_index_size) / (1024 * 1024), 2)
                }
        except Exception as e:
            raise
    
    @mcp.tool()
    def generate_performance_report() -> dict:
        """Generates a performance analysis report with visual charts."""
        try:
            with adapter:
                tables = adapter.get_tables()
                
                # Collect table size information
                size_data = []
                for table in tables:
                    size_info = adapter.get_table_size(table)
                    if size_info:
                        rows = size_info.get("rows", 0)
                        data_size = size_info.get("data_size_mb", 0)
                        index_size = size_info.get("index_size_mb", 0)
                        total_size = data_size + index_size
                        size_data.append((table, rows, data_size, index_size, total_size))
                
                # Sort by size
                size_data.sort(key=lambda x: x[4], reverse=True)
                top_10_tables = size_data[:10]
                
                # Analyze index efficiency
                index_data = []
                all_indexes = adapter.get_indexes()
                for table_name, indexes in all_indexes.items():
                    index_count = len(indexes)
                    cardinalities = []
                    for index_info in indexes.values():
                        cardinality = index_info.get("cardinality", 0)
                        if cardinality > 0:
                            cardinalities.append(cardinality)
                    
                    avg_cardinality = sum(cardinalities) / len(cardinalities) if cardinalities else 0
                    index_data.append((table_name, index_count, avg_cardinality))
                
                # Sort by average cardinality
                index_data.sort(key=lambda x: x[2], reverse=True)
                
                # Generate markdown report
                report_lines = [
                    "# 📊 Database Performance Analysis Report",
                    "",
                    "## 💾 Table Size Analysis",
                    "",
                    "```",
                    "Table Size (MB) - Top 10",
                    "=" * 50
                ]
                
                # Generate ASCII chart
                if top_10_tables:
                    max_size = max(row[4] for row in top_10_tables) if top_10_tables else 1
                    for table_name, rows, data_size, index_size, total_size in top_10_tables:
                        bar_length = int((total_size / max_size) * 30) if max_size > 0 else 0
                        bar = "█" * bar_length + "░" * (30 - bar_length)
                        report_lines.append(f"{table_name:<20} |{bar}| {total_size:.2f}MB")
                
                report_lines.extend([
                    "```",
                    "",
                    "## 🔍 Index Efficiency Analysis",
                    "",
                    "| Table Name | Index Count | Avg. Cardinality | Efficiency |",
                    "|------------|-------------|------------------|------------|"
                ])
                
                # Index efficiency table
                for table_name, index_count, avg_cardinality in index_data:
                    efficiency = "🟢 Good" if avg_cardinality > 100 else "🟡 Average" if avg_cardinality > 10 else "🔴 Poor"
                    report_lines.append(f"| `{table_name}` | {index_count} | {avg_cardinality:.1f} | {efficiency} |")
                
                # Also add a Mermaid chart
                report_lines.extend([
                    "",
                    "## 📈 Performance Trend (Mermaid)",
                    "",
                    "```mermaid",
                    "pie title Data Distribution by Table"
                ])
                
                # Pie chart data (Top 5 tables only)
                if top_10_tables[:5]:
                    for table_name, _, _, _, total_size in top_10_tables[:5]:
                        report_lines.append(f'    "{table_name}" : {total_size:.1f}')
                
                report_lines.extend([
                    "```",
                    "",
                    "## 💡 Recommendations",
                    "",
                    "### Immediate Improvements",
                    "- 🔴 Review indexes with poor efficiency",
                    "- 📊 Consider partitioning for large tables",
                    "- 🧹 Remove unnecessary indexes",
                    "",
                    "### Needs Monitoring",
                    "- 📈 Observe data growth trends",
                    "- ⚡ Continuously check query performance",
                    "- 💾 Monitor disk usage"
                ])
                
                performance_report = "\n".join(report_lines)
                
                return {
                    "performance_report": performance_report,
                    "analyzed_tables": len(top_10_tables),
                    "top_table_size_mb": round(top_10_tables[0][4], 2) if top_10_tables else 0
                }
        except Exception as e:
            raise