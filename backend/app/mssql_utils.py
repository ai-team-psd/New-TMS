"""
MSSQL utility functions for ANPR data synchronization.
"""
from typing import Dict, Any, Optional, Tuple

from app.core.config import settings
from app.core.logger import app_logger

# Optional import for pyodbc - gracefully handle missing ODBC driver
try:
    import pyodbc
    PYODBC_AVAILABLE = True
except ImportError as e:
    app_logger.warning(f"pyodbc not available: {str(e)}. MSSQL functionality will be disabled.")
    PYODBC_AVAILABLE = False
    pyodbc = None


def test_mssql_connection() -> Dict[str, Any]:
    """
    Test MSSQL database connection and return status information.
    
    Returns:
        dict: Connection test results with status, message, and server info
    """
    result = {
        "connected": False,
        "message": "",
        "server_info": {},
        "error": None
    }
    
    if not PYODBC_AVAILABLE:
        result["error"] = "pyodbc not available - ODBC driver not installed"
        result["message"] = "MSSQL functionality disabled: ODBC driver not found"
        return result
    
    try:
        connection_string = (
            f'DRIVER={{ODBC Driver 17 for SQL Server}};'
            f'SERVER={settings.MSSQL_SERVER};'
            f'DATABASE={settings.MSSQL_DB};'
            f'UID={settings.MSSQL_USER};'
            f'PWD={settings.MSSQL_PASSWORD};'
            f'Connection Timeout=10;'
        )
        
        app_logger.info(f"Testing MSSQL connection to {settings.MSSQL_SERVER}")
        
        with pyodbc.connect(connection_string) as conn:
            cursor = conn.cursor()
            
            # Get server information
            cursor.execute("SELECT @@VERSION as version, @@SERVERNAME as server_name, DB_NAME() as database_name")
            row = cursor.fetchone()
            
            if row:
                result["server_info"] = {
                    "version": row.version.split('\n')[0] if row.version else "Unknown",
                    "server_name": row.server_name,
                    "database_name": row.database_name
                }
            
            result["connected"] = True
            result["message"] = "Connection successful"
            app_logger.info("✅ MSSQL connection test successful")
            
    except pyodbc.Error as e:
        result["error"] = str(e)
        result["message"] = f"MSSQL connection failed: {str(e)}"
        app_logger.error(f"❌ MSSQL connection test failed: {str(e)}")
    except Exception as e:
        result["error"] = str(e)
        result["message"] = f"Unexpected error: {str(e)}"
        app_logger.error(f"❌ Unexpected error during MSSQL connection test: {str(e)}")
    
    return result


def get_mssql_table_info(table_name: str) -> Dict[str, Any]:
    """
    Get information about a specific table in the MSSQL database.
    
    Args:
        table_name: Name of the table to inspect
        
    Returns:
        dict: Table information including columns, row count, and sample data
    """
    result = {
        "exists": False,
        "columns": [],
        "row_count": 0,
        "sample_data": [],
        "error": None
    }
    
    if not PYODBC_AVAILABLE:
        result["error"] = "pyodbc not available - ODBC driver not installed"
        return result
    
    try:
        connection_string = (
            f'DRIVER={{ODBC Driver 17 for SQL Server}};'
            f'SERVER={settings.MSSQL_SERVER};'
            f'DATABASE={settings.MSSQL_DB};'
            f'UID={settings.MSSQL_USER};'
            f'PWD={settings.MSSQL_PASSWORD};'
            f'Connection Timeout=10;'
        )
        
        with pyodbc.connect(connection_string) as conn:
            cursor = conn.cursor()
            
            # Check if table exists
            cursor.execute("""
                SELECT COUNT(*) 
                FROM INFORMATION_SCHEMA.TABLES 
                WHERE TABLE_NAME = ?
            """, (table_name,))
            
            table_exists = cursor.fetchone()[0] > 0
            
            if not table_exists:
                result["error"] = f"Table '{table_name}' does not exist"
                return result
            
            result["exists"] = True
            
            # Get column information
            cursor.execute("""
                SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE, COLUMN_DEFAULT
                FROM INFORMATION_SCHEMA.COLUMNS 
                WHERE TABLE_NAME = ?
                ORDER BY ORDINAL_POSITION
            """, (table_name,))
            
            columns = []
            for row in cursor.fetchall():
                columns.append({
                    "name": row.COLUMN_NAME,
                    "type": row.DATA_TYPE,
                    "nullable": row.IS_NULLABLE == "YES",
                    "default": row.COLUMN_DEFAULT
                })
            
            result["columns"] = columns
            
            # Get row count
            cursor.execute(f"SELECT COUNT(*) FROM [{table_name}]")
            result["row_count"] = cursor.fetchone()[0]
            
            # Get sample data (first 5 rows)
            cursor.execute(f"SELECT TOP 5 * FROM [{table_name}] ORDER BY 1")
            sample_rows = []
            for row in cursor.fetchall():
                sample_rows.append([str(col) for col in row])
            
            result["sample_data"] = sample_rows
            
            app_logger.info(f"✅ Retrieved info for table '{table_name}': {result['row_count']} rows, {len(columns)} columns")
            
    except pyodbc.Error as e:
        result["error"] = f"MSSQL error: {str(e)}"
        app_logger.error(f"❌ Error getting table info for '{table_name}': {str(e)}")
    except Exception as e:
        result["error"] = f"Unexpected error: {str(e)}"
        app_logger.error(f"❌ Unexpected error getting table info for '{table_name}': {str(e)}")
    
    return result


def get_mssql_record_count_since(table_name: str, read_id_column: str, since_id: int) -> Tuple[bool, int, Optional[str]]:
    """
    Get count of records in MSSQL table since a specific read_id.
    
    Args:
        table_name: Name of the source table
        read_id_column: Name of the read_id column
        since_id: Get count of records with read_id > since_id
        
    Returns:
        tuple: (success, count, error_message)
    """
    if not PYODBC_AVAILABLE:
        return False, 0, "pyodbc not available - ODBC driver not installed"
    
    try:
        connection_string = (
            f'DRIVER={{ODBC Driver 17 for SQL Server}};'
            f'SERVER={settings.MSSQL_SERVER};'
            f'DATABASE={settings.MSSQL_DB};'
            f'UID={settings.MSSQL_USER};'
            f'PWD={settings.MSSQL_PASSWORD};'
            f'Connection Timeout=10;'
        )
        
        with pyodbc.connect(connection_string) as conn:
            cursor = conn.cursor()
            
            query = f"SELECT COUNT(*) FROM [{table_name}] WHERE [{read_id_column}] > ?"
            cursor.execute(query, (since_id,))
            
            count = cursor.fetchone()[0]
            app_logger.info(f"Found {count} new records in '{table_name}' since read_id {since_id}")
            
            return True, count, None
            
    except pyodbc.Error as e:
        error_msg = f"MSSQL error: {str(e)}"
        app_logger.error(f"❌ Error counting records: {error_msg}")
        return False, 0, error_msg
    except Exception as e:
        error_msg = f"Unexpected error: {str(e)}"
        app_logger.error(f"❌ Unexpected error counting records: {error_msg}")
        return False, 0, error_msg


def validate_mssql_source_table(table_name: str, required_columns: list[str]) -> Dict[str, Any]:
    """
    Validate that the MSSQL source table has the required structure.
    
    Args:
        table_name: Name of the table to validate
        required_columns: List of required column names
        
    Returns:
        dict: Validation results
    """
    result = {
        "valid": False,
        "missing_columns": [],
        "extra_columns": [],
        "column_types": {},
        "error": None
    }
    
    try:
        table_info = get_mssql_table_info(table_name)
        
        if table_info["error"]:
            result["error"] = table_info["error"]
            return result
        
        if not table_info["exists"]:
            result["error"] = f"Table '{table_name}' does not exist"
            return result
        
        # Check for required columns
        existing_columns = [col["name"].lower() for col in table_info["columns"]]
        required_columns_lower = [col.lower() for col in required_columns]
        
        missing_columns = [col for col in required_columns_lower if col not in existing_columns]
        extra_columns = [col for col in existing_columns if col not in required_columns_lower]
        
        result["missing_columns"] = missing_columns
        result["extra_columns"] = extra_columns
        
        # Store column types
        for col in table_info["columns"]:
            result["column_types"][col["name"].lower()] = col["type"]
        
        result["valid"] = len(missing_columns) == 0
        
        if result["valid"]:
            app_logger.info(f"✅ Table '{table_name}' validation successful")
        else:
            app_logger.warning(f"⚠️ Table '{table_name}' validation failed: missing columns {missing_columns}")
        
    except Exception as e:
        result["error"] = f"Validation error: {str(e)}"
        app_logger.error(f"❌ Error validating table '{table_name}': {str(e)}")
    
    return result


def get_mssql_health_status() -> Dict[str, Any]:
    """
    Get comprehensive health status of the MSSQL connection and source table.
    
    Returns:
        dict: Health status information
    """
    health = {
        "timestamp": None,
        "connection": {},
        "source_table": {},
        "overall_status": "unknown"
    }
    
    from datetime import datetime
    health["timestamp"] = datetime.now()
    
    # Test connection
    health["connection"] = test_mssql_connection()
    
    if health["connection"]["connected"]:
        # Validate source table (assuming default table name)
        required_columns = ["read_id", "cam_number", "plate_number", "created_at"]
        health["source_table"] = validate_mssql_source_table("anpr_source_table", required_columns)
        
        if health["source_table"]["valid"]:
            health["overall_status"] = "healthy"
        else:
            health["overall_status"] = "degraded"
    else:
        health["overall_status"] = "unhealthy"
    
    return health 