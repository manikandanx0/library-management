"""
Member management view for the Library Management System
"""

import tkinter as tk
from tkinter import ttk, messagebox
from typing import List, Optional
from datetime import date
from services.member_service import MemberService
from models.member import Member
from utils.logger import get_logger

class MemberView:
    """Member management interface"""
    
    def __init__(self, parent_frame: ttk.Frame):
        self.parent_frame = parent_frame
        self.member_service = MemberService()
        self.logger = get_logger()
        
        # Current members list
        self.members: List[Member] = []
        self.selected_member: Optional[Member] = None
        
        self._create_widgets()
        self._load_members()
    
    def _create_widgets(self):
        """Create UI widgets"""
        # Main container
        self.main_frame = ttk.Frame(self.parent_frame)
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        title_label = ttk.Label(self.main_frame, text="Member Management", 
                               font=('Segoe UI', 14, 'bold'))
        title_label.pack(pady=(0, 10))
        
        # Search and filter frame
        search_frame = ttk.Frame(self.main_frame)
        search_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(search_frame, text="Search:").pack(side=tk.LEFT, padx=(0, 5))
        
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(search_frame, textvariable=self.search_var, width=30)
        self.search_entry.pack(side=tk.LEFT, padx=(0, 5))
        self.search_entry.bind('<KeyRelease>', self._on_search)
        
        ttk.Button(search_frame, text="Search", command=self._search_members).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(search_frame, text="Clear", command=self._clear_search).pack(side=tk.LEFT, padx=(0, 10))
        
        # Filter dropdown
        ttk.Label(search_frame, text="Filter:").pack(side=tk.LEFT, padx=(10, 5))
        self.filter_var = tk.StringVar(value="All Members")
        filter_combo = ttk.Combobox(search_frame, textvariable=self.filter_var, 
                                   values=["All Members", "Active Only", "Inactive Only", "With Active Loans", "With Overdue Books"],
                                   state="readonly", width=15)
        filter_combo.pack(side=tk.LEFT, padx=(0, 10))
        filter_combo.bind('<<ComboboxSelected>>', self._on_filter_change)
        
        # Action buttons
        ttk.Button(search_frame, text="Add Member", command=self._add_member).pack(side=tk.RIGHT, padx=(5, 0))
        ttk.Button(search_frame, text="Edit Member", command=self._edit_member).pack(side=tk.RIGHT, padx=(5, 0))
        ttk.Button(search_frame, text="View History", command=self._view_history).pack(side=tk.RIGHT, padx=(5, 0))
        
        # Members table frame
        table_frame = ttk.Frame(self.main_frame)
        table_frame.pack(fill=tk.BOTH, expand=True)
        
        # Create treeview for members
        columns = ('ID', 'Name', 'Email', 'Phone', 'Membership Date', 'Status')
        self.tree = ttk.Treeview(table_frame, columns=columns, show='headings', height=15)
        
        # Configure columns
        self.tree.heading('ID', text='ID')
        self.tree.heading('Name', text='Name')
        self.tree.heading('Email', text='Email')
        self.tree.heading('Phone', text='Phone')
        self.tree.heading('Membership Date', text='Member Since')
        self.tree.heading('Status', text='Status')
        
        # Column widths
        self.tree.column('ID', width=50, minwidth=50)
        self.tree.column('Name', width=200, minwidth=150)
        self.tree.column('Email', width=200, minwidth=150)
        self.tree.column('Phone', width=120, minwidth=100)
        self.tree.column('Membership Date', width=100, minwidth=80)
        self.tree.column('Status', width=80, minwidth=60)
        
        # Scrollbars
        v_scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        h_scrollbar = ttk.Scrollbar(table_frame, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Pack treeview and scrollbars
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Bind selection event
        self.tree.bind('<<TreeviewSelect>>', self._on_member_select)
        self.tree.bind('<Double-1>', self._on_member_double_click)
        
        # Context menu
        self.context_menu = tk.Menu(self.tree, tearoff=0)
        self.context_menu.add_command(label="Edit Member", command=self._edit_member)
        self.context_menu.add_command(label="View History", command=self._view_history)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Activate", command=self._activate_member)
        self.context_menu.add_command(label="Deactivate", command=self._deactivate_member)
        
        self.tree.bind('<Button-3>', self._show_context_menu)
        
        # Status frame
        status_frame = ttk.Frame(self.main_frame)
        status_frame.pack(fill=tk.X, pady=(10, 0))
        
        self.status_label = ttk.Label(status_frame, text="Ready")
        self.status_label.pack(side=tk.LEFT)
        
        # Member count label
        self.count_label = ttk.Label(status_frame, text="")
        self.count_label.pack(side=tk.RIGHT)
    
    def _load_members(self):
        """Load members from service"""
        try:
            filter_type = self.filter_var.get()
            
            if filter_type == "Active Only":
                self.members = self.member_service.get_active_members()
            elif filter_type == "Inactive Only":
                self.members = self.member_service.get_inactive_members()
            elif filter_type == "With Active Loans":
                self.members = self.member_service.get_members_with_active_loans()
            elif filter_type == "With Overdue Books":
                self.members = self.member_service.get_members_with_overdue_books()
            else:  # All Members
                self.members = self.member_service.get_all_members()
            
            self._update_tree()
            self._update_status(f"Loaded {len(self.members)} members")
        except Exception as e:
            self.logger.error(f"Failed to load members: {e}")
            messagebox.showerror("Error", f"Failed to load members: {e}")
    
    def _update_tree(self):
        """Update the treeview with current members"""
        # Clear existing items
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Add members to tree
        for member in self.members:
            values = (
                member.id,
                member.full_name,
                member.email,
                member.formatted_phone,
                member.membership_date.strftime('%Y-%m-%d') if member.membership_date else '',
                'Active' if member.is_active else 'Inactive'
            )
            
            # Color code based on status
            tags = []
            if not member.is_active:
                tags.append('inactive')
            
            self.tree.insert('', tk.END, values=values, tags=tags)
        
        # Configure tags
        self.tree.tag_configure('inactive', background='#ffcccc')
        
        # Update count
        self.count_label.config(text=f"Total: {len(self.members)} members")
    
    def _on_search(self, event=None):
        """Handle search as user types"""
        # Debounce search - only search after user stops typing
        if hasattr(self, '_search_timer'):
            self.parent_frame.after_cancel(self._search_timer)
        
        self._search_timer = self.parent_frame.after(500, self._search_members)
    
    def _search_members(self):
        """Search members based on search entry"""
        try:
            query = self.search_var.get().strip()
            if query:
                self.members = self.member_service.search_members(query)
                self._update_status(f"Found {len(self.members)} members matching '{query}'")
            else:
                self._load_members()  # Reload with current filter
                return
            
            self._update_tree()
            
        except Exception as e:
            self.logger.error(f"Search failed: {e}")
            messagebox.showerror("Error", f"Search failed: {e}")
    
    def _clear_search(self):
        """Clear search and show all members"""
        self.search_var.set("")
        self._load_members()
    
    def _on_filter_change(self, event=None):
        """Handle filter change"""
        self._load_members()
    
    def _on_member_select(self, event):
        """Handle member selection"""
        selection = self.tree.selection()
        if selection:
            item = self.tree.item(selection[0])
            member_id = item['values'][0]
            
            # Find selected member
            self.selected_member = next((member for member in self.members if member.id == member_id), None)
    
    def _on_member_double_click(self, event):
        """Handle double-click on member"""
        if self.selected_member:
            self._edit_member()
    
    def _show_context_menu(self, event):
        """Show context menu"""
        # Select item under cursor
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
            self._on_member_select(None)
            
            # Update menu items based on member status
            if self.selected_member:
                # Enable/disable activate/deactivate based on current status
                self.context_menu.entryconfig("Activate", 
                                            state=tk.NORMAL if not self.selected_member.is_active else tk.DISABLED)
                self.context_menu.entryconfig("Deactivate", 
                                            state=tk.NORMAL if self.selected_member.is_active else tk.DISABLED)
                
                self.context_menu.post(event.x_root, event.y_root)
    
    def _add_member(self):
        """Add a new member"""
        dialog = MemberDialog(self.main_frame, "Add Member")
        if dialog.result:
            try:
                member = self.member_service.register_member(dialog.result)
                self._load_members()  # Refresh the list
                self._update_status(f"Added member: {member.full_name}")
                
                # Select the new member
                for item in self.tree.get_children():
                    if self.tree.item(item)['values'][0] == member.id:
                        self.tree.selection_set(item)
                        self.tree.see(item)
                        break
                        
            except Exception as e:
                self.logger.error(f"Failed to add member: {e}")
                messagebox.showerror("Error", f"Failed to add member: {e}")
    
    def _edit_member(self):
        """Edit selected member"""
        if not self.selected_member:
            messagebox.showwarning("Warning", "Please select a member to edit")
            return
        
        dialog = MemberDialog(self.main_frame, "Edit Member", self.selected_member)
        if dialog.result:
            try:
                updated_member = self.member_service.update_member(self.selected_member.id, dialog.result)
                self._load_members()  # Refresh the list
                self._update_status(f"Updated member: {updated_member.full_name}")
                
            except Exception as e:
                self.logger.error(f"Failed to update member: {e}")
                messagebox.showerror("Error", f"Failed to update member: {e}")
    
    def _activate_member(self):
        """Activate selected member"""
        if not self.selected_member:
            messagebox.showwarning("Warning", "Please select a member")
            return
        
        if self.selected_member.is_active:
            messagebox.showinfo("Info", "Member is already active")
            return
        
        try:
            success = self.member_service.activate_member(self.selected_member.id)
            if success:
                self._load_members()  # Refresh the list
                self._update_status(f"Activated member: {self.selected_member.full_name}")
            else:
                messagebox.showwarning("Warning", "Member could not be activated")
                
        except Exception as e:
            self.logger.error(f"Failed to activate member: {e}")
            messagebox.showerror("Error", f"Failed to activate member: {e}")
    
    def _deactivate_member(self):
        """Deactivate selected member"""
        if not self.selected_member:
            messagebox.showwarning("Warning", "Please select a member")
            return
        
        if not self.selected_member.is_active:
            messagebox.showinfo("Info", "Member is already inactive")
            return
        
        # Confirm deactivation
        if messagebox.askyesno("Confirm Deactivation", 
                              f"Are you sure you want to deactivate {self.selected_member.full_name}?\n"
                              f"They will not be able to check out books while inactive."):
            try:
                success = self.member_service.deactivate_member(self.selected_member.id)
                if success:
                    self._load_members()  # Refresh the list
                    self._update_status(f"Deactivated member: {self.selected_member.full_name}")
                else:
                    messagebox.showwarning("Warning", "Member could not be deactivated")
                    
            except Exception as e:
                self.logger.error(f"Failed to deactivate member: {e}")
                messagebox.showerror("Error", f"Failed to deactivate member: {e}")
    
    def _view_history(self):
        """View member's loan history"""
        if not self.selected_member:
            messagebox.showwarning("Warning", "Please select a member")
            return
        
        try:
            history = self.member_service.get_member_history(self.selected_member.id, limit=50)
            stats = self.member_service.get_member_statistics(self.selected_member.id)
            
            # Create history dialog
            HistoryDialog(self.main_frame, self.selected_member, history, stats)
            
        except Exception as e:
            self.logger.error(f"Failed to get member history: {e}")
            messagebox.showerror("Error", f"Failed to get member history: {e}")
    
    def _update_status(self, message: str):
        """Update status label"""
        self.status_label.config(text=message)
    
    def refresh(self):
        """Refresh the member list"""
        self._load_members()


class MemberDialog:
    """Dialog for adding/editing members"""
    
    def __init__(self, parent, title: str, member: Optional[Member] = None):
        self.result = None
        
        # Create dialog window
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.geometry("400x400")
        self.dialog.resizable(False, False)
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Center dialog
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (400 // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (400 // 2)
        self.dialog.geometry(f"400x400+{x}+{y}")
        
        self._create_widgets(member)
        
        # Wait for dialog to close
        self.dialog.wait_window()
    
    def _create_widgets(self, member: Optional[Member]):
        """Create dialog widgets"""
        main_frame = ttk.Frame(self.dialog, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        ttk.Label(main_frame, text="Member Information", 
                 font=('Segoe UI', 12, 'bold')).pack(pady=(0, 20))
        
        # Form fields
        fields_frame = ttk.Frame(main_frame)
        fields_frame.pack(fill=tk.X, pady=(0, 20))
        
        # First name field
        ttk.Label(fields_frame, text="First Name *").pack(anchor=tk.W)
        self.first_name_var = tk.StringVar(value=member.first_name if member else "")
        ttk.Entry(fields_frame, textvariable=self.first_name_var, width=50).pack(fill=tk.X, pady=(0, 10))
        
        # Last name field
        ttk.Label(fields_frame, text="Last Name *").pack(anchor=tk.W)
        self.last_name_var = tk.StringVar(value=member.last_name if member else "")
        ttk.Entry(fields_frame, textvariable=self.last_name_var, width=50).pack(fill=tk.X, pady=(0, 10))
        
        # Email field
        ttk.Label(fields_frame, text="Email *").pack(anchor=tk.W)
        self.email_var = tk.StringVar(value=member.email if member else "")
        ttk.Entry(fields_frame, textvariable=self.email_var, width=50).pack(fill=tk.X, pady=(0, 10))
        
        # Phone field
        ttk.Label(fields_frame, text="Phone").pack(anchor=tk.W)
        self.phone_var = tk.StringVar(value=member.phone if member else "")
        ttk.Entry(fields_frame, textvariable=self.phone_var, width=50).pack(fill=tk.X, pady=(0, 10))
        
        # Address field
        ttk.Label(fields_frame, text="Address").pack(anchor=tk.W)
        self.address_var = tk.StringVar(value=member.address if member else "")
        address_text = tk.Text(fields_frame, height=3, width=50)
        address_text.pack(fill=tk.X, pady=(0, 10))
        if member and member.address:
            address_text.insert('1.0', member.address)
        self.address_text = address_text
        
        # Status field (only for editing)
        if member:
            ttk.Label(fields_frame, text="Status").pack(anchor=tk.W)
            self.status_var = tk.BooleanVar(value=member.is_active)
            ttk.Checkbutton(fields_frame, text="Active", variable=self.status_var).pack(anchor=tk.W, pady=(0, 10))
        else:
            self.status_var = None
        
        # Required fields note
        ttk.Label(fields_frame, text="* Required fields", 
                 font=('Segoe UI', 8), foreground='gray').pack(anchor=tk.W, pady=(10, 0))
        
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X)
        
        ttk.Button(button_frame, text="Cancel", command=self._cancel).pack(side=tk.RIGHT, padx=(10, 0))
        ttk.Button(button_frame, text="Save", command=self._save).pack(side=tk.RIGHT)
        
        # Focus on first name field
        fields_frame.winfo_children()[1].focus()
    
    def _save(self):
        """Save member data"""
        try:
            # Validate required fields
            if not self.first_name_var.get().strip():
                messagebox.showerror("Error", "First name is required")
                return
            
            if not self.last_name_var.get().strip():
                messagebox.showerror("Error", "Last name is required")
                return
            
            if not self.email_var.get().strip():
                messagebox.showerror("Error", "Email is required")
                return
            
            # Build result dictionary
            self.result = {
                'first_name': self.first_name_var.get().strip(),
                'last_name': self.last_name_var.get().strip(),
                'email': self.email_var.get().strip(),
                'phone': self.phone_var.get().strip(),
                'address': self.address_text.get('1.0', tk.END).strip()
            }
            
            # Add status if editing
            if self.status_var is not None:
                self.result['is_active'] = self.status_var.get()
            
            self.dialog.destroy()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save member: {e}")
    
    def _cancel(self):
        """Cancel dialog"""
        self.dialog.destroy()


class HistoryDialog:
    """Dialog for viewing member history"""
    
    def __init__(self, parent, member: Member, history: List, stats: dict):
        # Create dialog window
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(f"Loan History - {member.full_name}")
        self.dialog.geometry("800x600")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Center dialog
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (800 // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (600 // 2)
        self.dialog.geometry(f"800x600+{x}+{y}")
        
        self._create_widgets(member, history, stats)
    
    def _create_widgets(self, member: Member, history: List, stats: dict):
        """Create dialog widgets"""
        main_frame = ttk.Frame(self.dialog, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        ttk.Label(main_frame, text=f"Loan History - {member.full_name}", 
                 font=('Segoe UI', 14, 'bold')).pack(pady=(0, 10))
        
        # Statistics frame
        stats_frame = ttk.LabelFrame(main_frame, text="Statistics", padding="10")
        stats_frame.pack(fill=tk.X, pady=(0, 10))
        
        stats_text = f"""Total Books Borrowed: {stats['total_books_borrowed']}
Current Loans: {stats['current_loans']}
Overdue Books: {stats['overdue_books']}
Total Fines: ${stats['total_fines']:.2f}
Outstanding Fines: ${stats['outstanding_fines']:.2f}
Member Since: {stats['membership_days']} days"""
        
        ttk.Label(stats_frame, text=stats_text, justify=tk.LEFT).pack(anchor=tk.W)
        
        # History table
        history_frame = ttk.LabelFrame(main_frame, text="Loan History", padding="10")
        history_frame.pack(fill=tk.BOTH, expand=True)
        
        # Create treeview for history
        columns = ('Book', 'Author', 'Checkout', 'Due', 'Returned', 'Fine')
        tree = ttk.Treeview(history_frame, columns=columns, show='headings', height=15)
        
        # Configure columns
        tree.heading('Book', text='Book Title')
        tree.heading('Author', text='Author')
        tree.heading('Checkout', text='Checkout Date')
        tree.heading('Due', text='Due Date')
        tree.heading('Returned', text='Return Date')
        tree.heading('Fine', text='Fine')
        
        # Column widths
        tree.column('Book', width=200, minwidth=150)
        tree.column('Author', width=150, minwidth=100)
        tree.column('Checkout', width=100, minwidth=80)
        tree.column('Due', width=100, minwidth=80)
        tree.column('Returned', width=100, minwidth=80)
        tree.column('Fine', width=80, minwidth=60)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(history_frame, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        
        # Pack treeview and scrollbar
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Add history data
        for record in history:
            values = (
                record['title'],
                record['author'],
                record['checkout_date'],
                record['due_date'],
                record['return_date'] if record['return_date'] else 'Not Returned',
                f"${float(record['fine_amount']):.2f}" if record['fine_amount'] else '$0.00'
            )
            
            # Color code overdue items
            tags = []
            if not record['return_date'] and record['due_date'] < str(tk.datetime.date.today()):
                tags.append('overdue')
            
            tree.insert('', tk.END, values=values, tags=tags)
        
        # Configure tags
        tree.tag_configure('overdue', background='#ffcccc')
        
        # Close button
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(10, 0))
        
        ttk.Button(button_frame, text="Close", command=self.dialog.destroy).pack(side=tk.RIGHT)