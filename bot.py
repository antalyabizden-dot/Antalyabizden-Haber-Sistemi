
import os
import json
import re
import html
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHANNEL = "@antalyabizden"
STATE_FILE = "sent_items.json"

FEEDS = {
    "Haber Antalya": "https://www.haberantalya.com/rss/category/guncel",
    "Antalya Basın": "https://www.antalyabasin.com.tr/rss/antalya",
    "Şehrim Antalya": "https://www.sehrimantalya.com/rss/antalya",
    "AntalyaMag": "https://antalyamag.com/rss/kategori/antalya-haber",
    "HaberX": "https://www.haberx.com/yerel/antalya-haberleri-yerel/feed/",
    "Antalya Hakkında": "https://www.antalyahakkinda.com/rss",
}
}


def temizle(metin):
    metin = re.sub(r"<[^>]+>", " ", metin or "")
    metin = html.unescape(metin)
    return re.sub(r"\s+", " ", metin).strip()


def alan(element, isim):
    for child in element.iter():
        if child.tag.split("}")[-1].lower() == isim.lower():
            if isim.lower() == "link":
                return child.attrib.get("href") or (child.text or "")
            return child.text or ""
    return ""


def rss_oku(url):
    istek = urllib.request.Request(
        url,
        headers={"User-Agent": "AntalyabizdenHaberBot/1.0"}
    )

    with urllib.request.urlopen(istek, timeout=25) as cevap:
        xml = cevap.read()

    kok = ET.fromstring(xml)

    entries = kok.findall(".//item")
    if not entries:
        entries = kok.findall(".//{*}entry")

    haberler = []

    for item in entries:
        baslik = temizle(alan(item, "title"))
        link = alan(item, "link").strip()
        aciklama = temizle(
            alan(item, "description") or alan(item, "summary")
        )
        kimlik = (
            alan(item, "guid")
            or alan(item, "id")
            or link
            or baslik
        )

        if baslik and link and kimlik:
            haberler.append({
                "id": kimlik,
                "title": baslik,
                "link": link,
                "description": aciklama
            })

    return haberler


def telegram_gonder(metin):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

    veri = json.dumps({
        "chat_id": CHANNEL,
        "text": metin,
        "disable_web_page_preview": False
    }).encode("utf-8")

    istek = urllib.request.Request(
        url,
        data=veri,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with urllib.request.urlopen(istek, timeout=30) as cevap:
        sonuc = json.loads(cevap.read().decode("utf-8"))

    if not sonuc.get("ok"):
        raise RuntimeError(str(sonuc))

    return True


def durum_oku():
    if not os.path.exists(STATE_FILE):
        return None

    with open(STATE_FILE, "r", encoding="utf-8") as dosya:
        return json.load(dosya)


def durum_kaydet(gorulen):
    with open(STATE_FILE, "w", encoding="utf-8") as dosya:
        json.dump(
            list(gorulen)[-1500:],
            dosya,
            ensure_ascii=False,
            indent=2
        )


def ana():
    gorulen = durum_oku()
    ilk_calistirma = gorulen is None

    if gorulen is None:
        gorulen = set()
    else:
        gorulen = set(gorulen)

    yeni_haberler = []
    basarili_kaynak = 0

    for kaynak, adres in FEEDS.items():
        try:
            haberler = rss_oku(adres)
            basarili_kaynak += 1

            if ilk_calistirma:
                for haber in haberler:
                    gorulen.add(haber["id"])
                print(kaynak, "ilk tarama tamamlandı.")
                continue

            for haber in haberler:
                if haber["id"] not in gorulen:
                    yeni_haberler.append((kaynak, haber))
                    gorulen.add(haber["id"])

            print(kaynak, len(haberler), "haber bulundu.")

        except Exception as hata:
            print(kaynak, "kaynak hatası:", hata)

    if ilk_calistirma:
        durum_kaydet(gorulen)
        telegram_gonder(
            "📰 ANTALYABİZDEN\n\n"
            "Haber botumuz başarıyla kuruldu!\n"
            "İlk kaynak taraması tamamlandı.\n"
            "Yeni Antalya haberleri otomatik paylaşılacak.\n\n"
            "#Antalya #Antalyabizden"
        )
        print("İlk kurulum tamamlandı.")
        return

    if basarili_kaynak == 0:
        raise RuntimeError("Hiçbir RSS kaynağına ulaşılamadı.")

    gonderilen = 0

    for kaynak, haber in yeni_haberler:
        aciklama = haber["description"][:600]

        mesaj = (
            "📰 ANTALYABİZDEN\n\n"
            f"📌 {haber['title']}\n\n"
            f"{aciklama}\n\n"
            f"🔗 Kaynak: {haber['link']}\n\n"
            "#Antalya #Antalyabizden"
        )

        try:
            telegram_gonder(mesaj)
            gonderilen += 1
            print("Gönderildi:", haber["title"])

        except Exception as hata:
            print("Gönderim hatası:", hata)
            gorulen.discard(haber["id"])

    durum_kaydet(gorulen)
    print("Toplam gönderilen haber:", gonderilen)


if __name__ == "__main__":
    ana()
