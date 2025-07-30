import sqlite3
import re
from collections import defaultdict


def parse_ref(reference: str) -> tuple[str, int, int]:
    # Ejemplo: "Ezequiel 2:9"
    match = re.match(r"(.+?) (\d+):(\d+)", reference)
    if not match:
        raise ValueError(f"Formato inválido: {reference}")
    book = match.group(1).strip()
    chapter = int(match.group(2))
    verse = int(match.group(3))
    return book, chapter, verse


class BibleRepository:

    def __init__(self):
        #try:
        #    references = self.get_verse_references(1, 'APOCALIPSIS', 5, 1)
        #    print('references', references)
        #except:
        #    pass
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
    
    def get_verse_references(self, version_id, book, chapter, verse):
        conn = sqlite3.connect("bible.db")
        cursor = conn.cursor()

        cursor.execute('''
            SELECT source_book, source_chapter, source_verse, target_book, target_chapter, target_verse, version_id
            FROM cross_references
            -- WHERE version_id = ? AND source_book = ? AND source_chapter = ? 
            -- AND source_verse = ?''')#, (version_id, book, chapter, verse))
        references = cursor.fetchall()
        conn.close()

        return references

    def insert_cross_references(self, references: list[dict], version: str):
        conn = sqlite3.connect("bible.db")
        cursor = conn.cursor()

        # Get version id with version_name
        cursor.execute("SELECT id FROM versions WHERE name = ?", (version,))
        result = cursor.fetchone()
        if not result:
            return []
        version_id = result[0]

        for ref in references:
            source_book, source_chapter, source_verse = parse_ref(ref["source"])
            for target in ref["targets"]:
                target_book, target_chapter, target_verse = parse_ref(target)

                cursor.execute('''
                    INSERT INTO cross_references (
                        version_id, source_book, source_chapter, source_verse,
                        target_book, target_chapter, target_verse
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (
                    version_id, source_book, source_chapter, source_verse,
                    target_book, target_chapter, target_verse
                ))

        conn.commit()
        conn.close()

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

        # Get version_id
        cursor.execute("SELECT id FROM versions WHERE abbreviation = ?", (version_abbr,))
        result = cursor.fetchone()
        if not result:
            return []
        version_id = result[0]

        # Get titles
        cursor.execute('''
            SELECT from_verse, title FROM titles
            WHERE version_id = ? AND book = ? AND chapter = ?
            ORDER BY from_verse
        ''', (version_id, book, chapter))
        titles = cursor.fetchall()

        # Get verses with references
        cursor.execute('''
            SELECT v.verse, v.text, r.source_book, r.source_chapter, r.source_verse, r.target_book, r.target_chapter, r.target_verse
            FROM verses v
            LEFT JOIN cross_references r ON v.version_id = r.version_id 
                AND v.book = r.source_book AND v.chapter = r.source_chapter AND v.verse = r.source_verse
            WHERE v.version_id = ? AND v.book = ? AND v.chapter = ?
            ORDER BY v.verse
        ''', (version_id, book, chapter))
        data = cursor.fetchall()
        conn.close()

        # Agrupar versículos
        verses_dict = {}
        for verse in data:
            number = verse[0]
            text = verse[1]
            reference = None
            if None not in verse[2:]:
                reference = {
                    "source": f"{verse[2]} {verse[3]}:{verse[4]}",
                    "target": f"{verse[5]} {verse[6]}:{verse[7]}"
                }
            
            if number not in verses_dict:
                verses_dict[number] = {
                    "type": "verse",
                    "number": number,
                    "text": text,
                    "references": []
                }
            if reference:
                verses_dict[number]["references"].append(reference)

        # Construir resultado combinando títulos y versículos
        output = []
        title_index = 0
        sorted_verse_numbers = sorted(verses_dict.keys())

        for number in sorted_verse_numbers:
            while title_index < len(titles) and titles[title_index][0] == number:
                output.append({
                    "type": "title",
                    "number": number,
                    "text": titles[title_index][1]
                })
                title_index += 1

            output.append(verses_dict[number])

        return output


