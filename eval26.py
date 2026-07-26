import streamlit as st
import pandas as pd
import json
import os
import time
import uuid
from datetime import datetime
import streamlit.components.v1 as components

# Konfiguration der Webseite
st.set_page_config(page_title="Unterrichtsfeedback", page_icon="🧪", layout="wide")

DATA_FILE = "responses.json"
RESET_PASSWORD = "EV01al_"  # Dein Admin-Passwort

# Schimpfwort-Filter für Beamer-Ansicht
BAD_WORDS = ["scheiße", "scheiss", "kacke", "dumm", "hurensohn", "idiot", "penner", "sack", "bastard"]

def load_data():
    """Lädt die gespeicherten Antworten aus der JSON-Datei."""
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError:
            return []
    return []

def save_response(new_response):
    """Speichert eine neue Antwort inklusive Zeitstempel und Geräte-ID."""
    data = load_data()
    new_response["_timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    data.append(new_response)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def clean_comment(text):
    """Zensiert Schimpfwörter in Freitexten für die Beamer-Ansicht."""
    if not isinstance(text, str):
        return text
    cleaned = text
    for word in BAD_WORDS:
        if word in cleaned.lower():
            return "⚠️ [Kommentar wegen unangebrachter Wortwahl ausgeblendet]"
    return text

# Hilfsfunktion: Anonyme Geräte-ID via LocalStorage / Session initialisieren
def get_or_create_device_id():
    if "device_id" not in st.session_state:
        # Erstelle eine kurze, eindeutige ID für dieses Gerät (z.B. Geræt_a8f3b1c2)
        st.session_state["device_id"] = f"Gerät_{uuid.uuid4().hex[:8]}"
    return st.session_state["device_id"]

# Fragenkatalog
ITEMS_LIKERT = [
    "1. Fachinhalte verständlich & anschaulich erklärt",
    "2. Hilfreiche Erklärungen bei Fragen erhalten",
    "3. Angemessenes Unterrichtstempo",
    "4. Unterstützende Visualisierungen & Arbeitsblätter",
    "5. Experimente haben zum Verständnis beigetragen",
    "6. Klare Struktur & roter Faden im Unterricht",
    "7. Transparente Leistungsmessung (Klausuren/Mündlich)",
    "8. Angenehmes & wertschätzendes Arbeitsklima",
    "9. Fehler machen war ohne Angst erlaubt",
    "10. Eigene aktive Beteiligung (Selbstreflexion)",
    "11. Regelmäßige Nachbereitung des Stoffs",
    "12. Rechtzeitiges Nachfragen bei Lücken"
]

ITEMS_TEXT = [
    "13. Was hat dir dieses Jahr besonders gut gefallen?",
    "14. Was wünschst du dir fürs nächste Schuljahr?",
    "15. Sonstige Anmerkungen an die Lehrkraft:"
]

# Tabs für Schüleransicht und Adminansicht
tabs = st.tabs(["📝 Feedback ausfüllen (Schüler)", "📊 Live-Auswertung (Admin)"])

# ==========================================
# TAB 1: SCHÜLER-FORMULAR
# ==========================================
with tabs[0]:
    st.title("🧪 Unterrichtsfeedback")
    
    st.markdown(
        "##### 💡 **Bitte bewerte ehrlich und in respektvollem Umgang. Deine Antworten helfen mir, den Unterricht weiterzuentwickeln.**"
    )
    st.divider()

    device_id = get_or_create_device_id()

    # Prüfen, ob mit diesem Gerät in dieser Sitzung bereits abgestimmt wurde
    if st.session_state.get("submitted", False) or st.query_params.get("voted") == "true":
        st.success("✅ Vielen Dank! Dein Feedback wurde bereits erfolgreich übermittelt.")
        st.info("Von diesem Gerät kann keine weitere Antwort gesendet werden.")
    else:
        with st.form("feedback_form", clear_on_submit=True):
            responses = {}
            st.subheader("Bewertung (1 = Gar nicht, 4 = Voll zu)")
            
            for item in ITEMS_LIKERT:
                responses[item] = st.radio(
                    item,
                    options=[1, 2, 3, 4],
                    format_func=lambda x: {1: "1 - Gar nicht", 2: "2 - Eher nicht", 3: "3 - Eher schon", 4: "4 - Voll zu"}[x],
                    horizontal=True,
                    index=3
                )
            
            st.subheader("Freitext-Kommentare")
            for item in ITEMS_TEXT:
                responses[item] = st.text_area(item, height=80)
                
            submitted = st.form_submit_button("Feedback anonym absenden 🚀")
            if submitted:
                # Füge die Geräte-ID zur Antwort hinzu
                responses["_device_id"] = device_id
                
                # Anti-Spam-Sperre: 2 Sekunden Absendeverzögerung
                with st.spinner("Feedback wird anonym übertragen..."):
                    time.sleep(2)
                
                save_response(responses)
                
                # Markiere das Gerät als "abgestimmt"
                st.session_state["submitted"] = True
                st.query_params["voted"] = "true"
                
                st.balloons()
                st.success("Vielen Dank! Dein Feedback wurde erfolgreich und anonym gespeichert.")
                st.rerun()

# ==========================================
# TAB 2: LIVE-DASHBOARD (PASSWORTGESCHÜTZT)
# ==========================================
with tabs[1]:
    st.title("📊 Live-Ergebnisse")
    
    # Passwort-Abfrage für die Auswertung
    admin_pwd = st.text_input("Bitte Admin-Passwort eingeben, um Ergebnisse zu sehen:", type="password", key="admin_auth_pwd")
    
    if admin_pwd == RESET_PASSWORD:
        st.success("Erfolgreich als Admin angemeldet.")
        
        # 🔑 Admin-Bereich (Export & Reset)
        with st.expander("🔑 Admin"):
            raw_export_data = load_data()
            if raw_export_data:
                df_export = pd.DataFrame(raw_export_data)
                csv_bytes = df_export.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")
                
                st.download_button(
                    label="📥 Daten als CSV/Excel herunterladen",
                    data=csv_bytes,
                    file_name="unterrichtsfeedback_export.csv",
                    mime="text/csv"
                )
            
            st.divider()
            if st.button("🗑️ Alle Daten löschen (Reset)"):
                if os.path.exists(DATA_FILE):
                    os.remove(DATA_FILE)
                st.success("Alle Daten wurden gelöscht!")
                st.rerun()

        raw_data = load_data()
        
        if raw_data:
            df_all = pd.DataFrame(raw_data)
            
            if "_timestamp" not in df_all.columns:
                df_all["_timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            if "_device_id" not in df_all.columns:
                df_all["_device_id"] = "unbekannt"
                
            df_all["_dt"] = pd.to_datetime(df_all["_timestamp"])
            min_time = df_all["_dt"].min()
            max_time = df_all["_dt"].max()
            
            # Zeit-Slider
            if min_time != max_time:
                st.write("---")
                st.subheader("⏳ Zeitfenster filtern (Spam / Ausreißer ausblenden)")
                time_range = st.slider(
                    "Nur Antworten im folgenden Zeitraum berücksichtigen:",
                    min_value=min_time.to_pydatetime(),
                    max_value=max_time.to_pydatetime(),
                    value=(min_time.to_pydatetime(), max_time.to_pydatetime()),
                    format="HH:MM:SS"
                )
                df = df_all[(df_all["_dt"] >= time_range[0]) & (df_all["_dt"] <= time_range[1])].copy()
            else:
                df = df_all.copy()
                
            st.metric("Angezeigte / Gesamte Antworten", f"{len(df)} von {len(df_all)}")
            st.divider()
            
            # DIAGRAMME
            st.subheader("Durchschnittsnoten (Skala 1 - 4)")
            avg_scores = {item: df[item].mean() for item in ITEMS_LIKERT if item in df.columns}
            df_avg = pd.DataFrame(list(avg_scores.items()), columns=["Frage", "Notenschnitt"]).set_index("Frage")
            
            st.bar_chart(df_avg, y="Notenschnitt")
            
            st.divider()
            
            st.subheader("Live-Kommentare")
            for item in ITEMS_TEXT:
                if item in df.columns:
                    st.write(f"**{item}**")
                    comments = [c for c in df[item].dropna() if str(c).strip()]
                    if comments:
                        for c in comments:
                            safe_c = clean_comment(c)
                            st.info(f"💬 {safe_c}")
                    else:
                        st.caption("Noch keine Kommentare abgegeben.")
                        
            # ZEITAUFGELÖSTE DETAIL-TABELLE MIT GERÄTE-ID & UHRZEIT
            st.divider()
            with st.expander("🔍 Zeitaufgelöste Detail-Tabelle (Geräte-IDs & Uhrzeiten prüfen)"):
                cols = ["_timestamp", "_device_id"] + [c for c in ITEMS_LIKERT + ITEMS_TEXT if c in df_all.columns]
                st.dataframe(df_all[cols])

        else:
            st.metric("Eingegangene Antworten", 0)
            st.info("Noch keine Rückmeldungen vorhanden.")
            
    elif admin_pwd != "":
        st.error("Falsches Passwort!")
    else:
        st.info("Bitte gib das Admin-Passwort ein, um Zugriff auf das Dashboard zu erhalten.")
