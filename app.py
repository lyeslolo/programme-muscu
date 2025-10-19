# app.py
# Streamlit app - Générateur de programme muscu simple (sans inscription)
import streamlit as st
from pathlib import Path
import base64
from PIL import Image
import io
import textwrap
from datetime import datetime

# Optional PDF export
try:
    from fpdf import FPDF
    FPDP_AVAILABLE = True
except Exception:
    FPDP_AVAILABLE = False

# ---------- CONFIG ----------
st.set_page_config(page_title="Programme Muscu", page_icon="💪", layout="wide")

ASSETS = Path("assets")
ASSETS.mkdir(exist_ok=True)

# --- background helper ---
def set_background(image_path: str):
    """Affiche une image de fond full screen si le fichier existe."""
    p = Path(image_path)
    if not p.exists():
        return
    with open(p, "rb") as f:
        data = f.read()
    encoded = base64.b64encode(data).decode()
    css = f"""
    <style>
    [data-testid="stAppViewContainer"] {{
        background-image: url("data:image/jpg;base64,{encoded}");
        background-size: cover;
        background-position: center;
        background-attachment: fixed;
    }}
    .stApp {{
        background: transparent;
    }}
    .card {{
        background: rgba(0,0,0,0.45);
        padding: 18px;
        border-radius: 10px;
    }}
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)

# Attempt to use provided image if present
bg_path = ASSETS / "fond.jpg"
if bg_path.exists():
    set_background(str(bg_path))

# ---------- UI ----------
st.title("💪 Le programme de muscu qui va changer ta vie")
st.markdown("Crée ton programme personnalisé et télécharge-le. Simple, sans inscription.")

st.markdown("---")

col1, col2 = st.columns([1, 2])

with col1:
    st.header("Paramètres")
    objectif = st.selectbox("Objectif", ["Prise de masse", "Perte de gras", "Full body", "Débutant", "Féminin"])
    jours = st.selectbox("Jours par semaine", [2, 3, 4, 5, 6])
    niveau = st.selectbox("Niveau", ["Débutant", "Intermédiaire", "Avancé"])
    poids_actuel = st.number_input("Poids actuel (kg)", min_value=30, max_value=300, value=75, step=1)
    poids_vise = st.number_input("Poids visé (kg)", min_value=30, max_value=300, value=80, step=1)
    sexe = st.selectbox("Sexe (influence programmes féminins/masculins)", ["Homme", "Femme", "Neutre"])
    notes = st.text_area("Remarques (blessures, matériel dispo...) (optionnel)", height=80)

    gen = st.button("⚡ Générer mon programme")

with col2:
    st.header("Program generated")
    preview_area = st.empty()

# ---------- Program generation logic ----------
def choose_split(objectif, jours):
    """Return a list of days names and example split based on objectif & jours."""
    jours_sem = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
    if objectif == "Prise de masse":
        if jours <= 3:
            plan = ["Full Body"] * jours
        elif jours == 4:
            plan = ["Pecs/Triceps", "Dos/Biceps", "Jambes", "Épaules/Abs"]
        else:
            plan = ["Pecs", "Dos", "Jambes", "Épaules", "Bras", "Abs"][:jours]
    elif objectif == "Perte de gras":
        if jours <= 3:
            plan = ["Full Body + cardio"] * jours
        else:
            plan = ["Full Body", "Cardio/HIIT", "Full Body", "Cardio", "Full Body"][:jours]
    elif objectif == "Full body":
        plan = ["Full Body"] * jours
    elif objectif == "Débutant":
        plan = ["Full Body"] * jours
    elif objectif == "Féminin":
        if jours <= 3:
            plan = ["Full Body focus fessiers/jambes"] * jours
        else:
            plan = ["Lower (fessiers/jambes)", "Upper (dos/poitrine)", "Full Body", "Cardio/Active Recovery"][:jours]
    else:
        plan = ["Full Body"] * jours

    return jours_sem[:jours], plan

def make_session_text(session_name, niveau):
    """Return a textual routine for a session name."""
    # Simple templates: warmup, exercises, conseils
    warmup = ["5-10 min échauffement (rameur, vélo, corde)", "Mobilité articulaire"]
    conseils = [
        "Récupère 60-120s entre les séries.",
        "Concentre-toi sur la technique d'abord.",
        "Progressive overload : augmente légèrement les charges chaque semaine."
    ]
    # Exercises by session
    exercises_db = {
        "Pecs/Triceps": [
            ("Développé couché", "4x6-10"),
            ("Développé incliné haltères", "3x8-12"),
            ("Dips ou poulie", "3x8-12"),
            ("Extensions triceps", "3x10-15"),
            ("Élévations latérales (pour épaules)", "3x12-15")
        ],
        "Dos/Biceps": [
            ("Tractions/Rowing", "4x6-10"),
            ("Rowing barre", "3x8-12"),
            ("Tirage horizontal", "3x8-12"),
            ("Curl barre", "3x8-12"),
            ("Curl incliné", "3x10-15")
        ],
        "Jambes": [
            ("Squat ou Presse", "4x6-10"),
            ("Soulevé jambes tendues", "3x8-12"),
            ("Fentes", "3x10-12"),
            ("Mollets", "4x12-20"),
            ("Abdos (planche)", "3x60s")
        ],
        "Épaules/Abs": [
            ("Développé militaire", "4x6-10"),
            ("Élévations latérales", "4x10-15"),
            ("Oiseau pour postérieur", "3x12-15"),
            ("Gainage", "3x60s")
        ],
        "Full Body": [
            ("Squat", "3x6-8"),
            ("Développé couché", "3x6-8"),
            ("Rowing", "3x8-10"),
            ("Soulevé de terre jambes semi-tendues", "3x8-10"),
            ("Abdos", "3x15")
        ],
        "Full Body + cardio": [
            ("Circuit Full Body (ex: 4 ex, 3 tours)", "3 tours"),
            ("Cardio modéré 20-30min", "")
        ],
        "Cardio/HIIT": [
            ("HIIT 20-25min (sprints 30/30 ou 40/20)", ""),
            ("Récup", "")
        ],
        "Lower (fessiers/jambes)": [
            ("Hip thrust", "4x8-12"),
            ("Squat bulgare", "3x8-12"),
            ("Soulevé jambes tendues", "3x10-12"),
            ("Abductions", "3x15")
        ],
        "Upper (dos/poitrine)": [
            ("Développé couché", "4x6-10"),
            ("Tractions/Rowing", "4x6-10"),
            ("Élévations latérales", "3x12")
        ],
    }

    exercises = exercises_db.get(session_name, [("Circuit", "3 tours")])

    # adjust rep ranges for level
    if niveau == "Débutant":
        exercises = [(name, f"{rep} (charge modérée)") for name, rep in exercises]
    elif niveau == "Intermédiaire":
        exercises = [(name, rep) for name, rep in exercises]
    else:  # Avancé
      exercises = [(name, f"{rep} (intensité élevée)") for name, rep in exercises]


    # Compose text
    txt = []
    txt.extend(warmup)
    txt.append("")
    txt.append(f"--- SEANCE: {session_name} ---")
    for ex, rep in exercises:
        if rep:
            txt.append(f"- {ex} — {rep}")
        else:
            txt.append(f"- {ex}")
    txt.append("")
    txt.extend(conseils[:3])
    return "\n".join(txt)

def generate_program(objectif, jours, niveau, poids_actuel, poids_vise, sexe, notes):
    days, plan = choose_split(objectif, jours)
    header = f"Programme : {objectif}\nNiveau : {niveau}\nJours/semaine : {jours}\nPoids actuel : {poids_actuel} kg\nPoids visé : {poids_vise} kg\nSexe : {sexe}\nGénéré le : {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\nRemarques : {notes}\n\n"
    body = []
    for d, s in zip(days, plan):
        session_text = make_session_text(s, niveau)
        body.append(f"{d} — {s}\n{session_text}\n\n")
    full = header + "\n".join(body)
    return full

# ---------- Interaction ----------
program_text = None
if gen:
    program_text = generate_program(objectif, jours, niveau, poids_actuel, poids_vise, sexe, notes)
    preview_area.code(program_text[:1000] + ("\n\n... (preview truncated)" if len(program_text) > 1000 else ""), language="text")
    st.success("Programme généré. Descends pour télécharger.")

# ---------- Download helpers ----------
def make_txt_bytes(text: str):
    return text.encode("utf-8")

def make_md_bytes(text: str):
    return text.encode("utf-8")

def make_pdf_bytes(text: str):
    if not FPDP_AVAILABLE:
        return None
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.set_font("Arial", size=12)
    lines = text.splitlines()
    for line in lines:
        # wrap long lines
        wrapped = textwrap.wrap(line, 90) or [""]
        for w in wrapped:
            pdf.cell(0, 6, w, ln=1)
    buf = pdf.output(dest="S").encode("latin-1", errors="replace")
    return buf

if program_text:
    st.markdown("---")
    st.header("Téléchargement")
    cola, colb, colc = st.columns([1,1,1])
    with cola:
        st.download_button("Télécharger .txt", make_txt_bytes(program_text), file_name="programme_muscu.txt", mime="text/plain")
    with colb:
        st.download_button("Télécharger .md", make_md_bytes(program_text), file_name="programme_muscu.md", mime="text/markdown")
    with colc:
        if FPDP_AVAILABLE:
            pdf_bytes = make_pdf_bytes(program_text)
            st.download_button("Télécharger .pdf", pdf_bytes, file_name="programme_muscu.pdf", mime="application/pdf")
        else:
            st.info("PDF non disponible (installez `fpdf` pour activer).")

    st.markdown("### Aperçu complet")
    st.text_area("Programme complet", value=program_text, height=420)

# Footer
st.markdown("---")
st.write("Besoin d'améliorer des séances ? Dis-moi ce que tu veux changer.")
