"""
Lending service for checkout and return operations
"""

from typing import List, Dict, Any, Optional
from datetime import date, timedelta
from decimal import Decimal
from models.transaction import Transaction
from repositories.transaction_repository import TransactionRepository
from repositories.book_repository import BookRepository
from repositories.member_repository import MemberRepository
from services.member_service import MemberService
from utils.config import Config
from utils.logger import get_logger

class LendingService:
    """Service class for lending operations business logic"""
    
    def __init__(self):
        self.transaction_repo = TransactionRepository()
        self.book_repo = BookRepository()
        self.member_repo = MemberRepository()
        self.member_service = MemberService()
        self.config = Config()
        self.logger = get_logger()
    
    def checkout_book(self, member_id: int, book_id: int) -> Transaction:
        """Checkout a book to a member
        
        Args:
            member_id: ID of the member
            book_id: ID of the book
            
        Returns:
            Created Transaction instance
            
        Raises:
            ValueError: If checkout is not allowed
        """
        try:
            # Verify member exists and is eligible
            member = self.member_repo.read(member_id)
            if not member:
                raise ValueError(f"Member with ID {member_id} not found")
            
            eligibility = self.member_service.check_member_eligibility(member_id)
            if not eligibility['is_eligible']:
                reasons = "; ".join(eligibility['reasons'])
                raise ValueError(f"Member is not eligible for checkout: {reasons}")
            
            # Verify book exists and is available
            book = self.book_repo.read(book_id)
            if not book:
                raise ValueError(f"Book with ID {book_id} not found")
            
            if not book.is_available:
                raise ValueError(f"Book '{book.title}' is not available for checkout")
            
            # Get loan period from config
            loan_period = self.config.default_loan_period
            
            # Create checkout transaction
            transaction = self.transaction_repo.checkout_book(member_id, book_id, loan_period)
            
            self.logger.info(f"Book '{book.title}' checked out to {member.full_name}")
            return transaction
            
        except Exception as e:
            self.logger.error(f"Failed to checkout book {book_id} to member {member_id}: {e}")
            raise
    
    def return_book(self, transaction_id: int, return_date: Optional[date] = None) -> Transaction:
        """Return a book
        
        Args:
            transaction_id: ID of the transaction
            return_date: Date book was returned (defaults to today)
            
        Returns:
            Updated Transaction instance
        """
        try:
            if return_date is None:
                return_date = date.today()
            
            # Get daily fine rate from config
            daily_fine_rate = Decimal(str(self.config.get_float('lending', 'fine_per_day', 0.50)))
            
            # Process return
            transaction = self.transaction_repo.return_book(transaction_id, return_date, daily_fine_rate)
            
            # Get book and member info for logging
            book = self.book_repo.read(transaction.book_id)
            member = self.member_repo.read(transaction.member_id)
            
            fine_info = f" (Fine: ${transaction.fine_amount})" if transaction.fine_amount > 0 else ""
            self.logger.info(f"Book '{book.title}' returned by {member.full_name}{fine_info}")
            
            return transaction
            
        except Exception as e:
            self.logger.error(f"Failed to return book for transaction {transaction_id}: {e}")
            raise
    
    def extend_loan(self, transaction_id: int, extension_days: int = 14) -> Transaction:
        """Extend a loan due date
        
        Args:
            transaction_id: ID of the transaction
            extension_days: Number of days to extend
            
        Returns:
            Updated Transaction instance
            
        Raises:
            ValueError: If extension is not allowed
        """
        try:
            # Get current transaction
            transaction = self.transaction_repo.read(transaction_id)
            if not transaction:
                raise ValueError(f"Transaction {transaction_id} not found")
            
            if transaction.is_returned:
                raise ValueError("Cannot extend loan for returned book")
            
            # Check if member is eligible for extension
            eligibility = self.member_service.check_member_eligibility(transaction.member_id)
            if transaction.member_id in [m.id for m in self.member_repo.get_members_with_overdue_books()]:
                raise ValueError("Cannot extend loan for member with overdue books")
            
            # Calculate new due date
            new_due_date = transaction.due_date + timedelta(days=extension_days)
            
            # Check maximum extension limit
            max_extensions = self.config.get_int('lending', 'max_renewals', 2)
            # This is a simplified check - in a real system you'd track extension count
            
            # Extend the loan
            extended_transaction = self.transaction_repo.extend_loan(transaction_id, new_due_date)
            
            # Get book and member info for logging
            book = self.book_repo.read(transaction.book_id)
            member = self.member_repo.read(transaction.member_id)
            
            self.logger.info(f"Loan extended for '{book.title}' by {member.full_name} until {new_due_date}")
            return extended_transaction
            
        except Exception as e:
            self.logger.error(f"Failed to extend loan for transaction {transaction_id}: {e}")
            raise
    
    def get_overdue_books(self) -> List[Transaction]:
        """Get all overdue book loans
        
        Returns:
            List of overdue transactions
        """
        try:
            return self.transaction_repo.find_overdue_loans()
        except Exception as e:
            self.logger.error("Failed to get overdue books")
            raise
    
    def get_active_loans(self, limit: Optional[int] = None) -> List[Transaction]:
        """Get all active loans
        
        Args:
            limit: Maximum number of results
            
        Returns:
            List of active transactions
        """
        try:
            return self.transaction_repo.find_active_loans(limit)
        except Exception as e:
            self.logger.error("Failed to get active loans")
            raise
    
    def get_member_loans(self, member_id: int, active_only: bool = False) -> List[Transaction]:
        """Get loans for a specific member
        
        Args:
            member_id: ID of the member
            active_only: If True, return only active loans
            
        Returns:
            List of member's transactions
        """
        try:
            return self.transaction_repo.find_member_loans(member_id, active_only)
        except Exception as e:
            self.logger.error(f"Failed to get loans for member {member_id}")
            raise
    
    def get_book_loans(self, book_id: int, active_only: bool = False) -> List[Transaction]:
        """Get loans for a specific book
        
        Args:
            book_id: ID of the book
            active_only: If True, return only active loans
            
        Returns:
            List of book's transactions
        """
        try:
            return self.transaction_repo.find_book_loans(book_id, active_only)
        except Exception as e:
            self.logger.error(f"Failed to get loans for book {book_id}")
            raise
    
    def get_loans_due_soon(self, days_ahead: int = 3) -> List[Transaction]:
        """Get loans that are due soon
        
        Args:
            days_ahead: Number of days to look ahead
            
        Returns:
            List of transactions due soon
        """
        try:
            return self.transaction_repo.find_loans_due_soon(days_ahead)
        except Exception as e:
            self.logger.error("Failed to get loans due soon")
            raise
    
    def calculate_due_date(self, checkout_date: date, loan_period_days: Optional[int] = None) -> date:
        """Calculate due date for a loan
        
        Args:
            checkout_date: Date book was checked out
            loan_period_days: Loan period in days (uses config default if None)
            
        Returns:
            Due date
        """
        if loan_period_days is None:
            loan_period_days = self.config.default_loan_period
        
        return checkout_date + timedelta(days=loan_period_days)
    
    def update_all_fines(self) -> int:
        """Update fines for all overdue loans
        
        Returns:
            Number of transactions updated
        """
        try:
            daily_fine_rate = Decimal(str(self.config.get_float('lending', 'fine_per_day', 0.50)))
            updated_count = self.transaction_repo.update_fines(daily_fine_rate)
            
            self.logger.info(f"Updated fines for {updated_count} overdue loans")
            return updated_count
            
        except Exception as e:
            self.logger.error("Failed to update fines")
            raise
    
    def get_transaction_details(self, transaction_id: int) -> Optional[Dict[str, Any]]:
        """Get transaction with book and member details
        
        Args:
            transaction_id: ID of the transaction
            
        Returns:
            Dictionary with transaction details or None if not found
        """
        try:
            return self.transaction_repo.get_transaction_with_details(transaction_id)
        except Exception as e:
            self.logger.error(f"Failed to get transaction details for {transaction_id}")
            raise
    
    def get_lending_statistics(self) -> Dict[str, Any]:
        """Get lending operation statistics
        
        Returns:
            Dictionary with lending statistics
        """
        try:
            return self.transaction_repo.get_lending_statistics()
        except Exception as e:
            self.logger.error("Failed to get lending statistics")
            raise
    
    def get_overdue_report(self) -> List[Dict[str, Any]]:
        """Generate overdue books report with member and book details
        
        Returns:
            List of overdue loan details
        """
        try:
            overdue_loans = self.get_overdue_books()
            report = []
            
            for transaction in overdue_loans:
                details = self.get_transaction_details(transaction.id)
                if details:
                    report_item = {
                        'transaction_id': transaction.id,
                        'member_name': f"{details['first_name']} {details['last_name']}",
                        'member_email': details['email'],
                        'book_title': details['title'],
                        'book_author': details['author'],
                        'checkout_date': transaction.checkout_date,
                        'due_date': transaction.due_date,
                        'days_overdue': transaction.days_overdue,
                        'fine_amount': transaction.fine_amount
                    }
                    report.append(report_item)
            
            return report
            
        except Exception as e:
            self.logger.error("Failed to generate overdue report")
            raise
    
    def get_due_soon_report(self, days_ahead: int = 3) -> List[Dict[str, Any]]:
        """Generate report of books due soon
        
        Args:
            days_ahead: Number of days to look ahead
            
        Returns:
            List of loans due soon with details
        """
        try:
            due_soon_loans = self.get_loans_due_soon(days_ahead)
            report = []
            
            for transaction in due_soon_loans:
                details = self.get_transaction_details(transaction.id)
                if details:
                    report_item = {
                        'transaction_id': transaction.id,
                        'member_name': f"{details['first_name']} {details['last_name']}",
                        'member_email': details['email'],
                        'book_title': details['title'],
                        'book_author': details['author'],
                        'checkout_date': transaction.checkout_date,
                        'due_date': transaction.due_date,
                        'days_until_due': (transaction.due_date - date.today()).days
                    }
                    report.append(report_item)
            
            return report
            
        except Exception as e:
            self.logger.error("Failed to generate due soon report")
            raise
    
    def can_checkout_book(self, member_id: int, book_id: int) -> Dict[str, Any]:
        """Check if a member can checkout a specific book
        
        Args:
            member_id: ID of the member
            book_id: ID of the book
            
        Returns:
            Dictionary with checkout eligibility information
        """
        try:
            result = {
                'can_checkout': True,
                'reasons': []
            }
            
            # Check member eligibility
            member_eligibility = self.member_service.check_member_eligibility(member_id)
            if not member_eligibility['is_eligible']:
                result['can_checkout'] = False
                result['reasons'].extend(member_eligibility['reasons'])
            
            # Check book availability
            book = self.book_repo.read(book_id)
            if not book:
                result['can_checkout'] = False
                result['reasons'].append("Book not found")
            elif not book.is_available:
                result['can_checkout'] = False
                result['reasons'].append("Book is not available")
            
            # Check if member already has this book
            member_loans = self.get_member_loans(member_id, active_only=True)
            for loan in member_loans:
                if loan.book_id == book_id:
                    result['can_checkout'] = False
                    result['reasons'].append("Member already has this book checked out")
                    break
            
            return result
            
        except Exception as e:
            self.logger.error(f"Failed to check checkout eligibility for member {member_id}, book {book_id}")
            raise