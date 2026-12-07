# models/schemas.py
from pydantic import BaseModel, Field
from typing import List

class HozzavaloElem(BaseModel):
    alapanyag_neve: str = Field(description="Az alapanyag törzsneve pontosan a készletből (pl. 'Csirkemellfilé')")
    felhasznalt_mennyiseg: float = Field(description="Felhasznált összes mennyiség grammban, ml-ben vagy db-ban")
    mertekegyseg: str = Field(description="Szigorúan 'g', 'ml' vagy 'db'")

class MarginChefReceptJavaslat(BaseModel):
    etel_neve: str = Field(description="Kreatív, figyelemfelkeltő név az étlapra")
    kategoria: str = Field(description="Pl. Olasz tésztakülönlegesség, Prémium halétel")
    leiras: str = Field(description="1-2 mondatos étvágygerjesztő leírás")
    adagok_szama: int = Field(description="Hány adag készíthető a lejáró mennyiségből", default=4)
    elkeszitesi_ido_perc: int = Field(description="Elkészítési idő percben")
    
    felhasznalt_alapanyagok: List[HozzavaloElem] = Field(description="A felhasznált alapanyagok és pontos mennyiségeik")
    konyhai_lepesek: List[str] = Field(description="Pontokba szedett konyhatechnológiai lépések")
    
    fogyasi_trend_illeszkedes: str = Field(description="Miért népszerű ez a fogás a vendégstatisztikák alapján?")
    gazdasagi_indoklas: str = Field(description="Mely lejáró sarzsokat ment meg és hogyan javítja az árrést?")