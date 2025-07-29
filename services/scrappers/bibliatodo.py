import requests
from bs4 import BeautifulSoup


def get_title_verse(soup: BeautifulSoup) -> str:
    # Obtener 
    re: list = []
    div_data = soup.find("div", id="info_capitulo0")
    element = div_data
    number: int = 1
    
    print(div_data)
    try:
        for x, child in enumerate(div_data.children):
            if child.name == 'p':
                # Eliminar el <sup> si existe
                if child.sup:
                    child.sup.decompose()
                data = { "type": "versicule", "number": number, "text": child.get_text(strip=True) }
                re.append(data)
                number += 1
            
            elif child.name == 'span':
                # get class
                print(child)
                class_ = child.get('class')
                if class_ and 'refx_tituloSupCap' in class_:
                    continue
                data = { "type": "title", "number": number, "text": child.get_text(strip=True) }
                re.append(data)

            elif child.name:
                continue
    
    except Exception as e:
        print(e)

    return re, element


class BibliaTodo:

    def __init__(self):
        self.base_concordancia_url: str = 'https://www.bibliatodo.com/concordancia-biblica?s={book}+{chapter}&version=RV1960&ant=tb'
        self.base_url: str = 'https://www.bibliatodo.com/concordancia-biblica?s={book}+{chapter}&version={version}'
        self.headers = {'User-Agent': 'Mozilla/5.0'}

    def get_data(self, chapter: str, book: str, version: str) -> dict:
        version = version if version != 'NVI' else 'NVI2022'

        title: str = ''
        comments: str = ''
        summary: str = ''

        url = self.base_url.format(chapter=chapter, book=book, version=version)
        response = requests.get(url=url, headers=self.headers)
        
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')
            data, element = get_title_verse(soup=soup)
            
        else:
            print(f"Error al acceder a la página: {response.status_code}")
        
        return data

