import sqlite3
import re
import unicodedata
from collections import defaultdict
from resources.exceptions.custom_exception import NoVerse, VersionNotFound


def parse_ref(reference: str, book: str) -> tuple[str, int, int]:
    # Ejemplo: "Ezequiel 2:9"
    print(f"Parsing reference: {reference}")  # Debugging line
    match = re.match(r"(.+?) (\d+):(\d+)", reference)
    if not match:
        reference = f'{book} {reference}'
        match = re.match(r"(.+?) (\d+):(\d+)", reference)
        if not match:
            raise ValueError(f"Formato inválido: {reference}")
    book = match.group(1).strip()
    chapter = int(match.group(2))
    verse = int(match.group(3))
    return book, chapter, verse, reference


class BibleRepository:

    def __init__(self):
        #try:
        #    references = self.get_verse_references('RVR1960',1,1,1)
        #    print('references', references)
        #except Exception as e:
        #    print('Error al obtener referencias:', e)
        pass

    def insert_version(self, name, abbreviation):
        conn = sqlite3.connect("bible.db")
        cursor = conn.cursor()

        # Buscar si ya existe por nombre o abreviación
        cursor.execute('''
            SELECT id FROM versions WHERE name = ? OR abbreviation = ?
        ''', (name, abbreviation))
        row = cursor.fetchone()
        conn.close()

        if row:
            version_id = row[0]
        else:
            # No existe la version
            raise VersionNotFound(name=name, abbreviation=abbreviation)

        return version_id

    def insert_title(self, version_id, book, chapter, from_verse, title):
        book = title_case(s=book)

        conn = sqlite3.connect("bible.db")
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO titles (version_id, book, chapter, from_verse, title)
            VALUES (?, ?, ?, ?, ?)
        ''', (version_id, book, chapter, from_verse, title))
        conn.commit()
        conn.close()

    def insert_verse(self, version_id, book, chapter, verse, text):
        book = title_case(s=book)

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
        return [{"id": b[0], "name": title_case(s=b[1]), "chapters": b[2], "testament": b[3]} for b in books]
    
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

    def insert_cross_references(self, book: str, references: list[dict], version: str):
        conn = sqlite3.connect("bible.db")
        cursor = conn.cursor()

        # Get version id with version_name
        cursor.execute("SELECT id FROM versions WHERE abbreviation = ?", (version,))
        result = cursor.fetchone()
        if not result:
            return []
        version_id = result[0]

        for ref in references:
            source_book, source_chapter, source_verse, ref["source"] = parse_ref(ref["source"], book)
            source_book = title_case(s=source_book)

            for target in ref["targets"]:
                target_book, target_chapter, target_verse, target = parse_ref(target, book)
                target_book = title_case(s=target_book)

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
                print(f"Inserted cross reference: {source_book} {source_chapter}:{source_verse} -> {target_book} {target_chapter}:{target_verse}")

        conn.commit()
        conn.close()

    def get_bible_versions(self):
        conn = sqlite3.connect("bible.db")
        cursor = conn.cursor()

        cursor.execute("SELECT id, name, abbreviation FROM versions")
        versions = cursor.fetchall()

        conn.close()
        return [{"id": v[0], "name": v[1], "abbreviation": v[2]} for v in versions]

    def get_verses_by_version(self, version_abbr: str) -> list:
        conn = sqlite3.connect("bible.db")
        cursor = conn.cursor()

        # Get version_id
        cursor.execute("SELECT id FROM versions WHERE abbreviation = ?", (version_abbr,))
        result = cursor.fetchone()
        if not result:
            return []
        version_id = result[0]

        # Get verses and titles and also with cross references
        cursor.execute('''
            SELECT v.book, v.chapter, v.verse, v.text, t.title,
                   r.source_book, r.source_chapter, r.source_verse,
                   r.target_book, r.target_chapter, r.target_verse
            FROM verses v
            LEFT JOIN titles t ON v.version_id = t.version_id 
                AND v.book = t.book AND v.chapter = t.chapter AND v.verse = t.from_verse
            LEFT JOIN cross_references r ON v.version_id = r.version_id 
                AND v.book = r.source_book AND v.chapter = r.source_chapter AND v.verse = r.source_verse
            WHERE v.version_id = ?
            ORDER BY v.book, v.chapter, v.verse
        ''', (version_id,))
        data = cursor.fetchall()
        conn.close()

        verses = defaultdict(lambda: defaultdict(lambda: {"text": "", "type": "verse", "references": []}))
        titles = []
        for row in data:
            book, chapter, verse, text, title, source_book, source_chapter, source_verse, target_book, target_chapter, target_verse = row
            book = title_case(s=book)
            source_book = title_case(s=source_book) if source_book else None
            target_book = title_case(s=target_book) if target_book else None

            if title:
                titles.append({"book": book, "chapter": chapter, "number": verse, "text": title})
            else:
                if verse not in verses[(book, chapter)] or not verses[(book, chapter)][verse]["text"]:
                    verses[(book, chapter)][verse] = {"text": text, "type": "verse", "references": []}

            if source_book and source_chapter and source_verse and target_book and target_chapter and target_verse:
                reference = {
                    "source": f"{source_book} {source_chapter}:{source_verse}",
                    "target": f"{target_book} {target_chapter}:{target_verse}"
                }
                if verse not in verses[(book, chapter)] or not verses[(book, chapter)][verse]["text"]:
                    verses[(book, chapter)][verse] = {"text": text, "type": "verse", "references": [reference]}
                else:
                    verses[(book, chapter)][verse]["references"].append(reference)
        result = []
        for (book, chapter), verse_data in verses.items():
            for verse, data in verse_data.items():
                entry = {
                    "book": book,
                    "chapter": chapter,
                    "number": verse,
                    "text": data["text"],
                    "type": data["type"],
                    "references": data["references"]
                }
                result.append(entry)
        for title in titles:
            result.append({
                "book": title["book"],
                "chapter": title["chapter"],
                "number": title["number"],
                "text": title["text"],
                "type": "title"
            })
        return result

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
        # print(data)

        # Agrupar versículos
        verses_dict = {}
        for verse in data:
            number = verse[0]
            text = verse[1]
            reference = None
            if None not in verse[2:]:
                reference = {
                    "source": f"{title_case(s=verse[2])} {verse[3]}:{verse[4]}",
                    "target": f"{title_case(s=verse[5])} {verse[6]}:{verse[7]}"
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

def title_case(s: str) -> str:
    """Convierte una cadena a formato de título, sin tildes ni caracteres especiales."""
    # Normalizar a forma 'NFD' y eliminar los caracteres de acento (diacríticos)
    s = unicodedata.normalize('NFD', s)
    s = ''.join(c for c in s if unicodedata.category(c) != 'Mn')
    
    s = s.title().strip()
    # Remover caracteres especiales y espacios extra, permitir solo letras, números, dos puntos y espacios
    s = re.sub(r'[^a-zA-Z0-9: ]', '', s)
    return s.title()
