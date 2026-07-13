def analyze_profile(secteurs, cv_keywords, profile_level):
    """
    Analyse le profil en fonction des secteurs ciblés et des mots-clés du CV.
    Retourne des recommandations : mots-clés manquants, certifications, astuces.
    """
    cv_keywords_lower = [k.lower() for k in cv_keywords]
    secteurs_lower = [s.lower() for s in secteurs]
    
    # Base de connaissances expert
    knowledge_base = {
        "data": {
            "expected_keywords": ["python", "sql", "machine", "learning", "data", "analyse", "statistiques", "pandas", "tableau", "powerbi"],
            "certifications": {
                "student": "Coursera: Machine Learning (Stanford) / DataCamp Data Scientist",
                "junior": "AWS Certified Data Analytics / Google Data Engineer",
                "experienced": "AWS Certified Machine Learning Specialty"
            },
            "tips": "Ajoutez un lien vers votre portfolio GitHub ou Kaggle pour prouver vos compétences techniques."
        },
        "web": {
            "expected_keywords": ["javascript", "html", "css", "react", "vue", "node", "git", "api", "agile", "web"],
            "certifications": {
                "student": "FreeCodeCamp: Responsive Web Design / JS Algorithms",
                "junior": "AWS Certified Developer - Associate",
                "experienced": "Certifications Cloud Architect (AWS/Azure) ou Scrum Master"
            },
            "tips": "Avoir des projets personnels déployés (Vercel, Netlify, Heroku) fait une énorme différence sur votre CV."
        },
        "dev": {
            "expected_keywords": ["java", "python", "c++", "c#", "git", "docker", "agile", "api", "logiciel", "développement"],
            "certifications": {
                "student": "HackerRank/LeetCode Badges",
                "junior": "AWS Certified Developer - Associate",
                "experienced": "AWS Certified Solutions Architect"
            },
            "tips": "Mettez en avant l'architecture de vos projets et vos bonnes pratiques (Tests unitaires, CI/CD)."
        },
        "marketing": {
            "expected_keywords": ["seo", "sea", "analytics", "google", "ads", "social", "media", "stratégie", "contenu", "b2b", "b2c", "campagne"],
            "certifications": {
                "student": "Google Analytics Individual Qualification (GAIQ)",
                "junior": "HubSpot Inbound Marketing / Meta Blueprint",
                "experienced": "HubSpot RevOps / Certifications avancées Google Ads"
            },
            "tips": "Chiffrez vos résultats (ex: '+25% de trafic SEO', 'ROI de x%') plutôt que de lister vos tâches."
        },
        "finance": {
            "expected_keywords": ["excel", "vba", "modélisation", "analyse", "financière", "reporting", "budget", "audit", "comptabilité", "risque"],
            "certifications": {
                "student": "Bloomberg Market Concepts (BMC)",
                "junior": "CFA Level I (Chartered Financial Analyst)",
                "experienced": "CFA / FRM (Financial Risk Manager)"
            },
            "tips": "La maîtrise parfaite d'Excel et la capacité à modéliser des scénarios complexes doivent être mises en évidence."
        }
    }
    
    analysis_results = {
        "missing_keywords": [],
        "certifications": [],
        "tips": []
    }
    
    # Generic advice based on profile level
    if profile_level == "student":
        analysis_results["tips"].append("💡 En tant qu'étudiant, mettez en avant vos projets académiques et votre motivation.")
    elif profile_level == "experienced":
        analysis_results["tips"].append("💡 Pour un profil confirmé, assurez-vous de bien chiffrer vos réalisations et votre impact.")
    
    matched_categories = set()
    
    for secteur in secteurs_lower:
        for cat, data in knowledge_base.items():
            if cat in secteur:
                matched_categories.add(cat)
                
    if not matched_categories:
        # Default advice if no category matches
        analysis_results["tips"].append("💡 Ajoutez des mots-clés spécifiques aux outils logiciels que vous maîtrisez dans ce secteur.")
        return analysis_results

    # Aggregate advice for matched categories
    for cat in matched_categories:
        data = knowledge_base[cat]
        
        # Missing keywords
        missing = [kw for kw in data["expected_keywords"] if kw not in cv_keywords_lower]
        if missing:
            # Recommend up to 5 missing keywords
            analysis_results["missing_keywords"].extend(missing[:5])
            
        # Certifications
        certif = data["certifications"].get(profile_level, data["certifications"]["junior"])
        if certif not in analysis_results["certifications"]:
            analysis_results["certifications"].append(certif)
            
        # Tips
        if data["tips"] not in analysis_results["tips"]:
            analysis_results["tips"].append("💡 " + data["tips"])
            
    # Deduplicate and limit missing keywords
    analysis_results["missing_keywords"] = list(set(analysis_results["missing_keywords"]))[:7]
    
    return analysis_results
