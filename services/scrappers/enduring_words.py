import requests
from bs4 import BeautifulSoup


def get_title(soup: BeautifulSoup) -> str:
    # Obtener el primer div con esa clase
    div_title = soup.find("div", class_="avia_textblock")
    h1 = div_title.find("h1")
    title = h1.text.strip()
    element = div_title
    return title if title is not None else '', element

def get_summary(soup: BeautifulSoup) -> str:
    # Obtener el primer div con esa clase
    summary: str = ''
    """
    p_summary = soup.find_all("p")
    for p in p_summary:
        summary = f'{summary} {p.text.strip()}'
    element = p_summary
    """

    bloque = soup.find("div", class_="avia_textblock")
    print(bloque.name)

    for x, child in enumerate(bloque.children):
        print(child.name, x)
        if child.name == 'p':
            summary = f'{summary} {child.get_text(strip=True)}'
        
        elif x == 0:
            pass

        elif child.name:
            break
    
    element = soup

    return summary.strip() if summary is not None else '', element


class EnduringWords:

    def __init__(self):
        self.base_url: str = 'https://es.enduringword.com/comentario-biblico/{book}-{chapter}/'
        self.headers = {'User-Agent': 'Mozilla/5.0'}

    def get_comments_data(self, chapter: str, book: str) -> dict:
        title: str = ''
        comments: str = ''
        summary: str = ''

        url = self.base_url.format(chapter=chapter, book=book)
        response = requests.get(url=url, headers=self.headers)
        
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')
            title, element = get_title(soup=soup)
            summary, element = get_summary(soup=soup)
                        
        else:
            print(f"Error al acceder a la página: {response.status_code}")
            
        return {
            'title': title,
            'summary': summary
        }
