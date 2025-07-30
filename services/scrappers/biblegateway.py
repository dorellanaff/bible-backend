import requests
from bs4 import BeautifulSoup
from bs4.element import Tag
from urllib.parse import quote
from collections import defaultdict
import re
from repository.bible import title_case


def expand_bibleref_range(ref_range: str) -> list[str]:
    ref_range = ref_range.strip()

    # Caso 1: "Levítico 17:10-Levítico 17:14"
    match = re.match(r"(.+?) (\d+):(\d+)-\1 (\d+):(\d+)", ref_range)
    if match:
        book = match.group(1)
        chap_start, verse_start = int(match.group(2)), int(match.group(3))
        chap_end, verse_end = int(match.group(4)), int(match.group(5))

        references = []
        for chapter in range(chap_start, chap_end + 1):
            start_verse = verse_start if chapter == chap_start else 1
            end_verse = verse_end if chapter == chap_end else 150  # Reemplaza con número real de versículos si lo tienes

            for verse in range(start_verse, end_verse + 1):
                references.append(f"{book} {chapter}:{verse}")
        return references

    # Caso 2: "Levítico 17:10-17:14" (libro una vez, cambia capítulo)
    match = re.match(r"(.+?) (\d+):(\d+)-(\d+):(\d+)", ref_range)
    if match:
        book = match.group(1)
        chap_start, verse_start = int(match.group(2)), int(match.group(3))
        chap_end, verse_end = int(match.group(4)), int(match.group(5))

        references = []
        for chapter in range(chap_start, chap_end + 1):
            start_verse = verse_start if chapter == chap_start else 1
            end_verse = verse_end if chapter == chap_end else 150

            for verse in range(start_verse, end_verse + 1):
                references.append(f"{book} {chapter}:{verse}")
        return references

    # Caso 3: "Levítico 17:10-14" (mismo capítulo)
    match = re.match(r"(.+?) (\d+):(\d+)-(\d+)", ref_range)
    if match:
        book = match.group(1)
        chapter = int(match.group(2))
        verse_start = int(match.group(3))
        verse_end = int(match.group(4))

        return [f"{book} {chapter}:{v}" for v in range(verse_start, verse_end + 1)]

    # Caso 4: Referencia única
    return [ref_range.strip()]


def get_cross_references(soup: BeautifulSoup) -> list[dict]:
    crossrefs_div = soup.find("div", class_="crossrefs")
    references = []

    if not crossrefs_div:
        return references

    for li in crossrefs_div.find_all("li"):
        anchors = li.find_all("a")
        if not anchors or len(anchors) < 2:
            continue

        source = anchors[0].get_text(strip=True)
        source = title_case(s=source)

        targets = []
        for a in anchors[1:]:
            if "crossref-link" in a.get("class", []):
                ref = a.get("data-bibleref")
                if ref:
                    refs = [r for r in ref.split(",")]
                    for r in refs:
                        targets.extend(expand_bibleref_range(r))
        
        references.append({
            "source": source,
            "targets": targets
        })

    return references


def merge_same_number_and_type(data):
    merged = defaultdict(lambda: {"text": "", "number": None, "type": ""})

    for item in data:
        key = (item["number"], item["type"])
        if merged[key]["text"]:
            merged[key]["text"] += " " + item["text"]
        else:
            merged[key]["text"] = item["text"]
            merged[key]["number"] = item["number"]
            merged[key]["type"] = item["type"]

    return list(merged.values())



def detect_title_verses(child: Tag, title_number: int, verse_number: int, chapter: int) -> tuple[list[dict], int, int]:
    results = []
    if child.name == 'h3':
        for sup in child.find_all('sup'):
            sup.decompose()

        for span in child.find_all('span', class_=re.compile(rf'-{chapter}-\d+')):
            if span.find_parent("h3"):
                match = re.search(rf'-{chapter}-(\d+)', ' '.join(span.get('class', [])))
                if match:
                    text = child.get_text(strip=True)
                    if text.startswith(f'{chapter}'):
                        text = text[len(f'{chapter}'):].strip()
                    results.append({
                        "type": "title",
                        "number": int(match.group(1)),
                        "text": text
                    })
                    title_number += 1
                    return results, title_number, verse_number

        text = child.get_text(strip=True)
        if text.startswith(f'{chapter}'):
            text = text[len(f'{chapter}'):].strip()
        results.append({
            "type": "title",
            "number": title_number,
            "text": text
        })
        title_number += 1
        return results, title_number, verse_number

    elif child.name in ['p', 'div']:
        for sup in child.find_all('sup'):
            sup.decompose()

        for span in child.find_all('span', class_=re.compile(rf'-{chapter}-\d+')):
            if span.find_parent("h3"):
                continue

            match = re.search(rf'-{chapter}-(\d+)', ' '.join(span.get('class', [])))
            if match:
                text = span.get_text().strip()

                if text.startswith(f'{chapter}'):
                    text = text[len(f'{chapter}'):].strip()
                results.append({
                    "type": "verse",
                    "number": int(match.group(1)),
                    "text": text
                })
                verse_number = int(match.group(1)) + 1

        return results, title_number, verse_number

    return [], title_number, verse_number


def get_title_verse(soup: BeautifulSoup, chapter: int, version: str):
    all_results = []
    all_references = []

    try:
        title_number = 1
        verse_number = 1

        if version in ['RVR1960']:  # 'NTV', 'NVI', 
            all_references = get_cross_references(soup=soup)
        div_data = soup.find_all("div", class_="text-html")

        for div in div_data:
            for child in div.children:
                if isinstance(child, str):
                    continue

                results, title_number, verse_number = detect_title_verses(
                    child=child,
                    title_number=title_number,
                    verse_number=verse_number,
                    chapter=chapter
                )

                all_results.extend(results)

    except Exception as e:
        print("Error:", e)

    all_results = merge_same_number_and_type(data=all_results)

    return all_results, all_references, div_data


class BibleGateway:

    def __init__(self):
        self.base_url: str = 'https://www.biblegateway.com/passage/?search={book} {chapter}&version={version}'
        self.headers = {'User-Agent': 'Mozilla/5.0'}

    def get_data(self, chapter: str, book: str, version: str) -> dict:
        data, references = [], []

        title: str = ''
        comments: str = ''
        summary: str = ''

        url = self.base_url.format(chapter=chapter, book=book, version=version)
        url = quote(url, safe=":/?=&")
        response = requests.get(url=url, headers=self.headers)
        
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')
            data, references, element = get_title_verse(soup=soup, chapter=chapter, version=version)
            
        else:
            print(f"Error al acceder a la página: {response.status_code}")
        
        return data, references

