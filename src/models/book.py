"""
Book model for the Library Management System
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
import re

@dataclass
class Book:
    """Book model with validation"""
    
    title: str
    author: str
    isbn: str
    publication_year: int
    genre: str = ""
    total_copies: int = 1
    available_copies: int = 1
    id: Optional[int] = None
    created_at: Optional[datetime] = field(default_factory=datetime.now)
    updated_at: Optional[datetime] = field(default_factory=datetime.now)
    
    def __post_init__(self):
        """Validate data after initialization"""
        self.validate()
        
        # Ensure available_copies doesn't exceed total_copies
        if self.available_copies > self.total_copies:
            self.available_copies = self.total_copies
    
    def validate(self) -> None:
        """Validate book data
        
        Raises:
            ValueError: If validation fails
        """
        # Title validation
        if not self.title or not self.title.strip():
            raise ValueError("Title is required")
        if len(self.title.strip()) > 255:
            raise ValueError("Title must be 255 characters or less")
        
        # Author validation
        if not self.author or not self.author.strip():
            raise ValueError("Author is required")
        if len(self.author.strip()) > 255:
            raise ValueError("Author must be 255 characters or less")
        
        # ISBN validation
        if not self.isbn or not self.isbn.strip():
            raise ValueError("ISBN is required")
        
        cleaned_isbn = self.isbn.replace("-", "").replace(" ", "")
        if not self._is_valid_isbn(cleaned_isbn):
            raise ValueError("Invalid ISBN format")
        
        # Publication year validation
        current_year = datetime.now().year
        if self.publication_year < 1000 or self.publication_year > current_year + 1:
            raise ValueError(f"Publication year must be between 1000 and {current_year + 1}")
        
        # Copies validation
        if self.total_copies < 1:
            raise ValueError("Total copies must be at least 1")
        if self.available_copies < 0:
            raise ValueError("Available copies cannot be negative")
        if self.available_copies > self.total_copies:
            raise ValueError("Available copies cannot exceed total copies")
    
    def _is_valid_isbn(self, isbn: str) -> bool:
        """Validate ISBN format (ISBN-10 or ISBN-13)
        
        Args:
            isbn: ISBN string without hyphens or spaces
            
        Returns:
            True if valid ISBN format
        """
        if len(isbn) == 10:
            return self._is_valid_isbn10(isbn)
        elif len(isbn) == 13:
            return self._is_valid_isbn13(isbn)
        return False
    
    def _is_valid_isbn10(self, isbn: str) -> bool:
        """Validate ISBN-10 format
        
        Args:
            isbn: 10-character ISBN string
            
        Returns:
            True if valid ISBN-10
        """
        if not re.match(r'^\d{9}[\dX]$', isbn):
            return False
        
        # Calculate checksum
        total = 0
        for i in range(9):
            total += int(isbn[i]) * (10 - i)
        
        check_digit = isbn[9]
        if check_digit == 'X':
            total += 10
        else:
            total += int(check_digit)
        
        return total % 11 == 0
    
    def _is_valid_isbn13(self, isbn: str) -> bool:
        """Validate ISBN-13 format
        
        Args:
            isbn: 13-character ISBN string
            
        Returns:
            True if valid ISBN-13
        """
        if not re.match(r'^\d{13}$', isbn):
            return False
        
        # Calculate checksum
        total = 0
        for i in range(12):
            multiplier = 1 if i % 2 == 0 else 3
            total += int(isbn[i]) * multiplier
        
        check_digit = (10 - (total % 10)) % 10
        return int(isbn[12]) == check_digit
    
    @property
    def is_available(self) -> bool:
        """Check if book is available for checkout"""
        return self.available_copies > 0
    
    @property
    def formatted_isbn(self) -> str:
        """Get formatted ISBN with hyphens"""
        cleaned = self.isbn.replace("-", "").replace(" ", "")
        if len(cleaned) == 10:
            return f"{cleaned[:1]}-{cleaned[1:4]}-{cleaned[4:9]}-{cleaned[9:]}"
        elif len(cleaned) == 13:
            return f"{cleaned[:3]}-{cleaned[3:4]}-{cleaned[4:6]}-{cleaned[6:12]}-{cleaned[12:]}"
        return self.isbn
    
    def checkout_copy(self) -> bool:
        """Checkout one copy of the book
        
        Returns:
            True if checkout successful, False if no copies available
        """
        if self.available_copies > 0:
            self.available_copies -= 1
            self.updated_at = datetime.now()
            return True
        return False
    
    def return_copy(self) -> bool:
        """Return one copy of the book
        
        Returns:
            True if return successful, False if all copies already returned
        """
        if self.available_copies < self.total_copies:
            self.available_copies += 1
            self.updated_at = datetime.now()
            return True
        return False
    
    def to_dict(self) -> dict:
        """Convert book to dictionary representation"""
        return {
            'id': self.id,
            'title': self.title,
            'author': self.author,
            'isbn': self.isbn,
            'publication_year': self.publication_year,
            'genre': self.genre,
            'total_copies': self.total_copies,
            'available_copies': self.available_copies,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'Book':
        """Create Book instance from dictionary
        
        Args:
            data: Dictionary containing book data
            
        Returns:
            Book instance
        """
        # Parse datetime fields
        created_at = None
        if data.get('created_at'):
            created_at = datetime.fromisoformat(data['created_at'])
        
        updated_at = None
        if data.get('updated_at'):
            updated_at = datetime.fromisoformat(data['updated_at'])
        
        return cls(
            id=data.get('id'),
            title=data['title'],
            author=data['author'],
            isbn=data['isbn'],
            publication_year=data['publication_year'],
            genre=data.get('genre', ''),
            total_copies=data.get('total_copies', 1),
            available_copies=data.get('available_copies', 1),
            created_at=created_at,
            updated_at=updated_at
        )
    
    def __str__(self) -> str:
        """String representation of book"""
        return f"{self.title} by {self.author} (ISBN: {self.formatted_isbn})"