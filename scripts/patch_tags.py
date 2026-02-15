#!/usr/bin/env python3
"""
🔧 Patch pour ajouter les tags RNCP aux projets dans data.json

L'API 42 ne retourne pas les tags des projets directement.
Ce script utilise les données exactes de la page GCC (Grand Cursus Checker)
pour ajouter les bons tags à chaque projet.

Couvre les 4 RNCP :
  - RNCP 6 Option 1 : Web + Mobile
  - RNCP 6 Option 2 : Imperative + Functional + OOP
  - RNCP 7 Option 1 : Security + Unix/Kernel + System Administration
  - RNCP 7 Option 2 : Artificial Intelligence + Web-Database

Tags communs à tous : Group, Work, Suite

Usage :
   python3 patch_tags.py

Il va lire data.json, ajouter les tags, et réécrire le fichier.
"""

import json
import os
import sys

# Chemin de base du projet (un niveau au-dessus de scripts/)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(BASE_DIR, "data", "data.json")

# =============================================================
# TAGS COMMUNS (partagés entre tous les RNCP)
# =============================================================

# --- Projets Group ---
GROUP_PROJECTS = {
    "filesystem", "42sh", "inception-of-things", "famine", "death",
    "n-puzzle", "matcha", "swifty-proteins", "roger-skyline-2",
    "kfs-1", "kfs-4", "kfs-9", "freddie-mercury", "guimp", "corewar",
    "ft_ality", "hypertube", "kfs-7", "lem_in", "ft_nmap", "krpsim",
    "red-tetris", "kfs-x", "ft_newton", "kfs-3", "ft_minecraft",
    "ft_turing", "xv", "matt-daemon", "pestilence", "ft_kalman",
    "bgp-at-doors-of-autonomous-systems-is-simple", "war", "override",
    "humangl", "kfs-8", "boot2root", "cow-neck-tid", "ft_vox",
    "doom-nukem", "tinky-winkey", "kfs-6", "old-irc", "vic-2-l",
    "cloud-1", "automaticdirectory", "userspace_digressions",
    "open-project", "dslr", "expert-system", "gomoku", "gbmu",
    "electronics-old", "zappy", "rt", "darkly", "taskmaster",
    "bomberman", "rubik", "mod1", "nibbler", "woody-woodpacker",
    "music-room", "ft_shield", "snow-crash", "kfs-2", "kfs-5",
    "leaffliction", "shaderpixel", "administrativedirectory", "rainfall",
    "veryrealengine",
}

# --- Projets Work ---
WORK_PROJECTS = {
    "work-experience-i", "work-experience-ii",
    "fr-apprentissage-rncp-7-1-an", "fr-apprentissage-rncp-7-2-ans",
    "fr-alternance-rncp6-1-an", "fr-alternance-rncp6-2-ans",
    "fr-alternance-rncp7-1-an", "fr-alternance-rncp7-2-ans",
    "apprenticeship-i", "apprentissage-1-an",
    "apprentissage-2-ans-2eme-annee", "startup-experience",
}

# --- Projets Suite ---
SUITE_PROJECTS = {
    "humangl", "total-perspective-vortex", "pestilence", "override",
    "doom-nukem", "doom_nukem", "kfs-2", "42sh", "rt",
    "inception-of-things",
    "bgp-at-doors-of-autonomous-systems-is-simple",
}

# =============================================================
# RNCP 7 - OPTION 1 : Security + Unix/Kernel + SysAdmin
# =============================================================

SECURITY_XP_PROJECTS = {
    "cybersecurity-ft_onion-web", "cybersecurity-vaccine-web",
    "darkly", "cybersecurity-reverse-me-rev", "ft_malcolm",
    "override", "cybersecurity-inquisitor-network", "snow-crash",
    "ft_shield", "cybersecurity-ft_otp-otp", "ft_ssl_md5",
    "cybersecurity-stockholm-malware", "activetechtales", "rainfall",
    "woody-woodpacker", "pestilence", "cybersecurity-arachnida-web",
    "boot2root", "famine", "unleashthebox", "microforensx",
    "activeconnect", "optional-cybersecurity-iron-dome-malware",
}

SECURITY_COUNT_PROJECTS = {
    "woody-woodpacker", "pestilence", "boot2root", "ft_ssl_md5",
    "snow-crash", "cybersecurity-vaccine-web", "activeconnect",
    "activetechtales", "override", "ft_malcolm", "microforensx",
    "ft_shield", "famine", "rainfall", "unleashthebox", "darkly",
}

UNIX_KERNEL_PROJECTS = {
    "kfs-2", "kfs-4", "strace", "little-penguin-1", "lem-ipc",
    "kfs-8", "nm", "kfs-1", "kfs-5", "matt-daemon", "gbmu",
    "kfs-9", "kfs-6", "malloc", "libasm", "ft_linux", "ft_script",
    "zappy", "ft_select", "kfs-x", "kfs-3", "taskmaster", "kfs-7",
}

SYSADMIN_PROJECTS = {
    "ft_traceroute", "bgp-at-doors-of-autonomous-systems-is-simple",
    "automaticdirectory", "administrativedirectory",
    "inception-of-things", "accessibledirectory", "taskmaster",
    "ft_ping", "activediscovery", "ft_nmap", "cloud-1",
}

# =============================================================
# RNCP 7 - OPTION 2 : AI + Web-Database
# =============================================================

AI_XP_PROJECTS = {
    "python-2-datatable", "python-0-starting", "learn2slither",
    "python-1-array", "data-science-3", "leaffliction", "cow-neck-tid",
    "ft_linear_regression", "data-science-2", "total-perspective-vortex",
    "python-4-dod", "expert-system", "matrix", "gomoku", "data-science-4",
    "krpsim", "vic-2-l", "python-3-oop", "ready-set-boole", "dslr",
    "data-science-0", "multilayer-perceptron", "data-science-1",
    "python-module-00", "python-module-01", "python-module-02",
    "python-module-03", "python-module-04",
    "ml-module-00", "ml-module-01", "ml-module-02",
    "ml-module-03", "ml-module-04",
}

AI_COUNT_PROJECTS = {
    "dslr", "expert-system", "multilayer-perceptron", "python-4-dod",
    "cow-neck-tid", "learn2slither", "vic-2-l", "leaffliction",
    "krpsim", "ready-set-boole", "matrix", "gomoku", "data-science-4",
    "total-perspective-vortex", "ft_linear_regression",
    "ml-module-04", "python-module-04",
}

WEB_DB_XP_PROJECTS = {
    "matcha", "ror-1-base-rails", "red-tetris", "symfony-0-oob",
    "symfony-1-composer", "tokenizeart", "django-0-starting",
    "music-room", "ror-3-sessions", "django-3-sessions",
    "symfony-0-starting", "django-1-base-django", "django-0-initiation",
    "symfony-2-sql", "tokenizer", "ror-2-sql", "django-0-oob",
    "ror-3-final", "django-2-sql", "symfony-0-initiation",
    "symfony-3-advanced", "symfony-3-final", "ror-0-starting",
    "camagru", "ror-0-initiation", "ror-1-gems", "ror-0-oob",
    "ror-3-advanced", "hypertube", "django-3-final", "django-1-lib",
    "django-3-advanced", "symfony-1-base-symfony", "symfony-3-sessions",
    "darkly", "h42n42",
    "piscine-php-symfony", "piscine-ruby-on-rails", "piscine-python-django",
}

WEB_DB_COUNT_PROJECTS = {
    "hypertube", "red-tetris", "matcha", "django-3-final",
    "ror-3-final", "music-room", "tokenizer", "camagru",
    "darkly", "h42n42", "tokenizeart", "symfony-3-final",
    "piscine-php-symfony", "piscine-ruby-on-rails", "piscine-python-django",
}

# =============================================================
# RNCP 6 - OPTION 1 : Web + Mobile
# =============================================================

WEB_XP_PROJECTS = {
    "ror-0-oob", "camagru", "django-3-sessions", "ror-0-starting",
    "ror-1-gems", "django-3-advanced", "red-tetris", "django-2-sql",
    "h42n42", "ror-3-sessions", "ror-3-final", "tokenizeart",
    "django-0-initiation", "symfony-1-composer", "music-room",
    "darkly", "ror-0-initiation", "ror-3-advanced", "django-1-base-django",
    "symfony-3-advanced", "matcha", "symfony-3-final",
    "ror-1-base-rails", "django-0-oob", "symfony-0-oob", "symfony-2-sql",
    "django-0-starting", "symfony-0-initiation", "tokenizer",
    "ror-2-sql", "symfony-0-starting", "symfony-1-base-symfony",
    "hypertube", "django-1-lib", "django-3-final", "django-0-oob",
    "piscine-swift-ios", "piscine-ruby-on-rails",
    "piscine-python-django", "piscine-php-symfony",
}

WEB_COUNT_PROJECTS = {
    "ror-3-final", "red-tetris", "music-room", "darkly", "matcha",
    "h42n42", "django-3-final", "tokenizeart", "camagru",
    "tokenizer", "symfony-3-final", "hypertube",
    "piscine-ruby-on-rails", "piscine-python-django", "piscine-php-symfony",
}

MOBILE_XP_PROJECTS = {
    "music-room", "peace_break", "ft_hangouts", "swifty-companion",
    "mobile-5-manage-data-and-display", "mobile-1-structure-and-logic",
    "mobile-4-auth-and-database", "mobile-0-basic-of-the-mobile-application",
    "mobile-2-api-and-data", "mobile-3-design", "swifty-proteins",
    "piscine-swift-ios",
}

MOBILE_COUNT_PROJECTS = {
    "mobile-5-manage-data-and-display", "ft_hangouts", "peace_break",
    "swifty-companion", "music-room", "swifty-proteins",
    "piscine-swift-ios",
}

# =============================================================
# RNCP 6 - OPTION 2 : Imperative + Functional + OOP
# =============================================================

IMPERATIVE_XP_PROJECTS = {
    "kfs-1", "ft_ssl_md5", "old-libftasm", "nm", "little-penguin-1",
    "matt-daemon", "lem-ipc", "ft_shield", "rainfall", "boot2root",
    "zappy", "pestilence", "ft_linux", "ft_script", "malloc",
    "libasm", "darkly", "woody-woodpacker", "snow-crash", "override",
    "kfs-2", "ft_select", "strace", "ft_malcolm", "taskmaster",
    "gbmu", "famine",
}

IMPERATIVE_COUNT_PROJECTS = {
    "taskmaster", "rainfall", "boot2root", "ft_ssl_md5", "ft_linux",
    "ft_shield", "libasm", "ft_script", "kfs-1", "matt-daemon",
    "pestilence", "nm", "woody-woodpacker", "strace", "gbmu",
    "lem-ipc", "old-libftasm", "zappy", "override", "malloc",
    "ft_select", "snow-crash", "kfs-2", "ft_malcolm", "famine",
    "little-penguin-1", "darkly",
}

FUNCTIONAL_XP_PROJECTS = {
    "ocaml-object-oriented-programming-2",
    "ocaml-pattern-matching-and-data-types-0",
    "ocaml-monoids-and-monads-3",
    "h42n42",
    "ocaml-recursion-and-higher-order-functions-0",
    "ocaml-imperative-features-1",
    "ocaml-functor-1",
    "ocaml-object-oriented-programming-1",
    "ft_turing",
    "ocaml-ocamls-modules-language-1",
    "ocaml-basic-syntax-and-semantics-0",
    "ft_ality",
    "piscine-ocaml",
}

FUNCTIONAL_COUNT_PROJECTS = {
    "ft_turing", "ocaml-monoids-and-monads-3", "ft_ality", "h42n42",
    "piscine-ocaml",
}

OOP_XP_PROJECTS = {
    "piscine-object-module-03-solid", "nibbler", "symfony-1-composer",
    "symfony-1-base-symfony", "fix-me",
    "piscine-object-module-00-encapsulation", "ror-3-advanced",
    "symfony-3-sessions", "swingy", "ror-1-gems", "django-0-initiation",
    "ror-2-sql", "django-1-lib", "symfony-0-starting", "swifty-companion",
    "ror-1-base-rails", "django-2-sql", "django-0-starting",
    "symfony-2-sql", "swifty-proteins", "matcha",
    "piscine-object-module-04-design-pattern", "red-tetris", "darkly",
    "mobile-0-basic-of-the-mobile-application", "symfony-3-advanced",
    "ror-3-sessions", "mobile-2-api-and-data", "mobile-3-design",
    "piscine-object-module-01-relationship", "hypertube",
    "django-3-final", "mobile-5-manage-data-and-display", "bomberman",
    "avaj-launcher", "ror-0-oob", "h42n42", "symfony-0-oob",
    "symfony-0-initiation", "symfony-3-final", "django-3-sessions",
    "mobile-4-auth-and-database", "ror-3-final", "django-0-oob",
    "camagru", "ror-0-starting", "django-3-advanced", "ror-0-initiation",
    "piscine-object-module-02-uml", "django-1-base-django",
    "ft_hangouts", "mobile-1-structure-and-logic",
    "piscine-object-module-05-practical-work",
    "piscine-swift-ios", "piscine-php-symfony",
    "piscine-ruby-on-rails", "piscine-python-django",
}

OOP_COUNT_PROJECTS = {
    "ror-3-final", "django-3-final", "bomberman", "fix-me",
    "swingy", "ft_hangouts", "camagru", "red-tetris",
    "swifty-proteins", "matcha", "avaj-launcher", "symfony-3-final",
    "darkly", "h42n42", "nibbler", "hypertube",
    "mobile-5-manage-data-and-display",
    "piscine-object-module-05-practical-work", "swifty-companion",
    "piscine-swift-ios", "piscine-php-symfony",
    "piscine-ruby-on-rails", "piscine-python-django",
}


# =============================================================
# LOGIQUE DE MATCHING
# =============================================================

def normalize_slug(slug):
    """
    Normalise un slug pour le matching :
    - minuscules
    - retire le préfixe "42cursus-" s'il est présent
    - retire "[deprecated] " ou "[deprecated]-"
    - remplace les espaces par des tirets
    """
    s = slug.lower().strip()
    for prefix in ["42cursus-", "[deprecated]-", "[deprecated] "]:
        if s.startswith(prefix):
            s = s[len(prefix):]
    return s


def slug_matches(project_slug, tag_set):
    """
    Vérifie si le slug d'un projet correspond à un des slugs dans le set.
    Compare après normalisation (minuscules, sans préfixe 42cursus-).
    """
    normalized = normalize_slug(project_slug)
    for tag_slug in tag_set:
        if normalized == normalize_slug(tag_slug):
            return True
    return False


# =============================================================
# CONFIGURATION DES TAGS
# =============================================================

TAG_CONFIG = {
    # Tags communs
    "Group": {"xp_set": GROUP_PROJECTS, "count_set": None},
    "Work": {"xp_set": WORK_PROJECTS, "count_set": None},
    "Suite": {"xp_set": SUITE_PROJECTS, "count_set": None},
    # RNCP 7 Option 1
    "Security": {"xp_set": SECURITY_XP_PROJECTS, "count_set": SECURITY_COUNT_PROJECTS},
    "Unix & Kernel": {"xp_set": UNIX_KERNEL_PROJECTS, "count_set": None},
    "System Administration": {"xp_set": SYSADMIN_PROJECTS, "count_set": None},
    # RNCP 7 Option 2
    "Artificial Intelligence": {"xp_set": AI_XP_PROJECTS, "count_set": AI_COUNT_PROJECTS},
    "Web - Database": {"xp_set": WEB_DB_XP_PROJECTS, "count_set": WEB_DB_COUNT_PROJECTS},
    # RNCP 6 Option 1
    "Web": {"xp_set": WEB_XP_PROJECTS, "count_set": WEB_COUNT_PROJECTS},
    "Mobile": {"xp_set": MOBILE_XP_PROJECTS, "count_set": MOBILE_COUNT_PROJECTS},
    # RNCP 6 Option 2
    "Imperative Programming": {"xp_set": IMPERATIVE_XP_PROJECTS, "count_set": IMPERATIVE_COUNT_PROJECTS},
    "Functional Programming": {"xp_set": FUNCTIONAL_XP_PROJECTS, "count_set": FUNCTIONAL_COUNT_PROJECTS},
    "Object Oriented Programming": {"xp_set": OOP_XP_PROJECTS, "count_set": OOP_COUNT_PROJECTS},
}

# =============================================================
# REQUIREMENTS RNCP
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


def main():
    # Charger data.json
    try:
        with open(DATA_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        print("❌ Fichier data/data.json introuvable !")
        print("   Lance d'abord scripts/fetch_data.py pour le générer.")
        sys.exit(1)

    print("🔧 Ajout des tags RNCP aux projets...")
    print(f"   Couvre {len(TAG_CONFIG)} catégories de tags")
    print("")

    projets = data.get("tous_les_projets", {})
    nb_tagged = 0
    stats = {tag: 0 for tag in TAG_CONFIG}

    for pid, projet in projets.items():
        slug = projet.get("slug", "")
        tags = []
        tags_xp_only = []

        for tag_name, config in TAG_CONFIG.items():
            xp_set = config["xp_set"]
            count_set = config.get("count_set")

            if slug_matches(slug, xp_set):
                tags.append(tag_name)
                stats[tag_name] += 1

                if count_set is not None and not slug_matches(slug, count_set):
                    tags_xp_only.append(tag_name)

        if tags:
            projet["tags"] = tags
            if tags_xp_only:
                projet["tags_xp_only"] = tags_xp_only
            nb_tagged += 1

    # Recalculer xp_par_tag et projets_par_tag
    print("📊 Recalcul de l'XP par catégorie...")

    xp_par_tag = {}
    projets_par_tag = {}
    count_par_tag = {}

    for projet_valide in data.get("projets_valides", []):
        project_id = str(projet_valide.get("project_id", ""))

        if project_id in projets:
            details = projets[project_id]
            xp = details.get("xp", 0)
            tags = details.get("tags", [])
            tags_xp_only = details.get("tags_xp_only", [])

            for tag in tags:
                if tag not in xp_par_tag:
                    xp_par_tag[tag] = 0
                    projets_par_tag[tag] = []
                    count_par_tag[tag] = 0
                xp_par_tag[tag] += xp
                projets_par_tag[tag].append(details.get("name", "?"))
                if tag not in tags_xp_only:
                    count_par_tag[tag] += 1

    data["xp_par_tag"] = xp_par_tag
    data["projets_par_tag"] = projets_par_tag
    data["count_par_tag"] = count_par_tag
    data["rncp_requirements"] = RNCP_REQUIREMENTS

    # Sauvegarder
    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    # Afficher le résumé
    print("")
    print("=" * 60)
    print("✅ Tags ajoutés avec succès !")
    print("=" * 60)
    print(f"   📦 {nb_tagged} projets taggés sur {len(projets)} total")
    print("")

    categories = [
        ("COMMUNS", ["Group", "Work", "Suite"]),
        ("RNCP 7 Opt1", ["Security", "Unix & Kernel", "System Administration"]),
        ("RNCP 7 Opt2", ["Artificial Intelligence", "Web - Database"]),
        ("RNCP 6 Opt1", ["Web", "Mobile"]),
        ("RNCP 6 Opt2", ["Imperative Programming", "Functional Programming", "Object Oriented Programming"]),
    ]
    for cat_name, cat_tags in categories:
        print(f"   [{cat_name}]")
        for tag in cat_tags:
            print(f"      {tag}: {stats.get(tag, 0)} projets")
        print("")

    # XP actuelle
    print("   📈 XP actuelle (projets déjà validés) :")
    print("   " + "-" * 50)
    if xp_par_tag:
        for tag, xp in sorted(xp_par_tag.items(), key=lambda x: x[1], reverse=True):
            nb = count_par_tag.get(tag, 0)
            print(f"      {tag}: {xp:,} XP ({nb} projets)")
    else:
        print("      Aucun projet validé avec des tags RNCP")

    # Progression RNCP
    print("")
    print("   🎓 Progression RNCP :")
    print("   " + "-" * 50)
    level = data.get("etudiant", {}).get("niveau", 0)
    events = data.get("etudiant", {}).get("events_validated", 0)

    for rncp_name, reqs in RNCP_REQUIREMENTS.items():
        print(f"\n   [{rncp_name}]")
        level_ok = "✅" if level >= reqs["level"] else "❌"
        print(f"      {level_ok} Level {level:.2f} / {reqs['level']}")
        events_ok = "✅" if events >= reqs["events"] else "❌"
        print(f"      {events_ok} Events {events} / {reqs['events']}")
        for tag, req in reqs["common"].items():
            current = count_par_tag.get(tag, 0)
            ok = "✅" if current >= req["count"] else "❌"
            print(f"      {ok} {tag}: {current} / {req['count']} projets")
        for tag, req in reqs["specializations"].items():
            current_xp = xp_par_tag.get(tag, 0)
            current_count = count_par_tag.get(tag, 0)
            xp_ok = "✅" if current_xp >= req["xp"] else "❌"
            count_ok = "✅" if current_count >= req["count"] else "❌"
            print(f"      {xp_ok} {tag}: {current_xp:,} / {req['xp']:,} XP")
            print(f"      {count_ok} {tag}: {current_count} / {req['count']} projets")

    print("")
    print("   👉 data.json mis à jour !")
    print("=" * 60)


if __name__ == "__main__":
    main()
