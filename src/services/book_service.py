"""
Book service for business logic operations
"""

from typing import List, Dict, Any, Optional
from models.book import Book
from repositories.book_repository import BookRepository
from utils.logger import get_logger

class BookService:
    """Service class for book management business logic"""
    
    def __init__(self):
        self.repository = BookRepository()
        self.logger = get_logger()
    
    def add_book(self, book_data: Dict[str, Any]) -> Book:
        """Add a new book to the catalog
        
        Args:
            book_data: Dictionary containing book information
            
        Returns:
            Created Book instance
            
        Raises:
            ValueError: If book data is invalid or ISBN already exists
        """
        try:
            # Check if ISBN already exists
            existing_book = self.repository.find_by_isbn(book_data['isbn'])
            if existing_book:
                raise ValueError(f"Book with ISBN {book_data['isbn']} already exists")
            
            # Create and validate book
            book = Book(
                title=book_data['title'],
                author=book_data['author'],
                isbn=book_data['isbn'],
                publication_year=book_data['publication_year'],
                genre=book_data.get('genre', ''),
                total_copies=book_data.get('total_copies', 1),
                available_copies=book_data.get('available_copies', book_data.get('total_copies', 1))
            )
            
            # Save to database
            created_book = self.repository.create(book)
            
            self.logger.info(f"Added new book: {created_book.title} by {created_book.author}")
            return created_book
            
        except Exception as e:
            self.logger.error(f"Failed to add book: {e}")
            raise
    
    def update_book(self, book_id: int, book_data: Dict[str, Any]) -> Book:
        """Update an existing book
        
        Args:
            book_id: ID of the book to update
            book_data: Dictionary containing updated book information
            
        Returns:
            Updated Book instance
            
        Raises:
            ValueError: If book not found or data is invalid
        """
        try:
            # Get existing book
            existing_book = self.repository.read(book_id)
            if not existing_book:
                raise ValueError(f"Book with ID {book_id} not found")
            
            # Check if ISBN is being changed and if it conflicts
            if 'isbn' in book_data and book_data['isbn'] != existing_book.isbn:
                isbn_conflict = self.repository.find_by_isbn(book_data['isbn'])
                if isbn_conflict and isbn_conflict.id != book_id:
                    raise ValueError(f"ISBN {book_data['isbn']} is already used by another book")
            
            # Update book fields
            if 'title' in book_data:
                existing_book.title = book_data['title']
            if 'author' in book_data:
                existing_book.author = book_data['author']
            if 'isbn' in book_data:
                existing_book.isbn = book_data['isbn']
            if 'publication_year' in book_data:
                existing_book.publication_year = book_data['publication_year']
            if 'genre' in book_data:
                existing_book.genre = book_data['genre']
            if 'total_copies' in book_data:
                existing_book.total_copies = book_data['total_copies']
                # Ensure available copies don't exceed total
                if existing_book.available_copies > existing_book.total_copies:
                    existing_book.available_copies = existing_book.total_copies
            
            # Validate updated book
            existing_book.validate()
            
            # Save changes
            updated_book = self.repository.update(existing_book)
            
            self.logger.info(f"Updated book: {updated_book.title} (ID: {book_id})")
            return updated_book
            
        except Exception as e:
            self.logger.error(f"Failed to update book {book_id}: {e}")
            raise
    
    def delete_book(self, book_id: int) -> bool:
        """Delete a book from the catalog
        
        Args:
            book_id: ID of the book to delete
            
        Returns:
            True if book was deleted
            
        Raises:
            ValueError: If book has active loans
        """
        try:
            # Check if book exists
            book = self.repository.read(book_id)
            if not book:
                raise ValueError(f"Book with ID {book_id} not found")
            
            # Check if book has active loans
            if book.available_copies < book.total_copies:
                raise ValueError("Cannot delete book with active loans")
            
            # Delete book
            success = self.repository.delete(book_id)
            
            if success:
                self.logger.info(f"Deleted book: {book.title} (ID: {book_id})")
            
            return success
            
        except Exception as e:
            self.logger.error(f"Failed to delete book {book_id}: {e}")
            raise
    
    def get_book(self, book_id: int) -> Optional[Book]:
        """Get a book by ID
        
        Args:
            book_id: ID of the book
            
        Returns:
            Book instance or None if not found
        """
        try:
            return self.repository.read(book_id)
        except Exception as e:
            self.logger.error(f"Failed to get book {book_id}: {e}")
            raise
    
    def search_books(self, query: str, limit: Optional[int] = None) -> List[Book]:
        """Search books by title, author, or ISBN
        
        Args:
            query: Search query string
            limit: Maximum number of results
            
        Returns:
            List of matching books
        """
        try:
            if not query or not query.strip():
                return self.get_all_books(limit)
            
            return self.repository.search_books(query.strip(), limit)
            
        except Exception as e:
            self.logger.error(f"Failed to search books with query '{query}': {e}")
            raise
    
    def get_all_books(self, limit: Optional[int] = None) -> List[Book]:
        """Get all books in the catalog
        
        Args:
            limit: Maximum number of results
            
        Returns:
            List of all books
        """
        try:
            return self.repository.find_all(limit)
        except Exception as e:
            self.logger.error("Failed to get all books")
            raise
    
    def get_available_books(self, limit: Optional[int] = None) -> List[Book]:
        """Get books that are available for checkout
        
        Args:
            limit: Maximum number of results
            
        Returns:
            List of available books
        """
        try:
            return self.repository.find_available_books(limit)
        except Exception as e:
            self.logger.error("Failed to get available books")
            raise
    
    def get_books_by_genre(self, genre: str, limit: Optional[int] = None) -> List[Book]:
        """Get books by genre
        
        Args:
            genre: Genre to filter by
            limit: Maximum number of results
            
        Returns:
            List of books in the genre
        """
        try:
            return self.repository.find_by_genre(genre, limit)
        except Exception as e:
            self.logger.error(f"Failed to get books by genre '{genre}': {e}")
            raise
    
    def get_books_by_author(self, author: str, limit: Optional[int] = None) -> List[Book]:
        """Get books by author
        
        Args:
            author: Author name to search for
            limit: Maximum number of results
            
        Returns:
            List of books by the author
        """
        try:
            return self.repository.get_books_by_author(author, limit)
        except Exception as e:
            self.logger.error(f"Failed to get books by author '{author}': {e}")
            raise
    
    def get_book_availability(self, book_id: int) -> bool:
        """Check if a book is available for checkout
        
        Args:
            book_id: ID of the book
            
        Returns:
            True if book is available
        """
        try:
            book = self.repository.read(book_id)
            return book.is_available if book else False
        except Exception as e:
            self.logger.error(f"Failed to check availability for book {book_id}: {e}")
            return False
    
    def get_popular_books(self, limit: int = 10) -> List[Book]:
        """Get most popular books based on checkout frequency
        
        Args:
            limit: Maximum number of results
            
        Returns:
            List of popular books
        """
        try:
            return self.repository.get_popular_books(limit)
        except Exception as e:
            self.logger.error("Failed to get popular books")
            raise
    
    def get_low_stock_books(self, threshold: int = 1) -> List[Book]:
        """Get books with low stock
        
        Args:
            threshold: Stock threshold
            
        Returns:
            List of low stock books
        """
        try:
            return self.repository.get_low_stock_books(threshold)
        except Exception as e:
            self.logger.error("Failed to get low stock books")
            raise
    
    def add_copies(self, book_id: int, additional_copies: int) -> Book:
        """Add additional copies of a book
        
        Args:
            book_id: ID of the book
            additional_copies: Number of copies to add
            
        Returns:
            Updated Book instance
            
        Raises:
            ValueError: If book not found or invalid copy count
        """
        try:
            if additional_copies <= 0:
                raise ValueError("Additional copies must be positive")
            
            book = self.repository.read(book_id)
            if not book:
                raise ValueError(f"Book with ID {book_id} not found")
            
            # Update copy counts
            book.total_copies += additional_copies
            book.available_copies += additional_copies
            
            # Save changes
            updated_book = self.repository.update(book)
            
            self.logger.info(f"Added {additional_copies} copies to book: {book.title}")
            return updated_book
            
        except Exception as e:
            self.logger.error(f"Failed to add copies to book {book_id}: {e}")
            raise
    
    def remove_copies(self, book_id: int, copies_to_remove: int) -> Book:
        """Remove copies of a book
        
        Args:
            book_id: ID of the book
            copies_to_remove: Number of copies to remove
            
        Returns:
            Updated Book instance
            
        Raises:
            ValueError: If invalid operation
        """
        try:
            if copies_to_remove <= 0:
                raise ValueError("Copies to remove must be positive")
            
            book = self.repository.read(book_id)
            if not book:
                raise ValueError(f"Book with ID {book_id} not found")
            
            # Check if removal is possible
            checked_out_copies = book.total_copies - book.available_copies
            min_total_copies = checked_out_copies
            
            if book.total_copies - copies_to_remove < min_total_copies:
                raise ValueError(f"Cannot remove {copies_to_remove} copies. "
                               f"Only {book.available_copies} copies are available for removal.")
            
            # Update copy counts
            book.total_copies -= copies_to_remove
            book.available_copies = min(book.available_copies, book.total_copies - checked_out_copies)
            
            # Save changes
            updated_book = self.repository.update(book)
            
            self.logger.info(f"Removed {copies_to_remove} copies from book: {book.title}")
            return updated_book
            
        except Exception as e:
            self.logger.error(f"Failed to remove copies from book {book_id}: {e}")
            raise
    
    def get_catalog_statistics(self) -> Dict[str, Any]:
        """Get book catalog statistics
        
        Returns:
            Dictionary with catalog statistics
        """
        try:
            return self.repository.get_books_statistics()
        except Exception as e:
            self.logger.error("Failed to get catalog statistics")
            raise
    
    def validate_isbn(self, isbn: str) -> bool:
        """Validate ISBN format
        
        Args:
            isbn: ISBN to validate
            
        Returns:
            True if ISBN is valid
        """
        try:
            # Create a temporary book to use its validation
            temp_book = Book(
                title="temp",
                author="temp", 
                isbn=isbn,
                publication_year=2000
            )
            return True
        except ValueError:
            return False