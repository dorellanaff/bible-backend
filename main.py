import os
from flask import Flask, request, jsonify
from services.scrappers.enduring_words import EnduringWords
from services.scrappers.bibliatodo import BibliaTodo
from resources.database import create_database
from use_cases.bible import BibleUseCase


app = Flask(__name__)

enduringword = EnduringWords()
bibliatodo = BibliaTodo()
bible_use_case = BibleUseCase()

create_database()
import traceback

@app.errorhandler(Exception)
def handle_exception(e):
    traceback.print_exc()  # Solo para debug en consola

    # Verifica si la excepción tiene atributos personalizados
    message = getattr(e, "message", None)
    status_code = getattr(e, "status_code", None)

    if message is not None and status_code is not None:
        return jsonify({
            "error": message,
            "type": e.__class__.__name__,
            "status": status_code
        }), status_code

    # Si no tiene esos atributos, responde genéricamente
    return jsonify({
        "error": "An unexpected error occurred. Please try again later.",
        "type": e.__class__.__name__,
        "status": 500
    }), 500
  

def fix_name(name: str) -> str:
  return name.upper().strip()


@app.route("/api/bible/<book>/<int:chapter>")
def get_bible_versicles(book: str, chapter: int):
  query_params: dict = request.args
  version = fix_name(name=query_params.get('version', 'RV1960'))
  
  return bible_use_case.bible_versicles(book=fix_name(name=book), chapter=chapter, version=version)

@app.route("/api/comments/<book>/<int:chapter>")
def get_bible_comments(book: str, chapter: int):
  comments = enduringword.get_comments_data(book=book, chapter=chapter)
  return comments

@app.route("/")
def hello_world():
  """Example Hello World route."""
  name = os.environ.get("NAME", "World")
  return f"Hello {name}!"

if __name__ == "__main__":
  app.run(debug=True, host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))