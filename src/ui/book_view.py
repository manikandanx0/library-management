"""
Book management view for the Library Management System
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from typing import List, Optional
from services.book_service import BookService
from models.book import Book
from utils.logger import get_logger

class BookView:
    """Book management interface"""
    
    def __init__(self, parent_frame: ttk.Frame):
        self.parent_frame = parent_frame
        self.book_service = BookService()
        self.logger = get_logger()
        
        # Current books list
        self.books: List[Book] = []
        self.selected_book: Optional[Book] = None
        
        self._create_widgets()
        self._load_books()
    
    def _create_widgets(self):
        """Create UI widgets"""
        # Main container
        self.main_frame = ttk.Frame(self.parent_frame)
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        title_label = ttk.Label(self.main_frame, text="Book Management", 
                               font=('Segoe UI', 14, 'bold'))
        title_label.pack(pady=(0, 10))
        
        # Search frame
        search_frame = ttk.Frame(self.main_frame)
        search_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(search_frame, text="Search:").pack(side=tk.LEFT, padx=(0, 5))
        
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(search_frame, textvariable=self.search_var, width=30)
        self.search_entry.pack(side=tk.LEFT, padx=(0, 5))
        self.search_entry.bind('<KeyRelease>', self._on_search)
        
        ttk.Button(search_frame, text="Search", command=self._search_books).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(search_frame, text="Clear", command=self._clear_search).pack(side=tk.LEFT, padx=(0, 10))
        
        # Action buttons
        ttk.Button(search_frame, text="Add Book", command=self._add_book).pack(side=tk.RIGHT, padx=(5, 0))
        ttk.Button(search_frame, text="Edit Book", command=self._edit_book).pack(side=tk.RIGHT, padx=(5, 0))
        ttk.Button(search_frame, text="Delete Book", command=self._delete_book).pack(side=tk.RIGHT, padx=(5, 0))
        
        # Books table frame
        table_frame = ttk.Frame(self.main_frame)
        table_frame.pack(fill=tk.BOTH, expand=True)
        
        # Create treeview for books
        columns = ('ID', 'Title', 'Author', 'ISBN', 'Year', 'Genre', 'Total', 'Available')
        self.tree = ttk.Treeview(table_frame, columns=columns, show='headings', height=15)
        
        # Configure columns
        self.tree.heading('ID', text='ID')
        self.tree.heading('Title', text='Title')
        self.tree.heading('Author', text='Author')
        self.tree.heading('ISBN', text='ISBN')
        self.tree.heading('Year', text='Year')
        self.tree.heading('Genre', text='Genre')
        self.tree.heading('Total', text='Total Copies')
        self.tree.heading('Available', text='Available')
        
        # Column widths
        self.tree.column('ID', width=50, minwidth=50)
        self.tree.column('Title', width=200, minwidth=150)
        self.tree.column('Author', width=150, minwidth=100)
        self.tree.column('ISBN', width=120, minwidth=100)
        self.tree.column('Year', width=60, minwidth=60)
        self.tree.column('Genre', width=100, minwidth=80)
        self.tree.column('Total', width=80, minwidth=60)
        self.tree.column('Available', width=80, minwidth=60)
        
        # Scrollbars
        v_scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        h_scrollbar = ttk.Scrollbar(table_frame, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Pack treeview and scrollbars
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Bind selection event
        self.tree.bind('<<TreeviewSelect>>', self._on_book_select)
        self.tree.bind('<Double-1>', self._on_book_double_click)
        
        # Status frame
        status_frame = ttk.Frame(self.main_frame)
        status_frame.pack(fill=tk.X, pady=(10, 0))
        
        self.status_label = ttk.Label(status_frame, text="Ready")
        self.status_label.pack(side=tk.LEFT)
        
        # Book count label
        self.count_label = ttk.Label(status_frame, text="")
        self.count_label.pack(side=tk.RIGHT)
    
    def _load_books(self):
        """Load books from service"""
        try:
            self.books = self.book_service.get_all_books()
            self._update_tree()
            self._update_status(f"Loaded {len(self.books)} books")
        except Exception as e:
            self.logger.error(f"Failed to load books: {e}")
            messagebox.showerror("Error", f"Failed to load books: {e}")
    
    def _update_tree(self):
        """Update the treeview with current books"""
        # Clear existing items
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Add books to tree
        for book in self.books:
            values = (
                book.id,
                book.title,
                book.author,
                book.formatted_isbn,
                book.publication_year,
                book.genre,
                book.total_copies,
                book.available_copies
            )
            
            # Color code based on availability
            tags = []
            if book.available_copies == 0:
                tags.append('unavailable')
            elif book.available_copies <= 1:
                tags.append('low_stock')
            
            self.tree.insert('', tk.END, values=values, tags=tags)
        
        # Configure tags
        self.tree.tag_configure('unavailable', background='#ffcccc')
        self.tree.tag_configure('low_stock', background='#fff2cc')
        
        # Update count
        self.count_label.config(text=f"Total: {len(self.books)} books")
    
    def _on_search(self, event=None):
        """Handle search as user types"""
        # Debounce search - only search after user stops typing
        if hasattr(self, '_search_timer'):
            self.parent_frame.after_cancel(self._search_timer)
        
        self._search_timer = self.parent_frame.after(500, self._search_books)
    
    def _search_books(self):
        """Search books based on search entry"""
        try:
            query = self.search_var.get().strip()
            if query:
                self.books = self.book_service.search_books(query)
                self._update_status(f"Found {len(self.books)} books matching '{query}'")
            else:
                self.books = self.book_service.get_all_books()
                self._update_status(f"Showing all {len(self.books)} books")
            
            self._update_tree()
            
        except Exception as e:
            self.logger.error(f"Search failed: {e}")
            messagebox.showerror("Error", f"Search failed: {e}")
    
    def _clear_search(self):
        """Clear search and show all books"""
        self.search_var.set("")
        self._load_books()
    
    def _on_book_select(self, event):
        """Handle book selection"""
        selection = self.tree.selection()
        if selection:
            item = self.tree.item(selection[0])
            book_id = item['values'][0]
            
            # Find selected book
            self.selected_book = next((book for book in self.books if book.id == book_id), None)
    
    def _on_book_double_click(self, event):
        """Handle double-click on book"""
        if self.selected_book:
            self._edit_book()
    
    def _add_book(self):
        """Add a new book"""
        dialog = BookDialog(self.main_frame, "Add Book")
        if dialog.result:
            try:
                book = self.book_service.add_book(dialog.result)
                self._load_books()  # Refresh the list
                self._update_status(f"Added book: {book.title}")
                
                # Select the new book
                for item in self.tree.get_children():
                    if self.tree.item(item)['values'][0] == book.id:
                        self.tree.selection_set(item)
                        self.tree.see(item)
                        break
                        
            except Exception as e:
                self.logger.error(f"Failed to add book: {e}")
                messagebox.showerror("Error", f"Failed to add book: {e}")
    
    def _edit_book(self):
        """Edit selected book"""
        if not self.selected_book:
            messagebox.showwarning("Warning", "Please select a book to edit")
            return
        
        dialog = BookDialog(self.main_frame, "Edit Book", self.selected_book)
        if dialog.result:
            try:
                updated_book = self.book_service.update_book(self.selected_book.id, dialog.result)
                self._load_books()  # Refresh the list
                self._update_status(f"Updated book: {updated_book.title}")
                
            except Exception as e:
                self.logger.error(f"Failed to update book: {e}")
                messagebox.showerror("Error", f"Failed to update book: {e}")
    
    def _delete_book(self):
        """Delete selected book"""
        if not self.selected_book:
            messagebox.showwarning("Warning", "Please select a book to delete")
            return
        
        # Confirm deletion
        if messagebox.askyesno("Confirm Delete", 
                              f"Are you sure you want to delete '{self.selected_book.title}'?\n"
                              f"This action cannot be undone."):
            try:
                success = self.book_service.delete_book(self.selected_book.id)
                if success:
                    self._load_books()  # Refresh the list
                    self._update_status(f"Deleted book: {self.selected_book.title}")
                    self.selected_book = None
                else:
                    messagebox.showwarning("Warning", "Book could not be deleted")
                    
            except Exception as e:
                self.logger.error(f"Failed to delete book: {e}")
                messagebox.showerror("Error", f"Failed to delete book: {e}")
    
    def _update_status(self, message: str):
        """Update status label"""
        self.status_label.config(text=message)
    
    def refresh(self):
        """Refresh the book list"""
        self._load_books()


class BookDialog:
    """Dialog for adding/editing books"""
    
    def __init__(self, parent, title: str, book: Optional[Book] = None):
        self.result = None
        
        # Create dialog window
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.geometry("400x500")
        self.dialog.resizable(False, False)
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Center dialog
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (400 // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (500 // 2)
        self.dialog.geometry(f"400x500+{x}+{y}")
        
        self._create_widgets(book)
        
        # Wait for dialog to close
        self.dialog.wait_window()
    
    def _create_widgets(self, book: Optional[Book]):
        """Create dialog widgets"""
        main_frame = ttk.Frame(self.dialog, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        ttk.Label(main_frame, text="Book Information", 
                 font=('Segoe UI', 12, 'bold')).pack(pady=(0, 20))
        
        # Form fields
        fields_frame = ttk.Frame(main_frame)
        fields_frame.pack(fill=tk.X, pady=(0, 20))
        
        # Title field
        ttk.Label(fields_frame, text="Title *").pack(anchor=tk.W)
        self.title_var = tk.StringVar(value=book.title if book else "")
        ttk.Entry(fields_frame, textvariable=self.title_var, width=50).pack(fill=tk.X, pady=(0, 10))
        
        # Author field
        ttk.Label(fields_frame, text="Author *").pack(anchor=tk.W)
        self.author_var = tk.StringVar(value=book.author if book else "")
        ttk.Entry(fields_frame, textvariable=self.author_var, width=50).pack(fill=tk.X, pady=(0, 10))
        
        # ISBN field
        ttk.Label(fields_frame, text="ISBN *").pack(anchor=tk.W)
        self.isbn_var = tk.StringVar(value=book.isbn if book else "")
        ttk.Entry(fields_frame, textvariable=self.isbn_var, width=50).pack(fill=tk.X, pady=(0, 10))
        
        # Publication year field
        ttk.Label(fields_frame, text="Publication Year *").pack(anchor=tk.W)
        self.year_var = tk.StringVar(value=str(book.publication_year) if book else "")
        ttk.Entry(fields_frame, textvariable=self.year_var, width=50).pack(fill=tk.X, pady=(0, 10))
        
        # Genre field
        ttk.Label(fields_frame, text="Genre").pack(anchor=tk.W)
        self.genre_var = tk.StringVar(value=book.genre if book else "")
        ttk.Entry(fields_frame, textvariable=self.genre_var, width=50).pack(fill=tk.X, pady=(0, 10))
        
        # Total copies field
        ttk.Label(fields_frame, text="Total Copies *").pack(anchor=tk.W)
        self.total_copies_var = tk.StringVar(value=str(book.total_copies) if book else "1")
        ttk.Entry(fields_frame, textvariable=self.total_copies_var, width=50).pack(fill=tk.X, pady=(0, 10))
        
        # Available copies field (only for editing)
        if book:
            ttk.Label(fields_frame, text="Available Copies").pack(anchor=tk.W)
            self.available_copies_var = tk.StringVar(value=str(book.available_copies))
            ttk.Entry(fields_frame, textvariable=self.available_copies_var, width=50).pack(fill=tk.X, pady=(0, 10))
        else:
            self.available_copies_var = None
        
        # Required fields note
        ttk.Label(fields_frame, text="* Required fields", 
                 font=('Segoe UI', 8), foreground='gray').pack(anchor=tk.W, pady=(10, 0))
        
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X)
        
        ttk.Button(button_frame, text="Cancel", command=self._cancel).pack(side=tk.RIGHT, padx=(10, 0))
        ttk.Button(button_frame, text="Save", command=self._save).pack(side=tk.RIGHT)
        
        # Focus on title field
        fields_frame.winfo_children()[1].focus()
    
    def _save(self):
        """Save book data"""
        try:
            # Validate required fields
            if not self.title_var.get().strip():
                messagebox.showerror("Error", "Title is required")
                return
            
            if not self.author_var.get().strip():
                messagebox.showerror("Error", "Author is required")
                return
            
            if not self.isbn_var.get().strip():
                messagebox.showerror("Error", "ISBN is required")
                return
            
            if not self.year_var.get().strip():
                messagebox.showerror("Error", "Publication year is required")
                return
            
            if not self.total_copies_var.get().strip():
                messagebox.showerror("Error", "Total copies is required")
                return
            
            # Validate numeric fields
            try:
                year = int(self.year_var.get())
                total_copies = int(self.total_copies_var.get())
                
                if total_copies < 1:
                    messagebox.showerror("Error", "Total copies must be at least 1")
                    return
                    
            except ValueError:
                messagebox.showerror("Error", "Year and total copies must be valid numbers")
                return
            
            # Build result dictionary
            self.result = {
                'title': self.title_var.get().strip(),
                'author': self.author_var.get().strip(),
                'isbn': self.isbn_var.get().strip(),
                'publication_year': year,
                'genre': self.genre_var.get().strip(),
                'total_copies': total_copies
            }
            
            # Add available copies if editing
            if self.available_copies_var:
                try:
                    available_copies = int(self.available_copies_var.get())
                    if available_copies < 0:
                        messagebox.showerror("Error", "Available copies cannot be negative")
                        return
                    if available_copies > total_copies:
                        messagebox.showerror("Error", "Available copies cannot exceed total copies")
                        return
                    self.result['available_copies'] = available_copies
                except ValueError:
                    messagebox.showerror("Error", "Available copies must be a valid number")
                    return
            
            self.dialog.destroy()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save book: {e}")
    
    def _cancel(self):
        """Cancel dialog"""
        self.dialog.destroy()