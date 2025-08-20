from mcp.server.fastmcp import FastMCP
import os
import logging
import sys
from dotenv import load_dotenv

# Import modules
from adapters import get_adapter
from tools.schema_tools import register_schema_tools
from tools.analysis_tools import register_analysis_tools
from tools.visualization_tools import register_visualization_tools

# Logging setup
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    stream=sys.stderr
)
logger = logging.getLogger(__name__)

# Load .env file
load_dotenv()

def get_db_config():
    """Gets database configuration from environment variables."""
    db_type = os.getenv("DB_TYPE", "mysql").lower()
    
    if db_type == "mysql":
        return {
            "host": os.getenv("DB_HOST"),
            "user": os.getenv("DB_USER"),
            "password": os.getenv("DB_PASSWORD"),
            "db": os.getenv("DB_NAME"),
            "charset": os.getenv("DB_CHARSET", "utf8mb4"),
            "port": int(os.getenv("DB_PORT", "3306"))
        }
    elif db_type == "postgresql":
        return {
            "host": os.getenv("DB_HOST"),
            "user": os.getenv("DB_USER"),
            "password": os.getenv("DB_PASSWORD"),
            "db": os.getenv("DB_NAME"),
            "port": int(os.getenv("DB_PORT", "5432")),
            "schema": os.getenv("DB_SCHEMA", "public")
        }
    elif db_type == "sqlite":
        return {
            "database": os.getenv("DB_PATH", "./database.sqlite")
        }
    else:
        raise ValueError(f"Unsupported database type: {db_type}")

def create_mcp_server():
    """Creates and configures the MCP server."""
    # Database configuration
    db_type = os.getenv("DB_TYPE", "mysql").lower()
    db_config = get_db_config()
    
    logger.info(f"Starting MCP Server - DB Type: {db_type}")
    logger.info(f"Database configuration: {db_config}")
    
    # Create MCP server (stdio mode)
    mcp = FastMCP(
        name="DatabaseMCPServer",
        mode="stdio", 
        version="2.0.0",
        description=f"{db_type.upper()} database analysis and visualization tool"
    )
    
    # Create adapter
    try:
        adapter = get_adapter(db_type, db_config)
        logger.info(f"{db_type.upper()} adapter created successfully")
    except Exception as e:
        logger.error(f"Adapter creation failed: {str(e)}")
        raise
    
    # Register MCP tools
    register_schema_tools(mcp, adapter)
    register_analysis_tools(mcp, adapter)
    register_visualization_tools(mcp, adapter)
    
    logger.info("All MCP tools have been registered")
    
    return mcp

if __name__ == "__main__":
    try:
        logger.info("Running MCP Server")
        mcp = create_mcp_server()
        mcp.run()
    except Exception as e:
        logger.error(f"An error occurred while running the MCP server: {str(e)}")
        raise