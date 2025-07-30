import requests
import time

url = "http://localhost:5000/api/bible/{book}/{chapter}?version={version}"

books = ['Génesis','Éxodo','Levítico','Números','Deuteronomio','Josué','Jueces','Rut','1 Samuel','2 Samuel','1 Reyes','2 Reyes','1 Crónicas','2 Crónicas','Esdras','Nehemías','Ester','Job','Salmos','Proverbios','Eclesiastés','Cantares','Isaías','Jeremías','Lamentaciones','Ezequiel','Daniel','Oseas','Joel','Amós','Abdías','Jonás','Miqueas','Nahúm','Habacuc','Sofonías','Hageo','Zacarías','Malaquías','Mateo','Marcos','Lucas','Juan','Hechos','Romanos','1 Corintios','2 Corintios','Gálatas','Efesios','Filipenses','Colosenses','1 Tesalonicenses','2 Tesalonicenses','1 Timoteo','2 Timoteo','Tito','Filemón','Hebreos','Santiago','1 Pedro','2 Pedro','1 Juan','2 Juan','3 Juan','Judas','Apocalipsis']
# versions = ['NTV','NVI','RVR1960','NBLA','LBLA','DHH','PDT']
versions = ['RVR1960']

def fetch_bible_text(book, chapter, version):
    formatted_url = url.format(book=book, chapter=chapter, version=version)
    response = requests.get(formatted_url)
    
    if response.status_code == 200:
        return 200  # response.json()
    else:
        print(f"Error fetching data for {book} {chapter}: {response.status_code}")
        return response.status_code


def main():
    for version in versions:
        for book in books:
            for chapter in range(1, 151):  # Assuming chapters go from 1 to 150
                result = fetch_bible_text(book, chapter, version)
                if result == 200:
                    print(f"Fetched {book} {chapter} in {version}: {result}")
                    time.sleep(0.5)  # To avoid overwhelming the server
                if result == 404:
                    break
                if result == 500:
                    time.sleep(4)

if __name__ == "__main__":
    main()
