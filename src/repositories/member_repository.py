"""
Member repository for data access operations
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, date
from models.member import Member
from repositories.base_repository import BaseRepository

class MemberRepository(BaseRepository):
    """Repository for member data access operations"""
    
    @property
    def table_name(self) -> str:
        return "members"
    
    def _row_to_model(self, row: Dict[str, Any]) -> Member:
        """Convert database row to Member model"""
        # Parse date fields
        membership_date = None
        if row.get('membership_date'):
            membership_date = date.fromisoformat(row['membership_date'])
        
        created_at = None
        if row.get('created_at'):
            created_at = datetime.fromisoformat(row['created_at'])
        
        updated_at = None
        if row.get('updated_at'):
            updated_at = datetime.fromisoformat(row['updated_at'])
        
        return Member(
            id=row['id'],
            first_name=row['first_name'],
            last_name=row['last_name'],
            email=row['email'],
            phone=row.get('phone', ''),
            address=row.get('address', ''),
            membership_date=membership_date,
            is_active=bool(row.get('is_active', True)),
            created_at=created_at,
            updated_at=updated_at
        )
    
    def _model_to_dict(self, model: Member) -> Dict[str, Any]:
        """Convert Member model to dictionary for database"""
        return {
            'id': model.id,
            'first_name': model.first_name,
            'last_name': model.last_name,
            'email': model.email,
            'phone': model.phone,
            'address': model.address,
            'membership_date': model.membership_date.isoformat() if model.membership_date else None,
            'is_active': model.is_active,
            'created_at': model.created_at.isoformat() if model.created_at else None,
            'updated_at': model.updated_at.isoformat() if model.updated_at else None
        }
    
    def search_members(self, query: str, limit: Optional[int] = None) -> List[Member]:
        """Search members by name or email
        
        Args:
            query: Search query string
            limit: Maximum number of results to return
            
        Returns:
            List of matching members
        """
        try:
            search_pattern = f"%{query.strip()}%"
            
            sql = """
                SELECT * FROM members 
                WHERE first_name LIKE ? OR last_name LIKE ? OR email LIKE ?
                ORDER BY 
                    CASE 
                        WHEN first_name LIKE ? OR last_name LIKE ? THEN 1
                        WHEN email LIKE ? THEN 2
                        ELSE 3
                    END,
                    last_name, first_name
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
            self.logger.error(f"Failed to search members: {e}")
            raise
    
    def find_by_email(self, email: str) -> Optional[Member]:
        """Find member by email address
        
        Args:
            email: Email address to search for
            
        Returns:
            Member if found, None otherwise
        """
        try:
            sql = "SELECT * FROM members WHERE email = ? LIMIT 1"
            
            with self.db.get_connection() as conn:
                cursor = conn.execute(sql, (email.lower().strip(),))
                row = cursor.fetchone()
                
                if row:
                    return self._row_to_model(dict(row))
                return None
                
        except Exception as e:
            self.logger.error(f"Failed to find member by email {email}: {e}")
            raise
    
    def find_active_members(self, limit: Optional[int] = None) -> List[Member]:
        """Find all active members
        
        Args:
            limit: Maximum number of results
            
        Returns:
            List of active members
        """
        try:
            sql = "SELECT * FROM members WHERE is_active = 1 ORDER BY last_name, first_name"
            
            if limit:
                sql += f" LIMIT {limit}"
            
            with self.db.get_connection() as conn:
                cursor = conn.execute(sql)
                rows = cursor.fetchall()
                
                return [self._row_to_model(dict(row)) for row in rows]
                
        except Exception as e:
            self.logger.error("Failed to find active members")
            raise
    
    def find_inactive_members(self, limit: Optional[int] = None) -> List[Member]:
        """Find all inactive members
        
        Args:
            limit: Maximum number of results
            
        Returns:
            List of inactive members
        """
        try:
            sql = "SELECT * FROM members WHERE is_active = 0 ORDER BY last_name, first_name"
            
            if limit:
                sql += f" LIMIT {limit}"
            
            with self.db.get_connection() as conn:
                cursor = conn.execute(sql)
                rows = cursor.fetchall()
                
                return [self._row_to_model(dict(row)) for row in rows]
                
        except Exception as e:
            self.logger.error("Failed to find inactive members")
            raise
    
    def get_members_with_overdue_books(self) -> List[Member]:
        """Get members who have overdue books
        
        Returns:
            List of members with overdue books
        """
        try:
            sql = """
                SELECT DISTINCT m.* FROM members m
                INNER JOIN transactions t ON m.id = t.member_id
                WHERE t.is_returned = 0 AND t.due_date < DATE('now')
                ORDER BY m.last_name, m.first_name
            """
            
            with self.db.get_connection() as conn:
                cursor = conn.execute(sql)
                rows = cursor.fetchall()
                
                return [self._row_to_model(dict(row)) for row in rows]
                
        except Exception as e:
            self.logger.error("Failed to get members with overdue books")
            raise
    
    def get_members_with_active_loans(self) -> List[Member]:
        """Get members who currently have books checked out
        
        Returns:
            List of members with active loans
        """
        try:
            sql = """
                SELECT DISTINCT m.* FROM members m
                INNER JOIN transactions t ON m.id = t.member_id
                WHERE t.is_returned = 0
                ORDER BY m.last_name, m.first_name
            """
            
            with self.db.get_connection() as conn:
                cursor = conn.execute(sql)
                rows = cursor.fetchall()
                
                return [self._row_to_model(dict(row)) for row in rows]
                
        except Exception as e:
            self.logger.error("Failed to get members with active loans")
            raise
    
    def get_member_loan_history(self, member_id: int, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """Get loan history for a specific member
        
        Args:
            member_id: ID of the member
            limit: Maximum number of results
            
        Returns:
            List of loan history records
        """
        try:
            sql = """
                SELECT t.*, b.title, b.author, b.isbn
                FROM transactions t
                INNER JOIN books b ON t.book_id = b.id
                WHERE t.member_id = ?
                ORDER BY t.checkout_date DESC
            """
            
            if limit:
                sql += f" LIMIT {limit}"
            
            with self.db.get_connection() as conn:
                cursor = conn.execute(sql, (member_id,))
                rows = cursor.fetchall()
                
                return [dict(row) for row in rows]
                
        except Exception as e:
            self.logger.error(f"Failed to get loan history for member {member_id}")
            raise
    
    def activate_member(self, member_id: int) -> bool:
        """Activate a member account
        
        Args:
            member_id: ID of the member to activate
            
        Returns:
            True if activation successful
        """
        try:
            sql = """
                UPDATE members 
                SET is_active = 1, updated_at = CURRENT_TIMESTAMP
                WHERE id = ? AND is_active = 0
            """
            
            rows_affected = self.db.execute_command(sql, (member_id,))
            
            if rows_affected > 0:
                self.logger.debug(f"Activated member {member_id}")
                return True
            return False
            
        except Exception as e:
            self.logger.error(f"Failed to activate member {member_id}: {e}")
            raise
    
    def deactivate_member(self, member_id: int) -> bool:
        """Deactivate a member account
        
        Args:
            member_id: ID of the member to deactivate
            
        Returns:
            True if deactivation successful
        """
        try:
            # Check if member has active loans
            active_loans_sql = """
                SELECT COUNT(*) FROM transactions 
                WHERE member_id = ? AND is_returned = 0
            """
            
            with self.db.get_connection() as conn:
                cursor = conn.execute(active_loans_sql, (member_id,))
                active_loans = cursor.fetchone()[0]
                
                if active_loans > 0:
                    raise ValueError(f"Cannot deactivate member with {active_loans} active loans")
            
            # Deactivate member
            sql = """
                UPDATE members 
                SET is_active = 0, updated_at = CURRENT_TIMESTAMP
                WHERE id = ? AND is_active = 1
            """
            
            rows_affected = self.db.execute_command(sql, (member_id,))
            
            if rows_affected > 0:
                self.logger.debug(f"Deactivated member {member_id}")
                return True
            return False
            
        except Exception as e:
            self.logger.error(f"Failed to deactivate member {member_id}: {e}")
            raise
    
    def get_member_statistics(self, member_id: int) -> Dict[str, Any]:
        """Get statistics for a specific member
        
        Args:
            member_id: ID of the member
            
        Returns:
            Dictionary with member statistics
        """
        try:
            stats = {}
            
            with self.db.get_connection() as conn:
                # Total books borrowed
                cursor = conn.execute("""
                    SELECT COUNT(*) FROM transactions WHERE member_id = ?
                """, (member_id,))
                stats['total_books_borrowed'] = cursor.fetchone()[0]
                
                # Currently borrowed books
                cursor = conn.execute("""
                    SELECT COUNT(*) FROM transactions 
                    WHERE member_id = ? AND is_returned = 0
                """, (member_id,))
                stats['current_loans'] = cursor.fetchone()[0]
                
                # Overdue books
                cursor = conn.execute("""
                    SELECT COUNT(*) FROM transactions 
                    WHERE member_id = ? AND is_returned = 0 AND due_date < DATE('now')
                """, (member_id,))
                stats['overdue_books'] = cursor.fetchone()[0]
                
                # Total fines
                cursor = conn.execute("""
                    SELECT COALESCE(SUM(fine_amount), 0) FROM transactions 
                    WHERE member_id = ?
                """, (member_id,))
                stats['total_fines'] = float(cursor.fetchone()[0])
                
                # Outstanding fines
                cursor = conn.execute("""
                    SELECT COALESCE(SUM(fine_amount), 0) FROM transactions 
                    WHERE member_id = ? AND fine_amount > 0 AND is_returned = 0
                """, (member_id,))
                stats['outstanding_fines'] = float(cursor.fetchone()[0])
                
                # Membership duration in days
                cursor = conn.execute("""
                    SELECT julianday('now') - julianday(membership_date) 
                    FROM members WHERE id = ?
                """, (member_id,))
                result = cursor.fetchone()[0]
                stats['membership_days'] = int(result) if result else 0
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Failed to get statistics for member {member_id}")
            raise
    
    def get_members_statistics(self) -> Dict[str, Any]:
        """Get overall member statistics
        
        Returns:
            Dictionary with various statistics
        """
        try:
            stats = {}
            
            with self.db.get_connection() as conn:
                # Total members
                cursor = conn.execute("SELECT COUNT(*) FROM members")
                stats['total_members'] = cursor.fetchone()[0]
                
                # Active members
                cursor = conn.execute("SELECT COUNT(*) FROM members WHERE is_active = 1")
                stats['active_members'] = cursor.fetchone()[0]
                
                # Inactive members
                stats['inactive_members'] = stats['total_members'] - stats['active_members']
                
                # Members with active loans
                cursor = conn.execute("""
                    SELECT COUNT(DISTINCT member_id) FROM transactions 
                    WHERE is_returned = 0
                """)
                stats['members_with_loans'] = cursor.fetchone()[0]
                
                # Members with overdue books
                cursor = conn.execute("""
                    SELECT COUNT(DISTINCT member_id) FROM transactions 
                    WHERE is_returned = 0 AND due_date < DATE('now')
                """)
                stats['members_with_overdue'] = cursor.fetchone()[0]
                
                # New members this month
                cursor = conn.execute("""
                    SELECT COUNT(*) FROM members 
                    WHERE membership_date >= DATE('now', 'start of month')
                """)
                stats['new_members_this_month'] = cursor.fetchone()[0]
            
            return stats
            
        except Exception as e:
            self.logger.error("Failed to get member statistics")
            raise