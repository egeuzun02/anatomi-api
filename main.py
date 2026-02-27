from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import json
import random
import sqlite3

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

with open("anatomi_veri_seti.json", "r", encoding="utf-8") as file:
    anatomi_verisi = json.load(file)

def init_db():
    conn = sqlite3.connect("skor.db")
    cursor = conn.cursor()
    # YENİ: Tabloya "toplam_xp" sütununu da ekledik
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS kullanici_istatistikleri (
            id INTEGER PRIMARY KEY,
            en_yuksek_skor INTEGER,
            toplam_xp INTEGER
        )
    ''')
    cursor.execute('SELECT COUNT(*) FROM kullanici_istatistikleri')
    if cursor.fetchone()[0] == 0:
        cursor.execute('INSERT INTO kullanici_istatistikleri (en_yuksek_skor, toplam_xp) VALUES (0, 0)')
    conn.commit()
    conn.close()

init_db()

class SkorVerisi(BaseModel):
    yeni_skor: int

@app.get("/")
def read_root():
    return {"mesaj": "Anatomi Backend'i Başarıyla Çalışıyor! 🧠"}

@app.get("/api/kartlar")
def kartlari_getir(kategori: str = "Tümü"):
    karisik_kartlar = anatomi_verisi.copy()
    if kategori == "Kemikler":
        karisik_kartlar = [kart for kart in karisik_kartlar if kart["sistem"] == "İskelet Sistemi"]
    elif kategori == "Kaslar":
        karisik_kartlar = [kart for kart in karisik_kartlar if kart["sistem"] == "Kas Sistemi"]
        
    random.shuffle(karisik_kartlar)
    return karisik_kartlar

@app.get("/api/skor")
def skoru_getir():
    conn = sqlite3.connect("skor.db")
    cursor = conn.cursor()
    cursor.execute('SELECT en_yuksek_skor, toplam_xp FROM kullanici_istatistikleri WHERE id = 1')
    row = cursor.fetchone()
    conn.close()
    return {"en_yuksek_skor": row[0], "toplam_xp": row[1]}

@app.post("/api/skor")
def skoru_kaydet(veri: SkorVerisi):
    conn = sqlite3.connect("skor.db")
    cursor = conn.cursor()
    
    cursor.execute('SELECT en_yuksek_skor, toplam_xp FROM kullanici_istatistikleri WHERE id = 1')
    row = cursor.fetchone()
    mevcut_skor = row[0]
    mevcut_toplam_xp = row[1]
    
    # YENİ: Kazanılan XP'yi toplam XP havuzuna ekle
    yeni_toplam_xp = mevcut_toplam_xp + veri.yeni_skor
    
    # Yeni rekor kırıldıysa onu da güncelle
    yeni_rekor = veri.yeni_skor if veri.yeni_skor > mevcut_skor else mevcut_skor

    cursor.execute('UPDATE kullanici_istatistikleri SET en_yuksek_skor = ?, toplam_xp = ? WHERE id = 1', (yeni_rekor, yeni_toplam_xp))
    conn.commit()
    conn.close()
    
    return {"en_yuksek_skor": yeni_rekor, "toplam_xp": yeni_toplam_xp}