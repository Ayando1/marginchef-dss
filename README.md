# MarginChef

### Keresletvezérelt és sarzsoptimalizált konyhai döntéstámogató rendszer

A MarginChef egy egyetemi TDK-projekt keretében fejlesztett alkalmazás, amely összekapcsolja az éttermi készletnyilvántartást, az AI-alapú ételjavaslatokat és a gazdasági kalkulációkat.

A cél a rendelkezésre álló alapanyagokra épülő menütervezés és a tudatosabb készletfelhasználás támogatása. A rendszer javaslatot készít, amelynek elfogadásáról a felhasználó dönt.

## Főbb funkciók

- **Készletdashboard:** a készletérték, mennyiségek és lejárati állapotok áttekintése.
- **Sarzsszintű nyilvántartás:** az egyes beszállítások külön kezelése, saját lejárattal és beszerzési árral.
- **Készletkezelés:** új alapanyag és beszállítás rögzítése, mennyiségjavítás és tétel eltávolítása.
- **AI-ételjavaslat:** napi recept készítése a készlet és a rögzített vendégpreferenciák alapján.
- **Gazdasági kalkuláció:** alapanyagköltség, cél food cost alapján javasolt ár és tervezett fedezet számítása.
- **Jóváhagyás és mentés:** receptmentés és lejárat szerinti készletlevonás közös adatbázis-tranzakcióban.
- **Menüelőzmények:** a jóváhagyott receptek és tervezett pénzügyi adatok visszakeresése.

## Működési folyamat

1. A felhasználó rögzíti és aktualizálja a készletet.
2. A rendszer átadja a készletadatokat és a rögzített preferenciákat a Gemini szolgáltatásnak.
3. Elkészül az ételjavaslat, majd külön programkód számítja a pénzügyi mutatókat.
4. A felhasználó ellenőrzi és jóváhagyja a javaslatot.
5. A program elmenti a receptet és levonja a kapcsolódó készletet.

A készletlevonás lejárati sorrendet követ, vagyis **FEFO** szerint működik. Egyes kódbeli és felületi elnevezésekben még FIFO szerepel.

## Technológiák

- Python
- Streamlit
- SQLite
- Google Gemini API
- Pydantic
- pandas

## Projektstruktúra

```text
app/          Streamlit-felület és készletdashboard
database/     Adatbázis létrehozása és bemutatóadatok
models/       A strukturált AI-válasz adatmodelljei
services/     Készletkezelés, AI-hívások és pénzügyi számítások
simulation/   Gazdasági szimuláció és ábrák
tests/        Automatizált készletkezelési tesztek
```

## Telepítés és indítás Windows alatt

Előfeltétel a telepített Git és Python 3.11 vagy újabb verzió, valamint az AI-funkciókhoz saját Gemini API-kulcs és internetkapcsolat. A parancsokat PowerShell-terminálban futtasd.

### 1. A projekt letöltése

```powershell
git clone https://github.com/Ayando1/marginchef-dss.git
cd marginchef-dss
```

Ha a projekt már a gépeden van, a meglévő gyökérmappájában folytasd.

### 2. Elkülönített Python-környezet és csomagok

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

A további parancsok közvetlenül ennek a környezetnek a Pythonját használják, ezért külön aktiválásra nincs szükség.

### 3. A Gemini beállítása

Másold a `.env.example` fájlt `.env` néven a projekt gyökérmappájába. Ha már van saját `.env` fájlod, tartsd meg a meglévőt.

A `.env` fájlban cseréld a helykitöltőt a saját API-kulcsodra:

```dotenv
GEMINI_API_KEY=ide_ird_a_sajat_api_kulcsodat
```

API-kulcsot a [Google AI Studio](https://aistudio.google.com/apikey) felületén kezelhetsz. A részleteket a [Gemini API dokumentációja](https://ai.google.dev/gemini-api/docs/api-key) ismerteti.

A `GEMINI_MODEL_NAME` változóval felülírhatod a kódbeli modellnevet. A saját hozzáféréseddel elérhető, szöveges és JSON-válaszokat támogató modellt válassz a [Gemini modellleírásai](https://ai.google.dev/gemini-api/docs/models) alapján. A kód alapértelmezése `gemini-1.5-flash`; ennek elérhetőségét a projekt nem garantálja. A kiválasztott modellt a jelenlegi integrációval külön is ki kell próbálni.

A valódi `.env` fájlt ne töltsd fel: a repositoryban csak a kulcs nélküli `.env.example` minta szerepel.

### 4. Bemutatóadatbázis létrehozása

Új telepítésnél, a projekt gyökérmappájából:

```powershell
.\.venv\Scripts\python.exe -m database.init_db
```

**Ez a parancs a meglévő helyi adatbázis tábláinak tartalmát is törli, majd bemutatóadatokat tölt be.** Meglévő készlet és mentett receptek esetén ne futtasd újra biztonsági másolat nélkül. A szokásos indításhoz nincs rá szükség.

### 5. Az alkalmazás indítása

```powershell
.\.venv\Scripts\python.exe -m streamlit run app/main.py
```

A terminál megjeleníti az alkalmazás helyi webcímét. A futtatást a terminálban a `Ctrl+C` billentyűkkel állíthatod le.

## Tesztek futtatása

A projekt gyökérmappájából:

```bash
python -m unittest discover -s tests -v
```

A tesztek külön ideiglenes adatbázist használnak.

## Jelenlegi állapot és korlátok

A MarginChef működő kutatási prototípus. A bemutatókészlet és a fogyási preferenciák tesztadatokat tartalmaznak. Jelenleg nincs közvetlen POS-kapcsolat vagy önálló kereslet-előrejelző modell.

A kijelzett árbevétel és fedezet tervezett érték, nem igazolt értékesítési eredmény. A szimulációs ábrák feltételezéseken alapuló forgatókönyveket szemléltetnek, nem valós éttermi méréseket.

A generált receptek szakmai ellenőrzést igényelnek. A rendszer tényleges gazdasági és környezeti hatásainak értékeléséhez további éttermi vizsgálatok szükségesek.

## Tervezett továbbfejlesztések

- Felhasználói igényfelmérés séfek és étteremvezetők bevonásával.
- Valós éttermi kipróbálás és használhatósági értékelés.
- Az adatellenőrzés és a lejáratkezelés további fejlesztése.
- Gazdasági és környezeti hatások mérése.

## Készítők

**Tóth Dániel Armand és Biró Zsófia**

Óbudai Egyetem – gazdaságinformatikus alapszak  
TDK-projekt, 2026
