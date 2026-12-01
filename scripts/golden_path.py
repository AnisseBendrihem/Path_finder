#!/usr/bin/env python3
"""
Calcule la "golden path" de chaque titre RNCP : la liste de projets qui remplit
toutes les conditions avec le moins d'effort possible.

Entrees (toutes locales, aucune cle API) :
  static/projects_catalog.json   catalogue (make catalog)
  data/profile.json              ton level, tes projets valides
  scripts/prereqs.json           prerequis du Holy Graph
  scripts/effort.json            effort estime par projet (semaines, avec IA)
  scripts/intra_marks.txt        notes reellement obtenues par les etudiants

Sortie : data/golden_paths.json (lu par le site)

Methode : programme lineaire en nombres entiers (scipy/HiGHS).
  minimiser   somme(effort des projets choisis)
  sous        XP totale >= XP manquante pour le level du titre (+ marge)
              XP et nombre de projets de chaque option du titre
              2 projets de groupe, 1 projet Suite
              prerequis bloquants (et chaine kfs)
Les experiences en entreprise suivent le choix du profil (profile["work"] : deux
stages, alternance d'un ou deux ans, startup) : leur XP et leur duree comptent.

Parcours par domaine (scripts/careers.json) : avec profile["career"], on calcule
en plus, pour chaque titre, le chemin "le plus formateur" : les projets
incontournables du domaine sont imposes, et les autres sont choisis en
privilegiant les projets pertinents pour ce domaine.

Usage :  python3 scripts/golden_path.py [domaine]   (ecrit data/golden_paths.json)
         domaine = cyber, cloud, ia, web, mobile, systeme, graphisme, logiciel
Le site appelle aussi compute_paths() pour le profil de chaque visiteur.
"""

import json
import os
import re
import sys

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "data", "golden_paths.json")

# Facons de faire ses experiences en entreprise. Les projets sont pris dans l'ordre,
# en sautant ceux deja valides, jusqu'a avoir le nombre d'experiences du titre.
# {n} = niveau du titre vise (6 ou 7). Un contrat de 2 ans compte pour 2 experiences.
WORK_PLANS = [
    {"id": "stages", "label": "Deux stages de 6 mois",
     "text": "Le plus court : deux stages à plein temps.",
     "projects": ["Work Experience I", "Work Experience II", "Startup Experience"]},
    {"id": "alt1", "label": "Alternance d'un an, puis un stage",
     "text": "Un contrat d'un an mené en même temps que les projets, puis un stage de 6 mois.",
     "projects": ["FR - Alternance - RNCP{n} - 1 an", "Work Experience I", "Work Experience II"]},
    {"id": "alt2", "label": "Alternance de deux ans",
     "text": "Un seul contrat de deux ans, qui compte pour les deux expériences.",
     "projects": ["FR - Alternance - RNCP{n} - 2 ans"]},
    {"id": "startup", "label": "Startup, puis un stage",
     "text": "Créer ou rejoindre une startup pendant 6 mois, puis un stage.",
     "projects": ["Startup Experience", "Work Experience I", "Work Experience II"]},
]


def work_count(name):
    return 2 if "2 ans" in name else 1
MARGIN_XP = 3000          # marge de securite sur le level
MIN_SAMPLE = 8            # nb de tentatives minimum pour croire une statistique
# Chemin "formateur" : un projet pertinent pour le domaine coute moins cher au
# solveur (3 = incontournable, impose), un projet hors domaine coute plus cher.
REL_FACTOR = {3: 0.4, 2: 0.55, 1: 0.8}
OFF_DOMAIN = 1.25


def load(path, default=None):
    try:
        with open(os.path.join(BASE, path), encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        if default is None:
            sys.exit(f"{path} introuvable")
        return default


def short(slug):
    return slug.removeprefix("42cursus-")


def load_marks():
    marks = {}
    path = os.path.join(BASE, "scripts", "intra_marks.txt")
    if not os.path.exists(path):
        return marks
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.startswith("#") or ":" not in line:
                continue
            slug, vals = line.strip().split(":")
            n, mx, ok, sup, hi = map(int, vals.split(","))
            marks[slug] = {"n": n, "max": mx, "ok": ok, "sup": sup, "hi": hi}
    return marks


def target_mark(slug, marks):
    """Note visee realiste : le max du projet si le bonus est couramment obtenu."""
    m = marks.get(slug)
    if not m or m["n"] < MIN_SAMPLE or m["ok"] == 0:
        return 100
    if m["hi"] / m["ok"] >= 0.30:
        return max(100, m["max"])
    if m["sup"] / m["ok"] >= 0.30:
        return 110
    return 100


_STATIC = {}


def static_data():
    """Catalogue, prerequis et notes : charges une fois, recharges si le catalogue change."""
    path = os.path.join(BASE, "static", "projects_catalog.json")
    stamp = os.path.getmtime(path)
    if _STATIC.get("stamp") != stamp:
        _STATIC.update(stamp=stamp, catalog=load("static/projects_catalog.json"),
                       prereqs=load("scripts/prereqs.json", {}), marks=load_marks())
    return _STATIC["catalog"], _STATIC["prereqs"], _STATIC["marks"]


def load_careers():
    return load("scripts/careers.json", {"careers": []}).get("careers", [])


def compute_paths(profile):
    """Golden path de chaque titre pour un profil :
    {"level": 13.77, "validated": ["Libft", ...], "work_mark": 100, "prefer": ["cloud-1", ...],
     "career": "cyber", "work": "alt2"}   (career et work sont optionnels)
    """
    catalog, prereqs, marks = static_data()
    levels = catalog["levels"]
    level = max(0.0, min(float(profile.get("level") or 0), len(levels) - 1.001))
    work_mark = max(0, min(125, int(profile.get("work_mark") or 100)))
    validated = profile.get("validated") or []
    prefer = {str(n).lower() for n in profile.get("prefer") or []}
    career = next((c for c in load_careers() if c["id"] == profile.get("career")), None)

    def level_to_xp(level):
        b = int(level)
        return levels[b] + (level - b) * (levels[b + 1] - levels[b])

    def xp_to_level(xp):
        lvl = 0
        while lvl < len(levels) - 2 and levels[lvl + 1] <= xp:
            lvl += 1
        return lvl + (xp - levels[lvl]) / (levels[lvl + 1] - levels[lvl])

    # Projets deja valides, avec leur note : {nom: note}
    done = {}
    for v in validated:
        name, mark = (v.get("name"), v.get("mark")) if isinstance(v, dict) else (v, 100)
        done[str(name).lower()] = max(0, min(125, int(mark or 100)))
    done_projects = [(p, done[p["name"].lower()]) for p in catalog["projects"] if p["name"].lower() in done]
    done_short = {short(p["slug"]) for p in catalog["projects"] if p["name"].lower() in done}

    # Projets candidats : accessibles, non valides, avec un effort estime
    pool = []
    for p in catalog["projects"]:
        if p["name"].lower() in done or p.get("work") or p.get("contract"):
            continue
        if not p.get("effort") or p["xp"] <= 0:
            continue
        chain = short(p["slug"]) in ("pestilence", "war", "death")  # ouverts par leur prerequis
        if p.get("status") in ("forbidden", "closed") and not chain:
            continue
        q = dict(p)
        q["key"] = short(p["slug"])
        q["mark"] = target_mark(p["slug"], marks)
        pool.append(q)
    index = {p["key"]: i for i, p in enumerate(pool)}
    n = len(pool)

    by_name = {p["name"]: p for p in catalog["projects"]}
    work_done = sum(work_count(p["name"]) for p in catalog["projects"] if p.get("work") and p["name"].lower() in done)
    work_plan = next((w for w in WORK_PLANS if w["id"] == profile.get("work")), WORK_PLANS[0])
    start_xp = level_to_xp(level)

    def works_for(track):
        """Experiences en entreprise qu'il reste a faire pour ce titre, selon le choix du profil."""
        need = track["experiences"] - work_done
        out = []
        for name in work_plan["projects"]:
            name = name.replace("{n}", re.search(r"\d", track["type"]).group())
            if need <= 0:
                break
            if name in by_name and name.lower() not in done:
                out.append(by_name[name])
                need -= work_count(name)
        return out

    def solve(track, rel=None):
        """rel = {projet: pertinence} pour le chemin formateur, None pour le plus rapide."""
        work_xp = sum(w["xp"] * work_mark / 100 for w in works_for(track))
        need = levels[int(track["level"])] - start_xp - work_xp + MARGIN_XP
        xp = np.array([p["xp"] * p["mark"] / 100 for p in pool])
        # effort d'abord ; leger malus projets rares ; leger avantage aux projets
        # deja inscrits ; heures officielles en tout dernier critere
        cost = np.array([
            p["weeks"]
            * (1.15 if p.get("completions", 0) < 50 else 1.0)
            * (0.97 if p["name"].lower() in prefer else 1.0)
            * (1.0 if rel is None else REL_FACTOR.get(rel.get(p["key"]), OFF_DOMAIN))
            + p.get("hours", 0) / 100000
            for p in pool
        ])
        # Chaque condition du titre, diminuee de ce que les projets deja valides apportent
        rows, lows = [xp], [need]
        for o in track["options"]:
            rows.append(np.array([x if o["key"] in p["tags"] else 0 for p, x in zip(pool, xp)]))
            lows.append(o["xp"] - sum(p["xp"] * m / 100 for p, m in done_projects if o["key"] in p["tags"]))
            rows.append(np.array([1.0 if o["key"] in p["count_tags"] else 0 for p in pool]))
            lows.append(o["count"] - sum(1 for p, _ in done_projects if o["key"] in p["count_tags"]))
        rows.append(np.array([1.0 if p["group"] and not p.get("core") else 0 for p in pool]))
        lows.append(2 - sum(1 for p, _ in done_projects if p["group"] and not p.get("core")))
        rows.append(np.array([1.0 if p["suite"] else 0 for p in pool]))
        lows.append(track["suite"] - sum(1 for p, _ in done_projects if p["suite"]))

        for key, rule in prereqs.items():
            if key not in index or not isinstance(rule, dict):
                continue
            groups = list(rule.get("must", []))
            if key.startswith("kfs-"):          # un kfs sans le precedent n'a pas de sens
                groups += rule.get("should", [])
            for group in groups:
                if any(a in done_short for a in group):
                    continue
                row = np.zeros(n)
                row[index[key]] = -1
                for a in group:
                    if a in index:
                        row[index[a]] = 1
                rows.append(row)
                lows.append(0)

        constraints = LinearConstraint(np.array(rows), lows, np.inf)
        forced = np.array([1.0 if rel and rel.get(p["key"]) == 3 else 0.0 for p in pool])
        # Si un incontournable est inaccessible (prerequis ferme), on retombe sur
        # le meme calcul sans rien imposer
        for lower in ([forced, np.zeros(n)] if forced.any() else [forced]):
            res = milp(c=cost, constraints=constraints, integrality=np.ones(n), bounds=Bounds(lower, 1))
            if res.success:
                return [p for p, v in zip(pool, res.x) if v > 0.5]
        return None

    def ordered(selection):
        """Ordre conseille : d'abord les projets solo, du plus simple au plus dur
        (on avance sans attendre de coequipier), puis les projets de groupe du plus
        rentable au moins rentable. Un prerequis passe toujours avant sa suite."""
        def rank(p):
            if p.get("solo"):
                return (0, p["weeks"], -(p.get("pass_rate") or 0.5))
            return (1, -(p["xp"] * p["mark"] / 100) / p["weeks"], 0)

        by_key = {p["key"]: p for p in selection}
        out, placed = [], set()

        def place(p, trail=()):
            if p["key"] in placed or p["key"] in trail:
                return
            rule = prereqs.get(p["key"], {})
            groups = rule.get("must", []) + rule.get("should", []) if isinstance(rule, dict) else []
            for group in groups:
                for dep in group:
                    if dep in by_key:
                        place(by_key[dep], trail + (p["key"],))
            placed.add(p["key"])
            out.append(p)

        for p in sorted(selection, key=rank):
            place(p)
        return out

    def build(track, rel=None):
        sel = solve(track, rel)
        if sel is None:
            return None
        sel = ordered(sel)
        works = works_for(track)
        gained = sum(p["xp"] * p["mark"] / 100 for p in sel)
        work_xp = sum(w["xp"] * work_mark / 100 for w in works)
        projects = [{"name": p["name"], "mark": p["mark"]} for p in sel]
        projects += [{"name": w["name"], "mark": work_mark} for w in works]
        return {
            "track": track["id"],
            "type": track["type"],
            "title": track["title"],
            "effort_weeks": round(sum(p["weeks"] for p in sel), 1),
            "final_level": round(xp_to_level(start_xp + work_xp + gained), 2),
            "n_projects": len(sel),
            "n_works": len(works),
            "work_weeks": sum(w.get("weeks") or 0 for w in works),
            "n_relevant": sum(1 for p in sel if rel and p["key"] in rel),
            "projects": projects,
        }

    paths = [p for p in (build(t) for t in catalog["rncp"]) if p]
    result = {"level": level, "work_mark": work_mark, "margin_xp": MARGIN_XP, "best": None, "paths": paths}
    if paths:
        # La golden path globale : le titre le plus eleve, puis le moins d'effort
        result["best"] = min(paths, key=lambda p: (-int(re.search(r"\d", p["type"]).group()), p["effort_weeks"]))["track"]
    if career:
        rel = {k: v[0] for k, v in career["projects"].items()}
        for p in paths:      # combien de projets du domaine dans le chemin le plus rapide
            keys = {short(q["slug"]) for q in catalog["projects"] if q["name"] in {x["name"] for x in p["projects"]}}
            p["n_relevant"] = len(keys & rel.keys())
        result["career"] = career["id"]
        result["career_paths"] = [p for p in (build(t, rel) for t in catalog["rncp"]) if p]
        # Le meilleur titre du domaine a chaque niveau (RNCP 6 et RNCP 7) : celui du
        # domaine a son niveau ; a l'autre niveau, celui dont le chemin garde le plus
        # de projets du domaine, puis le moins d'effort
        digit = lambda p: re.search(r"\d", p["type"]).group()
        best = {}
        for p in result["career_paths"]:
            rank = (p["track"] != career["track"], -p["n_relevant"], p["effort_weeks"])
            if digit(p) not in best or rank < best[digit(p)][0]:
                best[digit(p)] = (rank, p["track"])
        result["career_best"] = {lv: track for lv, (_, track) in best.items()}
    return result


def main():
    profile = load("data/profile.json", {"level": 0, "validated": []})
    profile.setdefault("prefer", profile.get("in_progress", []))
    if len(sys.argv) > 1:
        profile["career"] = sys.argv[1]
    result = compute_paths(profile)
    for p in result["paths"] + result.get("career_paths", []):
        print(f"{p['type']} {p['title'][:38]:38} {p['n_projects']:2} projets  {p['effort_weeks']:5.1f} sem  level {p['final_level']:.2f}")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print(f"-> {os.path.relpath(OUT, BASE)}  (golden path globale : {result['best']})")


if __name__ == "__main__":
    main()
