import sqlite3
import psycopg2
import os

db_name = 'baza_lotow.db'
pelna_sciezka = os.path.abspath(db_name)
print(f"Docelowy plik SQLite: {pelna_sciezka}")

s_con = sqlite3.connect(db_name)
s_cur = s_con.cursor()

przed = s_cur.execute("SELECT COUNT(*) FROM loty").fetchone()[0]
print(f"Wierszy w SQLite PRZED migracją: {przed}")

db_url = os.environ.get("DATABASE_URL")
p_con = psycopg2.connect(db_url)
p_cur = p_con.cursor()

print("Pobieranie danych z Supabase...")
p_cur.execute('SELECT kierunek, data_lotu, cena, waluta, data_sprawdzenia FROM loty')

count = 0
batch_size = 10000
blad_wystapil = False

while True:
    wyniki = p_cur.fetchmany(batch_size)
    if not wyniki:
        break

    paczka_do_zapisu = []
    for lot in wyniki:
        kierunek, data_lotu, cena, waluta, data_sprawdzenia = lot

        data_lotu = str(data_lotu) if data_lotu is not None else None
        data_sprawdzenia = str(data_sprawdzenia) if data_sprawdzenia is not None else None
        if isinstance(cena, str):
            cena = cena.replace(",", ".").replace(" ", "").replace("\xa0", "")
        if cena is not None:
            try:
                cena = float(cena)
            except (ValueError, TypeError):
                pass

        paczka_do_zapisu.append((kierunek, data_lotu, cena, waluta, data_sprawdzenia))

    try:
        s_cur.executemany("""
            INSERT INTO loty (kierunek, data_lotu, cena, waluta, data_sprawdzenia)
            VALUES (?, ?, ?, ?, ?)
        """, paczka_do_zapisu)

        s_con.commit()
        count += len(paczka_do_zapisu)
        print(f"Zapisano już {count} lotów...")

    except sqlite3.Error as e:
        print(f"BŁĄD SQLite (przerwano transfer): {e}")
        s_con.rollback()
        blad_wystapil = True
        break

po = s_cur.execute("SELECT COUNT(*) FROM loty").fetchone()[0]
print(f"Wierszy w SQLite PO migracji: {po} (przybyło: {po - przed})")

if not blad_wystapil and (po - przed) > 0:
    print("Zakończono transfer pomyślnie!")
elif not blad_wystapil and count == 0:
    print("Uwaga: Tabela w Supabase była pusta (pobrano 0 wierszy).")

p_cur.close()
p_con.close()
s_cur.close()
s_con.close()