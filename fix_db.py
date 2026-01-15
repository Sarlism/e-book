import sqlite3

# Menghubungkan ke database
conn = sqlite3.connect('akademik.db')
cursor = conn.cursor()

try:
    # Menambahkan kolom semester secara manual
    cursor.execute('ALTER TABLE mata_kuliah ADD COLUMN semester INTEGER DEFAULT 1')
    conn.commit()
    print("Berhasil menambahkan kolom semester!")
except sqlite3.OperationalError:
    print("Kolom semester mungkin sudah ada.")
finally:
    conn.close()