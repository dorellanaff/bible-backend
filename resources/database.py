from resources.db_connection import get_connection
from repository.bible import title_case


def create_database():
    conn = get_connection()
    cursor = conn.cursor()

    # Versions table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS versions (
            id SERIAL PRIMARY KEY,
            name TEXT NOT NULL,
            abbreviation TEXT NOT NULL
        )
    ''')
    
    # Insert default versions if not exists
    # Insert ['NVI', 'RVR1960']
    cursor.execute('SELECT COUNT(*) FROM versions')
    count = cursor.fetchone()[0]
    
    if count == 0:
        versions = [
            ("Nueva Versión Internacional", "NVI"),
            ("Reina-Valera 1960", "RVR1960"),
            ("Nueva Traducción Viviente", "NTV")
        ]
        cursor.executemany('INSERT INTO versions (name, abbreviation) VALUES (?, ?)', versions)
        conn.commit()
        print("Versiones insertadas.")
    else:
        print("La tabla versions ya contiene datos. No se insertó nada.")
    
    # Crear tabla con columna adicional 'testament'
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS books (
            id SERIAL PRIMARY KEY,
            name TEXT NOT NULL UNIQUE,
            chapters INTEGER NOT NULL,
            testament TEXT NOT NULL CHECK(testament IN ('AT', 'NT'))
        )
    ''')

    # Verificar si ya hay libros
    cursor.execute('SELECT COUNT(*) FROM books')
    count = cursor.fetchone()[0]

    if count == 0:
        books = [
            # Antiguo Testamento
            ("Génesis", 50, "AT"), ("Éxodo", 40, "AT"), ("Levítico", 27, "AT"), ("Números", 36, "AT"), ("Deuteronomio", 34, "AT"),
            ("Josué", 24, "AT"), ("Jueces", 21, "AT"), ("Rut", 4, "AT"), ("1 Samuel", 31, "AT"), ("2 Samuel", 24, "AT"),
            ("1 Reyes", 22, "AT"), ("2 Reyes", 25, "AT"), ("1 Crónicas", 29, "AT"), ("2 Crónicas", 36, "AT"), ("Esdras", 10, "AT"),
            ("Nehemías", 13, "AT"), ("Ester", 10, "AT"), ("Job", 42, "AT"), ("Salmos", 150, "AT"), ("Proverbios", 31, "AT"),
            ("Eclesiastés", 12, "AT"), ("Cantares", 8, "AT"), ("Isaías", 66, "AT"), ("Jeremías", 52, "AT"), ("Lamentaciones", 5, "AT"),
            ("Ezequiel", 48, "AT"), ("Daniel", 12, "AT"), ("Oseas", 14, "AT"), ("Joel", 3, "AT"), ("Amós", 9, "AT"),
            ("Abdías", 1, "AT"), ("Jonás", 4, "AT"), ("Miqueas", 7, "AT"), ("Nahúm", 3, "AT"), ("Habacuc", 3, "AT"),
            ("Sofonías", 3, "AT"), ("Hageo", 2, "AT"), ("Zacarías", 14, "AT"), ("Malaquías", 4, "AT"),

            # Nuevo Testamento
            ("Mateo", 28, "NT"), ("Marcos", 16, "NT"), ("Lucas", 24, "NT"), ("Juan", 21, "NT"), ("Hechos", 28, "NT"),
            ("Romanos", 16, "NT"), ("1 Corintios", 16, "NT"), ("2 Corintios", 13, "NT"), ("Gálatas", 6, "NT"), ("Efesios", 6, "NT"),
            ("Filipenses", 4, "NT"), ("Colosenses", 4, "NT"), ("1 Tesalonicenses", 5, "NT"), ("2 Tesalonicenses", 3, "NT"),
            ("1 Timoteo", 6, "NT"), ("2 Timoteo", 4, "NT"), ("Tito", 3, "NT"), ("Filemón", 1, "NT"), ("Hebreos", 13, "NT"),
            ("Santiago", 5, "NT"), ("1 Pedro", 5, "NT"), ("2 Pedro", 3, "NT"), ("1 Juan", 5, "NT"), ("2 Juan", 1, "NT"),
            ("3 Juan", 1, "NT"), ("Judas", 1, "NT"), ("Apocalipsis", 22, "NT")
        ]

        for book in books:
            book_name, chapters, testament = book
            book_name = title_case(s=book_name)
            cursor.execute('INSERT INTO books (name, chapters, testament) VALUES (?, ?, ?)', (book_name, chapters, testament))

        #cursor.executemany('INSERT INTO books (name, chapters, testament) VALUES (?, ?, ?)', title_case(s=books))
        conn.commit()
        print("Libros insertados.")
    else:
        print("La tabla books ya contiene datos. No se insertó nada.")

    # Cross references table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS cross_references (
            id SERIAL PRIMARY KEY,
            version_id INTEGER NOT NULL,
            source_book TEXT NOT NULL,
            source_chapter INTEGER NOT NULL,
            source_verse INTEGER NOT NULL,
            target_book TEXT NOT NULL,
            target_chapter INTEGER NOT NULL,
            target_verse INTEGER NOT NULL,
            FOREIGN KEY (version_id) REFERENCES versions(id)
        )
    ''')

    # Titles table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS titles (
            id SERIAL PRIMARY KEY,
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
            id SERIAL PRIMARY KEY,
            version_id INTEGER NOT NULL,
            book TEXT NOT NULL,
            chapter INTEGER NOT NULL,
            verse INTEGER NOT NULL,
            text TEXT NOT NULL,
            FOREIGN KEY (version_id) REFERENCES versions(id)
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS user_highlights (
            user_id TEXT NOT NULL,
            highlight_id TEXT NOT NULL,
            payload JSONB,
            updated_at TIMESTAMPTZ NOT NULL,
            deleted_at TIMESTAMPTZ,
            PRIMARY KEY (user_id, highlight_id)
        )
    ''')

    conn.commit()
    conn.close()
