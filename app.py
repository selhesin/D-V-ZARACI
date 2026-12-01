from datetime import date, timedelta
import xml.etree.ElementTree as ET
import pandas as pd
import requests
import streamlit as st

st.set_page_config(page_title="TCMB Kur Hesaplayıcı", layout="centered")
st.title("TCMB USD / EUR Kur Karşılığı")

@st.cache_data(ttl=3600)
def tcmb_kur_getir(hedef_tarih: date):
    """Seçilen tarihteki TCMB kurunu getirir; tatil/hafta sonuysa önceki iş gününe iner."""
    headers = {"User-Agent": "Mozilla/5.0"}
    for gun_farki in range(10):
        tarih = hedef_tarih - timedelta(days=gun_farki)
        if tarih == date.today():
            url = "https://www.tcmb.gov.tr/kurlar/today.xml"
        else:
            url = f"https://www.tcmb.gov.tr/kurlar/{tarih.strftime('%Y%m')}/{tarih.strftime('%d%m%Y')}.xml"

        try:
            r = requests.get(url, headers=headers, timeout=8)
            if r.status_code == 200 and r.content:
                root = ET.fromstring(r.content)
                kurlar = {"baz_tarih": tarih}
                for cur in root.findall("Currency"):
                    kod = cur.attrib.get("CurrencyCode")
                    if kod in ("USD", "EUR"):
                        kurlar[kod] = {
                            "Döviz Alış": float((cur.findtext("ForexBuying") or "0").replace(",", ".")),
                            "Döviz Satış": float((cur.findtext("ForexSelling") or "0").replace(",", ".")),
                            "Efektif Alış": float((cur.findtext("BanknoteBuying") or "0").replace(",", ".")),
                            "Efektif Satış": float((cur.findtext("BanknoteSelling") or "0").replace(",", ".")),
                        }
                if "USD" in kurlar and "EUR" in kurlar:
                    return kurlar
        except Exception:
            continue
    return None

col1, col2 = st.columns(2)
with col1:
    secilen_tarih = st.date_input(
        "Tarih Seçin",
        value=date.today(),
        min_value=date.today() - timedelta(days=730),
        max_value=date.today(),
    )
    doviz = st.selectbox("Döviz Cinsi", ["USD", "EUR"])

with col2:
    kur_tipi = st.selectbox(
        "TCMB Kur Tipi",
        ["Döviz Alış", "Döviz Satış", "Efektif Alış", "Efektif Satış"],
    )
    yon = st.selectbox("Hesaplama Yönü", ["Döviz → TL", "TL → Döviz"])

tutar = st.number_input("Tutar", min_value=0.0, value=1000.0, step=50.0, format="%.2f")

veri = tcmb_kur_getir(secilen_tarih)

if veri and doviz in veri:
    kur = veri[doviz][kur_tipi]
    baz_tarih = veri["baz_tarih"]

    if baz_tarih != secilen_tarih:
        st.caption(f"Not: {secilen_tarih.strftime('%d.%m.%Y')} için kur yayımlanmadığından {baz_tarih.strftime('%d.%m.%Y')} kuru kullanıldı.")

    c1, c2 = st.columns(2)
    c1.metric(f"TCMB {doviz} ({kur_tipi})", f"{kur:,.4f} ₺")

    if kur > 0:
        if yon == "Döviz → TL":
            karsilik = tutar * kur
            c2.metric("TL Karşılığı", f"{karsilik:,.2f} ₺")
        else:
            karsilik = tutar / kur
            c2.metric(f"{doviz} Karşılığı", f"{karsilik:,.2f} {doviz}")
else:
    st.warning("TCMB verisi şu an alınamadı. Bağlantıyı veya tarihi kontrol et.")
