"""
Member service for business logic operations
"""

from typing import List, Dict, Any, Optional
from models.member import Member
from repositories.member_repository import MemberRepository
from utils.logger import get_logger

class MemberService:
    """Service class for member management business logic"""
    
    def __init__(self):
        self.repository = MemberRepository()
        self.logger = get_logger()
    
    def register_member(self, member_data: Dict[str, Any]) -> Member:
        """Register a new library member
        
        Args:
            member_data: Dictionary containing member information
            
        Returns:
            Created Member instance
            
        Raises:
            ValueError: If member data is invalid or email already exists
        """
        try:
            # Check if email already exists
            existing_member = self.repository.find_by_email(member_data['email'])
            if existing_member:
                raise ValueError(f"Member with email {member_data['email']} already exists")
            
            # Create and validate member
            member = Member(
                first_name=member_data['first_name'],
                last_name=member_data['last_name'],
                email=member_data['email'],
                phone=member_data.get('phone', ''),
                address=member_data.get('address', ''),
                is_active=member_data.get('is_active', True)
            )
            
            # Save to database
            created_member = self.repository.create(member)
            
            self.logger.info(f"Registered new member: {created_member.full_name} ({created_member.email})")
            return created_member
            
        except Exception as e:
            self.logger.error(f"Failed to register member: {e}")
            raise
    
    def update_member(self, member_id: int, member_data: Dict[str, Any]) -> Member:
        """Update an existing member
        
        Args:
            member_id: ID of the member to update
            member_data: Dictionary containing updated member information
            
        Returns:
            Updated Member instance
            
        Raises:
            ValueError: If member not found or data is invalid
        """
        try:
            # Get existing member
            existing_member = self.repository.read(member_id)
            if not existing_member:
                raise ValueError(f"Member with ID {member_id} not found")
            
            # Check if email is being changed and if it conflicts
            if 'email' in member_data and member_data['email'] != existing_member.email:
                email_conflict = self.repository.find_by_email(member_data['email'])
                if email_conflict and email_conflict.id != member_id:
                    raise ValueError(f"Email {member_data['email']} is already used by another member")
            
            # Update member fields
            if 'first_name' in member_data:
                existing_member.first_name = member_data['first_name']
            if 'last_name' in member_data:
                existing_member.last_name = member_data['last_name']
            if 'email' in member_data:
                existing_member.email = member_data['email']
            if 'phone' in member_data:
                existing_member.phone = member_data['phone']
            if 'address' in member_data:
                existing_member.address = member_data['address']
            if 'is_active' in member_data:
                existing_member.is_active = member_data['is_active']
            
            # Validate updated member
            existing_member.validate()
            
            # Save changes
            updated_member = self.repository.update(existing_member)
            
            self.logger.info(f"Updated member: {updated_member.full_name} (ID: {member_id})")
            return updated_member
            
        except Exception as e:
            self.logger.error(f"Failed to update member {member_id}: {e}")
            raise
    
    def deactivate_member(self, member_id: int) -> bool:
        """Deactivate a member account
        
        Args:
            member_id: ID of the member to deactivate
            
        Returns:
            True if member was deactivated
            
        Raises:
            ValueError: If member has active loans
        """
        try:
            # Use repository method which checks for active loans
            success = self.repository.deactivate_member(member_id)
            
            if success:
                member = self.repository.read(member_id)
                self.logger.info(f"Deactivated member: {member.full_name} (ID: {member_id})")
            
            return success
            
        except Exception as e:
            self.logger.error(f"Failed to deactivate member {member_id}: {e}")
            raise
    
    def activate_member(self, member_id: int) -> bool:
        """Activate a member account
        
        Args:
            member_id: ID of the member to activate
            
        Returns:
            True if member was activated
        """
        try:
            success = self.repository.activate_member(member_id)
            
            if success:
                member = self.repository.read(member_id)
                self.logger.info(f"Activated member: {member.full_name} (ID: {member_id})")
            
            return success
            
        except Exception as e:
            self.logger.error(f"Failed to activate member {member_id}: {e}")
            raise
    
    def get_member(self, member_id: int) -> Optional[Member]:
        """Get a member by ID
        
        Args:
            member_id: ID of the member
            
        Returns:
            Member instance or None if not found
        """
        try:
            return self.repository.read(member_id)
        except Exception as e:
            self.logger.error(f"Failed to get member {member_id}: {e}")
            raise
    
    def search_members(self, query: str, limit: Optional[int] = None) -> List[Member]:
        """Search members by name or email
        
        Args:
            query: Search query string
            limit: Maximum number of results
            
        Returns:
            List of matching members
        """
        try:
            if not query or not query.strip():
                return self.get_all_members(limit)
            
            return self.repository.search_members(query.strip(), limit)
            
        except Exception as e:
            self.logger.error(f"Failed to search members with query '{query}': {e}")
            raise
    
    def get_all_members(self, limit: Optional[int] = None, active_only: bool = False) -> List[Member]:
        """Get all members
        
        Args:
            limit: Maximum number of results
            active_only: If True, return only active members
            
        Returns:
            List of members
        """
        try:
            if active_only:
                return self.repository.find_active_members(limit)
            else:
                return self.repository.find_all(limit)
        except Exception as e:
            self.logger.error("Failed to get all members")
            raise
    
    def get_active_members(self, limit: Optional[int] = None) -> List[Member]:
        """Get all active members
        
        Args:
            limit: Maximum number of results
            
        Returns:
            List of active members
        """
        try:
            return self.repository.find_active_members(limit)
        except Exception as e:
            self.logger.error("Failed to get active members")
            raise
    
    def get_inactive_members(self, limit: Optional[int] = None) -> List[Member]:
        """Get all inactive members
        
        Args:
            limit: Maximum number of results
            
        Returns:
            List of inactive members
        """
        try:
            return self.repository.find_inactive_members(limit)
        except Exception as e:
            self.logger.error("Failed to get inactive members")
            raise
    
    def get_members_with_overdue_books(self) -> List[Member]:
        """Get members who have overdue books
        
        Returns:
            List of members with overdue books
        """
        try:
            return self.repository.get_members_with_overdue_books()
        except Exception as e:
            self.logger.error("Failed to get members with overdue books")
            raise
    
    def get_members_with_active_loans(self) -> List[Member]:
        """Get members who currently have books checked out
        
        Returns:
            List of members with active loans
        """
        try:
            return self.repository.get_members_with_active_loans()
        except Exception as e:
            self.logger.error("Failed to get members with active loans")
            raise
    
    def get_member_history(self, member_id: int, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """Get loan history for a member
        
        Args:
            member_id: ID of the member
            limit: Maximum number of results
            
        Returns:
            List of loan history records
        """
        try:
            # Verify member exists
            member = self.repository.read(member_id)
            if not member:
                raise ValueError(f"Member with ID {member_id} not found")
            
            return self.repository.get_member_loan_history(member_id, limit)
            
        except Exception as e:
            self.logger.error(f"Failed to get history for member {member_id}: {e}")
            raise
    
    def update_contact_info(self, member_id: int, email: str = None, 
                           phone: str = None, address: str = None) -> Member:
        """Update member contact information
        
        Args:
            member_id: ID of the member
            email: New email address
            phone: New phone number
            address: New address
            
        Returns:
            Updated Member instance
        """
        try:
            member = self.repository.read(member_id)
            if not member:
                raise ValueError(f"Member with ID {member_id} not found")
            
            # Check email uniqueness if being updated
            if email and email != member.email:
                existing = self.repository.find_by_email(email)
                if existing and existing.id != member_id:
                    raise ValueError(f"Email {email} is already used by another member")
            
            # Update contact info using member method
            member.update_contact_info(email, phone, address)
            
            # Save changes
            updated_member = self.repository.update(member)
            
            self.logger.info(f"Updated contact info for member: {member.full_name}")
            return updated_member
            
        except Exception as e:
            self.logger.error(f"Failed to update contact info for member {member_id}: {e}")
            raise
    
    def get_member_statistics(self, member_id: int) -> Dict[str, Any]:
        """Get statistics for a specific member
        
        Args:
            member_id: ID of the member
            
        Returns:
            Dictionary with member statistics
        """
        try:
            # Verify member exists
            member = self.repository.read(member_id)
            if not member:
                raise ValueError(f"Member with ID {member_id} not found")
            
            return self.repository.get_member_statistics(member_id)
            
        except Exception as e:
            self.logger.error(f"Failed to get statistics for member {member_id}: {e}")
            raise
    
    def get_membership_statistics(self) -> Dict[str, Any]:
        """Get overall membership statistics
        
        Returns:
            Dictionary with membership statistics
        """
        try:
            return self.repository.get_members_statistics()
        except Exception as e:
            self.logger.error("Failed to get membership statistics")
            raise
    
    def validate_email(self, email: str) -> bool:
        """Validate email format
        
        Args:
            email: Email to validate
            
        Returns:
            True if email is valid
        """
        try:
            # Create a temporary member to use its validation
            temp_member = Member(
                first_name="temp",
                last_name="temp",
                email=email
            )
            return True
        except ValueError:
            return False
    
    def validate_phone(self, phone: str) -> bool:
        """Validate phone number format
        
        Args:
            phone: Phone number to validate
            
        Returns:
            True if phone is valid
        """
        try:
            # Create a temporary member to use its validation
            temp_member = Member(
                first_name="temp",
                last_name="temp",
                email="temp@example.com",
                phone=phone
            )
            return True
        except ValueError:
            return False
    
    def check_member_eligibility(self, member_id: int) -> Dict[str, Any]:
        """Check if member is eligible for new loans
        
        Args:
            member_id: ID of the member
            
        Returns:
            Dictionary with eligibility information
        """
        try:
            member = self.repository.read(member_id)
            if not member:
                raise ValueError(f"Member with ID {member_id} not found")
            
            stats = self.repository.get_member_statistics(member_id)
            
            eligibility = {
                'is_eligible': True,
                'reasons': [],
                'current_loans': stats['current_loans'],
                'overdue_books': stats['overdue_books'],
                'outstanding_fines': stats['outstanding_fines'],
                'is_active': member.is_active
            }
            
            # Check eligibility criteria
            if not member.is_active:
                eligibility['is_eligible'] = False
                eligibility['reasons'].append("Member account is inactive")
            
            if stats['overdue_books'] > 0:
                eligibility['is_eligible'] = False
                eligibility['reasons'].append(f"Member has {stats['overdue_books']} overdue books")
            
            if stats['outstanding_fines'] > 0:
                eligibility['is_eligible'] = False
                eligibility['reasons'].append(f"Member has outstanding fines: ${stats['outstanding_fines']:.2f}")
            
            # Check loan limit (assuming max 5 concurrent loans)
            max_loans = 5
            if stats['current_loans'] >= max_loans:
                eligibility['is_eligible'] = False
                eligibility['reasons'].append(f"Member has reached maximum loan limit ({max_loans})")
            
            return eligibility
            
        except Exception as e:
            self.logger.error(f"Failed to check eligibility for member {member_id}: {e}")
            raise