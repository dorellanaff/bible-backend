from resources.db_connection import get_connection

conn = get_connection()
cursor = conn.cursor()

# Get titles for that chapter
cursor.execute('''
    SELECT * FROM verses
    where version_id = 2
    -- WHERE version_id = ? AND book = ? AND chapter = ?
''')
titles = cursor.fetchall()
print(titles)