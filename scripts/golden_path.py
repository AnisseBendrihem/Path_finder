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
La 2e experience pro (Work Experience II) est supposee faite.

Usage :  python3 scripts/golden_path.py      (ecrit data/golden_paths.json)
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

WORK_ORDER = ["Work Experience I", "Work Experience II", "Startup Experience"]
MARGIN_XP = 3000          # marge de securite sur le level
MIN_SAMPLE = 8            # nb de tentatives minimum pour croire une statistique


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


def compute_paths(profile):
    """Golden path de chaque titre pour un profil :
    {"level": 13.77, "validated": ["Libft", ...], "work_mark": 100, "prefer": ["cloud-1", ...]}
    """
    catalog, prereqs, marks = static_data()
    levels = catalog["levels"]
    level = max(0.0, min(float(profile.get("level") or 0), len(levels) - 1.001))
    work_mark = max(0, min(125, int(profile.get("work_mark") or 100)))
    validated = profile.get("validated") or []
    prefer = {str(n).lower() for n in profile.get("prefer") or []}

    def level_to_xp(level):
        b = int(level)
        return levels[b] + (level - b) * (levels[b + 1] - levels[b])

    def xp_to_level(xp):
        lvl = 0
        while lvl < len(levels) - 2 and levels[lvl + 1] <= xp:
            lvl += 1
        return lvl + (xp - levels[lvl]) / (levels[lvl + 1] - levels[lvl])

    done = {(v["name"] if isinstance(v, dict) else str(v)).lower() for v in validated}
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
    work_done = sum(1 for p in catalog["projects"] if p.get("work") and p["name"].lower() in done)
    work_left = [by_name[n] for n in WORK_ORDER if n in by_name and n.lower() not in done]
    start_xp = level_to_xp(level)

    def works_for(track):
        """Experiences en entreprise qu'il reste a faire pour ce titre."""
        return work_left[:max(0, track["experiences"] - work_done)]

    def solve(track):
        work_xp = sum(w["xp"] * work_mark / 100 for w in works_for(track))
        need = levels[int(track["level"])] - start_xp - work_xp + MARGIN_XP
        xp = np.array([p["xp"] * p["mark"] / 100 for p in pool])
        # effort d'abord ; leger malus projets rares ; leger avantage aux projets
        # deja inscrits ; heures officielles en tout dernier critere
        cost = np.array([
            p["weeks"]
            * (1.15 if p.get("completions", 0) < 50 else 1.0)
            * (0.97 if p["name"].lower() in prefer else 1.0)
            + p.get("hours", 0) / 100000
            for p in pool
        ])
        rows, lows = [xp], [need]
        for o in track["options"]:
            rows.append(np.array([x if o["key"] in p["tags"] else 0 for p, x in zip(pool, xp)]))
            lows.append(o["xp"])
            rows.append(np.array([1.0 if o["key"] in p["count_tags"] else 0 for p in pool]))
            lows.append(o["count"])
        rows.append(np.array([1.0 if p["group"] and not p.get("core") else 0 for p in pool]))
        lows.append(2)
        rows.append(np.array([1.0 if p["suite"] else 0 for p in pool]))
        lows.append(track["suite"])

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

        res = milp(c=cost, constraints=LinearConstraint(np.array(rows), lows, np.inf),
                   integrality=np.ones(n), bounds=Bounds(0, 1))
        if not res.success:
            return None
        return [p for p, v in zip(pool, res.x) if v > 0.5]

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

    paths = []
    for track in catalog["rncp"]:
        sel = solve(track)
        if sel is None:
            continue
        sel = ordered(sel)
        works = works_for(track)
        gained = sum(p["xp"] * p["mark"] / 100 for p in sel)
        work_xp = sum(w["xp"] * work_mark / 100 for w in works)
        effort = sum(p["weeks"] for p in sel)
        final = xp_to_level(start_xp + work_xp + gained)
        projects = [{"name": p["name"], "mark": p["mark"]} for p in sel]
        projects += [{"name": w["name"], "mark": work_mark} for w in works]
        paths.append({
            "track": track["id"],
            "type": track["type"],
            "title": track["title"],
            "effort_weeks": round(effort, 1),
            "final_level": round(final, 2),
            "n_projects": len(sel),
            "n_works": len(works),
            "projects": projects,
        })
    if not paths:
        return {"level": level, "best": None, "paths": []}

    # La golden path globale : le titre le plus eleve, puis le moins d'effort
    best = min(paths, key=lambda p: (-int(re.search(r"\d", p["type"]).group()), p["effort_weeks"]))
    return {"level": level, "work_mark": work_mark, "margin_xp": MARGIN_XP, "best": best["track"], "paths": paths}


def main():
    profile = load("data/profile.json", {"level": 0, "validated": []})
    profile.setdefault("prefer", profile.get("in_progress", []))
    result = compute_paths(profile)
    for p in result["paths"]:
        print(f"{p['type']} {p['title'][:38]:38} {p['n_projects']:2} projets  {p['effort_weeks']:5.1f} sem  level {p['final_level']:.2f}")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print(f"-> {os.path.relpath(OUT, BASE)}  (golden path globale : {result['best']})")


if __name__ == "__main__":
    main()
