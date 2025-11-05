"""
Database schema creation and migration utilities
"""

from typing import List, Dict, Any
from utils.logger import get_logger
from database.connection import get_database, DatabaseError

class DatabaseMigration:
    """Handles database schema creation and migrations"""
    
    def __init__(self):
        self.logger = get_logger()
        self.db = get_database()
    
    def create_schema(self) -> None:
        """Create the complete database schema"""
        self.logger.info("Creating database schema...")
        
        try:
            # Create tables in dependency order
            self._create_books_table()
            self._create_members_table()
            self._create_transactions_table()
            
            # Create indexes for performance
            self._create_indexes()
            
            # Create triggers for automatic timestamp updates
            self._create_triggers()
            
            self.logger.info("Database schema created successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to create database schema: {e}")
            raise DatabaseError(f"Schema creation failed: {e}")
    
    def _create_books_table(self) -> None:
        """Create the books table"""
        sql = """
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            isbn TEXT UNIQUE NOT NULL,
            publication_year INTEGER NOT NULL,
            genre TEXT DEFAULT '',
            total_copies INTEGER DEFAULT 1 CHECK (total_copies >= 1),
            available_copies INTEGER DEFAULT 1 CHECK (available_copies >= 0),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            
            CONSTRAINT chk_available_copies 
                CHECK (available_copies <= total_copies)
        );
        """
        
        self.db.execute_script(sql)
        self.logger.debug("Books table created")
    
    def _create_members_table(self) -> None:
        """Create the members table"""
        sql = """
        CREATE TABLE IF NOT EXISTS members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT DEFAULT '',
            address TEXT DEFAULT '',
            membership_date DATE DEFAULT CURRENT_DATE,
            is_active BOOLEAN DEFAULT TRUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
        
        self.db.execute_script(sql)
        self.logger.debug("Members table created")
    
    def _create_transactions_table(self) -> None:
        """Create the transactions table"""
        sql = """
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_id INTEGER NOT NULL,
            book_id INTEGER NOT NULL,
            checkout_date DATE NOT NULL,
            due_date DATE NOT NULL,
            return_date DATE NULL,
            is_returned BOOLEAN DEFAULT FALSE,
            fine_amount DECIMAL(10,2) DEFAULT 0.00 CHECK (fine_amount >= 0),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            
            FOREIGN KEY (member_id) REFERENCES members(id) ON DELETE RESTRICT,
            FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE RESTRICT,
            
            CONSTRAINT chk_dates 
                CHECK (due_date >= checkout_date),
            CONSTRAINT chk_return_date 
                CHECK (return_date IS NULL OR return_date >= checkout_date)
        );
        """
        
        self.db.execute_script(sql)
        self.logger.debug("Transactions table created")
    
    def _create_indexes(self) -> None:
        """Create database indexes for performance optimization"""
        indexes = [
            # Books indexes
            "CREATE INDEX IF NOT EXISTS idx_books_title ON books(title);",
            "CREATE INDEX IF NOT EXISTS idx_books_author ON books(author);",
            "CREATE INDEX IF NOT EXISTS idx_books_isbn ON books(isbn);",
            "CREATE INDEX IF NOT EXISTS idx_books_genre ON books(genre);",
            "CREATE INDEX IF NOT EXISTS idx_books_available ON books(available_copies);",
            
            # Members indexes
            "CREATE INDEX IF NOT EXISTS idx_members_name ON members(last_name, first_name);",
            "CREATE INDEX IF NOT EXISTS idx_members_email ON members(email);",
            "CREATE INDEX IF NOT EXISTS idx_members_active ON members(is_active);",
            
            # Transactions indexes
            "CREATE INDEX IF NOT EXISTS idx_transactions_member ON transactions(member_id);",
            "CREATE INDEX IF NOT EXISTS idx_transactions_book ON transactions(book_id);",
            "CREATE INDEX IF NOT EXISTS idx_transactions_checkout ON transactions(checkout_date);",
            "CREATE INDEX IF NOT EXISTS idx_transactions_due ON transactions(due_date);",
            "CREATE INDEX IF NOT EXISTS idx_transactions_returned ON transactions(is_returned);",
            "CREATE INDEX IF NOT EXISTS idx_transactions_overdue ON transactions(due_date, is_returned);",
        ]
        
        for index_sql in indexes:
            try:
                self.db.execute_command(index_sql)
            except DatabaseError as e:
                self.logger.warning(f"Failed to create index: {e}")
        
        self.logger.debug("Database indexes created")
    
    def _create_triggers(self) -> None:
        """Create database triggers for automatic timestamp updates"""
        triggers = [
            # Books update trigger
            """
            CREATE TRIGGER IF NOT EXISTS trg_books_updated_at
            AFTER UPDATE ON books
            FOR EACH ROW
            BEGIN
                UPDATE books SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
            END;
            """,
            
            # Members update trigger
            """
            CREATE TRIGGER IF NOT EXISTS trg_members_updated_at
            AFTER UPDATE ON members
            FOR EACH ROW
            BEGIN
                UPDATE members SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
            END;
            """,
            
            # Transactions update trigger
            """
            CREATE TRIGGER IF NOT EXISTS trg_transactions_updated_at
            AFTER UPDATE ON transactions
            FOR EACH ROW
            BEGIN
                UPDATE transactions SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
            END;
            """,
            
            # Book availability trigger (decrease on checkout)
            """
            CREATE TRIGGER IF NOT EXISTS trg_book_checkout
            AFTER INSERT ON transactions
            FOR EACH ROW
            WHEN NEW.is_returned = FALSE
            BEGIN
                UPDATE books 
                SET available_copies = available_copies - 1 
                WHERE id = NEW.book_id AND available_copies > 0;
            END;
            """,
            
            # Book availability trigger (increase on return)
            """
            CREATE TRIGGER IF NOT EXISTS trg_book_return
            AFTER UPDATE ON transactions
            FOR EACH ROW
            WHEN OLD.is_returned = FALSE AND NEW.is_returned = TRUE
            BEGIN
                UPDATE books 
                SET available_copies = available_copies + 1 
                WHERE id = NEW.book_id AND available_copies < total_copies;
            END;
            """
        ]
        
        for trigger_sql in triggers:
            try:
                self.db.execute_script(trigger_sql)
            except DatabaseError as e:
                self.logger.warning(f"Failed to create trigger: {e}")
        
        self.logger.debug("Database triggers created")
    
    def initialize_database(self) -> None:
        """Initialize database with schema and sample data if needed"""
        self.logger.info("Initializing database...")
        
        # Check if database is already initialized
        if self._is_database_initialized():
            self.logger.info("Database already initialized")
            return
        
        # Create schema
        self.create_schema()
        
        # Optionally add sample data for development
        if self._should_add_sample_data():
            self._add_sample_data()
        
        self.logger.info("Database initialization complete")
    
    def _is_database_initialized(self) -> bool:
        """Check if database is already initialized
        
        Returns:
            True if database has required tables
        """
        required_tables = ['books', 'members', 'transactions']
        
        for table in required_tables:
            if not self.db.table_exists(table):
                return False
        
        return True
    
    def _should_add_sample_data(self) -> bool:
        """Determine if sample data should be added
        
        Returns:
            True if sample data should be added (development mode)
        """
        # Add sample data if tables are empty (development convenience)
        try:
            with self.db.get_connection() as conn:
                cursor = conn.execute("SELECT COUNT(*) FROM books")
                book_count = cursor.fetchone()[0]
                
                cursor = conn.execute("SELECT COUNT(*) FROM members")
                member_count = cursor.fetchone()[0]
                
                return book_count == 0 and member_count == 0
        except:
            return False
    
    def _add_sample_data(self) -> None:
        """Add sample data for development and testing"""
        self.logger.info("Adding sample data...")
        
        try:
            # Sample books
            sample_books = [
                ("The Great Gatsby", "F. Scott Fitzgerald", "9780743273565", 1925, "Fiction", 3, 3),
                ("To Kill a Mockingbird", "Harper Lee", "9780061120084", 1960, "Fiction", 2, 2),
                ("1984", "George Orwell", "9780451524935", 1949, "Dystopian Fiction", 4, 4),
                ("Pride and Prejudice", "Jane Austen", "9780141439518", 1813, "Romance", 2, 2),
                ("The Catcher in the Rye", "J.D. Salinger", "9780316769174", 1951, "Fiction", 3, 3)
            ]
            
            book_sql = """
                INSERT INTO books (title, author, isbn, publication_year, genre, total_copies, available_copies)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """
            
            for book in sample_books:
                self.db.execute_command(book_sql, book)
            
            # Sample members
            sample_members = [
                ("John", "Doe", "john.doe@email.com", "555-0101", "123 Main St, City, State"),
                ("Jane", "Smith", "jane.smith@email.com", "555-0102", "456 Oak Ave, City, State"),
                ("Bob", "Johnson", "bob.johnson@email.com", "555-0103", "789 Pine Rd, City, State"),
                ("Alice", "Brown", "alice.brown@email.com", "555-0104", "321 Elm St, City, State")
            ]
            
            member_sql = """
                INSERT INTO members (first_name, last_name, email, phone, address)
                VALUES (?, ?, ?, ?, ?)
            """
            
            for member in sample_members:
                self.db.execute_command(member_sql, member)
            
            self.logger.info("Sample data added successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to add sample data: {e}")
    
    def get_schema_version(self) -> str:
        """Get current schema version
        
        Returns:
            Schema version string
        """
        try:
            # Create version table if it doesn't exist
            version_table_sql = """
                CREATE TABLE IF NOT EXISTS schema_version (
                    version TEXT PRIMARY KEY,
                    applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """
            self.db.execute_script(version_table_sql)
            
            # Get current version
            with self.db.get_connection() as conn:
                cursor = conn.execute("SELECT version FROM schema_version ORDER BY applied_at DESC LIMIT 1")
                result = cursor.fetchone()
                return result[0] if result else "1.0.0"
                
        except Exception:
            return "1.0.0"
    
    def update_schema_version(self, version: str) -> None:
        """Update schema version
        
        Args:
            version: New schema version
        """
        try:
            sql = "INSERT OR REPLACE INTO schema_version (version) VALUES (?)"
            self.db.execute_command(sql, (version,))
            self.logger.info(f"Schema version updated to {version}")
        except Exception as e:
            self.logger.error(f"Failed to update schema version: {e}")


def initialize_database() -> None:
    """Initialize the database schema (convenience function)"""
    migration = DatabaseMigration()
    migration.initialize_database()