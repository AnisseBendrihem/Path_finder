#!/usr/bin/env python3
"""
🎮 42 RNCP PathFinder — Phase 1 : Récupération des données
===========================================================

Ce script se connecte à l'API de l'intra 42 et récupère :
- Ton profil (niveau, XP)
- Tous tes projets validés
- Tous les projets disponibles avec leur XP et leurs tags
- Sauvegarde tout dans un fichier data.json

=== AVANT DE LANCER ===

1. Installe la librairie requests (une seule fois) :
   pip install requests

2. Va sur https://profile.intra.42.fr/oauth/applications
   - Clique "Register a new app"
   - Name : pathfinder
   - Redirect URI : https://localhost
   - Submit
   - Copie le UID et le SECRET

3. Remplis les 3 variables ci-dessous (CLIENT_ID, CLIENT_SECRET, LOGIN)

4. Lance le script :
   python3 fetch_data.py

5. Le fichier data.json sera créé avec toutes tes données
"""

# =============================================================
# La librairie "requests" permet de faire des requêtes HTTP
# (= parler avec un serveur web, comme ton navigateur le fait)
# =============================================================
import requests

# "json" permet de lire/écrire des fichiers JSON
# (JSON = format de données structurées, comme un dictionnaire Python)
import json

# "time" permet de faire des pauses (pour pas spammer l'API)
import time

# "sys" permet de quitter le programme proprement
import sys
import os

# Chemin de base du projet (un niveau au-dessus de scripts/)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")


# =============================================================
# ⬇️ REMPLIS ICI TES IDENTIFIANTS ⬇️
# (ou crée un fichier .env à la racine du projet)
# =============================================================

def charger_env():
    """Charge les variables depuis .env si présent."""
    env_path = os.path.join(BASE_DIR, ".env")
    env_vars = {}
    if os.path.exists(env_path):
        with open(env_path, "r") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, val = line.split("=", 1)
                    env_vars[key.strip()] = val.strip().strip('"')
    return env_vars

_env = charger_env()

CLIENT_ID = _env.get("CLIENT_ID", "u-s4t2ud-cd5ab185f009e610c42944951225170dc3a94e30b4ee7a0542275293413085a1")
CLIENT_SECRET = _env.get("CLIENT_SECRET", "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")
LOGIN = _env.get("LOGIN", "abendrih")

# =============================================================
# ⬆️ C'EST TOUT, TOUCHE PLUS À RIEN EN DESSOUS ⬆️
# =============================================================


def verifier_identifiants():
    """
    Vérifie que l'utilisateur a bien rempli ses identifiants.
    Si non, on affiche un message d'erreur et on quitte.
    """
    if "COLLE" in CLIENT_ID or "COLLE" in CLIENT_SECRET or "COLLE" in LOGIN:
        print("")
        print("❌ ERREUR : Tu n'as pas rempli tes identifiants !")
        print("")
        print("   Ouvre ce fichier (fetch_data.py) dans un éditeur de texte")
        print("   et remplace les 3 lignes :")
        print('   CLIENT_ID = "COLLE_TON_UID_ICI"')
        print('   CLIENT_SECRET = "COLLE_TON_SECRET_ICI"')
        print('   LOGIN = "COLLE_TON_LOGIN_ICI"')
        print("")
        print("   Si tu n'as pas encore de UID/SECRET :")
        print("   → Va sur https://profile.intra.42.fr/oauth/applications")
        print("")
        sys.exit(1)


def obtenir_token():
    """
    Demande un "token" à l'API 42.

    C'est quoi un token ? C'est comme un badge temporaire.
    Tu donnes ton CLIENT_ID + SECRET (= ta carte d'identité)
    et l'API te donne un badge qui dit "ok, t'es autorisé à entrer".
    Ce badge expire au bout d'un moment.
    """
    print("🔑 Demande du token d'accès...")

    # On envoie une requête POST (= on envoie des données) à l'API
    reponse = requests.post(
        "https://api.intra.42.fr/oauth/token",  # L'adresse où on envoie
        data={  # Les données qu'on envoie
            "grant_type": "client_credentials",  # Type d'auth (toujours ça)
            "client_id": CLIENT_ID,  # Notre UID
            "client_secret": CLIENT_SECRET,  # Notre SECRET
        }
    )

    # On vérifie si ça a marché
    # Code 200 = tout va bien, autre chose = problème
    if reponse.status_code != 200:
        print(f"❌ Erreur d'authentification (code {reponse.status_code})")
        print(f"   Réponse : {reponse.text}")
        print("")
        print("   Vérifie que ton CLIENT_ID et CLIENT_SECRET sont corrects")
        sys.exit(1)

    # On extrait le token de la réponse
    # .json() transforme la réponse texte en dictionnaire Python
    token = reponse.json()["access_token"]
    print("✅ Token obtenu avec succès !")
    return token


def appel_api(token, chemin, params=None):
    """
    Fait un appel GET à l'API 42.

    GET = on DEMANDE des données (comme quand tu vas sur une page web)
    POST = on ENVOIE des données (comme quand tu remplis un formulaire)

    Arguments :
    - token : notre badge d'accès
    - chemin : l'endpoint qu'on veut appeler (ex: "/users/monlogin")
    - params : des filtres optionnels (ex: page, nombre de résultats)
    """
    # L'URL complète = base + chemin
    url = f"https://api.intra.42.fr/v2{chemin}"

    # On met notre token dans les "headers" (= les en-têtes de la requête)
    # C'est comme montrer son badge à l'entrée
    headers = {"Authorization": f"Bearer {token}"}

    # On fait la requête
    reponse = requests.get(url, headers=headers, params=params)

    # Si on est rate-limited (= on a fait trop de requêtes trop vite)
    if reponse.status_code == 429:
        print("   ⏳ Trop de requêtes, on attend 5 secondes...")
        time.sleep(5)
        return appel_api(token, chemin, params)  # On réessaie

    # Si erreur
    if reponse.status_code != 200:
        print(f"   ⚠️ Erreur sur {chemin} (code {reponse.status_code})")
        return None

    # Petite pause pour pas spammer l'API (respect du rate limit)
    time.sleep(0.5)

    return reponse.json()


def appel_api_pagine(token, chemin, params=None):
    """
    Certains endpoints retournent beaucoup de données.
    L'API les découpe en "pages" (comme les pages d'un livre).
    Cette fonction récupère TOUTES les pages automatiquement.
    """
    tous_les_resultats = []
    page = 1

    if params is None:
        params = {}

    while True:
        # On demande la page X avec 100 résultats par page
        params["page[size]"] = 100
        params["page[number]"] = page

        resultats = appel_api(token, chemin, params.copy())

        # Si pas de résultats ou erreur, on arrête
        if not resultats:
            break

        tous_les_resultats.extend(resultats)

        # Si on a reçu moins de 100 résultats, c'est la dernière page
        if len(resultats) < 100:
            break

        page += 1
        print(f"      Page {page}...")

    return tous_les_resultats


# =============================================================
# FONCTIONS PRINCIPALES
# =============================================================

def recuperer_profil(token):
    """Récupère ton profil 42 (niveau, XP, etc.)"""
    print(f"\n👤 Récupération du profil de {LOGIN}...")

    profil = appel_api(token, f"/users/{LOGIN}")
    if not profil:
        print("❌ Impossible de récupérer le profil. Vérifie ton LOGIN.")
        sys.exit(1)

    # Trouver le niveau dans le cursus 21 (cursus principal de 42)
    niveau = 0
    for cursus in profil.get("cursus_users", []):
        if cursus.get("cursus_id") == 21:
            niveau = cursus.get("level", 0)

    print(f"   ✅ Niveau actuel : {niveau}")
    print(f"   ✅ ID : {profil['id']}")

    return profil, niveau


def recuperer_projets_etudiant(token, user_id):
    """Récupère tous les projets que tu as faits ou commencés."""
    print(f"\n📂 Récupération de tes projets...")

    projets = appel_api_pagine(token, f"/users/{user_id}/projects_users")
    print(f"   ✅ {len(projets)} projets trouvés")

    # Séparer les projets validés des autres
    valides = []
    en_cours = []
    echoues = []

    for p in projets:
        nom = p.get("project", {}).get("name", "Inconnu")
        status = p.get("status", "")
        validated = p.get("validated?", False)
        note = p.get("final_mark", 0)

        if status == "finished" and validated:
            valides.append({
                "nom": nom,
                "slug": p.get("project", {}).get("slug", ""),
                "note": note,
                "project_id": p.get("project", {}).get("id"),
            })
        elif status == "in_progress" or status == "searching_a_group":
            en_cours.append({"nom": nom, "status": status})
        elif status == "finished" and not validated:
            echoues.append({"nom": nom, "note": note})

    print(f"   ✅ {len(valides)} validés")
    print(f"   ⏳ {len(en_cours)} en cours")
    print(f"   ❌ {len(echoues)} échoués")

    return projets, valides, en_cours, echoues


def recuperer_projets_cursus(token):
    """Récupère TOUS les projets disponibles dans le cursus 21."""
    print(f"\n📦 Récupération de tous les projets du cursus 21...")

    projets = appel_api_pagine(token, "/cursus/21/projects")
    print(f"   ✅ {len(projets)} projets dans le cursus")

    return projets


def recuperer_details_projet(token, project_id):
    """
    Récupère les détails d'un projet spécifique.
    C'est ici qu'on trouve l'XP (= difficulty) et les tags.
    """
    details = appel_api(token, f"/projects/{project_id}")
    if not details:
        return None

    # Extraire les tags
    tags = []
    for tag in details.get("tags", []):
        tags.append(tag.get("name", ""))

    # L'XP se trouve dans le champ "difficulty"
    xp = details.get("difficulty", 0) or 0

    # Parfois l'XP est dans les "project_sessions"
    if xp == 0:
        for session in details.get("project_sessions", []):
            session_xp = session.get("difficulty")
            if session_xp:
                xp = session_xp
                break

    return {
        "id": project_id,
        "name": details.get("name", "Inconnu"),
        "slug": details.get("slug", ""),
        "xp": xp,
        "tags": tags,
        "description": details.get("description", ""),
        "exam": details.get("exam", False),
    }


def recuperer_tous_les_details(token, projets_cursus):
    """
    Pour chaque projet du cursus, récupère ses détails (XP + tags).
    ⚠️ C'est long ! Il y a beaucoup de projets et l'API est limitée.
    """
    total = len(projets_cursus)
    print(f"\n🔍 Récupération des détails de {total} projets...")
    print(f"   (Ça peut prendre quelques minutes, sois patient)")
    print("")

    tous_les_details = {}
    erreurs = 0

    for i, projet in enumerate(projets_cursus):
        project_id = projet.get("id")
        nom = projet.get("name", "?")

        # Afficher la progression tous les 20 projets
        if (i + 1) % 20 == 0 or i == 0:
            print(f"   📊 Progression : {i+1}/{total} ({int((i+1)/total*100)}%)")

        details = recuperer_details_projet(token, project_id)
        if details:
            tous_les_details[str(project_id)] = details
        else:
            erreurs += 1

    print(f"\n   ✅ {len(tous_les_details)} projets détaillés récupérés")
    if erreurs > 0:
        print(f"   ⚠️ {erreurs} erreurs (projets inaccessibles)")

    return tous_les_details


def calculer_xp_par_tag(projets_valides, tous_les_details):
    """
    Calcule combien d'XP tu as accumulé dans chaque catégorie/tag.

    Logique :
    1. Pour chaque projet que tu as validé
    2. On regarde ses tags (Security, Unix, etc.)
    3. On additionne l'XP de ce projet à chaque tag correspondant
    """
    print(f"\n📊 Calcul de ton XP par catégorie...")

    xp_par_tag = {}  # Ex: {"Security": 15000, "Unix": 9450, ...}
    projets_par_tag = {}  # Ex: {"Security": ["snow-crash", "darkly"], ...}

    for projet_valide in projets_valides:
        project_id = str(projet_valide.get("project_id", ""))

        # Trouver les détails de ce projet
        if project_id in tous_les_details:
            details = tous_les_details[project_id]
            xp = details.get("xp", 0)
            tags = details.get("tags", [])

            for tag in tags:
                # Ajouter l'XP à ce tag
                if tag not in xp_par_tag:
                    xp_par_tag[tag] = 0
                    projets_par_tag[tag] = []
                xp_par_tag[tag] += xp
                projets_par_tag[tag].append(details.get("name", "?"))

    # Afficher le résumé
    if xp_par_tag:
        for tag, xp in sorted(xp_par_tag.items(), key=lambda x: x[1], reverse=True):
            nb_projets = len(projets_par_tag.get(tag, []))
            print(f"   {tag}: {xp} XP ({nb_projets} projets)")
    else:
        print("   Aucun XP post-common-core pour le moment")

    return xp_par_tag, projets_par_tag


# =============================================================
# PROGRAMME PRINCIPAL
# =============================================================

def main():
    """Fonction principale qui orchestre tout."""

    print("")
    print("=" * 60)
    print("🎮 42 RNCP PathFinder — Récupération des données")
    print("=" * 60)

    # Vérifier que les identifiants sont remplis
    verifier_identifiants()

    # Étape 1 : Obtenir le token d'accès
    token = obtenir_token()

    # Étape 2 : Récupérer le profil
    profil, niveau = recuperer_profil(token)
    user_id = profil["id"]

    # Étape 3 : Récupérer les projets de l'étudiant
    projets_bruts, valides, en_cours, echoues = recuperer_projets_etudiant(token, user_id)

    # Étape 4 : Récupérer tous les projets du cursus
    projets_cursus = recuperer_projets_cursus(token)

    # Étape 5 : Récupérer les détails (XP + tags) de chaque projet
    tous_les_details = recuperer_tous_les_details(token, projets_cursus)

    # Étape 6 : Calculer l'XP par tag
    xp_par_tag, projets_par_tag = calculer_xp_par_tag(valides, tous_les_details)

    # Étape 7 : Sauvegarder TOUT dans un fichier JSON
    print(f"\n💾 Sauvegarde des données...")

    donnees = {
        "etudiant": {
            "login": LOGIN,
            "niveau": niveau,
            "user_id": user_id,
        },
        "projets_valides": valides,
        "projets_en_cours": en_cours,
        "projets_echoues": echoues,
        "xp_par_tag": xp_par_tag,
        "projets_par_tag": projets_par_tag,
        "tous_les_projets": tous_les_details,
        "nombre_projets_cursus": len(projets_cursus),
    }

    os.makedirs(DATA_DIR, exist_ok=True)
    data_path = os.path.join(DATA_DIR, "data.json")
    with open(data_path, "w", encoding="utf-8") as fichier:
        json.dump(donnees, fichier, indent=2, ensure_ascii=False)

    print(f"   ✅ Données sauvegardées dans data/data.json")

    # Résumé final
    print("")
    print("=" * 60)
    print("📋 RÉSUMÉ")
    print("=" * 60)
    print(f"   👤 Login : {LOGIN}")
    print(f"   📊 Niveau : {niveau}")
    print(f"   ✅ Projets validés : {len(valides)}")
    print(f"   ⏳ Projets en cours : {len(en_cours)}")
    print(f"   📦 Projets dans le cursus : {len(projets_cursus)}")
    print(f"   🔍 Projets avec détails : {len(tous_les_details)}")
    print("")
    print("   👉 Fichier data.json créé avec succès !")
    print("   👉 Tu peux maintenant lancer l'app web (Phase 2)")
    print("=" * 60)
    print("")


# Ceci lance le programme quand tu fais "python3 fetch_data.py"
if __name__ == "__main__":
    main()
