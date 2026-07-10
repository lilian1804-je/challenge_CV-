"""
job_search.py
Recherche d'offres d'emploi sur le web à partir de secteurs/métiers,
avec priorité donnée aux sites carrière d'entreprises plutôt qu'aux
agrégateurs généralistes (Indeed, JobTeaser, LinkedIn...).

Backend de recherche :
- Par défaut : DuckDuckGo (gratuit, sans clé API) via le package `ddgs`
- Optionnel  : Serper.dev (Google Search API) si la variable d'env
  SERPER_API_KEY est définie -> résultats généralement meilleurs.
"""

import os
import re
import time
from urllib.parse import urlparse

import requests

# Domaines considérés comme des agrégateurs / jobboards généralistes.
# Tout ce qui n'est pas dans cette liste est traité comme "site carrière"
# potentiel (site propre à une entreprise).
AGGREGATOR_DOMAINS = {
    "indeed.com", "indeed.fr",
    "jobteaser.com",
    "linkedin.com",
    "glassdoor.com", "glassdoor.fr",
    "monster.fr", "monster.com",
    "apec.fr",
    "pole-emploi.fr", "francetravail.fr",
    "hellowork.com",
    "welcometothejungle.com",
    "cadremploi.fr",
    "keljob.com",
    "regionsjob.com",
    "meteojob.com",
    "leboncoin.fr",
    "jobijoba.com",
    "optioncarriere.com",
    "talent.com",
    "letudiant.fr",
    "capital.fr",
    "jooble.org",
}

# Mots-clés qui indiquent qu'un résultat concerne bien une offre / une page
# de recrutement, pour filtrer le bruit (articles de blog, actualités...).
JOB_SIGNAL_WORDS = [
    "emploi", "recrut", "carrière", "carriere", "job", "jobs", "offre",
    "poste", "cdi", "cdd", "stage", "alternance", "candidature", "hiring",
    "career", "careers", "vacancy", "vacancies", "apply", "join us",
    "rejoignez", "nous rejoindre",
]


def build_queries(secteurs, extra_keywords=None, profile_level="junior"):
    """
    Construit une liste de requêtes de recherche variées à partir des
    secteurs/métiers fournis par l'utilisateur (recherche large), adaptées
    au niveau du profil détecté dans le CV (étudiant/junior/expérimenté).
    """
    extra_keywords = extra_keywords or []
    queries = []

    if profile_level == "student":
        templates = [
            '{secteur} offre stage recrutement',
            '{secteur} offre alternance recrutement',
            '{secteur} stage étudiant "carrière" -senior -confirmé',
            '{secteur} alternance "rejoignez-nous" recrutement',
            'stage OR alternance {secteur} recrutement carrière',
            '{secteur} stage fin d\'études recrutement',
        ]
    elif profile_level == "experienced":
        templates = [
            '{secteur} recrutement "carrière" offre emploi confirmé',
            '{secteur} "rejoignez-nous" recrutement site carrière',
            '{secteur} careers page offre emploi CDI expérimenté',
            '{secteur} "nous recrutons" emploi senior',
            'offre emploi {secteur} expérimenté',
        ]
    else:  # "junior" par défaut : mix stage/alternance/junior sans exclure le confirmé
        templates = [
            '{secteur} recrutement "carrière" offre emploi junior',
            '{secteur} offre stage OR alternance recrutement',
            '{secteur} careers page offre emploi débutant',
            '{secteur} "nous recrutons" emploi junior',
            'offre emploi {secteur} junior débutant',
        ]

    for secteur in secteurs:
        secteur = secteur.strip()
        if not secteur:
            continue
        for t in templates:
            queries.append(t.format(secteur=secteur))

    # Ajoute quelques requêtes combinant secteur + mots-clés extraits du CV
    if extra_keywords:
        kw_sample = extra_keywords[:5]
        suffix = "stage alternance" if profile_level == "student" else "offre emploi"
        for secteur in secteurs:
            for kw in kw_sample[:2]:
                queries.append(f"{secteur.strip()} {kw} {suffix} carrière")

    return queries


def classify_url(url: str) -> str:
    """Retourne 'aggregator' ou 'career_site' selon le domaine de l'URL."""
    try:
        domain = urlparse(url).netloc.lower()
        domain = domain.replace("www.", "")
    except Exception:
        return "career_site"

    for agg in AGGREGATOR_DOMAINS:
        if domain == agg or domain.endswith("." + agg):
            return "aggregator"
    return "career_site"


def looks_like_job_page(title: str, snippet: str) -> bool:
    """Heuristique simple pour écarter les résultats hors-sujet."""
    text = f"{title} {snippet}".lower()
    return any(word in text for word in JOB_SIGNAL_WORDS)


# Segments d'URL qui indiquent une page "hub" générique (page d'accueil
# carrière, page "à propos"...) plutôt qu'une offre précise.
GENERIC_PAGE_SLUGS = {
    "carrieres", "carrière", "carriere", "careers", "career", "jobs", "job",
    "emplois", "emploi", "recrutement", "recrutements", "join-us", "joinus",
    "about", "about-us", "a-propos", "apropos", "qui-sommes-nous",
    "notre-entreprise", "nos-valeurs", "contact", "home", "accueil",
    "nous-rejoindre", "nous-recrutons",
}

JOB_TITLE_WORDS = [
    "développeur", "developpeur", "développeuse", "ingénieur", "ingenieur",
    "data", "chef de projet", "assistant", "assistante", "consultant",
    "consultante", "technicien", "technicienne", "stagiaire", "alternant",
    "alternante", "analyste", "chargé", "charge", "chargée", "manager",
    "commercial", "commerciale", "comptable", "juriste", "designer",
    "product owner", "marketing", "ressources humaines", "responsable",
    "coordinateur", "coordinatrice", "gestionnaire", "vendeur", "vendeuse",
    "technico-commercial", "administrateur", "administratrice",
]


def is_specific_job_posting(url: str, title: str, snippet: str) -> bool:
    """
    Filtre les pages génériques d'entreprise (page carrière d'accueil, page
    'à propos', page de contact...) pour ne garder que les pages qui
    ressemblent à une offre d'emploi précise.
    """
    path = urlparse(url).path
    segments = [s.lower() for s in path.split("/") if s]
    text = f"{title} {snippet}".lower()

    # Aucune page (juste le domaine) -> page d'accueil générique
    if not segments:
        return False

    # Signal positif : un identifiant numérique dans l'URL (typique des
    # offres individuelles : /jobs/12345-data-scientist)
    has_id = bool(re.search(r"\d{3,}", path))

    # Signal positif : un intitulé de poste dans le titre/URL
    has_job_word = any(w in text for w in JOB_TITLE_WORDS) or any(
        w in path.lower().replace("-", " ") for w in JOB_TITLE_WORDS
    )

    if has_id or has_job_word:
        return True

    # Le dernier segment de l'URL est un mot générique (ex: .../en/careers,
    # .../about-us) sans ID ni intitulé de poste -> probable page hub,
    # pas une offre précise, même si l'URL a plusieurs segments.
    if segments[-1] in GENERIC_PAGE_SLUGS:
        return False

    # Sinon on se base sur la profondeur de l'URL : une offre précise a
    # souvent une URL avec plusieurs segments (ex: /careers/data-analyst-paris)
    return len(segments) >= 2


def extract_company(url: str, title: str) -> str:
    """Devine le nom de l'entreprise à partir du domaine ou du titre."""
    domain = urlparse(url).netloc.lower().replace("www.", "")

    prefixes = [
        "careers.", "career.", "jobs.", "job.", "carriere.", "carrieres.",
        "emploi.", "emplois.", "recrutement.", "talent.", "talents.",
        "people.", "join.", "work.", "rh.", "candidature.", "candidatures.",
    ]
    for p in prefixes:
        if domain.startswith(p):
            domain = domain[len(p):]
            break

    base = domain.split(".")[0] if domain else ""
    company_guess = base.replace("-", " ").title() if base else "Inconnu"

    # Essaye de repérer un nom d'entreprise dans le titre, souvent formaté
    # "Intitulé du poste - NomEntreprise" ou "NomEntreprise recrute..."
    m = re.search(r"[-–|]\s*([A-ZÀ-Ý][\w&.\'’ -]{2,30})\s*$", title)
    if m:
        candidate = m.group(1).strip()
        if 1 <= len(candidate.split()) <= 4 and candidate.lower() not in {
            "cdi", "cdd", "stage", "alternance", "h/f",
        }:
            company_guess = candidate

    return company_guess


def _search_ddg(query: str, max_results: int = 8):
    """Recherche via DuckDuckGo (gratuit, pas de clé API nécessaire)."""
    from ddgs import DDGS

    results = []
    try:
        with DDGS() as ddgs:
            for r in ddgs.text(query, region="fr-fr", max_results=max_results):
                results.append({
                    "title": r.get("title", ""),
                    "url": r.get("href") or r.get("link", ""),
                    "snippet": r.get("body", ""),
                })
    except Exception as e:
        print(f"  [!] Erreur DuckDuckGo pour la requête « {query} » : {e}")
    return results


def _search_serper(query: str, max_results: int = 8):
    """Recherche via Serper.dev (nécessite SERPER_API_KEY), meilleure qualité."""
    api_key = os.environ.get("SERPER_API_KEY")
    if not api_key:
        return []

    try:
        resp = requests.post(
            "https://google.serper.dev/search",
            headers={"X-API-KEY": api_key, "Content-Type": "application/json"},
            json={"q": query, "gl": "fr", "hl": "fr", "num": max_results},
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()
        results = []
        for r in data.get("organic", [])[:max_results]:
            results.append({
                "title": r.get("title", ""),
                "url": r.get("link", ""),
                "snippet": r.get("snippet", ""),
            })
        return results
    except Exception as e:
        print(f"  [!] Erreur Serper pour la requête « {query} » : {e}")
        return []


def search(query: str, max_results: int = 8):
    """Choisit automatiquement le backend disponible."""
    if os.environ.get("SERPER_API_KEY"):
        return _search_serper(query, max_results)
    return _search_ddg(query, max_results)


def run_search(secteurs, extra_keywords=None, profile_level="junior",
               max_results_per_query: int = 8, pause: float = 1.0):
    """
    Lance la recherche complète sur tous les secteurs et retourne une liste
    dédupliquée de résultats, classés et filtrés (offres précises
    uniquement, adaptées au niveau du profil détecté dans le CV).
    """
    queries = build_queries(secteurs, extra_keywords, profile_level=profile_level)
    print(f"→ {len(queries)} requêtes de recherche générées (profil : {profile_level}).\n")

    seen_urls = set()
    all_results = []

    for i, q in enumerate(queries, 1):
        print(f"[{i}/{len(queries)}] Recherche : {q}")
        results = search(q, max_results=max_results_per_query)

        for r in results:
            url = r.get("url", "")
            title = r.get("title", "")
            snippet = r.get("snippet", "")

            if not url or url in seen_urls:
                continue
            if not looks_like_job_page(title, snippet):
                continue
            if not is_specific_job_posting(url, title, snippet):
                continue

            seen_urls.add(url)
            r["type"] = classify_url(url)
            r["entreprise"] = extract_company(url, title)
            r["query"] = q
            all_results.append(r)

        time.sleep(pause)  # pour éviter de se faire bloquer / rate-limit

    # Priorité aux sites carrière d'entreprise, agrégateurs en second
    all_results.sort(key=lambda r: 0 if r["type"] == "career_site" else 1)
    return all_results
