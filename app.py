#!/usr/bin/env python3
"""
42 RNCP PathFinder -- Phase 2 : Application Web
===================================================

Lance avec : python3 app.py
Ouvre : http://localhost:5000
"""

from flask import Flask, render_template, jsonify, request, send_from_directory, session, redirect
from urllib.parse import urlencode
import hmac
import json
import os
import secrets
import sys
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "templates"),
    static_folder=os.path.join(BASE_DIR, "static"),
)

# Cle des cookies de session (connexion intra) : SECRET_KEY si elle est reglee,
# sinon une cle tiree au demarrage (les connexions sont oubliees a chaque relance)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.config.update(SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_HTTPONLY=True)

# =============================================================
# CHARGEMENT DES DONNEES
# =============================================================

def charger_donnees():
    """Charge data.json et retourne les donnees."""
    try:
        data_path = os.path.join(BASE_DIR, "data", "data.json")
        with open(data_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        print("data/data.json introuvable ! Lance d'abord scripts/fetch_data.py puis scripts/patch_tags.py")
        return None


def _no_data():
    return jsonify({"error": "data.json introuvable (API 42 non synchronisee)"}), 503


# =============================================================
# RNCP REQUIREMENTS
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
# DUREES ESTIMEES (en semaines)
# =============================================================

PROJECT_DURATIONS = {
    # Work experiences (durees fixes)
    "work-experience-i": 26,
    "work-experience-ii": 26,
    "startup-experience": 26,
    "apprenticeship-i": 52,
    "apprentissage-1-an": 52,
    "apprentissage-2-ans-2eme-annee": 104,
    "fr-apprentissage-rncp-7-1-an": 52,
    "fr-apprentissage-rncp-7-2-ans": 104,
    "fr-alternance-rncp6-1-an": 52,
    "fr-alternance-rncp6-2-ans": 104,
    "fr-alternance-rncp7-1-an": 52,
    "fr-alternance-rncp7-2-ans": 104,
    # Gros projets (8-10 semaines)
    "kfs-1": 8, "kfs-2": 8, "kfs-3": 10, "kfs-4": 10, "kfs-5": 10,
    "kfs-6": 10, "kfs-7": 10, "kfs-8": 8, "kfs-9": 8, "kfs-x": 10,
    "gbmu": 8, "zappy": 6, "42sh": 6, "doom-nukem": 6, "rt": 6,
    "bomberman": 6, "override": 6, "rainfall": 4,
    # Projets moyens (3-5 semaines)
    "hypertube": 4, "matcha": 4, "red-tetris": 3, "music-room": 4,
    "boot2root": 3, "pestilence": 5, "famine": 4, "ft_shield": 4,
    "woody-woodpacker": 3, "ft_nmap": 3, "ft_ssl_md5": 3,
    "malloc": 4, "strace": 3, "nm": 3, "matt-daemon": 3,
    "inception-of-things": 3, "cloud-1": 3, "taskmaster": 3,
    "multilayer-perceptron": 4, "gomoku": 4, "expert-system": 3,
    "little-penguin-1": 3, "libasm": 2, "nibbler": 3, "swingy": 3,
    "fix-me": 3, "swifty-proteins": 3, "open-project": 6,
    "cow-neck-tid": 5, "leaffliction": 4, "learn2slither": 3,
    "bgp-at-doors-of-autonomous-systems-is-simple": 4,
    "ready-set-boole": 2, "matrix": 2,
    # Petits projets (1-2 semaines)
    "snow-crash": 2, "darkly": 2, "ft_malcolm": 2, "ft_ping": 2,
    "ft_traceroute": 2, "ft_linear_regression": 1, "dslr": 2,
    "camagru": 3, "ft_linux": 2, "ft_script": 1, "ft_select": 2,
    "avaj-launcher": 1, "ft_hangouts": 2, "swifty-companion": 2,
    "ft_turing": 2, "ft_ality": 2, "h42n42": 2, "humangl": 2,
    "total-perspective-vortex": 2, "lem-ipc": 2,
    # Piscines et modules
    "piscine-ocaml": 2, "python-4-dod": 1, "data-science-4": 1,
    "cybersecurity-vaccine-web": 1, "cybersecurity-arachnida-web": 1,
    "cybersecurity-ft_otp-otp": 1, "cybersecurity-ft_onion-web": 1,
    "cybersecurity-reverse-me-rev": 1, "cybersecurity-stockholm-malware": 1,
    "cybersecurity-inquisitor-network": 1,
    "ror-3-final": 3, "django-3-final": 3, "symfony-3-final": 3,
    "piscine-ruby-on-rails": 2, "piscine-python-django": 2, "piscine-php-symfony": 2,
    "krpsim": 3, "n-puzzle": 3, "rubik": 2,
}

DEFAULT_DURATION = 3  # semaines par defaut si pas dans le dict

# Options Work pour le selecteur frontend
WORK_OPTIONS = [
    {
        "id": "2x-stage-6mois",
        "label": "2x Stage 6 mois",
        "description": "Le plus rapide : 2 stages de 6 mois (Work Experience I + II)",
        "icon": ">>",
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
        "icon": ">>",
        "projects": [
            {"slug": "fr-alternance-rncp7-1-an", "name": "Alternance RNCP 7 - 1 an", "xp": 90000, "duration_weeks": 52},
            {"slug": "work-experience-i", "name": "Work Experience I", "xp": 42000, "duration_weeks": 26},
        ],
        "total_duration_months": 18,
    },
    {
        "id": "alternance-2ans",
        "label": "Alternance 2 ans",
        "description": "Alternance 2 ans -- compte pour 2 Work d'un coup",
        "icon": ">>",
        "projects": [
            {"slug": "fr-alternance-rncp7-2-ans", "name": "Alternance RNCP 7 - 2 ans", "xp": 180000, "duration_weeks": 104},
        ],
        "total_duration_months": 24,
        "work_count": 2,
    },
    {
        "id": "startup",
        "label": "Startup Experience + Stage 6 mois",
        "description": "Creer ta boite ou rejoindre une startup + un stage",
        "icon": ">>",
        "projects": [
            {"slug": "startup-experience", "name": "Startup Experience", "xp": 63000, "duration_weeks": 26},
            {"slug": "work-experience-i", "name": "Work Experience I", "xp": 42000, "duration_weeks": 26},
        ],
        "total_duration_months": 12,
    },
]


# =============================================================
# DESCRIPTIONS DES PROJETS — Complet par orientation metier
# =============================================================

PROJECT_DESCRIPTIONS = {
    # ===== SECURITY =====
    "snow-crash": {"difficulty": "Moyen", "tech": "Reverse eng., exploits", "cv_value": "Tres bon pour Cybersecurite"},
    "darkly": {"difficulty": "Moyen", "tech": "Web exploits, SQL injection", "cv_value": "Classique secu web"},
    "boot2root": {"difficulty": "Dur", "tech": "Pentest complet", "cv_value": "Impressionnant en secu"},
    "rainfall": {"difficulty": "Dur", "tech": "Buffer overflow, ASM", "cv_value": "Secu bas niveau"},
    "override": {"difficulty": "Tres dur", "tech": "Format string, ROP", "cv_value": "Secu avancee + Suite"},
    "ft_malcolm": {"difficulty": "Facile", "tech": "ARP spoofing, reseau", "cv_value": "Bon pour DevOps/Reseau"},
    "ft_ssl_md5": {"difficulty": "Moyen", "tech": "Crypto, hashing", "cv_value": "Crypto appliquee"},
    "woody-woodpacker": {"difficulty": "Dur", "tech": "ELF packing, ASM", "cv_value": "Impressionnant en secu"},
    "pestilence": {"difficulty": "Tres dur", "tech": "Virus polymorphe", "cv_value": "Elite secu + Suite"},
    "famine": {"difficulty": "Dur", "tech": "Virus ELF", "cv_value": "Elite secu"},
    "ft_shield": {"difficulty": "Dur", "tech": "Daemon securise", "cv_value": "Secu systeme"},
    # ===== UNIX & KERNEL =====
    "malloc": {"difficulty": "Dur", "tech": "Memory management", "cv_value": "Fondamental systeme"},
    "nm": {"difficulty": "Moyen", "tech": "ELF parsing", "cv_value": "Comprehension binaires"},
    "libasm": {"difficulty": "Moyen", "tech": "x86_64 Assembly", "cv_value": "Tres rare et valorise"},
    "strace": {"difficulty": "Dur", "tech": "ptrace, syscalls", "cv_value": "Debug systeme avance"},
    "little-penguin-1": {"difficulty": "Moyen", "tech": "Linux kernel module", "cv_value": "Kernel dev"},
    "kfs-1": {"difficulty": "Tres dur", "tech": "Kernel from scratch", "cv_value": "Exceptionnel"},
    "kfs-2": {"difficulty": "Tres dur", "tech": "GDT, paging kernel", "cv_value": "Exceptionnel + Suite"},
    "kfs-3": {"difficulty": "Tres dur", "tech": "Memory management kernel", "cv_value": "Exceptionnel"},
    "taskmaster": {"difficulty": "Moyen", "tech": "Process manager", "cv_value": "Bon pour DevOps"},
    "matt-daemon": {"difficulty": "Dur", "tech": "Daemon, sockets", "cv_value": "Systeme avance"},
    "gbmu": {"difficulty": "Tres dur", "tech": "Emulateur Game Boy", "cv_value": "Systeme embarque elite"},
    "zappy": {"difficulty": "Dur", "tech": "Serveur + client + IA", "cv_value": "Projet complet systeme"},
    "ft_linux": {"difficulty": "Facile", "tech": "Linux From Scratch", "cv_value": "Comprehension OS"},
    "ft_script": {"difficulty": "Facile", "tech": "Scripting systeme", "cv_value": "Admin systeme"},
    "ft_select": {"difficulty": "Moyen", "tech": "Terminal, select()", "cv_value": "Programmation systeme"},
    "lem-ipc": {"difficulty": "Moyen", "tech": "IPC, shared memory", "cv_value": "Communication inter-process"},
    # ===== SYSADMIN =====
    "cloud-1": {"difficulty": "Moyen", "tech": "Docker, K8s, cloud", "cv_value": "Essentiel DevOps/Cloud"},
    "ft_ping": {"difficulty": "Moyen", "tech": "ICMP, raw sockets", "cv_value": "Reseau bas niveau"},
    "ft_traceroute": {"difficulty": "Moyen", "tech": "Traceroute, ICMP", "cv_value": "Reseau"},
    "ft_nmap": {"difficulty": "Dur", "tech": "Port scanning", "cv_value": "Secu reseau"},
    "inception-of-things": {"difficulty": "Moyen", "tech": "K8s, Vagrant, ArgoCD", "cv_value": "Top DevOps/Cloud + Suite"},
    "bgp-at-doors-of-autonomous-systems-is-simple": {"difficulty": "Dur", "tech": "BGP, routage", "cv_value": "Reseau avance + Suite"},
    # ===== AI =====
    "ft_linear_regression": {"difficulty": "Facile", "tech": "ML basics, Python", "cv_value": "Introduction ML"},
    "dslr": {"difficulty": "Moyen", "tech": "Logistic regression", "cv_value": "Data Science"},
    "multilayer-perceptron": {"difficulty": "Dur", "tech": "Neural network from scratch", "cv_value": "Deep Learning"},
    "expert-system": {"difficulty": "Moyen", "tech": "Inference engine", "cv_value": "AI classique"},
    "gomoku": {"difficulty": "Dur", "tech": "Min-max, alpha-beta", "cv_value": "Game AI impressionnant"},
    "total-perspective-vortex": {"difficulty": "Moyen", "tech": "PCA, dimensionality reduction", "cv_value": "Data Science + Suite"},
    "leaffliction": {"difficulty": "Moyen", "tech": "CNN, image classification", "cv_value": "Computer Vision"},
    "cow-neck-tid": {"difficulty": "Dur", "tech": "Traitement signal/data", "cv_value": "Data Engineering"},
    "learn2slither": {"difficulty": "Moyen", "tech": "Reinforcement learning", "cv_value": "RL applique"},
    "krpsim": {"difficulty": "Moyen", "tech": "Optimisation, simulation", "cv_value": "Recherche operationnelle"},
    "ready-set-boole": {"difficulty": "Moyen", "tech": "Logique booleenne, SAT", "cv_value": "Fondements maths/IA"},
    "matrix": {"difficulty": "Moyen", "tech": "Algebre lineaire", "cv_value": "Fondements maths/ML"},
    "python-4-dod": {"difficulty": "Moyen", "tech": "Python avance, decorateurs", "cv_value": "Python pro"},
    "data-science-4": {"difficulty": "Moyen", "tech": "Data pipeline complet", "cv_value": "Data Engineering"},
    # ===== WEB =====
    "camagru": {"difficulty": "Moyen", "tech": "PHP/JS fullstack", "cv_value": "Web classique"},
    "matcha": {"difficulty": "Dur", "tech": "Fullstack, realtime", "cv_value": "Web avance"},
    "hypertube": {"difficulty": "Dur", "tech": "Streaming, API", "cv_value": "Web complexe"},
    "red-tetris": {"difficulty": "Moyen", "tech": "React, Socket.io", "cv_value": "Frontend moderne"},
    "music-room": {"difficulty": "Dur", "tech": "Fullstack + Mobile", "cv_value": "Web + Mobile complet"},
    "h42n42": {"difficulty": "Moyen", "tech": "Haskell, fullstack", "cv_value": "Web + Functional"},
    "ror-3-final": {"difficulty": "Moyen", "tech": "Ruby on Rails", "cv_value": "Backend Rails"},
    "django-3-final": {"difficulty": "Moyen", "tech": "Python Django", "cv_value": "Backend Django"},
    "symfony-3-final": {"difficulty": "Moyen", "tech": "PHP Symfony", "cv_value": "Backend Symfony"},
    # ===== MOBILE =====
    "ft_hangouts": {"difficulty": "Moyen", "tech": "Android/Kotlin", "cv_value": "Dev mobile Android"},
    "swifty-companion": {"difficulty": "Moyen", "tech": "Swift, API 42", "cv_value": "Dev mobile iOS"},
    "swifty-proteins": {"difficulty": "Dur", "tech": "Swift, 3D rendering", "cv_value": "iOS avance"},
    # ===== OOP =====
    "avaj-launcher": {"difficulty": "Facile", "tech": "Java, design patterns", "cv_value": "OOP fondamental"},
    "swingy": {"difficulty": "Moyen", "tech": "Java, MVC, Swing", "cv_value": "Architecture MVC"},
    "fix-me": {"difficulty": "Dur", "tech": "Java, protocole FIX", "cv_value": "Finance tech"},
    "nibbler": {"difficulty": "Moyen", "tech": "C++, libs dynamiques", "cv_value": "C++ avance"},
    "bomberman": {"difficulty": "Dur", "tech": "C++, game engine", "cv_value": "Game dev C++"},
    # ===== FUNCTIONAL =====
    "ft_turing": {"difficulty": "Moyen", "tech": "Machine de Turing, OCaml/Haskell", "cv_value": "Theorie CS"},
    "ft_ality": {"difficulty": "Moyen", "tech": "Automates, parseur", "cv_value": "Theorie des langages"},
    "piscine-ocaml": {"difficulty": "Moyen", "tech": "OCaml complet", "cv_value": "Programmation fonctionnelle"},
    # ===== COMMON =====
    "humangl": {"difficulty": "Moyen", "tech": "OpenGL, animation", "cv_value": "Graphisme 3D + Suite"},
    "open-project": {"difficulty": "Variable", "tech": "Projet libre", "cv_value": "Initiative personnelle"},
}


# =============================================================
# PROJETS "MOST WORTH" PAR ORIENTATION METIER
# =============================================================
# Classement des projets les plus rentables par corps de metier,
# tenant compte du ratio XP/temps, multi-tags, valeur CV, et
# pertinence technique pour le marche du travail 2025-2026.

BEST_PROJECTS_BY_ORIENTATION = {
    "DevOps / Cloud": {
        "tier_s": [  # Absolument incontournables
            ("inception-of-things", "K8s + Vagrant + ArgoCD. SUITE + GROUP + SYSADMIN. Le projet DevOps ultime de 42."),
            ("cloud-1", "Docker + K8s + deploiement cloud. GROUP + SYSADMIN. Essentiel."),
            ("taskmaster", "Process manager. GROUP + UNIX + SYSADMIN + IMPERATIVE. 4 tags d'un coup !"),
        ],
        "tier_a": [  # Tres bons choix
            ("ft_nmap", "Port scanning reseau. GROUP + SYSADMIN. Secu reseau valorise en DevOps."),
            ("bgp-at-doors-of-autonomous-systems-is-simple", "BGP routing. GROUP + SUITE + SYSADMIN. Reseau avance."),
            ("ft_ping", "ICMP bas niveau. SYSADMIN. Rapide a faire, comprehension reseau."),
            ("ft_traceroute", "Traceroute. SYSADMIN. Rapide, bon complement ft_ping."),
        ],
        "tier_b": [  # Bons choix si besoin de plus
            ("darkly", "Web exploits. 6 tags ! GROUP+SECURITY+WEB+IMPERATIVE+OOP. Le roi du multi-tag."),
            ("snow-crash", "CTF-style. GROUP+SECURITY+IMPERATIVE. Secu pour DevSecOps."),
            ("matt-daemon", "Daemon C. GROUP+UNIX+IMPERATIVE. Comprehension systeme."),
        ],
    },
    "Cybersecurite": {
        "tier_s": [
            ("override", "Format string + ROP. GROUP+SUITE+SECURITY+IMPERATIVE. 35700 XP !"),
            ("rainfall", "Buffer overflow. GROUP+SECURITY+IMPERATIVE. 25200 XP. Classique secu."),
            ("boot2root", "Pentest complet. GROUP+SECURITY+IMPERATIVE. Tres impressionnant."),
        ],
        "tier_a": [
            ("pestilence", "Virus polymorphe. GROUP+SUITE+SECURITY+IMPERATIVE. Elite."),
            ("darkly", "Web exploits. 6 tags. GROUP+SECURITY+WEB+IMPERATIVE+OOP."),
            ("snow-crash", "CTF exploits. GROUP+SECURITY+IMPERATIVE. Bon ratio XP/temps."),
            ("woody-woodpacker", "ELF packing. GROUP+SECURITY+IMPERATIVE. Impressionnant."),
            ("famine", "Virus ELF. GROUP+SECURITY+IMPERATIVE. Secu avancee."),
        ],
        "tier_b": [
            ("ft_shield", "Daemon securise. GROUP+SECURITY+IMPERATIVE."),
            ("ft_ssl_md5", "Crypto. SECURITY+IMPERATIVE. Hashing from scratch."),
            ("ft_malcolm", "ARP spoofing. SECURITY+IMPERATIVE. Rapide a faire."),
            ("ft_nmap", "Port scanning. GROUP+SYSADMIN. Utile pour la secu reseau."),
        ],
    },
    "Intelligence Artificielle / Data Science": {
        "tier_s": [
            ("gomoku", "Game AI min-max. GROUP+AI. 25200 XP. Impressionnant."),
            ("multilayer-perceptron", "Neural network from scratch. AI. Deep learning."),
            ("total-perspective-vortex", "PCA + ML. SUITE+AI. Suite = bonus RNCP."),
        ],
        "tier_a": [
            ("expert-system", "Moteur inference. GROUP+AI. IA classique."),
            ("dslr", "Logistic regression. GROUP+AI. Data science."),
            ("leaffliction", "CNN image classif. GROUP+AI. Computer vision."),
            ("cow-neck-tid", "Data engineering. GROUP+AI. 20000 XP."),
            ("krpsim", "Optimisation. GROUP+AI. Recherche operationnelle."),
        ],
        "tier_b": [
            ("ft_linear_regression", "ML basics. AI. Rapide, 1 semaine."),
            ("learn2slither", "Reinforcement learning. AI. RL applique."),
            ("ready-set-boole", "Logique, SAT. AI. Fondements maths."),
            ("matrix", "Algebre lineaire. AI. Fondements ML."),
            ("data-science-4", "Pipeline data. AI. Data engineering."),
        ],
    },
    "Developpement Web": {
        "tier_s": [
            ("hypertube", "Streaming fullstack. GROUP+WEB+WEB-DB+OOP. 15750 XP. 4 tags !"),
            ("music-room", "Web+Mobile fullstack. GROUP+WEB+WEB-DB+MOBILE. 25200 XP. 4 tags !"),
            ("matcha", "Dating app fullstack. GROUP+WEB+WEB-DB+OOP. 4 tags, tres complet."),
        ],
        "tier_a": [
            ("red-tetris", "React+Socket.io. GROUP+WEB+WEB-DB+OOP. Frontend moderne."),
            ("darkly", "Web exploits. 6 tags. Secu web indispensable."),
            ("h42n42", "Haskell web. WEB+WEB-DB+FUNCTIONAL+OOP. 4 tags !"),
            ("camagru", "PHP fullstack. WEB+WEB-DB+OOP. Rapide a faire."),
        ],
        "tier_b": [
            ("django-3-final", "Python Django. WEB+WEB-DB+OOP. Backend Python."),
            ("ror-3-final", "Ruby on Rails. WEB+WEB-DB+OOP. Backend Rails."),
            ("symfony-3-final", "PHP Symfony. WEB+WEB-DB+OOP. Backend PHP."),
        ],
    },
    "Systemes / Embarque / Kernel": {
        "tier_s": [
            ("gbmu", "Emulateur Game Boy. GROUP+UNIX+IMPERATIVE. 31500 XP. Elite."),
            ("kfs-1", "Kernel from scratch. GROUP+UNIX+IMPERATIVE. Exceptionnel."),
            ("kfs-2", "Kernel paging. GROUP+SUITE+UNIX+IMPERATIVE. Suite en plus !"),
            ("zappy", "Serveur+client+IA. GROUP+UNIX+IMPERATIVE. 25200 XP."),
        ],
        "tier_a": [
            ("malloc", "Memory management. UNIX+IMPERATIVE. Fondamental."),
            ("strace", "ptrace syscalls. UNIX+IMPERATIVE. Debug avance."),
            ("little-penguin-1", "Linux kernel module. UNIX+IMPERATIVE. Kernel dev."),
            ("matt-daemon", "Daemon C. GROUP+UNIX+IMPERATIVE. Systeme avance."),
            ("taskmaster", "Process manager. GROUP+UNIX+SYSADMIN+IMPERATIVE. 4 tags !"),
        ],
        "tier_b": [
            ("nm", "ELF parsing. UNIX+IMPERATIVE. Comprendre les binaires."),
            ("libasm", "Assembly x86_64. UNIX+IMPERATIVE. Rare et valorise."),
            ("lem-ipc", "IPC shared memory. UNIX+IMPERATIVE. Inter-process."),
            ("ft_linux", "Linux From Scratch. UNIX+IMPERATIVE. Rapide."),
        ],
    },
}


# =============================================================
# ALGORITHME D'OPTIMISATION (v2 -- corrige et optimise)
# =============================================================

def _normalize_slug(slug):
    """Normalise un slug pour comparaison."""
    s = slug.lower().strip()
    for prefix in ["42cursus-", "[deprecated]-", "[deprecated] "]:
        if s.startswith(prefix):
            s = s[len(prefix):]
    return s


def calculer_gaps(data, rncp_name):
    """
    Calcule les gaps entre l'etat actuel de l'etudiant et les requirements RNCP.
    Retourne un dict avec pour chaque tag : gap_xp, gap_count, etc.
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

    # Tags communs (Group, Work, Suite) -- seulement du count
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

    # Tags de specialisation (XP + count)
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
    Exclut les projets deja valides, les exams, et les Work purs.
    """
    reqs = RNCP_REQUIREMENTS[rncp_name]
    tous_les_projets = data.get("tous_les_projets", {})

    # Pre-normaliser les slugs valides pour une recherche O(1)
    projets_valides_norm = set()
    for p in data.get("projets_valides", []):
        projets_valides_norm.add(_normalize_slug(p["slug"]))

    # Tags pertinents pour ce RNCP
    tags_pertinents = set(reqs["common"].keys()) | set(reqs["specializations"].keys())

    candidats = []
    for pid, projet in tous_les_projets.items():
        slug = projet.get("slug", "")
        tags = projet.get("tags", [])
        xp = projet.get("xp", 0)
        tags_xp_only = projet.get("tags_xp_only", [])

        norm_slug = _normalize_slug(slug)

        # Exclure les projets Work purs (l'utilisateur les choisit)
        non_work_tags = [t for t in tags if t != "Work"]
        if "Work" in tags and len(non_work_tags) == 0:
            continue

        # Exclure les projets deja valides (recherche O(1))
        if norm_slug in projets_valides_norm:
            continue

        # Exclure les exams
        if projet.get("exam", False) or "exam" in slug.lower():
            continue

        # Exclure les sous-projets administratifs (contract upload, duration, evaluation, etc.)
        skip_keywords = ["contract-upload", "duration", "mid-evaluation", "final-evaluation",
                         "peer-video", "begin-evaluation", "annual-evaluation", "define-your-subject",
                         "complete-the-project"]
        if any(kw in norm_slug for kw in skip_keywords):
            continue

        # Garder seulement les projets avec au moins un tag pertinent
        tags_utiles = [t for t in tags if t in tags_pertinents]
        if not tags_utiles:
            continue

        # Separer tags count vs tags xp-only
        tags_count = []
        tags_xp = []
        for tag in tags_utiles:
            tags_xp.append(tag)
            if tag not in tags_xp_only:
                tags_count.append(tag)

        duration = PROJECT_DURATIONS.get(norm_slug, DEFAULT_DURATION)

        candidats.append({
            "id": pid,
            "name": projet.get("name", "?"),
            "slug": slug,
            "norm_slug": norm_slug,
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


def _has_remaining_gaps(gaps_restants):
    """Verifie s'il reste des gaps a combler."""
    for tag, info in gaps_restants.items():
        if info["gap_xp"] > 0 or info["gap_count"] > 0:
            return True
    return False


def _apply_selection(gaps_restants, projet):
    """Met a jour les gaps apres selection d'un projet."""
    for tag in projet["tags_utiles"]:
        if tag in gaps_restants:
            gaps_restants[tag]["gap_xp"] = max(0, gaps_restants[tag]["gap_xp"] - projet["xp"])
            if tag in projet["tags_count"]:
                gaps_restants[tag]["gap_count"] = max(0, gaps_restants[tag]["gap_count"] - 1)


def _calc_gap_score(candidat, gaps_restants):
    """
    Calcule le score d'utilite d'un candidat par rapport aux gaps restants.
    Retourne (score_total, nb_gaps_combles) pour un scoring precis.
    """
    score = 0
    nb_gaps_combles = 0

    for tag in candidat["tags_utiles"]:
        if tag not in gaps_restants:
            continue
        gap = gaps_restants[tag]

        # Score XP : combien ce projet comble effectivement le gap
        if gap["gap_xp"] > 0:
            contribution_xp = min(candidat["xp"], gap["gap_xp"])
            score += contribution_xp
            if contribution_xp > 0:
                nb_gaps_combles += 1

        # Score count : bonus tres fort pour combler un gap de count
        if gap["gap_count"] > 0 and tag in candidat["tags_count"]:
            score += 20000  # Priorite absolue aux gaps de count
            nb_gaps_combles += 1

    return score, nb_gaps_combles


def fast_run(data, rncp_name):
    """
    Fast Run -- Chemin le plus court vers le diplome.

    Strategie optimisee :
    1. Priorite absolue aux projets qui comblent des gaps de COUNT
    2. A utilite egale, preferer le ratio XP_utile / duree le plus haut
    3. Bonus multi-tags : un projet qui comble 3 gaps vaut mieux que 3 projets
    """
    gaps = calculer_gaps(data, rncp_name)
    candidats = trouver_projets_candidats(data, rncp_name)

    selectionnes_ids = set()
    selectionnes = []
    gaps_restants = {tag: dict(info) for tag, info in gaps["tags"].items()}

    # Work gere par l'utilisateur
    if "Work" in gaps_restants:
        gaps_restants["Work"]["gap_count"] = 0
        gaps_restants["Work"]["gap_xp"] = 0

    max_iter = len(candidats) + 1
    for _ in range(max_iter):
        if not _has_remaining_gaps(gaps_restants):
            break

        meilleur = None
        meilleur_score = -1

        for c in candidats:
            if c["id"] in selectionnes_ids:
                continue

            gap_score, nb_gaps = _calc_gap_score(c, gaps_restants)

            # Pas d'utilite = pas selectionne (evite les projets inutiles)
            if gap_score <= 0:
                continue

            # Score final = utilite du gap / duree (efficacite temporelle)
            # + bonus multi-tags (combler plusieurs gaps d'un coup)
            duration = max(1, c["duration_weeks"])
            efficiency = gap_score / duration
            multi_tag_bonus = nb_gaps * 5000  # Bonus par gap comble

            score = efficiency + multi_tag_bonus

            if score > meilleur_score:
                meilleur_score = score
                meilleur = c

        if not meilleur:
            break

        selectionnes.append(meilleur)
        selectionnes_ids.add(meilleur["id"])
        _apply_selection(gaps_restants, meilleur)

    return selectionnes, gaps, gaps_restants


def opti_run(data, rncp_name, orientation="DevOps / Cloud"):
    """
    Opti Run -- Diplome + profil metier concret.

    Strategie optimisee :
    1. SEULS les projets qui comblent un gap reel sont eligibles
    2. Parmi ceux-la, bonus d'orientation pour departager
    3. L'orientation ne peut PAS faire selectionner un projet inutile
    """
    # Bonus par orientation metier (valeurs 0-100)
    ORIENTATION_BONUS = {
        "DevOps / Cloud": {
            "cloud-1": 90, "inception-of-things": 95, "taskmaster": 85,
            "ft_ping": 40, "ft_traceroute": 40, "ft_nmap": 70,
            "bgp-at-doors-of-autonomous-systems-is-simple": 80,
            "automaticdirectory": 50, "administrativedirectory": 50,
            "accessibledirectory": 45, "activediscovery": 45,
            "darkly": 30, "snow-crash": 25, "matt-daemon": 55,
            "malloc": 30, "strace": 35,
        },
        "Cybersecurite": {
            "override": 95, "rainfall": 90, "boot2root": 90,
            "pestilence": 85, "darkly": 80, "snow-crash": 75,
            "woody-woodpacker": 80, "famine": 80, "ft_shield": 70,
            "ft_ssl_md5": 65, "ft_malcolm": 55, "ft_nmap": 60,
            "inception-of-things": 30, "cloud-1": 25,
        },
        "Intelligence Artificielle / Data Science": {
            "gomoku": 95, "multilayer-perceptron": 90,
            "total-perspective-vortex": 85, "expert-system": 75,
            "dslr": 70, "leaffliction": 80, "cow-neck-tid": 75,
            "krpsim": 65, "learn2slither": 70,
            "ft_linear_regression": 55, "ready-set-boole": 50,
            "matrix": 50, "data-science-4": 60, "python-4-dod": 55,
        },
        "Developpement Web": {
            "hypertube": 95, "music-room": 90, "matcha": 90,
            "red-tetris": 80, "h42n42": 70, "darkly": 60,
            "camagru": 55, "django-3-final": 65, "ror-3-final": 60,
            "symfony-3-final": 60,
        },
        "Systemes / Embarque / Kernel": {
            "gbmu": 95, "kfs-1": 95, "kfs-2": 90, "kfs-3": 85,
            "zappy": 85, "malloc": 90, "strace": 85,
            "little-penguin-1": 80, "matt-daemon": 75,
            "taskmaster": 70, "nm": 65, "libasm": 70,
            "lem-ipc": 60, "ft_linux": 45, "ft_select": 50,
        },
    }

    bonus_map = ORIENTATION_BONUS.get(orientation, {})

    gaps = calculer_gaps(data, rncp_name)
    candidats = trouver_projets_candidats(data, rncp_name)

    # Pre-calculer le score d'orientation pour chaque candidat
    for c in candidats:
        c["orientation_score"] = bonus_map.get(c["norm_slug"], 0)

    selectionnes_ids = set()
    selectionnes = []
    gaps_restants = {tag: dict(info) for tag, info in gaps["tags"].items()}

    if "Work" in gaps_restants:
        gaps_restants["Work"]["gap_count"] = 0
        gaps_restants["Work"]["gap_xp"] = 0

    max_iter = len(candidats) + 1
    for _ in range(max_iter):
        if not _has_remaining_gaps(gaps_restants):
            break

        meilleur = None
        meilleur_score = -1

        for c in candidats:
            if c["id"] in selectionnes_ids:
                continue

            gap_score, nb_gaps = _calc_gap_score(c, gaps_restants)

            # CRUCIAL : seuls les projets avec utilite reelle sont eligibles
            if gap_score <= 0:
                continue

            # Score = gap_score + bonus orientation (plafonne pour ne pas
            # dominer le gap_score quand celui-ci est grand)
            orientation_bonus = c["orientation_score"] * 200
            duration = max(1, c["duration_weeks"])
            multi_tag_bonus = nb_gaps * 5000

            score = (gap_score + orientation_bonus) / duration + multi_tag_bonus

            if score > meilleur_score:
                meilleur_score = score
                meilleur = c

        if not meilleur:
            break

        selectionnes.append(meilleur)
        selectionnes_ids.add(meilleur["id"])
        _apply_selection(gaps_restants, meilleur)

    return selectionnes, gaps, gaps_restants


def i_have_time_run(data, rncp_name):
    """
    I Have Time Run -- Profil le plus puissant possible.

    Strategie optimisee :
    1. D'abord combler tous les gaps RNCP
    2. Parmi les projets utiles, preferer les plus formateurs/impressionnants
    3. Apres gaps combles, ajouter des projets bonus a haute valeur formative
    """
    # Score de "puissance" de chaque projet (0-100)
    POWER_SCORES = {
        # Tier S (90-100) : projets exceptionnels
        "kfs-1": 100, "kfs-2": 98, "kfs-3": 97, "gbmu": 95,
        "override": 95, "pestilence": 93, "rainfall": 92,
        "zappy": 90, "malloc": 90, "multilayer-perceptron": 90,
        # Tier A (75-89) : projets tres impressionnants
        "strace": 88, "boot2root": 87, "famine": 85,
        "inception-of-things": 85, "woody-woodpacker": 83,
        "gomoku": 82, "little-penguin-1": 80, "ft_shield": 80,
        "hypertube": 80, "matt-daemon": 78, "cloud-1": 78,
        "ft_nmap": 77, "music-room": 76, "cow-neck-tid": 75,
        "bgp-at-doors-of-autonomous-systems-is-simple": 75,
        # Tier B (60-74) : bons projets
        "total-perspective-vortex": 72, "darkly": 72,
        "matcha": 70, "leaffliction": 70, "snow-crash": 68,
        "libasm": 67, "taskmaster": 67, "expert-system": 65,
        "nm": 65, "red-tetris": 63, "ft_ssl_md5": 62,
        "dslr": 60, "krpsim": 60, "bomberman": 60,
        # Tier C (40-59) : projets corrects
        "ft_malcolm": 55, "h42n42": 55, "ft_ping": 50,
        "ft_traceroute": 50, "camagru": 50, "nibbler": 50,
        "lem-ipc": 48, "fix-me": 48, "swingy": 45,
        "learn2slither": 55, "ready-set-boole": 45, "matrix": 45,
        "ft_linear_regression": 42, "ft_linux": 40,
        "humangl": 45, "avaj-launcher": 40,
    }

    gaps = calculer_gaps(data, rncp_name)
    candidats = trouver_projets_candidats(data, rncp_name)

    for c in candidats:
        c["power_score"] = POWER_SCORES.get(c["norm_slug"], 25)

    selectionnes_ids = set()
    selectionnes = []
    gaps_restants = {tag: dict(info) for tag, info in gaps["tags"].items()}

    if "Work" in gaps_restants:
        gaps_restants["Work"]["gap_count"] = 0
        gaps_restants["Work"]["gap_xp"] = 0

    # Phase 1 : Combler tous les gaps avec les projets les plus puissants
    max_iter = len(candidats) + 1
    for _ in range(max_iter):
        if not _has_remaining_gaps(gaps_restants):
            break

        meilleur = None
        meilleur_score = -1

        for c in candidats:
            if c["id"] in selectionnes_ids:
                continue

            gap_score, nb_gaps = _calc_gap_score(c, gaps_restants)
            if gap_score <= 0:
                continue

            # Score = utilite gap * power_score
            # Le power_score departage les projets a utilite similaire
            power = c["power_score"]
            multi_tag_bonus = nb_gaps * 5000

            score = gap_score + power * 100 + multi_tag_bonus

            if score > meilleur_score:
                meilleur_score = score
                meilleur = c

        if not meilleur:
            break

        selectionnes.append(meilleur)
        selectionnes_ids.add(meilleur["id"])
        _apply_selection(gaps_restants, meilleur)

    # Phase 2 : Ajouter des projets bonus impressionnants (max 3 extras)
    # Uniquement des projets qui ont un power_score >= 70
    extras_added = 0
    max_extras = 3
    candidats_bonus = sorted(
        [c for c in candidats if c["id"] not in selectionnes_ids and c["power_score"] >= 70],
        key=lambda c: c["power_score"],
        reverse=True
    )
    for c in candidats_bonus:
        if extras_added >= max_extras:
            break
        # Verifier que le projet apporte au moins de l'XP dans un tag RNCP
        has_value = any(tag in gaps["tags"] for tag in c["tags_utiles"])
        if has_value:
            selectionnes.append(c)
            selectionnes_ids.add(c["id"])
            extras_added += 1

    return selectionnes, gaps, gaps_restants


# =============================================================
# ROUTES FLASK
# =============================================================

@app.route("/")
def index():
    """Page principale."""
    return render_template("index.html")


@app.route("/api/profile")
def api_profile():
    """Profil reel releve sur l'intra (data/profile.json), pour le simulateur."""
    try:
        with open(os.path.join(BASE_DIR, "data", "profile.json"), encoding="utf-8") as f:
            return jsonify(json.load(f))
    except FileNotFoundError:
        return jsonify({"error": "pas de profil"}), 404


@app.route("/api/careers")
def api_careers():
    """Parcours par domaine : projets pertinents et titre RNCP conseille."""
    with open(os.path.join(BASE_DIR, "scripts", "careers.json"), encoding="utf-8") as f:
        return jsonify(json.load(f)["careers"])


@app.route("/api/work-plans")
def api_work_plans():
    """Facons de faire ses experiences en entreprise (stages, alternance, startup)."""
    sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))
    from golden_path import WORK_PLANS
    return jsonify(WORK_PLANS)


@app.route("/sw.js")
def service_worker():
    """Servi a la racine pour que l'application installee couvre tout le site."""
    r = send_from_directory(os.path.join(BASE_DIR, "static"), "sw.js", mimetype="text/javascript")
    r.headers["Cache-Control"] = "no-cache"
    return r


# =============================================================
# CONNEXION AVEC L'INTRA 42 (OAuth2, "Se connecter avec 42")
# =============================================================
# L'etudiant est envoye sur l'intra, qui le renvoie ici avec un code. Ce code
# est echange contre un jeton qui sert une seule fois, a lire son level, ses
# projets et ses events. Le profil est remis au navigateur puis oublie : rien
# n'est garde sur le serveur, ni le jeton ni le profil.
# Reglage : CLIENT_ID et CLIENT_SECRET dans .env (voir README).

INTRA = "https://api.intra.42.fr"
CURSUS_42 = 21
_PENDING = {}      # profils en attente d'etre remis au navigateur : {cle: (heure, profil)}


def intra_config():
    """CLIENT_ID / CLIENT_SECRET / REDIRECT_URI, lus dans .env puis l'environnement."""
    conf = {}
    try:
        with open(os.path.join(BASE_DIR, ".env"), encoding="utf-8") as f:
            for line in f:
                if "=" in line and not line.lstrip().startswith("#"):
                    key, val = line.split("=", 1)
                    conf[key.strip()] = val.strip().strip('"\'')
    except FileNotFoundError:
        pass
    for key in ("CLIENT_ID", "CLIENT_SECRET", "REDIRECT_URI", "SECRET_KEY"):
        if os.environ.get(key):
            conf[key] = os.environ[key]
    ok = bool(conf.get("CLIENT_ID")) and bool(conf.get("CLIENT_SECRET")) and "COLLE" not in conf.get("CLIENT_ID", "")
    return conf if ok else None


def redirect_uri(conf):
    return conf.get("REDIRECT_URI") or request.url_root.rstrip("/") + "/auth/callback"


def profile_from_intra(me, n_events):
    """Reponse de /v2/me -> profil PathFinder (level, projets valides, projets en cours)."""
    cursus = next((c for c in me.get("cursus_users") or []
                   if c.get("cursus_id") == CURSUS_42 or (c.get("cursus") or {}).get("slug") == "42cursus"), None)
    validated, in_progress = [], []
    for pu in me.get("projects_users") or []:
        project = pu.get("project") or {}
        if CURSUS_42 not in (pu.get("cursus_ids") or []) or not project.get("name"):
            continue
        if pu.get("validated?"):
            validated.append({"name": project["name"], "slug": project.get("slug", ""), "mark": pu.get("final_mark") or 100})
        elif pu.get("status") in ("in_progress", "searching_a_group", "creating_group", "waiting_for_correction"):
            in_progress.append(project["name"])
    return {
        "login": me.get("login", ""),
        "level": int(float((cursus or {}).get("level") or 0) * 100) / 100,     # l'intra tronque
        "events": n_events,
        "validated": validated,
        "in_progress": in_progress,
    }


def count_events(user_id, headers):
    """Nombre d'events auxquels l'etudiant est inscrit ; None si l'intra ne repond pas."""
    import requests
    total = 0
    try:
        for page in range(1, 6):
            r = requests.get(f"{INTRA}/v2/users/{user_id}/events_users", headers=headers, timeout=15,
                             params={"page[size]": 100, "page[number]": page})
            r.raise_for_status()
            batch = r.json()
            total += len(batch)
            if len(batch) < 100:
                break
        return total
    except (requests.RequestException, ValueError):
        return None


@app.route("/api/auth")
def api_auth():
    """Le bouton de connexion est-il utilisable, et qui est connecte ?"""
    return jsonify({"configured": intra_config() is not None, "login": session.get("login")})


@app.route("/auth/login")
def auth_login():
    conf = intra_config()
    if not conf:
        return redirect("/?connexion=absente#profil")
    session["oauth_state"] = secrets.token_urlsafe(24)
    return redirect(f"{INTRA}/oauth/authorize?" + urlencode({
        "client_id": conf["CLIENT_ID"], "redirect_uri": redirect_uri(conf),
        "response_type": "code", "scope": "public", "state": session["oauth_state"],
    }))


@app.route("/auth/callback")
def auth_callback():
    import requests
    conf = intra_config()
    state = session.pop("oauth_state", None)
    code = request.args.get("code")
    # state : la reponse doit venir de la demande que ce navigateur vient de faire
    if not conf or not code or not state or not hmac.compare_digest(state, request.args.get("state", "")):
        return redirect("/?connexion=erreur#profil")
    try:
        token = requests.post(f"{INTRA}/oauth/token", timeout=15, data={
            "grant_type": "authorization_code", "client_id": conf["CLIENT_ID"],
            "client_secret": conf["CLIENT_SECRET"], "code": code, "redirect_uri": redirect_uri(conf),
        })
        token.raise_for_status()
        headers = {"Authorization": f"Bearer {token.json()['access_token']}"}
        me = requests.get(f"{INTRA}/v2/me", headers=headers, timeout=15)
        me.raise_for_status()
        me = me.json()
        profile = profile_from_intra(me, count_events(me.get("id"), headers))
    except (requests.RequestException, ValueError, KeyError):
        return redirect("/?connexion=erreur#profil")

    now = time.time()
    for key in [k for k, (t, _) in _PENDING.items() if now - t > 300]:
        del _PENDING[key]
    key = secrets.token_urlsafe(16)
    _PENDING[key] = (now, profile)
    session["pending"] = key
    session["login"] = profile["login"]
    return redirect("/?connexion=ok#chemin")


@app.route("/api/me")
def api_me():
    """Remet au navigateur le profil lu sur l'intra, une seule fois."""
    entry = _PENDING.pop(session.pop("pending", None), None)
    if not entry:
        return jsonify({"error": "aucun profil en attente"}), 404
    return jsonify(entry[1])


@app.route("/auth/logout", methods=["POST"])
def auth_logout():
    session.clear()
    return jsonify({"ok": True})


_GOLDEN_CACHE = {}


@app.route("/api/golden", methods=["POST"])
def api_golden():
    """Golden path de chaque titre RNCP pour le profil envoye par le navigateur."""
    sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))
    from golden_path import compute_paths

    def validated(v):
        """Un projet valide : son nom, ou {nom, note}."""
        if not isinstance(v, dict):
            return {"name": str(v)[:120], "mark": 100}
        try:
            mark = max(0, min(125, int(v.get("mark") or 100)))
        except (ValueError, TypeError):
            mark = 100
        return {"name": str(v.get("name", ""))[:120], "mark": mark}

    body = request.get_json(silent=True) or {}
    profile = {
        "level": body.get("level", 0),
        "validated": [validated(v) for v in (body.get("validated") or [])[:400]],
        "work_mark": body.get("work_mark", 100),
        "prefer": [str(n)[:120] for n in (body.get("prefer") or [])][:400],
        "career": str(body.get("career") or "")[:40],
        "work": str(body.get("work") or "")[:20],
    }
    key = json.dumps(profile, sort_keys=True)
    if key not in _GOLDEN_CACHE:
        if len(_GOLDEN_CACHE) > 200:
            _GOLDEN_CACHE.clear()
        try:
            _GOLDEN_CACHE[key] = compute_paths(profile)
        except (ValueError, TypeError) as e:
            return jsonify({"error": str(e)}), 400
    return jsonify(_GOLDEN_CACHE[key])


@app.route("/api/work-options")
def api_work_options():
    """Retourne les options Work disponibles."""
    return jsonify(WORK_OPTIONS)


@app.route("/api/dashboard")
def api_dashboard():
    """Retourne l'état actuel de l'étudiant pour le dashboard."""
    data = charger_donnees()
    if data is None:
        return _no_data()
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
    if data is None:
        return _no_data()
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


@app.route("/api/best-projects")
def api_best_projects():
    """Retourne les projets 'most worth' par orientation metier."""
    return jsonify(BEST_PROJECTS_BY_ORIENTATION)


# =============================================================
# LANCEMENT
# =============================================================

if __name__ == "__main__":
    print("")
    print("=" * 60)
    print("42 RNCP PathFinder -- App Web")
    print("=" * 60)
    print("   -> Ouvre http://localhost:5000 dans ton navigateur")
    print("=" * 60)
    print("")
    # En local seulement par defaut : le mode debug ne doit pas etre joignable depuis le reseau
    app.run(debug=True, host=os.environ.get("HOST", "127.0.0.1"), port=5000)
