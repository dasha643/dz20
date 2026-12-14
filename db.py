import sqlite3

DB_NAME: str = "finance.db"


def create_connection() -> sqlite3.Connection:
    """створює підключення до бд"""
    conn: sqlite3.Connection = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def setup_db() -> None:
    """створює таблиці та початкові дані"""
    conn: sqlite3.Connection = create_connection()
    cursor: sqlite3.Cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        type TEXT NOT NULL CHECK(type IN ('income', 'expense'))
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS accounts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        currency TEXT NOT NULL,
        initial_balance INTEGER NOT NULL DEFAULT 0
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category_id INTEGER NOT NULL,
        amount INTEGER NOT NULL,
        description TEXT,
        transaction_date TEXT NOT NULL,
        created_at TEXT NOT NULL,
        account_id INTEGER DEFAULT 1,
        FOREIGN KEY (category_id) REFERENCES categories (id),
        FOREIGN KEY (account_id) REFERENCES accounts (id)
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS budgets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category_id INTEGER NOT NULL,
        monthly_limit INTEGER NOT NULL,
        FOREIGN KEY (category_id) REFERENCES categories (id)
    )
    """)

    cursor.execute("CREATE INDEX IF NOT EXISTS idx_date ON transactions(transaction_date)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_cat ON transactions(category_id)")

    cursor.execute("SELECT COUNT(*) FROM accounts")
    if cursor.fetchone()[0] == 0:
        cursor.execute("INSERT INTO accounts (name, currency, initial_balance) VALUES ('гаманець', 'UAH', 0)")

    cursor.execute("SELECT COUNT(*) FROM categories")
    if cursor.fetchone()[0] == 0:
        cats: list[tuple[str, str]] = [
            ('зарплата', 'income'),
            ('їжа', 'expense'),
            ('транспорт', 'expense')
        ]
        cursor.executemany("INSERT INTO categories (name, type) VALUES (?, ?)", cats)

    conn.commit()
    conn.close()