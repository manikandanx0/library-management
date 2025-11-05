"""
Member model for the Library Management System
"""

from dataclasses import dataclass, field
from datetime import datetime, date
from typing import Optional
import re

@dataclass
class Member:
    """Member model with validation"""
    
    first_name: str
    last_name: str
    email: str
    phone: str = ""
    address: str = ""
    is_active: bool = True
    id: Optional[int] = None
    membership_date: Optional[date] = field(default_factory=date.today)
    created_at: Optional[datetime] = field(default_factory=datetime.now)
    updated_at: Optional[datetime] = field(default_factory=datetime.now)
    
    def __post_init__(self):
        """Validate data after initialization"""
        self.validate()
    
    def validate(self) -> None:
        """Validate member data
        
        Raises:
            ValueError: If validation fails
        """
        # First name validation
        if not self.first_name or not self.first_name.strip():
            raise ValueError("First name is required")
        if len(self.first_name.strip()) > 100:
            raise ValueError("First name must be 100 characters or less")
        if not re.match(r'^[a-zA-Z\s\-\'\.]+$', self.first_name.strip()):
            raise ValueError("First name contains invalid characters")
        
        # Last name validation
        if not self.last_name or not self.last_name.strip():
            raise ValueError("Last name is required")
        if len(self.last_name.strip()) > 100:
            raise ValueError("Last name must be 100 characters or less")
        if not re.match(r'^[a-zA-Z\s\-\'\.]+$', self.last_name.strip()):
            raise ValueError("Last name contains invalid characters")
        
        # Email validation
        if not self.email or not self.email.strip():
            raise ValueError("Email is required")
        if not self._is_valid_email(self.email.strip()):
            raise ValueError("Invalid email format")
        if len(self.email.strip()) > 255:
            raise ValueError("Email must be 255 characters or less")
        
        # Phone validation (optional)
        if self.phone and not self._is_valid_phone(self.phone.strip()):
            raise ValueError("Invalid phone number format")
        
        # Address validation (optional)
        if self.address and len(self.address.strip()) > 500:
            raise ValueError("Address must be 500 characters or less")
        
        # Membership date validation
        if self.membership_date and self.membership_date > date.today():
            raise ValueError("Membership date cannot be in the future")
    
    def _is_valid_email(self, email: str) -> bool:
        """Validate email format
        
        Args:
            email: Email address to validate
            
        Returns:
            True if valid email format
        """
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None
    
    def _is_valid_phone(self, phone: str) -> bool:
        """Validate phone number format
        
        Args:
            phone: Phone number to validate
            
        Returns:
            True if valid phone format
        """
        # Remove common separators
        cleaned = re.sub(r'[\s\-\(\)\+\.]', '', phone)
        
        # Check if it's all digits and reasonable length
        if not cleaned.isdigit():
            return False
        
        # Phone number should be between 7 and 15 digits
        return 7 <= len(cleaned) <= 15
    
    @property
    def full_name(self) -> str:
        """Get full name"""
        return f"{self.first_name} {self.last_name}"
    
    @property
    def formatted_phone(self) -> str:
        """Get formatted phone number"""
        if not self.phone:
            return ""
        
        # Remove all non-digits
        digits = re.sub(r'\D', '', self.phone)
        
        # Format based on length
        if len(digits) == 10:
            return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"
        elif len(digits) == 11 and digits[0] == '1':
            return f"+1 ({digits[1:4]}) {digits[4:7]}-{digits[7:]}"
        else:
            return self.phone
    
    def activate(self) -> None:
        """Activate member account"""
        self.is_active = True
        self.updated_at = datetime.now()
    
    def deactivate(self) -> None:
        """Deactivate member account"""
        self.is_active = False
        self.updated_at = datetime.now()
    
    def update_contact_info(self, email: str = None, phone: str = None, address: str = None) -> None:
        """Update member contact information
        
        Args:
            email: New email address
            phone: New phone number
            address: New address
        """
        if email is not None:
            old_email = self.email
            self.email = email
            try:
                self.validate()
            except ValueError:
                self.email = old_email  # Rollback on validation error
                raise
        
        if phone is not None:
            old_phone = self.phone
            self.phone = phone
            try:
                self.validate()
            except ValueError:
                self.phone = old_phone  # Rollback on validation error
                raise
        
        if address is not None:
            old_address = self.address
            self.address = address
            try:
                self.validate()
            except ValueError:
                self.address = old_address  # Rollback on validation error
                raise
        
        self.updated_at = datetime.now()
    
    def to_dict(self) -> dict:
        """Convert member to dictionary representation"""
        return {
            'id': self.id,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'email': self.email,
            'phone': self.phone,
            'address': self.address,
            'membership_date': self.membership_date.isoformat() if self.membership_date else None,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'Member':
        """Create Member instance from dictionary
        
        Args:
            data: Dictionary containing member data
            
        Returns:
            Member instance
        """
        # Parse date fields
        membership_date = None
        if data.get('membership_date'):
            membership_date = date.fromisoformat(data['membership_date'])
        
        created_at = None
        if data.get('created_at'):
            created_at = datetime.fromisoformat(data['created_at'])
        
        updated_at = None
        if data.get('updated_at'):
            updated_at = datetime.fromisoformat(data['updated_at'])
        
        return cls(
            id=data.get('id'),
            first_name=data['first_name'],
            last_name=data['last_name'],
            email=data['email'],
            phone=data.get('phone', ''),
            address=data.get('address', ''),
            membership_date=membership_date,
            is_active=data.get('is_active', True),
            created_at=created_at,
            updated_at=updated_at
        )
    
    def __str__(self) -> str:
        """String representation of member"""
        status = "Active" if self.is_active else "Inactive"
        return f"{self.full_name} ({self.email}) - {status}"