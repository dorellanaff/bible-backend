import requests
from bs4 import BeautifulSoup
from bs4.element import Tag
import re
from urllib.parse import quote
from collections import defaultdict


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
    print(child.name, ' - ', child)
    if child.name == 'h3':
        print(child)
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
                text = span.get_text(strip=True)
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


def get_title_verse(soup: BeautifulSoup, chapter: int):
    all_results = []

    try:
        title_number = 1
        verse_number = 1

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

    return all_results, div_data


class BibleGateway:

    def __init__(self):
        self.base_url: str = 'https://www.biblegateway.com/passage/?search={book} {chapter}&version={version}'
        self.headers = {'User-Agent': 'Mozilla/5.0'}

    def get_data(self, chapter: str, book: str, version: str) -> dict:
        version = 'RVR1960' if version == 'RV1960' else version

        title: str = ''
        comments: str = ''
        summary: str = ''

        url = self.base_url.format(chapter=chapter, book=book, version=version)
        url = quote(url, safe=":/?=&")
        response = requests.get(url=url, headers=self.headers)
        
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')
            data, element = get_title_verse(soup=soup, chapter=chapter)
            
        else:
            print(f"Error al acceder a la página: {response.status_code}")
        
        return data

