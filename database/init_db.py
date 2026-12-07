# database/init_db.py
import sqlite3
import os
from datetime import datetime, timedelta

DB_DIR = "database"
DB_PATH = os.path.join(DB_DIR, "kitchen_data.db")

def init_database():
    os.makedirs(DB_DIR, exist_ok=True)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("PRAGMA foreign_keys = ON;")

    # 1. Alapanyag törzsadatok
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS alapanyag_torzs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nev TEXT NOT NULL UNIQUE,
        kategoria TEXT NOT NULL,
        mertekegyseg TEXT NOT NULL,
        tartos_kamrakeslet BOOLEAN NOT NULL DEFAULT 0
    );
    """)

    # 2. Beszállítások / Sarzsok
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS alapanyag_tetelek (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        alapanyag_id INTEGER NOT NULL,
        beszallitas_datum TEXT NOT NULL,
        lejarati_datum TEXT NOT NULL,
        aktualis_mennyiseg REAL NOT NULL CHECK(aktualis_mennyiseg >= 0),
        egyseg_beszerzesiar REAL NOT NULL,
        FOREIGN KEY (alapanyag_id) REFERENCES alapanyag_torzs(id) ON DELETE CASCADE
    );
    """)

    # 3. Fogyási trendek
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS fogyasi_statisztika (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        kategoria_vagy_etel TEXT NOT NULL UNIQUE,
        heti_eladott_adag INTEGER NOT NULL CHECK(heti_eladott_adag >= 0),
        nepszerusegi_index INTEGER NOT NULL CHECK(nepszerusegi_index BETWEEN 1 AND 100),
        vendeg_preferencia TEXT NOT NULL,
        utolso_frissites TEXT NOT NULL
    );
    """)

    # 4. Mentett receptek
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS mentett_receptek (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        trend_id INTEGER,
        etel_neve TEXT NOT NULL,
        kategoria TEXT NOT NULL,
        adagok_szama INTEGER NOT NULL CHECK(adagok_szama > 0),
        elkeszitesi_ido_perc INTEGER NOT NULL,
        adagonkenti_onkoltseg REAL NOT NULL,
        javasolt_eladasi_ar REAL NOT NULL,
        cel_haszonkulcs_pct REAL NOT NULL,
        piaci_indoklas TEXT,
        letrehozva TEXT NOT NULL,
        FOREIGN KEY (trend_id) REFERENCES fogyasi_statisztika(id) ON DELETE SET NULL
    );
    """)

    # 5. Recept hozzávalók
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS recept_hozzavalok (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        recept_id INTEGER NOT NULL,
        tetel_id INTEGER NOT NULL,
        felhasznalt_menny REAL NOT NULL CHECK(felhasznalt_menny > 0),
        tetel_onkoltseg REAL NOT NULL,
        FOREIGN KEY (recept_id) REFERENCES mentett_receptek(id) ON DELETE CASCADE,
        FOREIGN KEY (tetel_id) REFERENCES alapanyag_tetelek(id) ON DELETE RESTRICT
    );
    """)

    # Tisztítás
    cursor.execute("DELETE FROM recept_hozzavalok;")
    cursor.execute("DELETE FROM mentett_receptek;")
    cursor.execute("DELETE FROM alapanyag_tetelek;")
    cursor.execute("DELETE FROM alapanyag_torzs;")
    cursor.execute("DELETE FROM fogyasi_statisztika;")

    ma = datetime.now().date()
    tegnap = ma - timedelta(days=1)
    ot_napja = ma - timedelta(days=5)
    holnap = ma + timedelta(days=1)
    ot_nap_mulva = ma + timedelta(days=5)
    egy_honap = ma + timedelta(days=30)

    # Törzsadatok
    torzs_adatok = [
        ("Lazacfilé", "Hal/Tenger gyümölcse", "g", 0),
        ("Friss habtejszín 30%", "Tejtermék", "ml", 0),
        ("Bébispenót", "Zöldség", "g", 0),
        ("Gorgonzola sajt", "Tejtermék", "g", 0),
        ("Csirkemellfilé", "Hús", "g", 0),
        ("Tagliatelle tészta", "Szárazáru", "g", 1),
        ("Jázmin rizs", "Szárazáru", "g", 1),
        ("Olívaolaj", "Szárazáru", "ml", 1),
        ("Fokhagyma", "Zöldség", "g", 1),
        ("Vaj", "Tejtermék", "g", 1),
        ("Fehérbor (főzéshez)", "Szárazáru", "ml", 1)
    ]
    cursor.executemany("INSERT INTO alapanyag_torzs (nev, kategoria, mertekegyseg, tartos_kamrakeslet) VALUES (?, ?, ?, ?);", torzs_adatok)

    alapanyag_idk = {
        nev: azonosito
        for azonosito, nev in cursor.execute("SELECT id, nev FROM alapanyag_torzs")
    }

    # Sarzsok
    tetelek_adatok = [
        (alapanyag_idk["Lazacfilé"], str(tegnap), str(holnap), 1500, 7.8),
        (alapanyag_idk["Friss habtejszín 30%"], str(tegnap), str(holnap), 1200, 2.4),
        (alapanyag_idk["Bébispenót"], str(tegnap), str(ma), 500, 4.2),
        (alapanyag_idk["Gorgonzola sajt"], str(tegnap), str(holnap), 450, 6.5),
        (alapanyag_idk["Csirkemellfilé"], str(ot_napja), str(holnap), 1200, 2.4),
        (alapanyag_idk["Csirkemellfilé"], str(tegnap), str(ot_nap_mulva), 2500, 2.5),
        (alapanyag_idk["Tagliatelle tészta"], str(ot_napja), str(egy_honap), 5000, 1.3),
        (alapanyag_idk["Jázmin rizs"], str(ot_napja), str(egy_honap), 8000, 0.95),
        (alapanyag_idk["Olívaolaj"], str(ot_napja), str(egy_honap), 2500, 4.8),
        (alapanyag_idk["Fokhagyma"], str(ot_napja), str(egy_honap), 1000, 1.6),
        (alapanyag_idk["Vaj"], str(ot_napja), str(egy_honap), 1500, 3.9),
        (alapanyag_idk["Fehérbor (főzéshez)"], str(ot_napja), str(egy_honap), 3000, 1.9)
    ]
    cursor.executemany("""
    INSERT INTO alapanyag_tetelek (alapanyag_id, beszallitas_datum, lejarati_datum, aktualis_mennyiseg, egyseg_beszerzesiar)
    VALUES (?, ?, ?, ?, ?);
    """, tetelek_adatok)

    # Trendek
    trend_lista = [
        ("Olasz tésztakülönlegességek", 165, 96, "Legnépszerűbb ebédidőben, gyorsan készíthető", str(ma)),
        ("Prémium grill- és halételek", 90, 89, "Vacsora favorit, magas fizetési hajlandóság", str(ma)),
        ("Egészségtudatos saláták és tálak", 65, 74, "Könnyű opció, növekvő népszerűség", str(ma)),
        ("Hagyományos zsírosabb sültek", 22, 38, "Alacsony rendelési arány hétköznap", str(ma))
    ]
    cursor.executemany("""
    INSERT INTO fogyasi_statisztika (kategoria_vagy_etel, heti_eladott_adag, nepszerusegi_index, vendeg_preferencia, utolso_frissites)
    VALUES (?, ?, ?, ?, ?);
    """, trend_lista)

    conn.commit()
    conn.close()
    print("✅ Sarzs- és beszállítás-kezelő MarginChef adatbázis sikeresen létrehozva!")

if __name__ == "__main__":
    init_database()
