import sqlite3


class BibleRepository:

    def __init__(self):
        pass

    def insert_version(self, name, abbreviation):
        conn = sqlite3.connect("bible.db")
        cursor = conn.cursor()

        # Buscar si ya existe por nombre o abreviación
        cursor.execute('''
            SELECT id FROM versions WHERE name = ? OR abbreviation = ?
        ''', (name, abbreviation))
        row = cursor.fetchone()

        if row:
            version_id = row[0]
        else:
            # Insertar si no existe
            cursor.execute('''
                INSERT INTO versions (name, abbreviation) VALUES (?, ?)
            ''', (name, abbreviation))
            conn.commit()
            version_id = cursor.lastrowid

        conn.close()

        return version_id


    def insert_title(self, version_id, book, chapter, from_verse, title):
        conn = sqlite3.connect("bible.db")
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO titles (version_id, book, chapter, from_verse, title)
            VALUES (?, ?, ?, ?, ?)
        ''', (version_id, book, chapter, from_verse, title))
        conn.commit()
        conn.close()

    def insert_verse(self, version_id, book, chapter, verse, text):
        conn = sqlite3.connect("bible.db")
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO verses (version_id, book, chapter, verse, text)
            VALUES (?, ?, ?, ?, ?)
        ''', (version_id, book, chapter, verse, text))
        conn.commit()
        conn.close()

    def get_bible_books(self):
        conn = sqlite3.connect("bible.db")
        cursor = conn.cursor()

        cursor.execute("SELECT id, name, chapters, testament FROM books")
        books = cursor.fetchall()

        conn.close()
        return [{"id": b[0], "name": b[1], "chapters": b[2], "testament": b[3]} for b in books]
    
    def get_bible_versions(self):
        conn = sqlite3.connect("bible.db")
        cursor = conn.cursor()

        cursor.execute("SELECT id, name, abbreviation FROM versions")
        versions = cursor.fetchall()

        conn.close()
        return [{"id": v[0], "name": v[1], "abbreviation": v[2]} for v in versions]

    def get_chapter(self, version_abbr, book, chapter):
        conn = sqlite3.connect("bible.db")
        cursor = conn.cursor()

        # Get version_id from abbreviation
        cursor.execute("SELECT id FROM versions WHERE abbreviation = ?", (version_abbr,))
        result = cursor.fetchone()
        if not result:
            return []
        version_id = result[0]

        # Get titles for that chapter
        cursor.execute('''
            SELECT from_verse, title, book, chapter FROM titles
            WHERE version_id = ? AND book = ? AND chapter = ?
            ORDER BY from_verse
        ''', (version_id, book, chapter))
        titles = cursor.fetchall()

        # Get all verses
        cursor.execute('''
            SELECT verse, text FROM verses
            WHERE version_id = ? AND book = ? AND chapter = ?
            ORDER BY verse
        ''', (version_id, book, chapter))
        verses = cursor.fetchall()
        conn.close()

        # Merge titles and verses into structured output
        output = []
        title_index = 0
        for verse in verses:
            while title_index < len(titles) and titles[title_index][0] == verse[0]:
                output.append({ "type": "title", "number": verse[0], "text": titles[title_index][1] })
                title_index += 1
            output.append({ "type": "verse", "number": verse[0], "text": verse[1] })

        return output

