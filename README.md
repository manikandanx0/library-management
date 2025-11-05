# Library Management System

A desktop library management application built with Python and tkinter for Windows.

## Features

- Book catalog management (add, edit, delete, search)
- Member registration and management
- Book lending and return operations
- Local SQLite database storage
- Native Windows UI with modern styling

## Project Structure

```
library_management_system/
├── main.py                 # Application entry point
├── requirements.txt        # Python dependencies
├── README.md              # Project documentation
├── config/
│   └── settings.ini       # Application configuration
├── data/
│   └── library.db         # SQLite database (created on first run)
├── logs/
│   └── library_system.log # Application logs
└── src/
    ├── models/            # Data models (Book, Member, Transaction)
    ├── repositories/      # Data access layer
    ├── services/          # Business logic layer
    ├── ui/               # User interface components
    ├── database/         # Database connection and migrations
    └── utils/            # Configuration and logging utilities
```

## Installation

1. Ensure Python 3.9+ is installed
2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```

## Running the Application

```
python main.py
```

## Architecture

The application follows a layered architecture with clear separation of concerns:

- **Presentation Layer**: tkinter UI components
- **Business Layer**: Service classes with business logic
- **Data Access Layer**: Repository pattern for database operations
- **Data Storage Layer**: SQLite database

## Configuration

Application settings can be modified in `config/settings.ini`:

- Database path and backup settings
- UI theme and window size
- Lending policies (loan period, fines)
- Logging configuration

## Usage

### First Run
On first run, the application will automatically:
- Create the SQLite database
- Set up the required tables with proper indexes and constraints
- Add sample data for testing (books and members)

### Features
- **Book Management**: Add, edit, delete, and search books with ISBN validation
- **Member Management**: Register members, manage contact info, view loan history
- **Lending Operations**: Checkout/return books, extend loans, track overdue items
- **Statistics**: View lending statistics and popular books
- **Fine Management**: Automatic fine calculation for overdue books

### Navigation
Use the navigation buttons or View menu to switch between:
- **Books**: Manage the book catalog
- **Members**: Handle member registration and management  
- **Lending**: Process checkouts, returns, and view active loans

### Sample Data
The application includes sample books and members for immediate testing:
- 5 classic books with proper ISBN numbers
- 4 sample members with complete contact information

## Development Status

✅ **COMPLETE** - Full Library Management System implementation with:
- Complete data models with validation
- SQLite database with proper schema and triggers
- Repository layer with comprehensive CRUD operations
- Business logic services with lending rules
- Full tkinter UI with book, member, and lending management
- Error handling and logging throughout
- Configuration management
- Sample data for immediate use