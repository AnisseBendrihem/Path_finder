#!/usr/bin/env python3
"""
🎮 42 RNCP PathFinder — Phase 2 : Application Web
===================================================

Lance avec : python3 app.py
Ouvre : http://localhost:5000
"""

from flask import Flask, render_template, jsonify, request
import json
import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "templates"),
    static_folder=os.path.join(BASE_DIR, "static"),
)

# =============================================================
# CHARGEMENT DES DONNÉES
# =============================================================

def charger_donnees():
    """Charge data.json et retourne les données."""
    try:
        data_path = os.path.join(BASE_DIR, "data", "data.json")
        with open(data_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        print("❌ data/data.json introuvable ! Lance d'abord scripts/fetch_data.py puis scripts/patch_tags.py")
        sys.exit(1)


# =============================================================
# RNCP REQUIREMENTS (copie de patch_tags.py pour référence)
# =============================================================

RNCP_REQUIREMENTS = {
    "RNCP 6 - Option 1": {
        "level": 17,
        "events": 10,
        "common": {
            "Group": {"count": 2},
            "Work": {"count": 2},
            "Suite": {"count": 1},
        },
        "specializations": {
            "Web": {"count": 2, "xp": 15000},
            "Mobile": {"count": 2, "xp": 10000},
        }
    },
    "RNCP 6 - Option 2": {
        "level": 17,
        "events": 10,
        "common": {
            "Group": {"count": 2},
            "Work": {"count": 2},
            "Suite": {"count": 1},
        },
        "specializations": {
            "Imperative Programming": {"count": 2, "xp": 10000},
            "Functional Programming": {"count": 2, "xp": 10000},
            "Object Oriented Programming": {"count": 2, "xp": 10000},
        }
    },
    "RNCP 7 - Option 1": {
        "level": 21,
        "events": 15,
        "common": {
            "Group": {"count": 2},
            "Work": {"count": 2},
            "Suite": {"count": 1},
        },
        "specializations": {
            "Security": {"count": 3, "xp": 50000},
            "Unix & Kernel": {"count": 2, "xp": 30000},
            "System Administration": {"count": 3, "xp": 50000},
        }
    },
    "RNCP 7 - Option 2": {
        "level": 21,
        "events": 15,
        "common": {
            "Group": {"count": 2},
            "Work": {"count": 2},
            "Suite": {"count": 1},
        },
        "specializations": {
            "Artificial Intelligence": {"count": 3, "xp": 70000},
            "Web - Database": {"count": 2, "xp": 50000},
        }
    },
}

# =============================================================
# DURÉES ESTIMÉES (en semaines)
# =============================================================

PROJECT_DURATIONS = {
    # Work experiences (durées fixes)
    "work-experience-i": 26,          # 6 mois
    "work-experience-ii": 26,         # 6 mois
    "startup-experience": 26,         # 6 mois
    "apprenticeship-i": 52,           # 1 an
    "apprentissage-1-an": 52,         # 1 an
    "apprentissage-2-ans-2eme-annee": 104,  # 2 ans
    "fr-apprentissage-rncp-7-1-an": 52,
    "fr-apprentissage-rncp-7-2-ans": 104,
    "fr-alternance-rncp6-1-an": 52,
    "fr-alternance-rncp6-2-ans": 104,
    "fr-alternance-rncp7-1-an": 52,
    "fr-alternance-rncp7-2-ans": 104,
    # Gros projets
    "kfs-1": 8, "kfs-2": 8, "kfs-3": 10, "kfs-4": 10, "kfs-5": 10,
    "kfs-6": 10, "kfs-7": 10, "kfs-8": 8, "kfs-9": 8, "kfs-x": 10,
    "gbmu": 8, "zappy": 6, "42sh": 6, "doom-nukem": 6, "rt": 6,
    "bomberman": 6, "override": 6, "rainfall": 4,
    # Projets moyens
    "hypertube": 4, "matcha": 4, "red-tetris": 3, "music-room": 4,
    "boot2root": 3, "pestilence": 5, "famine": 4, "ft_shield": 4,
    "woody-woodpacker": 3, "ft_nmap": 3, "ft_ssl_md5": 3,
    "malloc": 4, "strace": 3, "nm": 3, "matt-daemon": 3,
    "inception-of-things": 3, "cloud-1": 3, "taskmaster": 3,
    "multilayer-perceptron": 4, "gomoku": 4, "expert-system": 3,
    "little-penguin-1": 3, "libasm": 2, "nibbler": 3, "swingy": 3,
    "fix-me": 3, "swifty-proteins": 3,
    # Petits projets
    "snow-crash": 2, "darkly": 2, "ft_malcolm": 2, "ft_ping": 2,
    "ft_traceroute": 2, "ft_linear_regression": 1, "dslr": 2,
    "camagru": 3, "ft_linux": 2, "ft_script": 1, "ft_select": 2,
    "avaj-launcher": 1, "ft_hangouts": 2, "swifty-companion": 2,
    "ft_turing": 2, "ft_ality": 2, "h42n42": 2, "humangl": 2,
    "total-perspective-vortex": 2, "lem-ipc": 2,
}

DEFAULT_DURATION = 3  # semaines par défaut si pas dans le dict

# Options Work pour le sélecteur frontend
WORK_OPTIONS = [
    {
        "id": "2x-stage-6mois",
        "label": "2× Stage 6 mois",
        "description": "Le plus rapide : 2 stages de 6 mois (Work Experience I + II)",
        "icon": "⚡",
        "projects": [
            {"slug": "work-experience-i", "name": "Work Experience I", "xp": 42000, "duration_weeks": 26},
            {"slug": "work-experience-ii", "name": "Work Experience II", "xp": 63000, "duration_weeks": 26},
        ],
        "total_duration_months": 12,
    },
    {
        "id": "alternance-1an",
        "label": "Alternance 1 an + Stage 6 mois",
        "description": "Alternance 1 an puis un stage",
        "icon": "📋",
        "projects": [
            {"slug": "fr-alternance-rncp7-1-an", "name": "Alternance RNCP 7 - 1 an", "xp": 90000, "duration_weeks": 52},
            {"slug": "work-experience-i", "name": "Work Experience I", "xp": 42000, "duration_weeks": 26},
        ],
        "total_duration_months": 18,
    },
    {
        "id": "alternance-2ans",
        "label": "Alternance 2 ans",
        "description": "Alternance 2 ans — compte pour 2 Work d'un coup",
        "icon": "📅",
        "projects": [
            {"slug": "fr-alternance-rncp7-2-ans", "name": "Alternance RNCP 7 - 2 ans", "xp": 180000, "duration_weeks": 104},
        ],
        "total_duration_months": 24,
        "work_count": 2,
    },
    {
        "id": "startup",
        "label": "Startup Experience + Stage 6 mois",
        "description": "Créer ta boîte ou rejoindre une startup + un stage",
        "icon": "🚀",
        "projects": [
            {"slug": "startup-experience", "name": "Startup Experience", "xp": 63000, "duration_weeks": 26},
            {"slug": "work-experience-i", "name": "Work Experience I", "xp": 42000, "duration_weeks": 26},
        ],
        "total_duration_months": 12,
    },
]


# Descriptions des projets pour le mode Opti / I Have Time
PROJECT_DESCRIPTIONS = {
    # Security
    "snow-crash": {"difficulty": "Moyen", "tech": "Reverse eng., exploits", "cv_value": "Très bon pour Cybersécurité"},
    "darkly": {"difficulty": "Moyen", "tech": "Web exploits, SQL injection", "cv_value": "Classique sécu web"},
    "boot2root": {"difficulty": "Dur", "tech": "Pentest complet", "cv_value": "Impressionnant en sécu"},
    "rainfall": {"difficulty": "Dur", "tech": "Buffer overflow, ASM", "cv_value": "Sécu bas niveau"},
    "override": {"difficulty": "Dur", "tech": "Format string, ROP", "cv_value": "Sécu avancée"},
    "ft_malcolm": {"difficulty": "Facile", "tech": "ARP spoofing, réseau", "cv_value": "Bon pour DevOps/Réseau"},
    "ft_ssl_md5": {"difficulty": "Moyen", "tech": "Crypto, hashing", "cv_value": "Crypto appliquée"},
    "woody-woodpacker": {"difficulty": "Dur", "tech": "ELF packing, ASM", "cv_value": "Impressionnant en sécu"},
    "pestilence": {"difficulty": "Très dur", "tech": "Virus polymorphe", "cv_value": "Elite sécu"},
    "famine": {"difficulty": "Dur", "tech": "Virus ELF", "cv_value": "Elite sécu"},
    "ft_shield": {"difficulty": "Dur", "tech": "Daemon sécurisé", "cv_value": "Sécu système"},
    # Unix & Kernel
    "malloc": {"difficulty": "Dur", "tech": "Memory management", "cv_value": "Fondamental système"},
    "nm": {"difficulty": "Moyen", "tech": "ELF parsing", "cv_value": "Compréhension binaires"},
    "libasm": {"difficulty": "Moyen", "tech": "x86_64 Assembly", "cv_value": "Très rare et valorisé"},
    "strace": {"difficulty": "Dur", "tech": "ptrace, syscalls", "cv_value": "Debug système avancé"},
    "little-penguin-1": {"difficulty": "Moyen", "tech": "Linux kernel module", "cv_value": "Kernel dev"},
    "kfs-1": {"difficulty": "Très dur", "tech": "Kernel from scratch", "cv_value": "Exceptionnel"},
    "taskmaster": {"difficulty": "Moyen", "tech": "Process manager", "cv_value": "Bon pour DevOps"},
    "matt-daemon": {"difficulty": "Dur", "tech": "Daemon, sockets", "cv_value": "Système avancé"},
    # SysAdmin
    "cloud-1": {"difficulty": "Moyen", "tech": "Docker, K8s, cloud", "cv_value": "Essentiel DevOps/Cloud"},
    "ft_ping": {"difficulty": "Moyen", "tech": "ICMP, raw sockets", "cv_value": "Réseau bas niveau"},
    "ft_traceroute": {"difficulty": "Moyen", "tech": "Traceroute, ICMP", "cv_value": "Réseau"},
    "ft_nmap": {"difficulty": "Dur", "tech": "Port scanning", "cv_value": "Sécu réseau"},
    "inception-of-things": {"difficulty": "Moyen", "tech": "K8s, Vagrant, ArgoCD", "cv_value": "Top DevOps/Cloud"},
    # AI
    "ft_linear_regression": {"difficulty": "Facile", "tech": "ML basics, Python", "cv_value": "Introduction ML"},
    "dslr": {"difficulty": "Moyen", "tech": "Logistic regression", "cv_value": "Data Science"},
    "multilayer-perceptron": {"difficulty": "Dur", "tech": "Neural network from scratch", "cv_value": "Deep Learning"},
    "expert-system": {"difficulty": "Moyen", "tech": "Inference engine", "cv_value": "AI classique"},
    # Web
    "camagru": {"difficulty": "Moyen", "tech": "PHP/JS fullstack", "cv_value": "Web classique"},
    "matcha": {"difficulty": "Dur", "tech": "Fullstack, realtime", "cv_value": "Web avancé"},
    "hypertube": {"difficulty": "Dur", "tech": "Streaming, API", "cv_value": "Web complexe"},
    "red-tetris": {"difficulty": "Moyen", "tech": "React, Socket.io", "cv_value": "Frontend moderne"},
}


# =============================================================
# ALGORITHME D'OPTIMISATION
# =============================================================

def calculer_gaps(data, rncp_name):
    """
    Calcule les gaps entre l'état actuel de l'étudiant et les requirements RNCP.
    Retourne un dict avec pour chaque tag : {required_xp, current_xp, gap_xp, required_count, current_count, gap_count}
    """
    reqs = RNCP_REQUIREMENTS[rncp_name]
    xp_par_tag = data.get("xp_par_tag", {})
    count_par_tag = data.get("count_par_tag", {})
    niveau = data.get("etudiant", {}).get("niveau", 0)

    gaps = {
        "level": {
            "current": niveau,
            "required": reqs["level"],
            "gap": max(0, reqs["level"] - niveau),
        },
        "tags": {}
    }

    # Tags communs (Group, Work, Suite) — seulement du count
    for tag, req in reqs["common"].items():
        current_count = count_par_tag.get(tag, 0)
        gaps["tags"][tag] = {
            "required_xp": 0,
            "current_xp": 0,
            "gap_xp": 0,
            "required_count": req["count"],
            "current_count": current_count,
            "gap_count": max(0, req["count"] - current_count),
        }

    # Tags de spécialisation (XP + count)
    for tag, req in reqs["specializations"].items():
        current_xp = xp_par_tag.get(tag, 0)
        current_count = count_par_tag.get(tag, 0)
        gaps["tags"][tag] = {
            "required_xp": req.get("xp", 0),
            "current_xp": current_xp,
            "gap_xp": max(0, req.get("xp", 0) - current_xp),
            "required_count": req["count"],
            "current_count": current_count,
            "gap_count": max(0, req["count"] - current_count),
        }

    return gaps


def trouver_projets_candidats(data, rncp_name):
    """
    Trouve tous les projets qui peuvent contribuer aux gaps du RNCP choisi.
    Exclut les projets déjà validés.
    """
    reqs = RNCP_REQUIREMENTS[rncp_name]
    tous_les_projets = data.get("tous_les_projets", {})
    projets_valides_slugs = {p["slug"] for p in data.get("projets_valides", [])}

    # Tags pertinents pour ce RNCP
    tags_pertinents = set(reqs["common"].keys()) | set(reqs["specializations"].keys())

    candidats = []
    for pid, projet in tous_les_projets.items():
        slug = projet.get("slug", "")
        tags = projet.get("tags", [])
        xp = projet.get("xp", 0)
        tags_xp_only = projet.get("tags_xp_only", [])

        # Normaliser le slug pour comparaison
        norm_slug = slug.lower().strip()
        for prefix in ["42cursus-", "[deprecated]-", "[deprecated] "]:
            if norm_slug.startswith(prefix):
                norm_slug = norm_slug[len(prefix):]

        # Exclure les projets Work — l'utilisateur les choisit lui-même
        if "Work" in tags and len([t for t in tags if t != "Work"]) == 0:
            continue

        # Vérifier si déjà validé
        deja_valide = False
        for vs in projets_valides_slugs:
            vs_norm = vs.lower().strip()
            for prefix in ["42cursus-", "[deprecated]-", "[deprecated] "]:
                if vs_norm.startswith(prefix):
                    vs_norm = vs_norm[len(prefix):]
            if norm_slug == vs_norm:
                deja_valide = True
                break

        if deja_valide:
            continue

        # Exclure les exams
        if projet.get("exam", False):
            continue
        if "exam" in slug.lower():
            continue

        # Garder seulement les projets qui ont au moins un tag pertinent
        tags_utiles = [t for t in tags if t in tags_pertinents]
        if not tags_utiles:
            continue

        # Calculer combien de tags RNCP ce projet couvre
        tags_count = []  # Tags qui comptent pour le count
        tags_xp = []     # Tags qui comptent pour l'XP

        for tag in tags_utiles:
            tags_xp.append(tag)
            if tag not in tags_xp_only:
                tags_count.append(tag)

        duration = PROJECT_DURATIONS.get(norm_slug, DEFAULT_DURATION)

        candidats.append({
            "id": pid,
            "name": projet.get("name", "?"),
            "slug": slug,
            "xp": xp,
            "tags": tags,
            "tags_utiles": tags_utiles,
            "tags_count": tags_count,
            "tags_xp": tags_xp,
            "nb_tags_utiles": len(tags_utiles),
            "description": PROJECT_DESCRIPTIONS.get(norm_slug, {}),
            "duration_weeks": duration,
        })

    return candidats


def fast_run(data, rncp_name):
    """
    🏎️ Fast Run — Chemin le plus court vers le diplôme.
    Priorité : projets multi-tags, puis ratio XP/difficulté.
    """
    gaps = calculer_gaps(data, rncp_name)
    candidats = trouver_projets_candidats(data, rncp_name)

    # Trier par : nombre de tags utiles (desc), puis XP (desc)
    candidats.sort(key=lambda p: (p["nb_tags_utiles"], p["xp"]), reverse=True)

    selectionnes = []
    gaps_restants = {tag: dict(info) for tag, info in gaps["tags"].items()}

    # Work est géré par l'utilisateur, on neutralise le gap
    if "Work" in gaps_restants:
        gaps_restants["Work"]["gap_count"] = 0
        gaps_restants["Work"]["gap_xp"] = 0

    # Tant qu'il reste des gaps à combler
    max_iter = 100
    iteration = 0
    while iteration < max_iter:
        iteration += 1

        # Vérifier s'il reste des gaps
        has_gap = False
        for tag, info in gaps_restants.items():
            if info["gap_xp"] > 0 or info["gap_count"] > 0:
                has_gap = True
                break
        if not has_gap:
            break

        # Trouver le meilleur candidat
        meilleur = None
        meilleur_score = -1

        for c in candidats:
            if c in selectionnes:
                continue

            score = 0
            for tag in c["tags_utiles"]:
                if tag in gaps_restants:
                    if gaps_restants[tag]["gap_xp"] > 0:
                        # Score basé sur combien ce projet comble le gap XP
                        score += min(c["xp"], gaps_restants[tag]["gap_xp"])
                    if gaps_restants[tag]["gap_count"] > 0 and tag in c["tags_count"]:
                        score += 10000  # Bonus fort pour combler un gap de count

            if score > meilleur_score:
                meilleur_score = score
                meilleur = c

        if not meilleur or meilleur_score <= 0:
            break

        selectionnes.append(meilleur)

        # Mettre à jour les gaps
        for tag in meilleur["tags_utiles"]:
            if tag in gaps_restants:
                gaps_restants[tag]["gap_xp"] = max(0, gaps_restants[tag]["gap_xp"] - meilleur["xp"])
                if tag in meilleur["tags_count"]:
                    gaps_restants[tag]["gap_count"] = max(0, gaps_restants[tag]["gap_count"] - 1)

    return selectionnes, gaps, gaps_restants


def opti_run(data, rncp_name, orientation="DevOps / Cloud"):
    """
    🎯 Opti Run — Diplôme + profil métier concret.
    Favorise les projets pertinents pour l'orientation choisie.
    """
    # Bonus par orientation métier
    ORIENTATION_BONUS = {
        "DevOps / Cloud": {
            "cloud-1": 50, "inception-of-things": 50, "taskmaster": 40,
            "ft_ping": 20, "ft_traceroute": 20, "ft_nmap": 30,
            "automaticdirectory": 30, "administrativedirectory": 30,
            "accessibledirectory": 25, "activediscovery": 25,
        },
        "Cybersécurité": {
            "darkly": 50, "snow-crash": 50, "boot2root": 50,
            "rainfall": 40, "override": 40, "ft_malcolm": 30,
            "ft_ssl_md5": 30, "woody-woodpacker": 40, "ft_shield": 35,
            "pestilence": 45, "famine": 40, "ft_nmap": 35,
        },
        "Intelligence Artificielle / Data Science": {
            "ft_linear_regression": 30, "dslr": 40,
            "multilayer-perceptron": 50, "expert-system": 35,
            "total-perspective-vortex": 40, "leaffliction": 35,
            "gomoku": 40, "learn2slither": 35,
        },
        "Développement Web": {
            "camagru": 30, "matcha": 45, "hypertube": 50,
            "red-tetris": 40, "music-room": 35, "darkly": 20,
            "tokenizer": 30, "tokenizeart": 30,
        },
        "Systèmes / Embarqué / Kernel": {
            "malloc": 50, "nm": 35, "libasm": 40, "strace": 45,
            "little-penguin-1": 50, "kfs-1": 50, "kfs-2": 50,
            "matt-daemon": 40, "gbmu": 45, "taskmaster": 35,
        },
    }

    bonus = ORIENTATION_BONUS.get(orientation, {})

    gaps = calculer_gaps(data, rncp_name)
    candidats = trouver_projets_candidats(data, rncp_name)

    # Ajouter le score d'orientation à chaque candidat
    for c in candidats:
        norm_slug = c["slug"].lower().strip()
        for prefix in ["42cursus-", "[deprecated]-"]:
            if norm_slug.startswith(prefix):
                norm_slug = norm_slug[len(prefix):]
        c["orientation_score"] = bonus.get(norm_slug, 0)

    # Trier par : orientation_score (desc), nb_tags (desc), xp (desc)
    candidats.sort(key=lambda p: (p["orientation_score"], p["nb_tags_utiles"], p["xp"]), reverse=True)

    selectionnes = []
    gaps_restants = {tag: dict(info) for tag, info in gaps["tags"].items()}

    # Work est géré par l'utilisateur, on neutralise le gap
    if "Work" in gaps_restants:
        gaps_restants["Work"]["gap_count"] = 0
        gaps_restants["Work"]["gap_xp"] = 0

    max_iter = 100
    iteration = 0
    while iteration < max_iter:
        iteration += 1

        has_gap = False
        for tag, info in gaps_restants.items():
            if info["gap_xp"] > 0 or info["gap_count"] > 0:
                has_gap = True
                break
        if not has_gap:
            break

        meilleur = None
        meilleur_score = -1

        for c in candidats:
            if c in selectionnes:
                continue

            score = c["orientation_score"] * 100  # Pondérer l'orientation
            for tag in c["tags_utiles"]:
                if tag in gaps_restants:
                    if gaps_restants[tag]["gap_xp"] > 0:
                        score += min(c["xp"], gaps_restants[tag]["gap_xp"])
                    if gaps_restants[tag]["gap_count"] > 0 and tag in c["tags_count"]:
                        score += 10000

            if score > meilleur_score:
                meilleur_score = score
                meilleur = c

        if not meilleur or meilleur_score <= 0:
            break

        selectionnes.append(meilleur)

        for tag in meilleur["tags_utiles"]:
            if tag in gaps_restants:
                gaps_restants[tag]["gap_xp"] = max(0, gaps_restants[tag]["gap_xp"] - meilleur["xp"])
                if tag in meilleur["tags_count"]:
                    gaps_restants[tag]["gap_count"] = max(0, gaps_restants[tag]["gap_count"] - 1)

    return selectionnes, gaps, gaps_restants


def i_have_time_run(data, rncp_name):
    """
    🏆 I Have Time Run — Profil le plus puissant possible.
    Prend les projets les plus formateurs et impressionnants.
    """
    # Score de "puissance" de chaque projet
    POWER_SCORES = {
        "kfs-1": 100, "kfs-2": 100, "malloc": 90, "strace": 85,
        "little-penguin-1": 80, "boot2root": 85, "darkly": 70,
        "snow-crash": 65, "rainfall": 80, "override": 80,
        "ft_ssl_md5": 60, "pestilence": 95, "famine": 85,
        "woody-woodpacker": 80, "ft_shield": 75, "matt-daemon": 70,
        "nm": 60, "libasm": 65, "ft_nmap": 70, "cloud-1": 75,
        "inception-of-things": 80, "taskmaster": 65,
        "multilayer-perceptron": 85, "expert-system": 60,
        "dslr": 55, "gomoku": 70, "ft_linear_regression": 40,
        "hypertube": 75, "matcha": 65, "red-tetris": 55,
        "camagru": 45, "gbmu": 90, "ft_ping": 40,
        "ft_traceroute": 40, "ft_malcolm": 50,
        "automaticdirectory": 55, "administrativedirectory": 55,
    }

    gaps = calculer_gaps(data, rncp_name)
    candidats = trouver_projets_candidats(data, rncp_name)

    for c in candidats:
        norm_slug = c["slug"].lower().strip()
        for prefix in ["42cursus-", "[deprecated]-"]:
            if norm_slug.startswith(prefix):
                norm_slug = norm_slug[len(prefix):]
        c["power_score"] = POWER_SCORES.get(norm_slug, 20)

    # Trier par power_score desc
    candidats.sort(key=lambda p: (p["power_score"], p["nb_tags_utiles"], p["xp"]), reverse=True)

    selectionnes = []
    gaps_restants = {tag: dict(info) for tag, info in gaps["tags"].items()}

    # Work est géré par l'utilisateur, on neutralise le gap
    if "Work" in gaps_restants:
        gaps_restants["Work"]["gap_count"] = 0
        gaps_restants["Work"]["gap_xp"] = 0

    # Prendre plus de projets que nécessaire pour un profil solide
    max_iter = 150
    iteration = 0
    while iteration < max_iter:
        iteration += 1

        has_gap = False
        for tag, info in gaps_restants.items():
            if info["gap_xp"] > 0 or info["gap_count"] > 0:
                has_gap = True
                break
        if not has_gap:
            break

        meilleur = None
        meilleur_score = -1

        for c in candidats:
            if c in selectionnes:
                continue

            score = c["power_score"] * 50
            for tag in c["tags_utiles"]:
                if tag in gaps_restants:
                    if gaps_restants[tag]["gap_xp"] > 0:
                        score += min(c["xp"], gaps_restants[tag]["gap_xp"])
                    if gaps_restants[tag]["gap_count"] > 0 and tag in c["tags_count"]:
                        score += 10000

            if score > meilleur_score:
                meilleur_score = score
                meilleur = c

        if not meilleur or meilleur_score <= 0:
            break

        selectionnes.append(meilleur)

        for tag in meilleur["tags_utiles"]:
            if tag in gaps_restants:
                gaps_restants[tag]["gap_xp"] = max(0, gaps_restants[tag]["gap_xp"] - meilleur["xp"])
                if tag in meilleur["tags_count"]:
                    gaps_restants[tag]["gap_count"] = max(0, gaps_restants[tag]["gap_count"] - 1)

    return selectionnes, gaps, gaps_restants


# =============================================================
# ROUTES FLASK
# =============================================================

@app.route("/")
def index():
    """Page principale."""
    return render_template("index.html")


@app.route("/api/work-options")
def api_work_options():
    """Retourne les options Work disponibles."""
    return jsonify(WORK_OPTIONS)


@app.route("/api/dashboard")
def api_dashboard():
    """Retourne l'état actuel de l'étudiant pour le dashboard."""
    data = charger_donnees()
    etudiant = data.get("etudiant", {})
    xp_par_tag = data.get("xp_par_tag", {})
    count_par_tag = data.get("count_par_tag", {})
    projets_valides = data.get("projets_valides", [])

    # Calculer la progression pour chaque RNCP
    progressions = {}
    for rncp_name, reqs in RNCP_REQUIREMENTS.items():
        conditions = []
        total_conditions = 0
        conditions_ok = 0

        # Level
        level_ok = etudiant.get("niveau", 0) >= reqs["level"]
        conditions.append({
            "label": f"Level {etudiant.get('niveau', 0):.2f} / {reqs['level']}",
            "ok": level_ok,
            "type": "level",
            "current": etudiant.get("niveau", 0),
            "required": reqs["level"],
            "percent": min(100, int(etudiant.get("niveau", 0) / reqs["level"] * 100)),
        })
        total_conditions += 1
        if level_ok:
            conditions_ok += 1

        # Common tags
        for tag, req in reqs["common"].items():
            current = count_par_tag.get(tag, 0)
            ok = current >= req["count"]
            conditions.append({
                "label": f"{tag}: {current} / {req['count']} projets",
                "ok": ok,
                "type": "count",
                "tag": tag,
                "current": current,
                "required": req["count"],
                "percent": min(100, int(current / req["count"] * 100)) if req["count"] > 0 else 100,
            })
            total_conditions += 1
            if ok:
                conditions_ok += 1

        # Specialization tags
        for tag, req in reqs["specializations"].items():
            current_xp = xp_par_tag.get(tag, 0)
            current_count = count_par_tag.get(tag, 0)

            xp_ok = current_xp >= req["xp"]
            conditions.append({
                "label": f"{tag}: {current_xp:,} / {req['xp']:,} XP",
                "ok": xp_ok,
                "type": "xp",
                "tag": tag,
                "current": current_xp,
                "required": req["xp"],
                "percent": min(100, int(current_xp / req["xp"] * 100)) if req["xp"] > 0 else 100,
            })
            total_conditions += 1
            if xp_ok:
                conditions_ok += 1

            count_ok = current_count >= req["count"]
            conditions.append({
                "label": f"{tag}: {current_count} / {req['count']} projets",
                "ok": count_ok,
                "type": "count",
                "tag": tag,
                "current": current_count,
                "required": req["count"],
                "percent": min(100, int(current_count / req["count"] * 100)) if req["count"] > 0 else 100,
            })
            total_conditions += 1
            if count_ok:
                conditions_ok += 1

        progressions[rncp_name] = {
            "conditions": conditions,
            "total": total_conditions,
            "ok": conditions_ok,
            "percent": int(conditions_ok / total_conditions * 100) if total_conditions > 0 else 0,
        }

    return jsonify({
        "etudiant": etudiant,
        "projets_valides": len(projets_valides),
        "xp_par_tag": xp_par_tag,
        "count_par_tag": count_par_tag,
        "progressions": progressions,
    })


@app.route("/api/plan", methods=["POST"])
def api_plan():
    """Calcule le plan de route selon le RNCP et le mode choisis."""
    data = charger_donnees()
    body = request.json or {}
    rncp_name = body.get("rncp", "RNCP 7 - Option 1")
    mode = body.get("mode", "fast")
    orientation = body.get("orientation", "DevOps / Cloud")
    work_choice_id = body.get("work_choice", "2x-stage-6mois")

    if rncp_name not in RNCP_REQUIREMENTS:
        return jsonify({"error": f"RNCP inconnu: {rncp_name}"}), 400

    # Trouver le choix Work de l'utilisateur
    work_choice = None
    for wo in WORK_OPTIONS:
        if wo["id"] == work_choice_id:
            work_choice = wo
            break
    if not work_choice:
        work_choice = WORK_OPTIONS[0]  # fallback

    # Exécuter l'algorithme
    if mode == "fast":
        selectionnes, gaps, gaps_restants = fast_run(data, rncp_name)
    elif mode == "opti":
        selectionnes, gaps, gaps_restants = opti_run(data, rncp_name, orientation)
    elif mode == "iht":
        selectionnes, gaps, gaps_restants = i_have_time_run(data, rncp_name)
    else:
        return jsonify({"error": f"Mode inconnu: {mode}"}), 400

    # --- Intégrer le choix Work dans le plan ---
    work_projects = []
    work_duration_weeks = 0
    work_xp_total = 0
    work_count_contribution = work_choice.get("work_count", len(work_choice["projects"]))

    for wp in work_choice["projects"]:
        work_projects.append({
            "name": wp["name"],
            "slug": wp["slug"],
            "xp": wp["xp"],
            "tags": ["Work"],
            "tags_count": ["Work"],
            "nb_tags": 1,
            "difficulty": "—",
            "tech": f"{wp['duration_weeks'] // 4} mois",
            "cv_value": "Expérience pro",
            "is_multi_tag": False,
            "is_work": True,
            "duration_weeks": wp["duration_weeks"],
        })
        work_duration_weeks += wp["duration_weeks"]
        work_xp_total += wp["xp"]

    # Calculer le total XP par tag après les projets recommandés
    xp_par_tag = data.get("xp_par_tag", {})
    count_par_tag = data.get("count_par_tag", {})
    simulation_xp = dict(xp_par_tag)
    simulation_count = dict(count_par_tag)
    total_xp_plan = work_xp_total
    total_duration_weeks = work_duration_weeks

    # Ajouter Work au simulation
    simulation_xp["Work"] = simulation_xp.get("Work", 0) + work_xp_total
    simulation_count["Work"] = simulation_count.get("Work", 0) + work_count_contribution

    for p in selectionnes:
        total_xp_plan += p.get("xp", 0)
        total_duration_weeks += p.get("duration_weeks", DEFAULT_DURATION)
        for tag in p.get("tags_utiles", []):
            simulation_xp[tag] = simulation_xp.get(tag, 0) + p.get("xp", 0)
            if tag in p.get("tags_count", []):
                simulation_count[tag] = simulation_count.get(tag, 0) + 1

    # Vérifier si toutes les conditions sont couvertes après simulation
    reqs = RNCP_REQUIREMENTS[rncp_name]
    simulation_conditions = []
    all_ok = True

    for tag, req in {**reqs["common"], **reqs["specializations"]}.items():
        if "xp" in req:
            sim_xp = simulation_xp.get(tag, 0)
            ok = sim_xp >= req["xp"]
            simulation_conditions.append({
                "tag": tag, "type": "xp",
                "current": sim_xp, "required": req["xp"], "ok": ok
            })
            if not ok:
                all_ok = False
        sim_count = simulation_count.get(tag, 0)
        ok = sim_count >= req["count"]
        simulation_conditions.append({
            "tag": tag, "type": "count",
            "current": sim_count, "required": req["count"], "ok": ok
        })
        if not ok:
            all_ok = False

    # Formater les projets pour le frontend
    projets_plan = []
    for p in selectionnes:
        desc = p.get("description", {})
        duration = p.get("duration_weeks", DEFAULT_DURATION)
        projets_plan.append({
            "name": p["name"],
            "slug": p["slug"],
            "xp": p["xp"],
            "tags": p["tags_utiles"],
            "tags_count": p["tags_count"],
            "nb_tags": p["nb_tags_utiles"],
            "difficulty": desc.get("difficulty", "—"),
            "tech": desc.get("tech", "—"),
            "cv_value": desc.get("cv_value", "—"),
            "is_multi_tag": p["nb_tags_utiles"] >= 2,
            "duration_weeks": duration,
        })

    # Durée totale formatée
    total_months = round(total_duration_weeks / 4.33)
    if total_months >= 12:
        duration_label = f"{total_months // 12} an{'s' if total_months // 12 > 1 else ''} {total_months % 12} mois" if total_months % 12 else f"{total_months // 12} an{'s' if total_months // 12 > 1 else ''}"
    else:
        duration_label = f"{total_months} mois"

    return jsonify({
        "rncp": rncp_name,
        "mode": mode,
        "orientation": orientation if mode == "opti" else None,
        "work_choice": {"id": work_choice["id"], "label": work_choice["label"]},
        "work_projects": work_projects,
        "projets": projets_plan,
        "nb_projets": len(projets_plan),
        "total_xp": total_xp_plan,
        "total_duration_weeks": total_duration_weeks,
        "total_duration_label": duration_label,
        "simulation": simulation_conditions,
        "all_conditions_met": all_ok,
        "gaps_initiaux": {tag: info for tag, info in gaps["tags"].items()},
    })


# =============================================================
# LANCEMENT
# =============================================================

if __name__ == "__main__":
    print("")
    print("=" * 60)
    print("🎮 42 RNCP PathFinder — App Web")
    print("=" * 60)
    print("   → Ouvre http://localhost:5000 dans ton navigateur")
    print("=" * 60)
    print("")
    app.run(debug=True, host="0.0.0.0", port=5000)
