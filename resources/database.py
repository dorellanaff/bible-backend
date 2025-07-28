import sqlite3

def create_database():
    conn = sqlite3.connect("bible.db")
    cursor = conn.cursor()

    # Versions table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS versions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            abbreviation TEXT NOT NULL
        )
    ''')

    # Titles table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS titles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            version_id INTEGER NOT NULL,
            book TEXT NOT NULL,
            chapter INTEGER NOT NULL,
            from_verse INTEGER NOT NULL,
            title TEXT NOT NULL,
            FOREIGN KEY (version_id) REFERENCES versions(id)
        )
    ''')

    # Verses table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS verses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            version_id INTEGER NOT NULL,
            book TEXT NOT NULL,
            chapter INTEGER NOT NULL,
            verse INTEGER NOT NULL,
            text TEXT NOT NULL,
            FOREIGN KEY (version_id) REFERENCES versions(id)
        )
    ''')

    conn.commit()
    conn.close()
