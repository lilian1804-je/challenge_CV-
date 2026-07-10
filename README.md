# Job Finder — Prototype local

Prototype en ligne de commande qui :
1. Extrait le texte d'un CV (PDF, DOCX ou TXT)
2. Génère des requêtes de recherche à partir des secteurs/métiers que tu donnes
3. Cherche sur le web (DuckDuckGo par défaut, gratuit sans clé API)
4. Sépare les résultats en deux catégories :
   - 🏢 **sites carrière d'entreprise** (priorité — c'est l'objectif principal)
   - 📋 **agrégateurs** (Indeed, JobTeaser, LinkedIn, etc.)
5. Sauvegarde tout dans un fichier CSV ou JSON

## Installation

```bash
cd job_finder
python3 -m venv venv
source venv/bin/activate      # sous Windows : venv\Scripts\activate
pip install -r requirements.txt
```

## Utilisation

```bash
python main.py --cv mon_cv.pdf --secteurs "data science,marketing digital,dev web"
```

Options :
- `--max-results 8` : nombre de résultats par requête (défaut 8)
- `--output resultats.json` : format de sortie (.csv ou .json)
- `--no-cv` : lance une recherche sans CV, juste sur les secteurs

## Améliorer la qualité des résultats (optionnel)

Par défaut, le script utilise DuckDuckGo, qui est gratuit mais parfois
limité (rate-limiting, résultats moins riches). Pour de meilleurs
résultats, tu peux utiliser **Serper.dev** (wrapper de Google Search) :

1. Crée un compte gratuit sur https://serper.dev (2500 requêtes offertes)
2. Récupère ta clé API
3. Lance le script avec :

```bash
export SERPER_API_KEY="ta_clé_ici"
python main.py --cv mon_cv.pdf --secteurs "..."
```

Le script bascule automatiquement sur Serper si la variable d'environnement
est définie.

## Comment ça marche (logique de recherche)

Pour chaque secteur donné, plusieurs variantes de requêtes sont générées
(ex: `"data science" recrutement "carrière" offre emploi`,
`"data science" "nous recrutons" emploi`, etc.) pour maximiser les chances
de tomber sur des pages carrière d'entreprises plutôt que uniquement sur
les gros agrégateurs.

Chaque URL trouvée est classée :
- **career_site** : domaine propre à une entreprise (ex: careers.google.com,
  carriere.airbus.com...)
- **aggregator** : appartient à une liste connue de jobboards généralistes
  (Indeed, LinkedIn, JobTeaser, APEC, HelloWork, etc. — liste modifiable
  dans `job_search.py` → `AGGREGATOR_DOMAINS`)

Les résultats hors-sujet (articles de blog, actualités...) sont filtrés
via une détection de mots-clés simples ("emploi", "recrut", "carrière",
"CDI", "hiring"...).

## Limites connues de ce prototype

- **DuckDuckGo peut bloquer temporairement** en cas de trop nombreuses
  requêtes rapprochées → le script attend 1 seconde entre chaque requête,
  mais si ça bloque, réessaie plus tard ou passe sur Serper.
- **Certains sites carrière modernes sont en JavaScript pur** (React/Vue) :
  le moteur de recherche indexe rarement le contenu dynamique, donc
  certaines offres très récentes peuvent ne pas apparaître. Une évolution
  possible serait d'ajouter du scraping direct (Selenium/Playwright) sur
  une liste d'entreprises ciblées.
- L'extraction de mots-clés du CV est volontairement simple (fréquence de
  mots, sans IA) — c'est un complément aux secteurs que tu saisis
  toi-même, pas un remplacement.
- Aucune clé API Anthropic n'est nécessaire pour cette version ; si tu veux
  ensuite un matching plus fin CV ↔ offres (via l'API Claude), on peut
  l'ajouter dans une v2.

## Pistes d'évolution possibles

- Ajouter une vraie extraction sémantique du CV via l'API Claude
  (compétences, séniorité, localisation souhaitée...)
- Scraper directement les pages "carrières" des entreprises identifiées
  pour en extraire les offres précises (titre, lieu, type de contrat)
- Interface web simple (Flask/Streamlit) au lieu du CLI
- Cache des résultats pour éviter de refaire les mêmes requêtes
