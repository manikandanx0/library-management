"""
Lending operations view for the Library Management System
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from typing import List, Optional, Dict, Any
from datetime import date, timedelta
from services.lending_service import LendingService
from services.book_service import BookService
from services.member_service import MemberService
from models.transaction import Transaction
from utils.logger import get_logger

class LendingView:
    """Lending operations interface"""
    
    def __init__(self, parent_frame: ttk.Frame):
        self.parent_frame = parent_frame
        self.lending_service = LendingService()
        self.book_service = BookService()
        self.member_service = MemberService()
        self.logger = get_logger()
        
        # Current transactions list
        self.transactions: List[Transaction] = []
        self.selected_transaction: Optional[Transaction] = None
        
        self._create_widgets()
        self._load_transactions()
    
    def _create_widgets(self):
        """Create UI widgets"""
        # Main container
        self.main_frame = ttk.Frame(self.parent_frame)
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        title_label = ttk.Label(self.main_frame, text="Lending Operations", 
                               font=('Segoe UI', 14, 'bold'))
        title_label.pack(pady=(0, 10))
        
        # Create notebook for different views
        self.notebook = ttk.Notebook(self.main_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True)
        
        # Active Loans tab
        self.active_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.active_frame, text="Active Loans")
        self._create_active_loans_tab()
        
        # Checkout tab
        self.checkout_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.checkout_frame, text="Checkout Book")
        self._create_checkout_tab()
        
        # Overdue tab
        self.overdue_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.overdue_frame, text="Overdue Books")
        self._create_overdue_tab()
        
        # Statistics tab
        self.stats_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.stats_frame, text="Statistics")
        self._create_statistics_tab()
    
    def _create_active_loans_tab(self):
        """Create active loans tab"""
        # Control frame
        control_frame = ttk.Frame(self.active_frame)
        control_frame.pack(fill=tk.X, pady=(10, 10))
        
        ttk.Button(control_frame, text="Refresh", command=self._load_transactions).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(control_frame, text="Return Book", command=self._return_book).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(control_frame, text="Extend Loan", command=self._extend_loan).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(control_frame, text="View Details", command=self._view_transaction_details).pack(side=tk.LEFT, padx=(0, 10))
        
        # Filter frame
        filter_frame = ttk.Frame(control_frame)
        filter_frame.pack(side=tk.RIGHT)
        
        ttk.Label(filter_frame, text="Filter:").pack(side=tk.LEFT, padx=(0, 5))
        self.loan_filter_var = tk.StringVar(value="All Active")
        filter_combo = ttk.Combobox(filter_frame, textvariable=self.loan_filter_var,
                                   values=["All Active", "Due Soon", "Overdue"],
                                   state="readonly", width=12)
        filter_combo.pack(side=tk.LEFT)
        filter_combo.bind('<<ComboboxSelected>>', self._on_loan_filter_change)
        
        # Transactions table
        table_frame = ttk.Frame(self.active_frame)
        table_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        
        columns = ('ID', 'Member', 'Book', 'Author', 'Checkout', 'Due', 'Days', 'Fine')
        self.loans_tree = ttk.Treeview(table_frame, columns=columns, show='headings', height=12)
        
        # Configure columns
        self.loans_tree.heading('ID', text='ID')
        self.loans_tree.heading('Member', text='Member')
        self.loans_tree.heading('Book', text='Book Title')
        self.loans_tree.heading('Author', text='Author')
        self.loans_tree.heading('Checkout', text='Checkout')
        self.loans_tree.heading('Due', text='Due Date')
        self.loans_tree.heading('Days', text='Days Left')
        self.loans_tree.heading('Fine', text='Fine')
        
        # Column widths
        self.loans_tree.column('ID', width=50, minwidth=50)
        self.loans_tree.column('Member', width=150, minwidth=100)
        self.loans_tree.column('Book', width=200, minwidth=150)
        self.loans_tree.column('Author', width=120, minwidth=100)
        self.loans_tree.column('Checkout', width=80, minwidth=70)
        self.loans_tree.column('Due', width=80, minwidth=70)
        self.loans_tree.column('Days', width=70, minwidth=60)
        self.loans_tree.column('Fine', width=70, minwidth=60)
        
        # Scrollbars
        v_scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.loans_tree.yview)
        self.loans_tree.configure(yscrollcommand=v_scrollbar.set)
        
        # Pack treeview and scrollbar
        self.loans_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Bind selection event
        self.loans_tree.bind('<<TreeviewSelect>>', self._on_loan_select)
        self.loans_tree.bind('<Double-1>', self._on_loan_double_click)
        
        # Status label
        self.loans_status_label = ttk.Label(self.active_frame, text="Ready")
        self.loans_status_label.pack(pady=(5, 10))
    
    def _create_checkout_tab(self):
        """Create checkout tab"""
        # Main checkout frame
        checkout_main = ttk.Frame(self.checkout_frame, padding="20")
        checkout_main.pack(fill=tk.BOTH, expand=True)
        
        # Title
        ttk.Label(checkout_main, text="Checkout Book", 
                 font=('Segoe UI', 12, 'bold')).pack(pady=(0, 20))
        
        # Member selection frame
        member_frame = ttk.LabelFrame(checkout_main, text="Select Member", padding="10")
        member_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(member_frame, text="Search Member:").pack(anchor=tk.W)
        
        member_search_frame = ttk.Frame(member_frame)
        member_search_frame.pack(fill=tk.X, pady=(5, 0))
        
        self.member_search_var = tk.StringVar()
        self.member_search_entry = ttk.Entry(member_search_frame, textvariable=self.member_search_var, width=40)
        self.member_search_entry.pack(side=tk.LEFT, padx=(0, 5))
        self.member_search_entry.bind('<KeyRelease>', self._on_member_search)
        
        ttk.Button(member_search_frame, text="Search", command=self._search_members_for_checkout).pack(side=tk.LEFT)
        
        # Member results
        self.member_listbox = tk.Listbox(member_frame, height=4)
        self.member_listbox.pack(fill=tk.X, pady=(10, 0))
        self.member_listbox.bind('<<ListboxSelect>>', self._on_member_select_checkout)
        
        self.selected_member_label = ttk.Label(member_frame, text="No member selected", foreground='gray')
        self.selected_member_label.pack(anchor=tk.W, pady=(5, 0))
        
        # Book selection frame
        book_frame = ttk.LabelFrame(checkout_main, text="Select Book", padding="10")
        book_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(book_frame, text="Search Book:").pack(anchor=tk.W)
        
        book_search_frame = ttk.Frame(book_frame)
        book_search_frame.pack(fill=tk.X, pady=(5, 0))
        
        self.book_search_var = tk.StringVar()
        self.book_search_entry = ttk.Entry(book_search_frame, textvariable=self.book_search_var, width=40)
        self.book_search_entry.pack(side=tk.LEFT, padx=(0, 5))
        self.book_search_entry.bind('<KeyRelease>', self._on_book_search)
        
        ttk.Button(book_search_frame, text="Search", command=self._search_books_for_checkout).pack(side=tk.LEFT)
        
        # Book results
        self.book_listbox = tk.Listbox(book_frame, height=4)
        self.book_listbox.pack(fill=tk.X, pady=(10, 0))
        self.book_listbox.bind('<<ListboxSelect>>', self._on_book_select_checkout)
        
        self.selected_book_label = ttk.Label(book_frame, text="No book selected", foreground='gray')
        self.selected_book_label.pack(anchor=tk.W, pady=(5, 0))
        
        # Checkout button
        checkout_button_frame = ttk.Frame(checkout_main)
        checkout_button_frame.pack(fill=tk.X, pady=(20, 0))
        
        self.checkout_button = ttk.Button(checkout_button_frame, text="Checkout Book", 
                                         command=self._perform_checkout, state=tk.DISABLED)
        self.checkout_button.pack()
        
        # Initialize member and book data
        self.checkout_members = []
        self.checkout_books = []
        self.selected_member_id = None
        self.selected_book_id = None
    
    def _create_overdue_tab(self):
        """Create overdue books tab"""
        # Control frame
        overdue_control = ttk.Frame(self.overdue_frame)
        overdue_control.pack(fill=tk.X, pady=(10, 10))
        
        ttk.Button(overdue_control, text="Refresh", command=self._load_overdue).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(overdue_control, text="Update Fines", command=self._update_fines).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(overdue_control, text="Return Book", command=self._return_overdue_book).pack(side=tk.LEFT, padx=(0, 10))
        
        # Overdue table
        overdue_table_frame = ttk.Frame(self.overdue_frame)
        overdue_table_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        
        overdue_columns = ('ID', 'Member', 'Email', 'Book', 'Due Date', 'Days Overdue', 'Fine')
        self.overdue_tree = ttk.Treeview(overdue_table_frame, columns=overdue_columns, show='headings', height=12)
        
        # Configure columns
        for col in overdue_columns:
            self.overdue_tree.heading(col, text=col)
        
        self.overdue_tree.column('ID', width=50, minwidth=50)
        self.overdue_tree.column('Member', width=150, minwidth=100)
        self.overdue_tree.column('Email', width=180, minwidth=120)
        self.overdue_tree.column('Book', width=200, minwidth=150)
        self.overdue_tree.column('Due Date', width=80, minwidth=70)
        self.overdue_tree.column('Days Overdue', width=90, minwidth=80)
        self.overdue_tree.column('Fine', width=70, minwidth=60)
        
        # Scrollbar
        overdue_scrollbar = ttk.Scrollbar(overdue_table_frame, orient=tk.VERTICAL, command=self.overdue_tree.yview)
        self.overdue_tree.configure(yscrollcommand=overdue_scrollbar.set)
        
        # Pack treeview and scrollbar
        self.overdue_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        overdue_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Bind selection
        self.overdue_tree.bind('<<TreeviewSelect>>', self._on_overdue_select)
        
        # Status
        self.overdue_status_label = ttk.Label(self.overdue_frame, text="Ready")
        self.overdue_status_label.pack(pady=(5, 10))
        
        self.selected_overdue_transaction = None
    
    def _create_statistics_tab(self):
        """Create statistics tab"""
        stats_main = ttk.Frame(self.stats_frame, padding="20")
        stats_main.pack(fill=tk.BOTH, expand=True)
        
        # Title
        ttk.Label(stats_main, text="Lending Statistics", 
                 font=('Segoe UI', 12, 'bold')).pack(pady=(0, 20))
        
        # Statistics display frame
        self.stats_display_frame = ttk.Frame(stats_main)
        self.stats_display_frame.pack(fill=tk.BOTH, expand=True)
        
        # Refresh button
        ttk.Button(stats_main, text="Refresh Statistics", 
                  command=self._load_statistics).pack(pady=(20, 0))
    
    def _load_transactions(self):
        """Load active transactions"""
        try:
            filter_type = self.loan_filter_var.get()
            
            if filter_type == "Due Soon":
                self.transactions = self.lending_service.get_loans_due_soon(3)
            elif filter_type == "Overdue":
                self.transactions = self.lending_service.get_overdue_books()
            else:  # All Active
                self.transactions = self.lending_service.get_active_loans()
            
            self._update_loans_tree()
            self.loans_status_label.config(text=f"Loaded {len(self.transactions)} active loans")
            
        except Exception as e:
            self.logger.error(f"Failed to load transactions: {e}")
            messagebox.showerror("Error", f"Failed to load transactions: {e}")
    
    def _update_loans_tree(self):
        """Update the loans treeview"""
        # Clear existing items
        for item in self.loans_tree.get_children():
            self.loans_tree.delete(item)
        
        # Add transactions to tree
        for transaction in self.transactions:
            try:
                # Get transaction details
                details = self.lending_service.get_transaction_details(transaction.id)
                if not details:
                    continue
                
                # Calculate days left/overdue
                days_diff = (transaction.due_date - date.today()).days
                if days_diff >= 0:
                    days_text = f"{days_diff} days left"
                else:
                    days_text = f"{abs(days_diff)} days overdue"
                
                values = (
                    transaction.id,
                    f"{details['first_name']} {details['last_name']}",
                    details['title'],
                    details['author'],
                    transaction.checkout_date.strftime('%m/%d/%y'),
                    transaction.due_date.strftime('%m/%d/%y'),
                    days_text,
                    f"${transaction.fine_amount:.2f}"
                )
                
                # Color code based on status
                tags = []
                if transaction.is_overdue:
                    tags.append('overdue')
                elif days_diff <= 3:
                    tags.append('due_soon')
                
                self.loans_tree.insert('', tk.END, values=values, tags=tags)
                
            except Exception as e:
                self.logger.error(f"Error processing transaction {transaction.id}: {e}")
        
        # Configure tags
        self.loans_tree.tag_configure('overdue', background='#ffcccc')
        self.loans_tree.tag_configure('due_soon', background='#fff2cc')
    
    def _on_loan_filter_change(self, event=None):
        """Handle loan filter change"""
        self._load_transactions()
    
    def _on_loan_select(self, event):
        """Handle loan selection"""
        selection = self.loans_tree.selection()
        if selection:
            item = self.loans_tree.item(selection[0])
            transaction_id = item['values'][0]
            
            # Find selected transaction
            self.selected_transaction = next((t for t in self.transactions if t.id == transaction_id), None)
    
    def _on_loan_double_click(self, event):
        """Handle double-click on loan"""
        if self.selected_transaction:
            self._view_transaction_details()
    
    def _return_book(self):
        """Return selected book"""
        if not self.selected_transaction:
            messagebox.showwarning("Warning", "Please select a loan to return")
            return
        
        if messagebox.askyesno("Confirm Return", 
                              f"Return book for transaction {self.selected_transaction.id}?"):
            try:
                returned_transaction = self.lending_service.return_book(self.selected_transaction.id)
                
                fine_msg = ""
                if returned_transaction.fine_amount > 0:
                    fine_msg = f"\nFine assessed: ${returned_transaction.fine_amount:.2f}"
                
                messagebox.showinfo("Success", f"Book returned successfully!{fine_msg}")
                self._load_transactions()  # Refresh
                
            except Exception as e:
                self.logger.error(f"Failed to return book: {e}")
                messagebox.showerror("Error", f"Failed to return book: {e}")
    
    def _extend_loan(self):
        """Extend selected loan"""
        if not self.selected_transaction:
            messagebox.showwarning("Warning", "Please select a loan to extend")
            return
        
        # Ask for extension days
        extension_days = simpledialog.askinteger("Extend Loan", 
                                                "Number of days to extend:", 
                                                initialvalue=14, minvalue=1, maxvalue=90)
        if extension_days:
            try:
                extended_transaction = self.lending_service.extend_loan(self.selected_transaction.id, extension_days)
                messagebox.showinfo("Success", 
                                   f"Loan extended until {extended_transaction.due_date}")
                self._load_transactions()  # Refresh
                
            except Exception as e:
                self.logger.error(f"Failed to extend loan: {e}")
                messagebox.showerror("Error", f"Failed to extend loan: {e}")
    
    def _view_transaction_details(self):
        """View transaction details"""
        if not self.selected_transaction:
            messagebox.showwarning("Warning", "Please select a transaction")
            return
        
        try:
            details = self.lending_service.get_transaction_details(self.selected_transaction.id)
            if details:
                TransactionDetailsDialog(self.main_frame, details, self.selected_transaction)
            else:
                messagebox.showerror("Error", "Could not load transaction details")
                
        except Exception as e:
            self.logger.error(f"Failed to get transaction details: {e}")
            messagebox.showerror("Error", f"Failed to get transaction details: {e}")
    
    def _on_member_search(self, event=None):
        """Handle member search"""
        if hasattr(self, '_member_search_timer'):
            self.parent_frame.after_cancel(self._member_search_timer)
        
        self._member_search_timer = self.parent_frame.after(500, self._search_members_for_checkout)
    
    def _search_members_for_checkout(self):
        """Search members for checkout"""
        try:
            query = self.member_search_var.get().strip()
            if query:
                self.checkout_members = self.member_service.search_members(query, limit=10)
            else:
                self.checkout_members = self.member_service.get_active_members(limit=10)
            
            # Update listbox
            self.member_listbox.delete(0, tk.END)
            for member in self.checkout_members:
                self.member_listbox.insert(tk.END, f"{member.full_name} ({member.email})")
            
        except Exception as e:
            self.logger.error(f"Member search failed: {e}")
    
    def _on_member_select_checkout(self, event):
        """Handle member selection for checkout"""
        selection = self.member_listbox.curselection()
        if selection:
            member = self.checkout_members[selection[0]]
            self.selected_member_id = member.id
            self.selected_member_label.config(text=f"Selected: {member.full_name}", foreground='black')
            self._update_checkout_button_state()
    
    def _on_book_search(self, event=None):
        """Handle book search"""
        if hasattr(self, '_book_search_timer'):
            self.parent_frame.after_cancel(self._book_search_timer)
        
        self._book_search_timer = self.parent_frame.after(500, self._search_books_for_checkout)
    
    def _search_books_for_checkout(self):
        """Search books for checkout"""
        try:
            query = self.book_search_var.get().strip()
            if query:
                self.checkout_books = self.book_service.search_books(query, limit=10)
            else:
                self.checkout_books = self.book_service.get_available_books(limit=10)
            
            # Update listbox
            self.book_listbox.delete(0, tk.END)
            for book in self.checkout_books:
                availability = f"({book.available_copies} available)" if book.available_copies > 0 else "(Not available)"
                self.book_listbox.insert(tk.END, f"{book.title} by {book.author} {availability}")
            
        except Exception as e:
            self.logger.error(f"Book search failed: {e}")
    
    def _on_book_select_checkout(self, event):
        """Handle book selection for checkout"""
        selection = self.book_listbox.curselection()
        if selection:
            book = self.checkout_books[selection[0]]
            self.selected_book_id = book.id
            self.selected_book_label.config(text=f"Selected: {book.title}", foreground='black')
            self._update_checkout_button_state()
    
    def _update_checkout_button_state(self):
        """Update checkout button state"""
        if self.selected_member_id and self.selected_book_id:
            self.checkout_button.config(state=tk.NORMAL)
        else:
            self.checkout_button.config(state=tk.DISABLED)
    
    def _perform_checkout(self):
        """Perform book checkout"""
        if not self.selected_member_id or not self.selected_book_id:
            messagebox.showerror("Error", "Please select both member and book")
            return
        
        try:
            # Check if checkout is allowed
            eligibility = self.lending_service.can_checkout_book(self.selected_member_id, self.selected_book_id)
            
            if not eligibility['can_checkout']:
                reasons = "\n".join(eligibility['reasons'])
                messagebox.showerror("Checkout Not Allowed", f"Cannot checkout book:\n\n{reasons}")
                return
            
            # Perform checkout
            transaction = self.lending_service.checkout_book(self.selected_member_id, self.selected_book_id)
            
            messagebox.showinfo("Success", 
                               f"Book checked out successfully!\n"
                               f"Transaction ID: {transaction.id}\n"
                               f"Due Date: {transaction.due_date}")
            
            # Clear selections
            self.selected_member_id = None
            self.selected_book_id = None
            self.selected_member_label.config(text="No member selected", foreground='gray')
            self.selected_book_label.config(text="No book selected", foreground='gray')
            self.member_search_var.set("")
            self.book_search_var.set("")
            self.member_listbox.delete(0, tk.END)
            self.book_listbox.delete(0, tk.END)
            self._update_checkout_button_state()
            
            # Refresh active loans
            self._load_transactions()
            
        except Exception as e:
            self.logger.error(f"Checkout failed: {e}")
            messagebox.showerror("Error", f"Checkout failed: {e}")
    
    def _load_overdue(self):
        """Load overdue books"""
        try:
            overdue_report = self.lending_service.get_overdue_report()
            
            # Clear existing items
            for item in self.overdue_tree.get_children():
                self.overdue_tree.delete(item)
            
            # Add overdue items
            for item in overdue_report:
                values = (
                    item['transaction_id'],
                    item['member_name'],
                    item['member_email'],
                    item['book_title'],
                    item['due_date'].strftime('%m/%d/%y'),
                    item['days_overdue'],
                    f"${item['fine_amount']:.2f}"
                )
                
                self.overdue_tree.insert('', tk.END, values=values)
            
            self.overdue_status_label.config(text=f"Found {len(overdue_report)} overdue books")
            
        except Exception as e:
            self.logger.error(f"Failed to load overdue books: {e}")
            messagebox.showerror("Error", f"Failed to load overdue books: {e}")
    
    def _on_overdue_select(self, event):
        """Handle overdue selection"""
        selection = self.overdue_tree.selection()
        if selection:
            item = self.overdue_tree.item(selection[0])
            transaction_id = item['values'][0]
            
            # Find transaction
            self.selected_overdue_transaction = next(
                (t for t in self.lending_service.get_overdue_books() if t.id == transaction_id), None)
    
    def _return_overdue_book(self):
        """Return selected overdue book"""
        if not self.selected_overdue_transaction:
            messagebox.showwarning("Warning", "Please select an overdue book to return")
            return
        
        self.selected_transaction = self.selected_overdue_transaction
        self._return_book()
        self._load_overdue()  # Refresh overdue list
    
    def _update_fines(self):
        """Update fines for all overdue books"""
        try:
            updated_count = self.lending_service.update_all_fines()
            messagebox.showinfo("Success", f"Updated fines for {updated_count} overdue loans")
            self._load_overdue()  # Refresh
            
        except Exception as e:
            self.logger.error(f"Failed to update fines: {e}")
            messagebox.showerror("Error", f"Failed to update fines: {e}")
    
    def _load_statistics(self):
        """Load and display statistics"""
        try:
            stats = self.lending_service.get_lending_statistics()
            
            # Clear existing widgets
            for widget in self.stats_display_frame.winfo_children():
                widget.destroy()
            
            # Create statistics display
            stats_text = f"""
Total Transactions: {stats['total_transactions']}
Active Loans: {stats['active_loans']}
Overdue Loans: {stats['overdue_loans']}
Loans Due Today: {stats['loans_due_today']}

Total Fines Collected: ${stats['total_fines_collected']:.2f}
Outstanding Fines: ${stats['outstanding_fines']:.2f}

Average Loan Duration: {stats['average_loan_duration_days']} days
"""
            
            ttk.Label(self.stats_display_frame, text=stats_text, 
                     justify=tk.LEFT, font=('Segoe UI', 10)).pack(anchor=tk.W, pady=(0, 20))
            
            # Most popular books
            if stats['most_popular_books']:
                ttk.Label(self.stats_display_frame, text="Most Popular Books:", 
                         font=('Segoe UI', 10, 'bold')).pack(anchor=tk.W)
                
                for i, book in enumerate(stats['most_popular_books'], 1):
                    book_text = f"{i}. {book['title']} by {book['author']} ({book['checkout_count']} checkouts)"
                    ttk.Label(self.stats_display_frame, text=book_text).pack(anchor=tk.W, padx=(20, 0))
            
        except Exception as e:
            self.logger.error(f"Failed to load statistics: {e}")
            messagebox.showerror("Error", f"Failed to load statistics: {e}")
    
    def refresh(self):
        """Refresh all data"""
        self._load_transactions()
        self._load_overdue()
        self._load_statistics()


class TransactionDetailsDialog:
    """Dialog for viewing transaction details"""
    
    def __init__(self, parent, details: Dict[str, Any], transaction: Transaction):
        # Create dialog window
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(f"Transaction Details - ID: {transaction.id}")
        self.dialog.geometry("500x400")
        self.dialog.resizable(False, False)
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Center dialog
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (500 // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (400 // 2)
        self.dialog.geometry(f"500x400+{x}+{y}")
        
        self._create_widgets(details, transaction)
    
    def _create_widgets(self, details: Dict[str, Any], transaction: Transaction):
        """Create dialog widgets"""
        main_frame = ttk.Frame(self.dialog, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        ttk.Label(main_frame, text=f"Transaction Details - ID: {transaction.id}", 
                 font=('Segoe UI', 14, 'bold')).pack(pady=(0, 20))
        
        # Details frame
        details_frame = ttk.Frame(main_frame)
        details_frame.pack(fill=tk.BOTH, expand=True)
        
        # Member information
        member_frame = ttk.LabelFrame(details_frame, text="Member Information", padding="10")
        member_frame.pack(fill=tk.X, pady=(0, 10))
        
        member_text = f"""Name: {details['first_name']} {details['last_name']}
Email: {details['email']}"""
        
        ttk.Label(member_frame, text=member_text, justify=tk.LEFT).pack(anchor=tk.W)
        
        # Book information
        book_frame = ttk.LabelFrame(details_frame, text="Book Information", padding="10")
        book_frame.pack(fill=tk.X, pady=(0, 10))
        
        book_text = f"""Title: {details['title']}
Author: {details['author']}
ISBN: {details['isbn']}"""
        
        ttk.Label(book_frame, text=book_text, justify=tk.LEFT).pack(anchor=tk.W)
        
        # Transaction information
        transaction_frame = ttk.LabelFrame(details_frame, text="Transaction Information", padding="10")
        transaction_frame.pack(fill=tk.X, pady=(0, 10))
        
        status = "Returned" if transaction.is_returned else "Active"
        days_info = ""
        if not transaction.is_returned:
            days_diff = (transaction.due_date - date.today()).days
            if days_diff >= 0:
                days_info = f" ({days_diff} days left)"
            else:
                days_info = f" ({abs(days_diff)} days overdue)"
        
        transaction_text = f"""Checkout Date: {transaction.checkout_date}
Due Date: {transaction.due_date}{days_info}
Return Date: {transaction.return_date if transaction.return_date else 'Not returned'}
Status: {status}
Fine Amount: ${transaction.fine_amount:.2f}"""
        
        ttk.Label(transaction_frame, text=transaction_text, justify=tk.LEFT).pack(anchor=tk.W)
        
        # Close button
        ttk.Button(main_frame, text="Close", command=self.dialog.destroy).pack(pady=(20, 0))