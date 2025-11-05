"""
Main application window for the Library Management System
"""

import tkinter as tk
from tkinter import ttk, messagebox
import sys
from pathlib import Path

# Import ttkthemes for modern styling (optional)
try:
    from tkinter import ttk
    THEMES_AVAILABLE = True
except ImportError:
    THEMES_AVAILABLE = False

from utils.config import Config
from utils.logger import get_logger
from database import initialize_database

class MainWindow:
    """Main application window with navigation and view management"""
    
    def __init__(self, config: Config):
        """Initialize main window
        
        Args:
            config: Application configuration instance
        """
        self.config = config
        self.logger = get_logger()
        
        # Create main window
        self.root = tk.Tk()
        self.root.title("Library Management System")
        
        # Set window size and position
        width, height = self.config.window_size
        self.root.geometry(f"{width}x{height}")
        self.root.minsize(800, 600)
        
        # Center window on screen
        self._center_window()
        
        # Configure style
        self._setup_style()
        
        # Create UI components
        self._create_menu()
        self._create_main_frame()
        self._create_status_bar()
        
        # Initialize database
        self._initialize_database()
        
        # Initialize with welcome view
        self._show_welcome_view()
        
        self.logger.info("Main window initialized")
    
    def _center_window(self) -> None:
        """Center the window on the screen"""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f"{width}x{height}+{x}+{y}")
    
    def _setup_style(self) -> None:
        """Configure application styling"""
        self.style = ttk.Style()
        
        # Try to use modern theme if available
        try:
            theme = self.config.ui_theme
            available_themes = self.style.theme_names()
            if theme in available_themes:
                self.style.theme_use(theme)
            else:
                # Fallback to default theme
                self.style.theme_use('clam' if 'clam' in available_themes else 'default')
        except Exception as e:
            self.logger.warning(f"Could not set theme: {e}")
    
    def _create_menu(self) -> None:
        """Create application menu bar"""
        self.menubar = tk.Menu(self.root)
        self.root.config(menu=self.menubar)
        
        # File menu
        file_menu = tk.Menu(self.menubar, tearoff=0)
        self.menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Exit", command=self._on_exit)
        
        # View menu
        view_menu = tk.Menu(self.menubar, tearoff=0)
        self.menubar.add_cascade(label="View", menu=view_menu)
        view_menu.add_command(label="Books", command=self._show_books_view)
        view_menu.add_command(label="Members", command=self._show_members_view)
        view_menu.add_command(label="Lending", command=self._show_lending_view)
        view_menu.add_separator()
        view_menu.add_command(label="Welcome", command=self._show_welcome_view)
        
        # Help menu
        help_menu = tk.Menu(self.menubar, tearoff=0)
        self.menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="About", command=self._show_about)
    
    def _create_main_frame(self) -> None:
        """Create main content frame"""
        # Main container
        self.main_frame = ttk.Frame(self.root)
        self.main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # Navigation frame
        self.nav_frame = ttk.Frame(self.main_frame)
        self.nav_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Navigation buttons
        self.nav_buttons = {}
        buttons = [
            ("Welcome", self._show_welcome_view),
            ("Books", self._show_books_view),
            ("Members", self._show_members_view),
            ("Lending", self._show_lending_view)
        ]
        
        for i, (text, command) in enumerate(buttons):
            btn = ttk.Button(self.nav_frame, text=text, command=command)
            btn.pack(side=tk.LEFT, padx=(0, 5))
            self.nav_buttons[text.lower()] = btn
        
        # Content frame
        self.content_frame = ttk.Frame(self.main_frame)
        self.content_frame.pack(fill=tk.BOTH, expand=True)
    
    def _create_status_bar(self) -> None:
        """Create status bar at bottom of window"""
        self.status_frame = ttk.Frame(self.root)
        self.status_frame.pack(fill=tk.X, side=tk.BOTTOM)
        
        self.status_label = ttk.Label(self.status_frame, text="Ready")
        self.status_label.pack(side=tk.LEFT, padx=5, pady=2)
        
        # Add separator
        ttk.Separator(self.status_frame, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=5)
        
        # Database status
        self.db_status_label = ttk.Label(self.status_frame, text="Database: Not connected")
        self.db_status_label.pack(side=tk.LEFT, padx=5, pady=2)
    
    def _clear_content(self) -> None:
        """Clear current content frame"""
        for widget in self.content_frame.winfo_children():
            widget.destroy()
    
    def _show_welcome_view(self) -> None:
        """Show welcome/dashboard view"""
        self._clear_content()
        self._update_nav_state("welcome")
        
        # Welcome content
        welcome_frame = ttk.Frame(self.content_frame)
        welcome_frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        title_label = ttk.Label(welcome_frame, text="Library Management System", 
                               font=('Segoe UI', 16, 'bold'))
        title_label.pack(pady=20)
        
        # Description
        desc_text = ("Welcome to the Library Management System.\n\n"
                    "Use the navigation buttons above or the View menu to access:\n"
                    "• Books - Manage book catalog\n"
                    "• Members - Manage library members\n"
                    "• Lending - Handle book checkouts and returns")
        
        desc_label = ttk.Label(welcome_frame, text=desc_text, justify=tk.CENTER)
        desc_label.pack(pady=10)
        
        # Quick action buttons
        action_frame = ttk.Frame(welcome_frame)
        action_frame.pack(pady=30)
        
        ttk.Button(action_frame, text="Manage Books", 
                  command=self._show_books_view).pack(side=tk.LEFT, padx=10)
        ttk.Button(action_frame, text="Manage Members", 
                  command=self._show_members_view).pack(side=tk.LEFT, padx=10)
        ttk.Button(action_frame, text="Lending Operations", 
                  command=self._show_lending_view).pack(side=tk.LEFT, padx=10)
        
        self.set_status("Welcome view loaded")
    
    def _show_books_view(self) -> None:
        """Show books management view"""
        self._clear_content()
        self._update_nav_state("books")
        
        # Import and create books view
        from ui.book_view import BookView
        self.book_view = BookView(self.content_frame)
        
        self.set_status("Books view loaded")
    
    def _show_members_view(self) -> None:
        """Show members management view"""
        self._clear_content()
        self._update_nav_state("members")
        
        # Import and create members view
        from ui.member_view import MemberView
        self.member_view = MemberView(self.content_frame)
        
        self.set_status("Members view loaded")
    
    def _show_lending_view(self) -> None:
        """Show lending operations view"""
        self._clear_content()
        self._update_nav_state("lending")
        
        # Import and create lending view
        from ui.lending_view import LendingView
        self.lending_view = LendingView(self.content_frame)
        
        self.set_status("Lending view loaded")
    
    def _update_nav_state(self, active_view: str) -> None:
        """Update navigation button states
        
        Args:
            active_view: Name of currently active view
        """
        for name, button in self.nav_buttons.items():
            if name == active_view:
                button.state(['pressed'])
            else:
                button.state(['!pressed'])
    
    def _show_about(self) -> None:
        """Show about dialog"""
        about_text = ("Library Management System v1.0\n\n"
                     "A desktop application for managing library operations.\n"
                     "Built with Python and tkinter.\n\n"
                     "Features:\n"
                     "• Book catalog management\n"
                     "• Member registration and management\n"
                     "• Book lending and return operations\n"
                     "• Local SQLite database storage")
        
        messagebox.showinfo("About", about_text)
    
    def _on_exit(self) -> None:
        """Handle application exit"""
        if messagebox.askokcancel("Exit", "Are you sure you want to exit?"):
            self.logger.info("Application closing")
            self.root.quit()
    
    def set_status(self, message: str) -> None:
        """Update status bar message
        
        Args:
            message: Status message to display
        """
        self.status_label.config(text=message)
        self.root.update_idletasks()
    
    def set_database_status(self, connected: bool) -> None:
        """Update database connection status
        
        Args:
            connected: True if database is connected
        """
        status = "Connected" if connected else "Not connected"
        self.db_status_label.config(text=f"Database: {status}")
    
    def run(self) -> None:
        """Start the application main loop"""
        try:
            self.logger.info("Starting application main loop")
            self.root.mainloop()
        except KeyboardInterrupt:
            self.logger.info("Application interrupted by user")
        except Exception as e:
            self.logger.error(f"Application error: {e}")
            messagebox.showerror("Error", f"An error occurred: {e}")
        finally:
            self.logger.info("Application shutdown complete")
    
    def _initialize_database(self) -> None:
        """Initialize the database"""
        try:
            initialize_database()
            self.set_database_status(True)
            self.logger.info("Database initialized successfully")
        except Exception as e:
            self.logger.error(f"Database initialization failed: {e}")
            self.set_database_status(False)
            messagebox.showerror("Database Error", 
                               f"Failed to initialize database: {e}\n\n"
                               f"The application may not work correctly.")
            
            # Ask if user wants to continue
            if not messagebox.askyesno("Continue?", 
                                     "Database initialization failed. Continue anyway?"):
                self.root.quit()