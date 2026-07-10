"""
cv_reader.py
Extraction du texte brut d'un CV (PDF, DOCX ou TXT).
"""

import os


def extract_text(path: str) -> str:
    """Extrait le texte d'un fichier CV en fonction de son extension."""
    if not os.path.isfile(path):
        raise FileNotFoundError(f"Fichier introuvable : {path}")

    ext = os.path.splitext(path)[1].lower()

    if ext == ".pdf":
        return _extract_pdf(path)
    elif ext == ".docx":
        return _extract_docx(path)
    elif ext == ".txt":
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()
    else:
        raise ValueError(
            f"Extension non supportée : {ext} (formats acceptés : .pdf, .docx, .txt)"
        )


def _extract_pdf(path: str) -> str:
    import pdfplumber

    text_parts = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
    return "\n".join(text_parts)


def _extract_docx(path: str) -> str:
    import docx

    doc = docx.Document(path)
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]

    # Récupère aussi le texte des tableaux (souvent utilisés dans les CV)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text.strip():
                    paragraphs.append(cell.text)

    return "\n".join(paragraphs)


def detect_profile_level(cv_text: str) -> str:
    """
    Détecte automatiquement le niveau du profil à partir du contenu du CV,
    pour cibler stage/alternance vs poste confirmé sans que l'utilisateur
    ait à le préciser.

    Retourne : "student" (stage/alternance), "experienced" (poste confirmé)
    ou "junior" (par défaut si le profil est ambigu).
    """
    import re

    text = cv_text.lower()

    student_signals = [
        "étudiant", "étudiante", "recherche de stage", "recherche un stage",
        "recherche une alternance", "recherche d'alternance",
        "à la recherche d'une alternance", "en alternance",
        "actuellement en formation", "en cours de formation",
        "3ème année", "2ème année", "1ère année", "licence 3", "licence 2",
        "master 1", "master 2", " l3 ", " m1 ", " m2 ", "bac+3", "bac+4",
        "bac+5", "bts ", "but ", "école d'ingénieur", "en école",
        "disponible pour un stage", "disponible pour une alternance",
        "stagiaire", "apprenti", "apprentie", "cursus scolaire",
        "scolarité", "promotion 20",
    ]

    student_hits = sum(1 for s in student_signals if s in text)

    years_matches = re.findall(r"(\d{1,2})\s*\+?\s*ans?\s+d[\'\u2019]exp[ée]rience", text)
    max_years = max([int(y) for y in years_matches], default=0)

    if max_years >= 3:
        return "experienced"
    if student_hits >= 1 or max_years == 0:
        return "student"
    return "junior"


def extract_keywords(cv_text: str, top_n: int = 25) -> list:
    """
    Extraction simple de mots-clés du CV (sans LLM) :
    - enlève les mots vides français/anglais courants
    - garde les mots de plus de 3 lettres
    - retourne les mots les plus fréquents

    Ceci sert de complément aux secteurs saisis manuellement par l'utilisateur,
    pour enrichir les requêtes de recherche.
    """
    import re
    from collections import Counter

    stopwords = {
        "les", "des", "une", "dans", "pour", "avec", "sur", "par", "plus",
        "cette", "vous", "nous", "ils", "elle", "leur", "leurs", "mais",
        "ainsi", "donc", "comme", "être", "avoir", "fait", "faire", "sont",
        "and", "the", "with", "from", "that", "this", "have", "has", "for",
        "was", "were", "your", "their", "our", "you", "not", "all", "can",
        "curriculum", "vitae", "email", "téléphone", "phone", "adresse",
        "expérience", "expériences", "formation", "formations", "compétence",
        "compétences", "profil", "objectif", "diplôme", "diplômes",
    }

    words = re.findall(r"[A-Za-zÀ-ÿ]{4,}", cv_text.lower())
    filtered = [w for w in words if w not in stopwords]
    counter = Counter(filtered)
    return [w for w, _ in counter.most_common(top_n)]
