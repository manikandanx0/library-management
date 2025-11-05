"""
Database connection management for the Library Management System
"""

import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Optional, Generator
from utils.logger import get_logger
from utils.config import Config

class DatabaseConnection:
    """Manages SQLite database connections with thread safety"""
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls, config: Optional[Config] = None):
        """Singleton pattern implementation"""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self, config: Optional[Config] = None):
        """Initialize database connection manager
        
        Args:
            config: Application configuration instance
        """
        if hasattr(self, '_initialized'):
            return
            
        self.config = config or Config()
        self.logger = get_logger()
        self._local = threading.local()
        self._initialized = True
        
        # Ensure database directory exists
        db_path = self.config.database_path
        db_path.parent.mkdir(parents=True, exist_ok=True)
        
        self.logger.info(f"Database connection manager initialized for: {db_path}")
    
    def _get_connection(self) -> sqlite3.Connection:
        """Get thread-local database connection
        
        Returns:
            SQLite connection for current thread
        """
        if not hasattr(self._local, 'connection') or self._local.connection is None:
            db_path = self.config.database_path
            
            try:
                # Create connection with optimized settings
                conn = sqlite3.connect(
                    str(db_path),
                    check_same_thread=False,
                    timeout=30.0
                )
                
                # Enable foreign key constraints
                conn.execute("PRAGMA foreign_keys = ON")
                
                # Set WAL mode for better concurrency
                conn.execute("PRAGMA journal_mode = WAL")
                
                # Optimize performance settings
                conn.execute("PRAGMA synchronous = NORMAL")
                conn.execute("PRAGMA cache_size = -64000")  # 64MB cache
                conn.execute("PRAGMA temp_store = MEMORY")
                
                # Set row factory for easier data access
                conn.row_factory = sqlite3.Row
                
                self._local.connection = conn
                self.logger.debug(f"Created new database connection for thread {threading.current_thread().name}")
                
            except sqlite3.Error as e:
                self.logger.error(f"Failed to connect to database: {e}")
                raise DatabaseError(f"Database connection failed: {e}")
        
        return self._local.connection
    
    @contextmanager
    def get_connection(self) -> Generator[sqlite3.Connection, None, None]:
        """Context manager for database connections
        
        Yields:
            SQLite connection with automatic transaction management
        """
        conn = self._get_connection()
        try:
            yield conn
        except Exception as e:
            conn.rollback()
            self.logger.error(f"Database transaction rolled back: {e}")
            raise
        finally:
            # Don't close connection here - keep it for thread reuse
            pass
    
    @contextmanager
    def get_transaction(self) -> Generator[sqlite3.Connection, None, None]:
        """Context manager for database transactions
        
        Yields:
            SQLite connection with automatic commit/rollback
        """
        conn = self._get_connection()
        try:
            conn.execute("BEGIN")
            yield conn
            conn.commit()
            self.logger.debug("Database transaction committed")
        except Exception as e:
            conn.rollback()
            self.logger.error(f"Database transaction rolled back: {e}")
            raise
    
    def execute_query(self, query: str, params: tuple = ()) -> sqlite3.Cursor:
        """Execute a SELECT query
        
        Args:
            query: SQL query string
            params: Query parameters
            
        Returns:
            Cursor with query results
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.execute(query, params)
                return cursor
        except sqlite3.Error as e:
            self.logger.error(f"Query execution failed: {query} - {e}")
            raise DatabaseError(f"Query failed: {e}")
    
    def execute_command(self, command: str, params: tuple = ()) -> int:
        """Execute an INSERT, UPDATE, or DELETE command
        
        Args:
            command: SQL command string
            params: Command parameters
            
        Returns:
            Number of affected rows
        """
        try:
            with self.get_transaction() as conn:
                cursor = conn.execute(command, params)
                return cursor.rowcount
        except sqlite3.Error as e:
            self.logger.error(f"Command execution failed: {command} - {e}")
            raise DatabaseError(f"Command failed: {e}")
    
    def execute_script(self, script: str) -> None:
        """Execute a SQL script (multiple statements)
        
        Args:
            script: SQL script string
        """
        try:
            with self.get_transaction() as conn:
                conn.executescript(script)
                self.logger.info("SQL script executed successfully")
        except sqlite3.Error as e:
            self.logger.error(f"Script execution failed: {e}")
            raise DatabaseError(f"Script execution failed: {e}")
    
    def get_last_insert_id(self) -> int:
        """Get the last inserted row ID
        
        Returns:
            Last insert row ID
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.execute("SELECT last_insert_rowid()")
                return cursor.fetchone()[0]
        except sqlite3.Error as e:
            self.logger.error(f"Failed to get last insert ID: {e}")
            raise DatabaseError(f"Failed to get last insert ID: {e}")
    
    def table_exists(self, table_name: str) -> bool:
        """Check if a table exists in the database
        
        Args:
            table_name: Name of the table to check
            
        Returns:
            True if table exists
        """
        try:
            query = """
                SELECT name FROM sqlite_master 
                WHERE type='table' AND name=?
            """
            with self.get_connection() as conn:
                cursor = conn.execute(query, (table_name,))
                return cursor.fetchone() is not None
        except sqlite3.Error as e:
            self.logger.error(f"Failed to check table existence: {e}")
            return False
    
    def get_table_info(self, table_name: str) -> list:
        """Get table schema information
        
        Args:
            table_name: Name of the table
            
        Returns:
            List of column information
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.execute(f"PRAGMA table_info({table_name})")
                return cursor.fetchall()
        except sqlite3.Error as e:
            self.logger.error(f"Failed to get table info: {e}")
            return []
    
    def backup_database(self, backup_path: str) -> bool:
        """Create a backup of the database
        
        Args:
            backup_path: Path for the backup file
            
        Returns:
            True if backup successful
        """
        try:
            backup_path_obj = Path(backup_path)
            backup_path_obj.parent.mkdir(parents=True, exist_ok=True)
            
            with self.get_connection() as source:
                backup = sqlite3.connect(str(backup_path_obj))
                source.backup(backup)
                backup.close()
            
            self.logger.info(f"Database backup created: {backup_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Database backup failed: {e}")
            return False
    
    def close_all_connections(self) -> None:
        """Close all database connections"""
        if hasattr(self._local, 'connection') and self._local.connection:
            try:
                self._local.connection.close()
                self._local.connection = None
                self.logger.info("Database connections closed")
            except sqlite3.Error as e:
                self.logger.error(f"Error closing database connection: {e}")
    
    def __del__(self):
        """Cleanup when object is destroyed"""
        self.close_all_connections()


class DatabaseError(Exception):
    """Custom exception for database-related errors"""
    pass


# Global database instance
_db_instance = None

def get_database(config: Optional[Config] = None) -> DatabaseConnection:
    """Get global database instance
    
    Args:
        config: Application configuration
        
    Returns:
        DatabaseConnection instance
    """
    global _db_instance
    if _db_instance is None:
        _db_instance = DatabaseConnection(config)
    return _db_instance