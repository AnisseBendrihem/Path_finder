#!/usr/bin/env python3
"""
Genere static/projects_catalog.json pour le simulateur de level.

Fonctionne SANS cles API 42 : les donnees viennent du depot public
github.com/lucas-ht/42calculator (dump de l'API 42, cursus 21) :
  - experience_21.json  : table XP -> level officielle
  - projects_21.json    : tous les projets (XP, duree moyenne, validations)
  - rncp_21.json        : titres RNCP et projets de chaque option
  - rncp_rules_21.json  : projets de groupe, piscines

Usage :
   python3 scripts/build_catalog.py
"""

import ast
import json
import os
import re
import sys
import urllib.request

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE_DIR, "static", "projects_catalog.json")
SOURCE = "https://raw.githubusercontent.com/lucas-ht/42calculator/main/data/{}.json"

sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))


def fetch(name):
    url = SOURCE.format(name)
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.load(r)


# Projets du tronc commun en groupe : valides AVANT ft_transcendence,
# ils ne comptent jamais dans les "2 projets de groupe" du RNCP.
COMMON_CORE_GROUP = {
    "ft_transcendence", "minishell", "cub3d", "minirt", "webserv", "ft_irc",
    "42next-push_swap", "inception", "netpractice",
}


def load_durations():
    """Reutilise les durees estimees maintenues dans app.py."""
    # app.py cree une app Flask a l'import : on lit juste le dict de durees
    src = open(os.path.join(BASE_DIR, "app.py"), encoding="utf-8").read()
    m = re.search(r"PROJECT_DURATIONS = (\{.*?\n\})", src, re.S)
    durations = ast.literal_eval(m.group(1)) if m else {}
    return durations


def main():
    print("Telechargement des donnees 42...")
    levels = fetch("experience_21")["levels"]
    projects = fetch("projects_21")["projects"]
    rncp_raw = fetch("rncp_21")
    rncp = rncp_raw["rncp"]
    suite_ids = set(rncp_raw.get("suite", {}).get("projects", []))
    experience_ids = set(rncp_raw.get("experience", {}).get("projects", []))
    rules = fetch("rncp_rules_21")

    durations = load_durations()
    group_ids = set(rules.get("group_project_ids", []))
    core_ids = set(rules.get("core_project_ids", []))

    # Une piscine compte comme 1 projet RNCP (via son module final),
    # l'XP vient de chacun de ses modules.
    piscine_of = {}
    piscine_final = set()
    for pi in rules.get("piscines", []):
        for mid in pi["project_ids"]:
            piscine_of[mid] = pi["id"]
        piscine_final.add(pi["final_project_id"])
    piscine_parents = {pi["id"] for pi in rules.get("piscines", [])}

    # Options RNCP -> projets
    tags_xp = {}     # project_id -> set(option keys) ou il donne de l'XP
    tags_count = {}  # project_id -> set(option keys) ou il compte comme projet
    rncp_out = []
    for i, r in enumerate(rncp):
        opts = []
        for o in r["options"]:
            key = o["title"]
            opts.append({"key": key, "xp": int(o["experience"]), "count": o["number_of_projects"]})
            for pid in o["projects"]:
                tags_xp.setdefault(pid, set()).add(key)
                tags_count.setdefault(pid, set()).add(key)
        rncp_out.append({
            "id": f"{r['type']}-{i}",
            "type": r["type"].upper().replace("-", " "),
            "title": r["title"],
            "level": r["level"],
            "events": r["number_of_events"],
            "experiences": r["number_of_experiences"],
            "suite": r["number_of_suite"],
            "options": opts,
        })

    # Les modules de piscine heritent des tags de leur piscine
    for mid, parent in piscine_of.items():
        if parent in tags_xp:
            tags_xp.setdefault(mid, set()).update(tags_xp[parent])
            if mid in piscine_final:
                tags_count.setdefault(mid, set()).update(tags_count[parent])

    out = []
    for p in projects:
        xp = p.get("difficulty") or 0
        pid = p["id"]
        # Une piscine "parente" est comptee via ses modules (sinon double compte)
        if pid in piscine_parents:
            continue
        # 0 XP : on garde seulement ce qui compte pour une condition RNCP (rushs = Group)
        if xp <= 0 and pid not in group_ids and pid not in tags_count:
            continue
        slug = p["slug"]
        short = slug.removeprefix("42cursus-")
        days = (p.get("duration") or 0) / 86400
        weeks = durations.get(short)
        if weeks is None and p.get("completions", 0) >= 100 and days >= 1:
            weeks = round(days / 7, 1)
        out.append({
            "id": pid,
            "name": p["name"].strip(),
            "slug": slug,
            "xp": xp,
            "weeks": weeks,
            "completions": p.get("completions", 0),
            "tags": sorted(tags_xp.get(pid, [])),
            "count_tags": sorted(tags_count.get(pid, [])),
            "group": pid in group_ids,
            "suite": pid in suite_ids,
            # Experience pro officielle (1 par contrat) ; les autres projets de
            # stage/alternance donnent de l'XP mais ne comptent pas
            "work": pid in experience_ids,
            "contract": bool(re.search(r"work-experience|startup|apprenti|alternance", short)),
            "core": pid in core_ids or short in COMMON_CORE_GROUP or slug in COMMON_CORE_GROUP,
            "created_at": p.get("created_at", ""),
        })

    # GCC (gcc.42.fr) est le verificateur officiel : ses listes Group / Work /
    # Suite font foi, et completent les options (ex : Cow-Neck-TID en IA)
    gcc_path = os.path.join(BASE_DIR, "scripts", "gcc_rules.json")
    if os.path.exists(gcc_path):
        with open(gcc_path, encoding="utf-8") as f:
            gcc = json.load(f)
        norm = lambda x: re.sub(r"[^a-z0-9]", "", x.lower())
        sets = {k: {norm(n) for n in gcc[k]} for k in ("group", "work", "suite")}
        opt_sets = {k: {norm(n) for n in v} for k, v in gcc.get("options", {}).items()}
        for p in out:
            key = norm(p["name"])
            p["group"] = key in sets["group"]
            p["work"] = key in sets["work"]
            p["suite"] = key in sets["suite"]
            for opt, names in opt_sets.items():
                if key in names:
                    p["tags"] = sorted(set(p["tags"]) | {opt})
                    p["count_tags"] = sorted(set(p["count_tags"]) | {opt})

    # Donnees relevees sur projects.intra.42.fr : XP reelle, statut d'inscription,
    # solo/groupe, duree officielle. Elles priment sur le dump.
    short_of = lambda slug: slug.removeprefix("42cursus-")
    intra_path = os.path.join(BASE_DIR, "scripts", "intra_projects.txt")
    if os.path.exists(intra_path):
        intra = {}
        with open(intra_path, encoding="utf-8") as f:
            for line in f:
                if line.startswith("#") or "|" not in line:
                    continue
                slug, status, mode, dur, xp, team = line.rstrip("\n").split("|")
                n = float(re.match(r"[\d.]+", dur).group())
                intra[slug] = {"status": status, "solo": mode == "S", "team": team,
                               "hours": n * (8 if dur.endswith("d") else 1), "xp": int(xp)}
        for p in out:
            i = intra.get(p["slug"])
            if i:
                if p["xp"] != i["xp"]:
                    print(f"  i {p['name']} : XP {p['xp']} -> {i['xp']} (intra)")
                p.update(xp=i["xp"], status=i["status"], solo=i["solo"], team=i["team"], hours=i["hours"])

    # Notes reellement obtenues par les etudiants (projects_users/all) :
    # note max atteignable + part des valides qui decrochent le bonus
    marks_path = os.path.join(BASE_DIR, "scripts", "intra_marks.txt")
    if os.path.exists(marks_path):
        by_slug = {p["slug"]: p for p in out}
        with open(marks_path, encoding="utf-8") as f:
            for line in f:
                if line.startswith("#") or ":" not in line:
                    continue
                slug, vals = line.strip().split(":")
                n, mx, ok, sup, hi = map(int, vals.split(","))
                p = by_slug.get(slug)
                if not p or n < 8 or ok == 0:
                    continue  # trop peu de donnees pour conclure
                p["max_mark"] = max(100, mx)
                p["bonus_rate"] = round(hi / ok, 2)
                p["pass_rate"] = round(ok / n, 2)

    # Effort reel estime (semaines, avec IA) : remplace la duree quand il existe
    effort_path = os.path.join(BASE_DIR, "scripts", "effort.json")
    if os.path.exists(effort_path):
        with open(effort_path, encoding="utf-8") as f:
            effort = json.load(f)
        for p in out:
            e = effort.get(short_of(p["slug"]))
            if isinstance(e, (int, float)):
                p["weeks"] = e
                p["effort"] = True

    # Prerequis du Holy Graph : groupes de noms, il en faut 1 par groupe
    prereq_path = os.path.join(BASE_DIR, "scripts", "prereqs.json")
    if os.path.exists(prereq_path):
        with open(prereq_path, encoding="utf-8") as f:
            prereqs = json.load(f)
        name_of = {short_of(p["slug"]): p["name"] for p in out}
        for p in out:
            r = prereqs.get(short_of(p["slug"]))
            if not isinstance(r, dict):
                continue
            groups = [[name_of.get(a, a) for a in g] for g in r.get("must", []) + r.get("should", [])]
            if groups:
                p["requires"] = groups
            if r.get("must_level"):
                p["min_level"] = r["must_level"]

    # Projets absents du dump mais reels (XP mesuree sur un historique de levels)
    if not any(p["slug"] == "ft_resume" for p in out):
        out.append({
            "id": 900001, "name": "ft_resume", "slug": "ft_resume", "xp": 2100,
            "weeks": 0.5, "completions": 1000, "tags": [], "count_tags": [],
            "group": False, "suite": False, "work": False, "contract": False,
            "core": False, "created_at": "",
        })

    # Doublons de nom :
    #  - "42next-*" = nouveau tronc commun (dec. 2025), regles differentes
    #    (ex : push_swap en groupe) -> entree separee
    #  - sinon, republication d'un projet : on prend XP et regles de la version
    #    la plus RECENTE (celle qu'on fait aujourd'hui), stats de la plus validee
    for p in out:
        if p["slug"].startswith("42next-"):
            p["name"] += " (42next)"
    best = {}
    for p in sorted(out, key=lambda p: p["created_at"], reverse=True):
        key = p["name"].lower()
        cur = best.get(key)
        if cur is None:
            best[key] = p
            continue
        if cur["xp"] != p["xp"]:
            print(f"  i {cur['name']} : XP {p['xp']} -> {cur['xp']} (version recente)")
        if p["completions"] > cur["completions"]:
            cur["completions"] = p["completions"]
            cur["weeks"] = cur["weeks"] if cur["weeks"] is not None else p["weeks"]
        if cur["weeks"] is None:
            cur["weeks"] = p["weeks"]
        cur["core"] = cur["core"] or p["core"]
        cur["contract"] = cur["contract"] or p["contract"]
    for p in best.values():
        del p["created_at"]
    out = sorted(best.values(), key=lambda p: (-p["completions"], p["name"].lower()))
    catalog = {
        "source": "API 42 via github.com/lucas-ht/42calculator + regles gcc.42.fr",
        "checked_at": rules.get("checked_at"),
        "levels": [l["experience"] for l in sorted(levels, key=lambda l: l["level"])],
        "rncp": rncp_out,
        "projects": out,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(catalog, f, ensure_ascii=False, separators=(",", ":"))
    print(f"{len(out)} projets, {len(rncp_out)} titres RNCP -> {os.path.relpath(OUT, BASE_DIR)}")


if __name__ == "__main__":
    main()
