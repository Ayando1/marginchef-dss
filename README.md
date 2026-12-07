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
