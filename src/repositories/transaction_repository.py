"""
Transaction repository for lending operations data access
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, date, timedelta
from decimal import Decimal
from models.transaction import Transaction
from repositories.base_repository import BaseRepository

class TransactionRepository(BaseRepository):
    """Repository for transaction data access operations"""
    
    @property
    def table_name(self) -> str:
        return "transactions"
    
    def _row_to_model(self, row: Dict[str, Any]) -> Transaction:
        """Convert database row to Transaction model"""
        # Parse date fields
        checkout_date = date.fromisoformat(row['checkout_date'])
        due_date = date.fromisoformat(row['due_date'])
        
        return_date = None
        if row.get('return_date'):
            return_date = date.fromisoformat(row['return_date'])
        
        created_at = None
        if row.get('created_at'):
            created_at = datetime.fromisoformat(row['created_at'])
        
        updated_at = None
        if row.get('updated_at'):
            updated_at = datetime.fromisoformat(row['updated_at'])
        
        # Parse fine amount
        fine_amount = Decimal('0.00')
        if row.get('fine_amount'):
            fine_amount = Decimal(str(row['fine_amount']))
        
        return Transaction(
            id=row['id'],
            member_id=row['member_id'],
            book_id=row['book_id'],
            checkout_date=checkout_date,
            due_date=due_date,
            return_date=return_date,
            is_returned=bool(row.get('is_returned', False)),
            fine_amount=fine_amount,
            created_at=created_at,
            updated_at=updated_at
        )
    
    def _model_to_dict(self, model: Transaction) -> Dict[str, Any]:
        """Convert Transaction model to dictionary for database"""
        return {
            'id': model.id,
            'member_id': model.member_id,
            'book_id': model.book_id,
            'checkout_date': model.checkout_date.isoformat(),
            'due_date': model.due_date.isoformat(),
            'return_date': model.return_date.isoformat() if model.return_date else None,
            'is_returned': model.is_returned,
            'fine_amount': str(model.fine_amount),
            'created_at': model.created_at.isoformat() if model.created_at else None,
            'updated_at': model.updated_at.isoformat() if model.updated_at else None
        }
    
    def find_active_loans(self, limit: Optional[int] = None) -> List[Transaction]:
        """Find all active (not returned) loans
        
        Args:
            limit: Maximum number of results
            
        Returns:
            List of active transactions
        """
        try:
            sql = """
                SELECT * FROM transactions 
                WHERE is_returned = 0 
                ORDER BY due_date ASC, checkout_date ASC
            """
            
            if limit:
                sql += f" LIMIT {limit}"
            
            with self.db.get_connection() as conn:
                cursor = conn.execute(sql)
                rows = cursor.fetchall()
                
                return [self._row_to_model(dict(row)) for row in rows]
                
        except Exception as e:
            self.logger.error("Failed to find active loans")
            raise
    
    def find_overdue_loans(self, limit: Optional[int] = None) -> List[Transaction]:
        """Find all overdue loans
        
        Args:
            limit: Maximum number of results
            
        Returns:
            List of overdue transactions
        """
        try:
            sql = """
                SELECT * FROM transactions 
                WHERE is_returned = 0 AND due_date < DATE('now')
                ORDER BY due_date ASC
            """
            
            if limit:
                sql += f" LIMIT {limit}"
            
            with self.db.get_connection() as conn:
                cursor = conn.execute(sql)
                rows = cursor.fetchall()
                
                return [self._row_to_model(dict(row)) for row in rows]
                
        except Exception as e:
            self.logger.error("Failed to find overdue loans")
            raise
    
    def find_member_loans(self, member_id: int, active_only: bool = False, 
                         limit: Optional[int] = None) -> List[Transaction]:
        """Find loans for a specific member
        
        Args:
            member_id: ID of the member
            active_only: If True, return only active loans
            limit: Maximum number of results
            
        Returns:
            List of member's transactions
        """
        try:
            sql = "SELECT * FROM transactions WHERE member_id = ?"
            params = [member_id]
            
            if active_only:
                sql += " AND is_returned = 0"
            
            sql += " ORDER BY checkout_date DESC"
            
            if limit:
                sql += f" LIMIT {limit}"
            
            with self.db.get_connection() as conn:
                cursor = conn.execute(sql, params)
                rows = cursor.fetchall()
                
                return [self._row_to_model(dict(row)) for row in rows]
                
        except Exception as e:
            self.logger.error(f"Failed to find loans for member {member_id}")
            raise
    
    def find_book_loans(self, book_id: int, active_only: bool = False, 
                       limit: Optional[int] = None) -> List[Transaction]:
        """Find loans for a specific book
        
        Args:
            book_id: ID of the book
            active_only: If True, return only active loans
            limit: Maximum number of results
            
        Returns:
            List of book's transactions
        """
        try:
            sql = "SELECT * FROM transactions WHERE book_id = ?"
            params = [book_id]
            
            if active_only:
                sql += " AND is_returned = 0"
            
            sql += " ORDER BY checkout_date DESC"
            
            if limit:
                sql += f" LIMIT {limit}"
            
            with self.db.get_connection() as conn:
                cursor = conn.execute(sql, params)
                rows = cursor.fetchall()
                
                return [self._row_to_model(dict(row)) for row in rows]
                
        except Exception as e:
            self.logger.error(f"Failed to find loans for book {book_id}")
            raise
    
    def find_loans_due_soon(self, days_ahead: int = 3, limit: Optional[int] = None) -> List[Transaction]:
        """Find loans that are due soon
        
        Args:
            days_ahead: Number of days to look ahead
            limit: Maximum number of results
            
        Returns:
            List of transactions due soon
        """
        try:
            future_date = date.today() + timedelta(days=days_ahead)
            
            sql = """
                SELECT * FROM transactions 
                WHERE is_returned = 0 
                AND due_date BETWEEN DATE('now') AND ?
                ORDER BY due_date ASC
            """
            
            if limit:
                sql += f" LIMIT {limit}"
            
            with self.db.get_connection() as conn:
                cursor = conn.execute(sql, (future_date.isoformat(),))
                rows = cursor.fetchall()
                
                return [self._row_to_model(dict(row)) for row in rows]
                
        except Exception as e:
            self.logger.error("Failed to find loans due soon")
            raise
    
    def checkout_book(self, member_id: int, book_id: int, 
                     loan_period_days: int = 14) -> Transaction:
        """Create a new checkout transaction
        
        Args:
            member_id: ID of the member
            book_id: ID of the book
            loan_period_days: Loan period in days
            
        Returns:
            Created transaction
        """
        try:
            # Check if book is available
            availability_sql = """
                SELECT available_copies FROM books WHERE id = ?
            """
            
            with self.db.get_connection() as conn:
                cursor = conn.execute(availability_sql, (book_id,))
                result = cursor.fetchone()
                
                if not result or result[0] <= 0:
                    raise ValueError("Book is not available for checkout")
            
            # Create transaction
            transaction = Transaction.create_checkout(member_id, book_id, loan_period_days)
            created_transaction = self.create(transaction)
            
            self.logger.info(f"Book {book_id} checked out to member {member_id}")
            return created_transaction
            
        except Exception as e:
            self.logger.error(f"Failed to checkout book {book_id} to member {member_id}: {e}")
            raise
    
    def return_book(self, transaction_id: int, return_date: Optional[date] = None,
                   daily_fine_rate: Decimal = Decimal('0.50')) -> Transaction:
        """Mark a book as returned
        
        Args:
            transaction_id: ID of the transaction
            return_date: Date book was returned (defaults to today)
            daily_fine_rate: Fine rate per day overdue
            
        Returns:
            Updated transaction
        """
        try:
            if return_date is None:
                return_date = date.today()
            
            # Get current transaction
            transaction = self.read(transaction_id)
            if not transaction:
                raise ValueError(f"Transaction {transaction_id} not found")
            
            if transaction.is_returned:
                raise ValueError("Book is already returned")
            
            # Update transaction
            transaction.return_book(return_date, daily_fine_rate)
            updated_transaction = self.update(transaction)
            
            self.logger.info(f"Book returned for transaction {transaction_id}")
            return updated_transaction
            
        except Exception as e:
            self.logger.error(f"Failed to return book for transaction {transaction_id}: {e}")
            raise
    
    def extend_loan(self, transaction_id: int, new_due_date: date) -> Transaction:
        """Extend the due date for a loan
        
        Args:
            transaction_id: ID of the transaction
            new_due_date: New due date
            
        Returns:
            Updated transaction
        """
        try:
            transaction = self.read(transaction_id)
            if not transaction:
                raise ValueError(f"Transaction {transaction_id} not found")
            
            if transaction.is_returned:
                raise ValueError("Cannot extend loan for returned book")
            
            transaction.extend_due_date(new_due_date)
            updated_transaction = self.update(transaction)
            
            self.logger.info(f"Loan extended for transaction {transaction_id} to {new_due_date}")
            return updated_transaction
            
        except Exception as e:
            self.logger.error(f"Failed to extend loan for transaction {transaction_id}: {e}")
            raise
    
    def update_fines(self, daily_fine_rate: Decimal = Decimal('0.50')) -> int:
        """Update fines for all overdue loans
        
        Args:
            daily_fine_rate: Fine rate per day overdue
            
        Returns:
            Number of transactions updated
        """
        try:
            overdue_loans = self.find_overdue_loans()
            updated_count = 0
            
            for transaction in overdue_loans:
                old_fine = transaction.fine_amount
                transaction.update_fine(daily_fine_rate)
                
                if transaction.fine_amount != old_fine:
                    self.update(transaction)
                    updated_count += 1
            
            self.logger.info(f"Updated fines for {updated_count} overdue loans")
            return updated_count
            
        except Exception as e:
            self.logger.error("Failed to update fines")
            raise
    
    def get_transaction_with_details(self, transaction_id: int) -> Optional[Dict[str, Any]]:
        """Get transaction with book and member details
        
        Args:
            transaction_id: ID of the transaction
            
        Returns:
            Dictionary with transaction, book, and member details
        """
        try:
            sql = """
                SELECT 
                    t.*,
                    b.title, b.author, b.isbn,
                    m.first_name, m.last_name, m.email
                FROM transactions t
                INNER JOIN books b ON t.book_id = b.id
                INNER JOIN members m ON t.member_id = m.id
                WHERE t.id = ?
            """
            
            with self.db.get_connection() as conn:
                cursor = conn.execute(sql, (transaction_id,))
                row = cursor.fetchone()
                
                if row:
                    return dict(row)
                return None
                
        except Exception as e:
            self.logger.error(f"Failed to get transaction details for {transaction_id}")
            raise
    
    def get_lending_statistics(self) -> Dict[str, Any]:
        """Get lending operation statistics
        
        Returns:
            Dictionary with various statistics
        """
        try:
            stats = {}
            
            with self.db.get_connection() as conn:
                # Total transactions
                cursor = conn.execute("SELECT COUNT(*) FROM transactions")
                stats['total_transactions'] = cursor.fetchone()[0]
                
                # Active loans
                cursor = conn.execute("SELECT COUNT(*) FROM transactions WHERE is_returned = 0")
                stats['active_loans'] = cursor.fetchone()[0]
                
                # Overdue loans
                cursor = conn.execute("""
                    SELECT COUNT(*) FROM transactions 
                    WHERE is_returned = 0 AND due_date < DATE('now')
                """)
                stats['overdue_loans'] = cursor.fetchone()[0]
                
                # Loans due today
                cursor = conn.execute("""
                    SELECT COUNT(*) FROM transactions 
                    WHERE is_returned = 0 AND due_date = DATE('now')
                """)
                stats['loans_due_today'] = cursor.fetchone()[0]
                
                # Total fines collected
                cursor = conn.execute("""
                    SELECT COALESCE(SUM(fine_amount), 0) FROM transactions 
                    WHERE is_returned = 1 AND fine_amount > 0
                """)
                stats['total_fines_collected'] = float(cursor.fetchone()[0])
                
                # Outstanding fines
                cursor = conn.execute("""
                    SELECT COALESCE(SUM(fine_amount), 0) FROM transactions 
                    WHERE is_returned = 0 AND fine_amount > 0
                """)
                stats['outstanding_fines'] = float(cursor.fetchone()[0])
                
                # Average loan duration
                cursor = conn.execute("""
                    SELECT AVG(julianday(COALESCE(return_date, DATE('now'))) - julianday(checkout_date))
                    FROM transactions
                """)
                result = cursor.fetchone()[0]
                stats['average_loan_duration_days'] = round(result, 1) if result else 0
                
                # Most popular books (by checkout count)
                cursor = conn.execute("""
                    SELECT b.title, b.author, COUNT(t.id) as checkout_count
                    FROM transactions t
                    INNER JOIN books b ON t.book_id = b.id
                    GROUP BY t.book_id
                    ORDER BY checkout_count DESC
                    LIMIT 5
                """)
                stats['most_popular_books'] = [dict(row) for row in cursor.fetchall()]
                
                # Checkouts by month (last 12 months)
                cursor = conn.execute("""
                    SELECT 
                        strftime('%Y-%m', checkout_date) as month,
                        COUNT(*) as checkouts
                    FROM transactions
                    WHERE checkout_date >= DATE('now', '-12 months')
                    GROUP BY strftime('%Y-%m', checkout_date)
                    ORDER BY month
                """)
                stats['checkouts_by_month'] = dict(cursor.fetchall())
            
            return stats
            
        except Exception as e:
            self.logger.error("Failed to get lending statistics")
            raise