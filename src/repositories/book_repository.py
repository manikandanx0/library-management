"""
Book repository for data access operations
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
from models.book import Book
from repositories.base_repository import BaseRepository

class BookRepository(BaseRepository):
    """Repository for book data access operations"""
    
    @property
    def table_name(self) -> str:
        return "books"
    
    def _row_to_model(self, row: Dict[str, Any]) -> Book:
        """Convert database row to Book model"""
        # Parse datetime fields
        created_at = None
        if row.get('created_at'):
            created_at = datetime.fromisoformat(row['created_at'])
        
        updated_at = None
        if row.get('updated_at'):
            updated_at = datetime.fromisoformat(row['updated_at'])
        
        return Book(
            id=row['id'],
            title=row['title'],
            author=row['author'],
            isbn=row['isbn'],
            publication_year=row['publication_year'],
            genre=row.get('genre', ''),
            total_copies=row.get('total_copies', 1),
            available_copies=row.get('available_copies', 1),
            created_at=created_at,
            updated_at=updated_at
        )
    
    def _model_to_dict(self, model: Book) -> Dict[str, Any]:
        """Convert Book model to dictionary for database"""
        return {
            'id': model.id,
            'title': model.title,
            'author': model.author,
            'isbn': model.isbn,
            'publication_year': model.publication_year,
            'genre': model.genre,
            'total_copies': model.total_copies,
            'available_copies': model.available_copies,
            'created_at': model.created_at.isoformat() if model.created_at else None,
            'updated_at': model.updated_at.isoformat() if model.updated_at else None
        }
    
    def search_books(self, query: str, limit: Optional[int] = None) -> List[Book]:
        """Search books by title, author, or ISBN
        
        Args:
            query: Search query string
            limit: Maximum number of results to return
            
        Returns:
            List of matching books
        """
        try:
            search_pattern = f"%{query.strip()}%"
            
            sql = """
                SELECT * FROM books 
                WHERE title LIKE ? OR author LIKE ? OR isbn LIKE ?
                ORDER BY 
                    CASE 
                        WHEN title LIKE ? THEN 1
                        WHEN author LIKE ? THEN 2
                        WHEN isbn LIKE ? THEN 3
                        ELSE 4
                    END,
                    title
            """
            
            params = (search_pattern, search_pattern, search_pattern,
                     search_pattern, search_pattern, search_pattern)
            
            if limit:
                sql += f" LIMIT {limit}"
            
            with self.db.get_connection() as conn:
                cursor = conn.execute(sql, params)
                rows = cursor.fetchall()
                
                return [self._row_to_model(dict(row)) for row in rows]
                
        except Exception as e:
            self.logger.error(f"Failed to search books: {e}")
            raise
    
    def find_by_isbn(self, isbn: str) -> Optional[Book]:
        """Find book by ISBN
        
        Args:
            isbn: ISBN to search for
            
        Returns:
            Book if found, None otherwise
        """
        try:
            # Clean ISBN for search
            clean_isbn = isbn.replace("-", "").replace(" ", "")
            
            sql = """
                SELECT * FROM books 
                WHERE REPLACE(REPLACE(isbn, '-', ''), ' ', '') = ?
                LIMIT 1
            """
            
            with self.db.get_connection() as conn:
                cursor = conn.execute(sql, (clean_isbn,))
                row = cursor.fetchone()
                
                if row:
                    return self._row_to_model(dict(row))
                return None
                
        except Exception as e:
            self.logger.error(f"Failed to find book by ISBN {isbn}: {e}")
            raise
    
    def find_by_genre(self, genre: str, limit: Optional[int] = None) -> List[Book]:
        """Find books by genre
        
        Args:
            genre: Genre to search for
            limit: Maximum number of results
            
        Returns:
            List of books in the genre
        """
        try:
            sql = "SELECT * FROM books WHERE genre LIKE ? ORDER BY title"
            params = (f"%{genre}%",)
            
            if limit:
                sql += f" LIMIT {limit}"
            
            with self.db.get_connection() as conn:
                cursor = conn.execute(sql, params)
                rows = cursor.fetchall()
                
                return [self._row_to_model(dict(row)) for row in rows]
                
        except Exception as e:
            self.logger.error(f"Failed to find books by genre {genre}: {e}")
            raise
    
    def find_available_books(self, limit: Optional[int] = None) -> List[Book]:
        """Find books that are available for checkout
        
        Args:
            limit: Maximum number of results
            
        Returns:
            List of available books
        """
        try:
            sql = "SELECT * FROM books WHERE available_copies > 0 ORDER BY title"
            
            if limit:
                sql += f" LIMIT {limit}"
            
            with self.db.get_connection() as conn:
                cursor = conn.execute(sql)
                rows = cursor.fetchall()
                
                return [self._row_to_model(dict(row)) for row in rows]
                
        except Exception as e:
            self.logger.error("Failed to find available books")
            raise
    
    def find_unavailable_books(self, limit: Optional[int] = None) -> List[Book]:
        """Find books that are currently unavailable
        
        Args:
            limit: Maximum number of results
            
        Returns:
            List of unavailable books
        """
        try:
            sql = "SELECT * FROM books WHERE available_copies = 0 ORDER BY title"
            
            if limit:
                sql += f" LIMIT {limit}"
            
            with self.db.get_connection() as conn:
                cursor = conn.execute(sql)
                rows = cursor.fetchall()
                
                return [self._row_to_model(dict(row)) for row in rows]
                
        except Exception as e:
            self.logger.error("Failed to find unavailable books")
            raise
    
    def get_books_by_author(self, author: str, limit: Optional[int] = None) -> List[Book]:
        """Get all books by a specific author
        
        Args:
            author: Author name to search for
            limit: Maximum number of results
            
        Returns:
            List of books by the author
        """
        try:
            sql = "SELECT * FROM books WHERE author LIKE ? ORDER BY publication_year DESC, title"
            params = (f"%{author}%",)
            
            if limit:
                sql += f" LIMIT {limit}"
            
            with self.db.get_connection() as conn:
                cursor = conn.execute(sql, params)
                rows = cursor.fetchall()
                
                return [self._row_to_model(dict(row)) for row in rows]
                
        except Exception as e:
            self.logger.error(f"Failed to find books by author {author}: {e}")
            raise
    
    def get_popular_books(self, limit: int = 10) -> List[Book]:
        """Get most popular books based on checkout frequency
        
        Args:
            limit: Maximum number of results
            
        Returns:
            List of popular books
        """
        try:
            sql = """
                SELECT b.*, COUNT(t.id) as checkout_count
                FROM books b
                LEFT JOIN transactions t ON b.id = t.book_id
                GROUP BY b.id
                ORDER BY checkout_count DESC, b.title
                LIMIT ?
            """
            
            with self.db.get_connection() as conn:
                cursor = conn.execute(sql, (limit,))
                rows = cursor.fetchall()
                
                return [self._row_to_model(dict(row)) for row in rows]
                
        except Exception as e:
            self.logger.error("Failed to get popular books")
            raise
    
    def update_availability(self, book_id: int, available_copies: int) -> bool:
        """Update book availability
        
        Args:
            book_id: ID of the book
            available_copies: New available copies count
            
        Returns:
            True if update successful
        """
        try:
            sql = """
                UPDATE books 
                SET available_copies = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ? AND available_copies != ?
            """
            
            rows_affected = self.db.execute_command(sql, (available_copies, book_id, available_copies))
            
            if rows_affected > 0:
                self.logger.debug(f"Updated availability for book {book_id} to {available_copies}")
                return True
            return False
            
        except Exception as e:
            self.logger.error(f"Failed to update book availability: {e}")
            raise
    
    def get_low_stock_books(self, threshold: int = 1) -> List[Book]:
        """Get books with low stock (available copies <= threshold)
        
        Args:
            threshold: Stock threshold
            
        Returns:
            List of low stock books
        """
        try:
            sql = """
                SELECT * FROM books 
                WHERE available_copies <= ? AND total_copies > 0
                ORDER BY available_copies ASC, title
            """
            
            with self.db.get_connection() as conn:
                cursor = conn.execute(sql, (threshold,))
                rows = cursor.fetchall()
                
                return [self._row_to_model(dict(row)) for row in rows]
                
        except Exception as e:
            self.logger.error("Failed to get low stock books")
            raise
    
    def get_books_statistics(self) -> Dict[str, Any]:
        """Get book collection statistics
        
        Returns:
            Dictionary with various statistics
        """
        try:
            stats = {}
            
            with self.db.get_connection() as conn:
                # Total books
                cursor = conn.execute("SELECT COUNT(*) FROM books")
                stats['total_books'] = cursor.fetchone()[0]
                
                # Total copies
                cursor = conn.execute("SELECT SUM(total_copies) FROM books")
                result = cursor.fetchone()[0]
                stats['total_copies'] = result if result else 0
                
                # Available copies
                cursor = conn.execute("SELECT SUM(available_copies) FROM books")
                result = cursor.fetchone()[0]
                stats['available_copies'] = result if result else 0
                
                # Checked out copies
                stats['checked_out_copies'] = stats['total_copies'] - stats['available_copies']
                
                # Books by genre
                cursor = conn.execute("""
                    SELECT genre, COUNT(*) as count 
                    FROM books 
                    WHERE genre != '' 
                    GROUP BY genre 
                    ORDER BY count DESC
                """)
                stats['books_by_genre'] = dict(cursor.fetchall())
                
                # Most prolific authors
                cursor = conn.execute("""
                    SELECT author, COUNT(*) as book_count 
                    FROM books 
                    GROUP BY author 
                    ORDER BY book_count DESC 
                    LIMIT 10
                """)
                stats['top_authors'] = dict(cursor.fetchall())
            
            return stats
            
        except Exception as e:
            self.logger.error("Failed to get book statistics")
            raise