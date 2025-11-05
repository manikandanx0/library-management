"""
Transaction model for the Library Management System
"""

from dataclasses import dataclass, field
from datetime import datetime, date, timedelta
from decimal import Decimal
from typing import Optional

@dataclass
class Transaction:
    """Transaction model for book lending operations"""
    
    member_id: int
    book_id: int
    checkout_date: date
    due_date: date
    return_date: Optional[date] = None
    is_returned: bool = False
    fine_amount: Decimal = field(default_factory=lambda: Decimal('0.00'))
    id: Optional[int] = None
    created_at: Optional[datetime] = field(default_factory=datetime.now)
    updated_at: Optional[datetime] = field(default_factory=datetime.now)
    
    def __post_init__(self):
        """Validate data after initialization"""
        self.validate()
    
    def validate(self) -> None:
        """Validate transaction data
        
        Raises:
            ValueError: If validation fails
        """
        # Member ID validation
        if not isinstance(self.member_id, int) or self.member_id <= 0:
            raise ValueError("Member ID must be a positive integer")
        
        # Book ID validation
        if not isinstance(self.book_id, int) or self.book_id <= 0:
            raise ValueError("Book ID must be a positive integer")
        
        # Checkout date validation
        if not isinstance(self.checkout_date, date):
            raise ValueError("Checkout date must be a valid date")
        
        # Due date validation
        if not isinstance(self.due_date, date):
            raise ValueError("Due date must be a valid date")
        
        if self.due_date < self.checkout_date:
            raise ValueError("Due date cannot be before checkout date")
        
        # Return date validation (if provided)
        if self.return_date is not None:
            if not isinstance(self.return_date, date):
                raise ValueError("Return date must be a valid date")
            
            if self.return_date < self.checkout_date:
                raise ValueError("Return date cannot be before checkout date")
        
        # Fine amount validation
        if not isinstance(self.fine_amount, Decimal):
            try:
                self.fine_amount = Decimal(str(self.fine_amount))
            except (ValueError, TypeError):
                raise ValueError("Fine amount must be a valid decimal number")
        
        if self.fine_amount < 0:
            raise ValueError("Fine amount cannot be negative")
        
        # Consistency validation
        if self.is_returned and self.return_date is None:
            raise ValueError("Return date is required when book is marked as returned")
        
        if not self.is_returned and self.return_date is not None:
            # Auto-mark as returned if return date is provided
            self.is_returned = True
    
    @property
    def days_overdue(self) -> int:
        """Calculate days overdue
        
        Returns:
            Number of days overdue (0 if not overdue or returned)
        """
        if self.is_returned:
            # Calculate based on return date
            if self.return_date > self.due_date:
                return (self.return_date - self.due_date).days
            return 0
        else:
            # Calculate based on current date
            today = date.today()
            if today > self.due_date:
                return (today - self.due_date).days
            return 0
    
    @property
    def is_overdue(self) -> bool:
        """Check if transaction is overdue"""
        return self.days_overdue > 0
    
    @property
    def loan_duration(self) -> int:
        """Get loan duration in days"""
        end_date = self.return_date if self.is_returned else date.today()
        return (end_date - self.checkout_date).days
    
    def calculate_fine(self, daily_fine_rate: Decimal = Decimal('0.50')) -> Decimal:
        """Calculate fine amount based on overdue days
        
        Args:
            daily_fine_rate: Fine amount per day overdue
            
        Returns:
            Calculated fine amount
        """
        if self.days_overdue <= 0:
            return Decimal('0.00')
        
        calculated_fine = Decimal(str(self.days_overdue)) * daily_fine_rate
        return calculated_fine.quantize(Decimal('0.01'))
    
    def update_fine(self, daily_fine_rate: Decimal = Decimal('0.50')) -> None:
        """Update fine amount based on current overdue status
        
        Args:
            daily_fine_rate: Fine amount per day overdue
        """
        self.fine_amount = self.calculate_fine(daily_fine_rate)
        self.updated_at = datetime.now()
    
    def return_book(self, return_date: date = None, daily_fine_rate: Decimal = Decimal('0.50')) -> None:
        """Mark book as returned and calculate final fine
        
        Args:
            return_date: Date book was returned (defaults to today)
            daily_fine_rate: Fine amount per day overdue
        """
        if self.is_returned:
            raise ValueError("Book is already marked as returned")
        
        if return_date is None:
            return_date = date.today()
        
        if return_date < self.checkout_date:
            raise ValueError("Return date cannot be before checkout date")
        
        self.return_date = return_date
        self.is_returned = True
        self.update_fine(daily_fine_rate)
        self.updated_at = datetime.now()
    
    def extend_due_date(self, new_due_date: date) -> None:
        """Extend the due date for the transaction
        
        Args:
            new_due_date: New due date
            
        Raises:
            ValueError: If book is already returned or new date is invalid
        """
        if self.is_returned:
            raise ValueError("Cannot extend due date for returned book")
        
        if new_due_date <= self.due_date:
            raise ValueError("New due date must be after current due date")
        
        if new_due_date <= date.today():
            raise ValueError("New due date must be in the future")
        
        self.due_date = new_due_date
        self.updated_at = datetime.now()
    
    def to_dict(self) -> dict:
        """Convert transaction to dictionary representation"""
        return {
            'id': self.id,
            'member_id': self.member_id,
            'book_id': self.book_id,
            'checkout_date': self.checkout_date.isoformat(),
            'due_date': self.due_date.isoformat(),
            'return_date': self.return_date.isoformat() if self.return_date else None,
            'is_returned': self.is_returned,
            'fine_amount': str(self.fine_amount),
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'Transaction':
        """Create Transaction instance from dictionary
        
        Args:
            data: Dictionary containing transaction data
            
        Returns:
            Transaction instance
        """
        # Parse date fields
        checkout_date = date.fromisoformat(data['checkout_date'])
        due_date = date.fromisoformat(data['due_date'])
        
        return_date = None
        if data.get('return_date'):
            return_date = date.fromisoformat(data['return_date'])
        
        created_at = None
        if data.get('created_at'):
            created_at = datetime.fromisoformat(data['created_at'])
        
        updated_at = None
        if data.get('updated_at'):
            updated_at = datetime.fromisoformat(data['updated_at'])
        
        # Parse fine amount
        fine_amount = Decimal('0.00')
        if data.get('fine_amount'):
            fine_amount = Decimal(str(data['fine_amount']))
        
        return cls(
            id=data.get('id'),
            member_id=data['member_id'],
            book_id=data['book_id'],
            checkout_date=checkout_date,
            due_date=due_date,
            return_date=return_date,
            is_returned=data.get('is_returned', False),
            fine_amount=fine_amount,
            created_at=created_at,
            updated_at=updated_at
        )
    
    @classmethod
    def create_checkout(cls, member_id: int, book_id: int, 
                       loan_period_days: int = 14) -> 'Transaction':
        """Create a new checkout transaction
        
        Args:
            member_id: ID of the member checking out the book
            book_id: ID of the book being checked out
            loan_period_days: Number of days for the loan period
            
        Returns:
            New Transaction instance
        """
        checkout_date = date.today()
        due_date = checkout_date + timedelta(days=loan_period_days)
        
        return cls(
            member_id=member_id,
            book_id=book_id,
            checkout_date=checkout_date,
            due_date=due_date
        )
    
    def __str__(self) -> str:
        """String representation of transaction"""
        status = "Returned" if self.is_returned else "Checked Out"
        overdue_info = f" (Overdue: {self.days_overdue} days)" if self.is_overdue and not self.is_returned else ""
        return f"Transaction {self.id}: Member {self.member_id}, Book {self.book_id} - {status}{overdue_info}"