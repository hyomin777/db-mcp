from .base import DatabaseAdapter
from .mysql import MySQLAdapter

try:
    from .postgresql import PostgreSQLAdapter
    POSTGRESQL_AVAILABLE = True
except ImportError:
    POSTGRESQL_AVAILABLE = False

__all__ = ['DatabaseAdapter', 'MySQLAdapter']

if POSTGRESQL_AVAILABLE:
    __all__.append('PostgreSQLAdapter')

def get_adapter(db_type: str, config: dict) -> DatabaseAdapter:
    """Adapter factory function."""
    if db_type.lower() == 'mysql':
        return MySQLAdapter(config)
    elif db_type.lower() == 'postgresql' and POSTGRESQL_AVAILABLE:
        return PostgreSQLAdapter(config)
    else:
        raise ValueError(f"Unsupported database type: {db_type}")
