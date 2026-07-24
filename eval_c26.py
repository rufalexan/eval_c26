import streamlit as st
import pandas as pd
import json
import os
from datetime import datetime

# Konfiguration der Webseite
st.set_page_config(page_title="Chemie J11 Feedback", page_icon="🧪", layout="wide")

DATA_FILE = "responses.json"
RESET_PASSWORD = "EV01al_"  # Dein festgelegtes Passwort für den Reset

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
    """Speichert eine neue Antwort inklusive präzisem Zeitstempel."""
    data = load_data()
    # Speichere die Absendezeit exakt ab
    new_response["_timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    data.append(new_response)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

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

# Tabs für Schüleransicht und Beameransicht
tabs = st.tabs(["📝 Feedback ausfüllen (Schüler)", "📊 Live-Auswertung (Beamer)"])

# ==========================================
# TAB 1: SCHÜLER-FORMULAR
# ==========================================
with tabs[0]:
    st.title("🧪 Chemie J11 – Anonymes Unterrichtsfeedback")
    st.caption("Bitte bewerte ehrlich. Deine Antworten helfen mir, den Unterricht weiterzuentwickeln.")
    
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
            save_response(responses)
            st.balloons()
            st.success("Vielen Dank! Dein Feedback wurde erfolgreich und anonym gespeichert.")

# ==========================================
# TAB 2: LIVE-DASHBOARD FÜR DEN BEAMER
# ==========================================
with tabs[1]:
    st.title("📊 Live-Ergebnisse")
    
    col1, col2 = st.columns([1, 2])
    
    with col1:
        if st.button("🔄 Ergebnisse aktualisieren"):
            st.rerun()
            
    with col2:
        # Passwort-geschützter Admin-Bereich
        with st.expander("🔑 Admin: Export, Filter & Reset"):
            pwd_input = st.text_input("Admin-Passwort:", type="password", key="reset_pwd")
            
            raw_export_data = load_data()
            if raw_export_data:
                df_export = pd.DataFrame(raw_export_data)
                csv_bytes = df_export.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")
                
                st.download_button(
                    label="📥 Daten als CSV/Excel herunterladen",
                    data=csv_bytes,
                    file_name="chemie_j11_feedback_export.csv",
                    mime="text/csv"
                )
            
            st.divider()
            if st.button("🗑️ Alle Daten löschen (Reset)"):
                if pwd_input == RESET_PASSWORD:
                    if os.path.exists(DATA_FILE):
                        os.remove(DATA_FILE)
                    st.success("Alle Daten wurden gelöscht!")
                    st.rerun()
                else:
                    st.error("Falsches Passwort!")

    raw_data = load_data()
    
    if raw_data:
        df_all = pd.DataFrame(raw_data)
        
        # Falls ältere Testdaten ohne Zeitstempel existieren
        if "_timestamp" not in df_all.columns:
            df_all["_timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
        df_all["_dt"] = pd.to_datetime(df_all["_timestamp"])
        min_time = df_all["_dt"].min()
        max_time = df_all["_dt"].max()
        
        # Zeit-Slider (wird aktiviert, sobald Antworten zu unterschiedlichen Zeiten eingehen)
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
                        st.info(f"💬 {c}")
                else:
                    st.caption("Noch keine Kommentare abgegeben.")
                    
        # ZEITAUFGELÖSTE DETAIL-TABELLE
        st.divider()
        with st.expander("🔍 Zeitaufgelöste Detail-Tabelle (Eingangszeiten prüfen)"):
            st.dataframe(df_all[["_timestamp"] + ITEMS_LIKERT + ITEMS_TEXT])

    else:
        st.metric("Eingegangene Antworten", 0)
        st.info("Noch keine Rückmeldungen vorhanden. Sobald Schüler absenden, klicke oben auf 'Ergebnisse aktualisieren'.")
