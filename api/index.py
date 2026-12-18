import os
from flask import Flask, request, jsonify
from services.scrappers.enduring_words import EnduringWords
from services.scrappers.bibliatodo import BibliaTodo
from resources.database import create_database
from resources.rate_limit import initialize_rate_limiter
from use_cases.bible import BibleUseCase
from flask_cors import CORS
from services.scrappers.biblegateway import BibleGateway
from api.highlights import highlights_blueprint
import unicodedata
import traceback

app = Flask(__name__)

frontend_origins = [
    origin.strip()
    for origin in os.environ.get("FRONTEND_ORIGINS", "*").split(",")
    if origin.strip()
]
CORS(app, origins=frontend_origins, allow_headers=["Content-Type", "Authorization"])
limiter = initialize_rate_limiter(app)
app.register_blueprint(highlights_blueprint)


bible_use_case = BibleUseCase()
create_database()


# handle 404 exceptions
@app.errorhandler(404)
def handle_404(e):
    return jsonify({
        "error": "Resource not found",
        "type": "NotFound",
        "status": 404
    }), 404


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
    # Normaliza y elimina tildes
    name = unicodedata.normalize('NFD', name)
    name = ''.join(char for char in name if unicodedata.category(char) != 'Mn')
    return name.upper().strip()

@app.route("/api/bible/")
@limiter.limit("5 per minute")
@limiter.limit("30 per day")
def get_bibles_verses():
    query_params: dict = request.args
    version = fix_name(name=query_params.get('version', 'RVR1960'))

    verses = bible_use_case.bible_verses(version=version)

    return jsonify(verses)

@app.route("/api/bible/versions")
def get_bible_versions():
  versions = bible_use_case.bible_versions()
  return jsonify(versions)

@app.route("/api/bible/books")
def get_bible_books():
	books = bible_use_case.bible_books()
	return jsonify(books)

@app.route("/api/bible/<book>/<int:chapter>")
@limiter.limit("8 per minute")
@limiter.limit("100 per day")
def get_bible_verses(book: str, chapter: int):
  query_params: dict = request.args
  version = fix_name(name=query_params.get('version', 'RVR1960'))
  
  return bible_use_case.bible_verses_references(book=fix_name(name=book), chapter=chapter, version=version)

@app.route("/api/comments/<book>/<int:chapter>")
@limiter.limit("3 per minute")
@limiter.limit("25 per day")
def get_bible_comments(book: str, chapter: int):
  comments = enduringword.get_comments_data(book=book, chapter=chapter)
  return comments

@app.route("/")
def hello_world():
  """Example Hello World route."""
  name = os.environ.get("NAME", "World")
  return f"Hello {name}!"

def handler(environ, start_response):
    return app(environ, start_response)
