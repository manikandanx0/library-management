"""
Base repository class with common CRUD operations
"""

from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any, Type, TypeVar
from database.connection import get_database, DatabaseError
from utils.logger import get_logger

T = TypeVar('T')

class BaseRepository(ABC):
    """Abstract base repository with common CRUD operations"""
    
    def __init__(self):
        self.db = get_database()
        self.logger = get_logger()
    
    @property
    @abstractmethod
    def table_name(self) -> str:
        """Table name for this repository"""
        pass
    
    @abstractmethod
    def _row_to_model(self, row: Dict[str, Any]) -> T:
        """Convert database row to model instance"""
        pass
    
    @abstractmethod
    def _model_to_dict(self, model: T) -> Dict[str, Any]:
        """Convert model instance to dictionary for database"""
        pass
    
    def create(self, model: T) -> T:
        """Create a new record
        
        Args:
            model: Model instance to create
            
        Returns:
            Created model with ID assigned
        """
        try:
            data = self._model_to_dict(model)
            
            # Remove id and timestamps for insert
            data.pop('id', None)
            data.pop('created_at', None)
            data.pop('updated_at', None)
            
            # Build INSERT query
            columns = list(data.keys())
            placeholders = ', '.join(['?' for _ in columns])
            values = [data[col] for col in columns]
            
            query = f"""
                INSERT INTO {self.table_name} ({', '.join(columns)})
                VALUES ({placeholders})
            """
            
            self.db.execute_command(query, tuple(values))
            
            # Get the created record with ID
            last_id = self.db.get_last_insert_id()
            created_model = self.read(last_id)
            
            self.logger.debug(f"Created {self.table_name} record with ID: {last_id}")
            return created_model
            
        except Exception as e:
            self.logger.error(f"Failed to create {self.table_name} record: {e}")
            raise DatabaseError(f"Create operation failed: {e}")
    
    def read(self, record_id: int) -> Optional[T]:
        """Read a record by ID
        
        Args:
            record_id: ID of the record to read
            
        Returns:
            Model instance or None if not found
        """
        try:
            query = f"SELECT * FROM {self.table_name} WHERE id = ?"
            
            with self.db.get_connection() as conn:
                cursor = conn.execute(query, (record_id,))
                row = cursor.fetchone()
                
                if row:
                    return self._row_to_model(dict(row))
                return None
                
        except Exception as e:
            self.logger.error(f"Failed to read {self.table_name} record {record_id}: {e}")
            raise DatabaseError(f"Read operation failed: {e}")
    
    def update(self, model: T) -> T:
        """Update an existing record
        
        Args:
            model: Model instance with updated data
            
        Returns:
            Updated model instance
        """
        try:
            data = self._model_to_dict(model)
            record_id = data.pop('id')
            
            if record_id is None:
                raise ValueError("Model must have an ID for update operation")
            
            # Remove timestamps - they'll be handled by triggers
            data.pop('created_at', None)
            data.pop('updated_at', None)
            
            # Build UPDATE query
            set_clauses = [f"{col} = ?" for col in data.keys()]
            values = list(data.values()) + [record_id]
            
            query = f"""
                UPDATE {self.table_name} 
                SET {', '.join(set_clauses)}
                WHERE id = ?
            """
            
            rows_affected = self.db.execute_command(query, tuple(values))
            
            if rows_affected == 0:
                raise DatabaseError(f"No {self.table_name} record found with ID: {record_id}")
            
            # Return updated record
            updated_model = self.read(record_id)
            self.logger.debug(f"Updated {self.table_name} record with ID: {record_id}")
            return updated_model
            
        except Exception as e:
            self.logger.error(f"Failed to update {self.table_name} record: {e}")
            raise DatabaseError(f"Update operation failed: {e}")
    
    def delete(self, record_id: int) -> bool:
        """Delete a record by ID
        
        Args:
            record_id: ID of the record to delete
            
        Returns:
            True if record was deleted
        """
        try:
            query = f"DELETE FROM {self.table_name} WHERE id = ?"
            rows_affected = self.db.execute_command(query, (record_id,))
            
            success = rows_affected > 0
            if success:
                self.logger.debug(f"Deleted {self.table_name} record with ID: {record_id}")
            else:
                self.logger.warning(f"No {self.table_name} record found with ID: {record_id}")
            
            return success
            
        except Exception as e:
            self.logger.error(f"Failed to delete {self.table_name} record {record_id}: {e}")
            raise DatabaseError(f"Delete operation failed: {e}")
    
    def find_all(self, limit: Optional[int] = None, offset: int = 0) -> List[T]:
        """Find all records
        
        Args:
            limit: Maximum number of records to return
            offset: Number of records to skip
            
        Returns:
            List of model instances
        """
        try:
            query = f"SELECT * FROM {self.table_name} ORDER BY id"
            
            if limit is not None:
                query += f" LIMIT {limit} OFFSET {offset}"
            
            with self.db.get_connection() as conn:
                cursor = conn.execute(query)
                rows = cursor.fetchall()
                
                return [self._row_to_model(dict(row)) for row in rows]
                
        except Exception as e:
            self.logger.error(f"Failed to find all {self.table_name} records: {e}")
            raise DatabaseError(f"Find all operation failed: {e}")
    
    def find_by_criteria(self, criteria: Dict[str, Any], 
                        limit: Optional[int] = None, 
                        offset: int = 0) -> List[T]:
        """Find records by criteria
        
        Args:
            criteria: Dictionary of column-value pairs for filtering
            limit: Maximum number of records to return
            offset: Number of records to skip
            
        Returns:
            List of matching model instances
        """
        try:
            if not criteria:
                return self.find_all(limit, offset)
            
            # Build WHERE clause
            where_clauses = []
            values = []
            
            for column, value in criteria.items():
                if value is None:
                    where_clauses.append(f"{column} IS NULL")
                else:
                    where_clauses.append(f"{column} = ?")
                    values.append(value)
            
            query = f"""
                SELECT * FROM {self.table_name} 
                WHERE {' AND '.join(where_clauses)}
                ORDER BY id
            """
            
            if limit is not None:
                query += f" LIMIT {limit} OFFSET {offset}"
            
            with self.db.get_connection() as conn:
                cursor = conn.execute(query, tuple(values))
                rows = cursor.fetchall()
                
                return [self._row_to_model(dict(row)) for row in rows]
                
        except Exception as e:
            self.logger.error(f"Failed to find {self.table_name} records by criteria: {e}")
            raise DatabaseError(f"Find by criteria operation failed: {e}")
    
    def count(self, criteria: Optional[Dict[str, Any]] = None) -> int:
        """Count records matching criteria
        
        Args:
            criteria: Optional dictionary of column-value pairs for filtering
            
        Returns:
            Number of matching records
        """
        try:
            if criteria:
                where_clauses = []
                values = []
                
                for column, value in criteria.items():
                    if value is None:
                        where_clauses.append(f"{column} IS NULL")
                    else:
                        where_clauses.append(f"{column} = ?")
                        values.append(value)
                
                query = f"""
                    SELECT COUNT(*) FROM {self.table_name} 
                    WHERE {' AND '.join(where_clauses)}
                """
                
                with self.db.get_connection() as conn:
                    cursor = conn.execute(query, tuple(values))
                    return cursor.fetchone()[0]
            else:
                query = f"SELECT COUNT(*) FROM {self.table_name}"
                
                with self.db.get_connection() as conn:
                    cursor = conn.execute(query)
                    return cursor.fetchone()[0]
                    
        except Exception as e:
            self.logger.error(f"Failed to count {self.table_name} records: {e}")
            raise DatabaseError(f"Count operation failed: {e}")
    
    def exists(self, record_id: int) -> bool:
        """Check if a record exists by ID
        
        Args:
            record_id: ID of the record to check
            
        Returns:
            True if record exists
        """
        try:
            query = f"SELECT 1 FROM {self.table_name} WHERE id = ? LIMIT 1"
            
            with self.db.get_connection() as conn:
                cursor = conn.execute(query, (record_id,))
                return cursor.fetchone() is not None
                
        except Exception as e:
            self.logger.error(f"Failed to check existence of {self.table_name} record {record_id}: {e}")
            return False
    
    def execute_custom_query(self, query: str, params: tuple = ()) -> List[Dict[str, Any]]:
        """Execute a custom query and return raw results
        
        Args:
            query: SQL query string
            params: Query parameters
            
        Returns:
            List of dictionaries representing rows
        """
        try:
            with self.db.get_connection() as conn:
                cursor = conn.execute(query, params)
                rows = cursor.fetchall()
                return [dict(row) for row in rows]
                
        except Exception as e:
            self.logger.error(f"Failed to execute custom query: {e}")
            raise DatabaseError(f"Custom query failed: {e}")