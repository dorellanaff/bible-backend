from services.scrappers.enduring_words import EnduringWords
from services.scrappers.bibliatodo import BibliaTodo
from repository.bible import BibleRepository
from resources.exceptions.custom_exception import NoVerse
from services.scrappers.biblegateway import BibleGateway
from repository.bible import title_case


class BibleUseCase:

    def __init__(self):
        self.biblegateway = BibleGateway()
        self.enduringword = EnduringWords()
        self.bibliatodo = BibliaTodo()
        self.bible_repository = BibleRepository()

    def bible_books(self):
        return self.bible_repository.get_bible_books()

    def bible_versions(self):
        return self.bible_repository.get_bible_versions()
    
    def bible_verses(self, version: str):
        return self.bible_repository.get_verses_by_version(version_abbr=version)

    def bible_verses_references(self, book: str, chapter: int, version: str):
        data: list = []
        book = title_case(s=book)
        chapter_data = self.bible_repository.get_chapter(version_abbr=version, book=book, chapter=chapter)

        if len(chapter_data) == 0:
            # print('Guardando versiculo', book, chapter, version)

            verses, references = self.biblegateway.get_data(book=book, chapter=chapter, version=version)

            version_id = self.bible_repository.insert_version(
                name=version, abbreviation=version)

            if len(references) > 0:
                self.bible_repository.insert_cross_references(book=book, references=references, version=version)

            if len(verses) == 0:
                raise NoVerse('No existe el versiculo solicitado')
            
            for verse in verses:
                if verse.get('type', '') == 'title':
                    self.bible_repository.insert_title(
                        version_id, book, chapter, verse.get('number'), verse.get('text'))
                else:
                    self.bible_repository.insert_verse(
                        version_id, book, chapter, verse.get('number'), verse.get('text'))

            chapter_data = self.bible_repository.get_chapter(version_abbr=version, book=book, chapter=chapter)

        return {
            "book": book,
            "version": version,
            "abreviacion": book[:3],
            "chapter": [
                {
                    "number": chapter,
                    "data": chapter_data
                }
            ]
        }

    def bible_references(self, book: str, chapter: int, version: str):
        data: list = []
        book = title_case(s=book)

        references = self.bibliatodo.get_data(book=book, chapter=chapter, version=version)
        
        return references
