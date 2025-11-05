"""
Configuration management for the Library Management System
"""

import configparser
import os
from pathlib import Path
from typing import Any, Optional

class Config:
    """Configuration manager for application settings"""
    
    def __init__(self, config_file: Optional[str] = None):
        """Initialize configuration manager
        
        Args:
            config_file: Path to configuration file. If None, uses default location.
        """
        self.config = configparser.ConfigParser()
        
        # Default configuration file path
        if config_file is None:
            config_file = Path(__file__).parent.parent.parent / "config" / "settings.ini"
        
        self.config_file = Path(config_file)
        self._load_config()
    
    def _load_config(self) -> None:
        """Load configuration from file"""
        if self.config_file.exists():
            self.config.read(self.config_file)
        else:
            # Create default configuration if file doesn't exist
            self._create_default_config()
    
    def _create_default_config(self) -> None:
        """Create default configuration file"""
        # Ensure config directory exists
        self.config_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Set default values
        self.config['database'] = {
            'path': 'data/library.db',
            'backup_enabled': 'true',
            'backup_interval_days': '7'
        }
        
        self.config['ui'] = {
            'theme': 'clam',
            'window_width': '1200',
            'window_height': '800',
            'font_family': 'Segoe UI',
            'font_size': '10'
        }
        
        self.config['lending'] = {
            'default_loan_period_days': '14',
            'max_renewals': '2',
            'fine_per_day': '0.50'
        }
        
        self.config['logging'] = {
            'level': 'INFO',
            'file_path': 'logs/library_system.log',
            'max_file_size_mb': '10',
            'backup_count': '5'
        }
        
        # Save default configuration
        with open(self.config_file, 'w') as f:
            self.config.write(f)
    
    def get(self, section: str, key: str, fallback: Any = None) -> str:
        """Get configuration value
        
        Args:
            section: Configuration section name
            key: Configuration key name
            fallback: Default value if key not found
            
        Returns:
            Configuration value as string
        """
        return self.config.get(section, key, fallback=fallback)
    
    def get_int(self, section: str, key: str, fallback: int = 0) -> int:
        """Get configuration value as integer
        
        Args:
            section: Configuration section name
            key: Configuration key name
            fallback: Default value if key not found
            
        Returns:
            Configuration value as integer
        """
        return self.config.getint(section, key, fallback=fallback)
    
    def get_float(self, section: str, key: str, fallback: float = 0.0) -> float:
        """Get configuration value as float
        
        Args:
            section: Configuration section name
            key: Configuration key name
            fallback: Default value if key not found
            
        Returns:
            Configuration value as float
        """
        return self.config.getfloat(section, key, fallback=fallback)
    
    def get_boolean(self, section: str, key: str, fallback: bool = False) -> bool:
        """Get configuration value as boolean
        
        Args:
            section: Configuration section name
            key: Configuration key name
            fallback: Default value if key not found
            
        Returns:
            Configuration value as boolean
        """
        return self.config.getboolean(section, key, fallback=fallback)
    
    @property
    def database_path(self) -> Path:
        """Get database file path"""
        db_path = self.get('database', 'path', 'data/library.db')
        return Path(db_path)
    
    @property
    def ui_theme(self) -> str:
        """Get UI theme name"""
        return self.get('ui', 'theme', 'clam')
    
    @property
    def window_size(self) -> tuple[int, int]:
        """Get window size as (width, height)"""
        width = self.get_int('ui', 'window_width', 1200)
        height = self.get_int('ui', 'window_height', 800)
        return (width, height)
    
    @property
    def default_loan_period(self) -> int:
        """Get default loan period in days"""
        return self.get_int('lending', 'default_loan_period_days', 14)