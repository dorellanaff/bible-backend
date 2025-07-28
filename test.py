import sqlite3

conn = sqlite3.connect("bible.db")
cursor = conn.cursor()

# Get titles for that chapter
cursor.execute('''
    SELECT * FROM verses
    where version_id = 2
    -- WHERE version_id = ? AND book = ? AND chapter = ?
''')
titles = cursor.fetchall()
print(titles)