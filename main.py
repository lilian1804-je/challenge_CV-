#!/usr/bin/env python3
"""
main.py — Prototype de recherche d'offres d'emploi.

Usage :
    python main.py --cv mon_cv.pdf --secteurs "data science,marketing digital,dev web"

Options utiles :
    --max-results   nombre max de résultats par requête (défaut 8)
    --output        chemin du fichier de sortie (.csv ou .json), défaut résultats.csv
    --no-cv         pour lancer une recherche sans CV (juste sur les secteurs)

Variables d'environnement optionnelles :
    SERPER_API_KEY  si définie, utilise Serper.dev (Google Search) au lieu de
                    DuckDuckGo pour de meilleurs résultats.
                    -> clé gratuite sur https://serper.dev (2500 requêtes offertes)
"""

import argparse
import csv
import json
import os
import sys

from cv_reader import extract_text, extract_keywords, detect_profile_level
from job_search import run_search


def parse_args():
    parser = argparse.ArgumentParser(description="Recherche d'offres d'emploi à partir d'un CV et de secteurs.")
    parser.add_argument("--cv", type=str, default=None, help="Chemin vers le CV (.pdf, .docx ou .txt)")
    parser.add_argument("--secteurs", type=str, required=True,
                         help="Secteurs/métiers séparés par des virgules, ex: 'data science,marketing digital'")
    parser.add_argument("--max-results", type=int, default=8, help="Résultats max par requête de recherche")
    parser.add_argument("--output", type=str, default="resultats.csv", help="Fichier de sortie (.csv ou .json)")
    parser.add_argument("--no-cv", action="store_true", help="Ne pas utiliser de CV, recherche sur secteurs seuls")
    return parser.parse_args()


def main():
    args = parse_args()
    secteurs = [s.strip() for s in args.secteurs.split(",") if s.strip()]

    if not secteurs:
        print("Erreur : merci de fournir au moins un secteur avec --secteurs")
        sys.exit(1)

    extra_keywords = []
    profile_level = "junior"  # valeur par défaut si --no-cv

    if not args.no_cv:
        if not args.cv:
            print("Erreur : merci de fournir --cv chemin/vers/cv.pdf (ou utiliser --no-cv)")
            sys.exit(1)
        print(f"→ Lecture du CV : {args.cv}")
        cv_text = extract_text(args.cv)
        print(f"  {len(cv_text)} caractères extraits.")
        extra_keywords = extract_keywords(cv_text)
        print(f"  Mots-clés détectés dans le CV : {', '.join(extra_keywords[:15])}")

        profile_level = detect_profile_level(cv_text)
        profile_labels = {
            "student": "Étudiant(e) — ciblage stage / alternance",
            "junior": "Junior / profil ambigu — ciblage large (stage à junior)",
            "experienced": "Expérimenté(e) — ciblage poste confirmé",
        }
        print(f"  Profil détecté : {profile_labels.get(profile_level, profile_level)}\n")

    print(f"→ Secteurs ciblés : {', '.join(secteurs)}\n")

    results = run_search(
        secteurs,
        extra_keywords=extra_keywords,
        profile_level=profile_level,
        max_results_per_query=args.max_results,
    )

    print(f"\n=== {len(results)} résultats trouvés ===\n")

    career_sites = [r for r in results if r["type"] == "career_site"]
    aggregators = [r for r in results if r["type"] == "aggregator"]

    def print_block(items):
        for r in items:
            print(f"  • Poste       : {r['title']}")
            print(f"    Entreprise  : {r.get('entreprise', '?')}")
            desc = r.get('snippet', '').strip()
            if len(desc) > 200:
                desc = desc[:200].rstrip() + "..."
            print(f"    Description : {desc}")
            print(f"    URL         : {r['url']}\n")

    print(f"🏢 Sites carrière d'entreprise ({len(career_sites)}) :\n")
    print_block(career_sites)

    print(f"📋 Agrégateurs / jobboards ({len(aggregators)}) :\n")
    print_block(aggregators)

    save_results(results, args.output)
    print(f"\n✓ Résultats sauvegardés dans {args.output}")


def save_results(results, output_path):
    ext = os.path.splitext(output_path)[1].lower()

    # Ordre des colonnes demandé : poste, entreprise, description, puis url
    fieldnames = ["type", "title", "entreprise", "snippet", "url", "query"]
    renamed = [
        {
            "type": r.get("type", ""),
            "title": r.get("title", ""),
            "entreprise": r.get("entreprise", ""),
            "snippet": r.get("snippet", ""),
            "url": r.get("url", ""),
            "query": r.get("query", ""),
        }
        for r in results
    ]

    if ext == ".json":
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(renamed, f, ensure_ascii=False, indent=2)
    else:
        # CSV par défaut
        with open(output_path, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for r in renamed:
                writer.writerow(r)


if __name__ == "__main__":
    main()
