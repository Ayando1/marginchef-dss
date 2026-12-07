# services/ai_generator.py
import os
import json
import sqlite3
from dotenv import load_dotenv
import google.generativeai as genai
from models.schemas import MarginChefReceptJavaslat

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise ValueError("A GEMINI_API_KEY hiányzik a .env fájlból! Ellenőrizd a .env tartalmát.")

genai.configure(api_key=api_key)

DB_PATH = os.path.join("database", "kitchen_data.db")

def get_real_unit_map():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT nev, mertekegyseg FROM alapanyag_torzs")
    rows = cur.fetchall()
    conn.close()
    return {row[0].strip().lower(): (row[0].strip(), row[1].strip()) for row in rows}

def generate_market_driven_recipe(expiring_batches: list, staples: list, trends: list) -> MarginChefReceptJavaslat:
    unit_map = get_real_unit_map()

    exp_text = "\n".join([f"- {b[1]}: {b[3]} {b[4]} (Lejárat: {b[7]})" for b in expiring_batches])
    staple_text = "\n".join([f"- {s[1]}: {s[3]} {s[4]} raktáron" for s in staples])
    trend_text = "\n".join([f"- {t[1]} (Népszerűség: {t[3]}/100, Fogyási trend: {t[4]})" for t in trends])

    model_name = os.getenv("GEMINI_MODEL_NAME", "gemini-1.5-flash")

    model = genai.GenerativeModel(
        model_name=model_name,
        generation_config={
            "response_mime_type": "application/json",
            "temperature": 0.2
        },
        system_instruction=(
            "Te vagy a 'MarginChef' éttermi gazdasági döntéstámogató és konyhatechnológiai AI motorja. "
            "A célod, hogy a raktárban fellelhető lejáró alapanyagokból és a tartós kamrakészletből "
            "egy éttermi színvonalú, 4 adagos napi menüajánlatot tervezz, amely szervesen illeszkedik "
            "a legnépszerűbb vendégtrendekhez.\n\n"
            "SZABÁLYOK:\n"
            "1. Mértékegység ('mertekegyseg'): Szigorúan CSAK 'g', 'ml' vagy 'db' lehet. Tilos kategórianeveket írni ide!\n"
            "2. Reális arányok: 4 adagra tervezz (pl. fokhagyma max 20g, tészta 350-450g, hús/hal 500-700g).\n"
            "3. Indoklás: Adj részletes, meggyőző gazdasági és piaci indoklást a döntéshez magyar nyelven."
        )
    )

    prompt = f"""
    KRITIKUS, LEJÁRÓ KÉSZLET:
    {exp_text}

    ELÉRHETŐ TARTÓS KAMRAKÉSZLET:
    {staple_text}

    ÉTTERMI FOGYÁSI TRENDEK:
    {trend_text}

    A válaszod kötelezően kövesse ezt a JSON formátumot:
    {{
        "etel_neve": "Étel pontos neve",
        "kategoria": "Illeszkedő kategória",
        "leiras": "Étvágygerjesztő éttermi leírás",
        "adagok_szama": 4,
        "elkeszitesi_ido_perc": 25,
        "felhasznalt_alapanyagok": [
            {{"alapanyag_neve": "Példa Alapanyag", "felhasznalt_mennyiseg": 500.0, "mertekegyseg": "g"}}
        ],
        "konyhai_lepesek": ["1. lépés...", "2. lépés..."],
        "fogyasi_trend_illeszkedes": "Részletes piaci illeszkedési magyarázat...",
        "gazdasagi_indoklas": "Részletes pénzügyi és hulladékcsökkentési indoklás..."
    }}
    """

    response = model.generate_content(prompt)
    data = json.loads(response.text)

    # Biztonsági mértékegység-korrekció
    for h in data.get("felhasznalt_alapanyagok", []):
        raw_nev = h.get("alapanyag_neve", "").strip().lower()
        for kulcs, (db_nev, db_egyseg) in unit_map.items():
            if kulcs in raw_nev or raw_nev in kulcs:
                h["alapanyag_neve"] = db_nev
                h["mertekegyseg"] = db_egyseg
                break

    return MarginChefReceptJavaslat.model_validate(data)