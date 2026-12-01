#!/usr/bin/env python3
"""
Verifie les chemins calcules par golden_path.py, sans reutiliser son code :
pour une serie de profils, de domaines et de formules en entreprise, chaque
chemin doit remplir toutes les conditions du titre (level, options, groupe,
Suite, experiences, prerequis) et ne contenir aucun projet superflu.

Usage :  python3 scripts/check_paths.py     (ou : make check)
"""

import itertools
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from golden_path import BASE, MARGIN_XP, WORK_PLANS, compute_paths, load_careers, short  # noqa: E402

CATALOG = json.load(open(os.path.join(BASE, "static", "projects_catalog.json"), encoding="utf-8"))
PREREQS = json.load(open(os.path.join(BASE, "scripts", "prereqs.json"), encoding="utf-8"))
BY_NAME = {p["name"]: p for p in CATALOG["projects"]}
LEVELS = CATALOG["levels"]

PROFILES = {
    "debutant": {"level": 0, "validated": []},
    "tronc commun fini": {"level": 11.2, "validated": ["Libft", "ft_transcendence"]},
    "securite entamee": {"level": 14.5, "validated": [
        "ft_transcendence", {"name": "snow-crash", "mark": 100}, {"name": "darkly", "mark": 125},
        {"name": "rainfall", "mark": 100}, {"name": "Work Experience I", "mark": 110}]},
    "presque RNCP 7": {"level": 20.4, "validated": [
        "ft_transcendence", "snow-crash", "rainfall", "override", "boot2root", "Inception-of-Things", "cloud-1",
        "Bgp At Doors of Autonomous Systems is Simple", "malloc", "nm", "taskmaster", "Work Experience I", "Work Experience II"]},
}


def level_xp(level):
    b = int(level)
    return LEVELS[b] + (level - b) * (LEVELS[b + 1] - LEVELS[b])


def problems(profile, path, margin=0):
    """Conditions du titre que ce chemin ne remplit pas (liste vide = chemin valable).
    margin = XP de securite exigee en plus du level du titre."""
    track = next(t for t in CATALOG["rncp"] if t["id"] == path["track"])
    done = {(v["name"] if isinstance(v, dict) else v): (v.get("mark", 100) if isinstance(v, dict) else 100) for v in profile["validated"]}
    planned = {x["name"]: x["mark"] for x in path["projects"]}
    out = [f"{n} est deja valide" for n in planned if n in done]
    every = [(BY_NAME[n], m) for n, m in {**done, **planned}.items() if n in BY_NAME]

    xp = level_xp(profile["level"]) + sum(BY_NAME[n]["xp"] * m / 100 for n, m in planned.items())
    if xp < LEVELS[int(track["level"])] + margin:
        out.append(f"level {track['level']} non atteint")
    for o in track["options"]:
        if sum(p["xp"] * m / 100 for p, m in every if o["key"] in p["tags"]) < o["xp"]:
            out.append(f"XP {o['key']} insuffisante")
        if sum(1 for p, _ in every if o["key"] in p["count_tags"]) < o["count"]:
            out.append(f"pas assez de projets {o['key']}")
    if sum(1 for p, _ in every if p["group"] and not p.get("core")) < 2:
        out.append("moins de 2 projets de groupe")
    if sum(1 for p, _ in every if p["suite"]) < track["suite"]:
        out.append("pas de projet Suite")
    if sum(2 if "2 ans" in p["name"] else 1 for p, _ in every if p.get("work")) < track["experiences"]:
        out.append("pas assez d'experiences en entreprise")
    have = {short(p["slug"]) for p, _ in every}
    for p, _ in every:
        rule = PREREQS.get(short(p["slug"]))
        if p["name"] in planned and isinstance(rule, dict):
            out += [f"{p['name']} sans son prerequis {group}" for group in rule.get("must", []) if not have & set(group)]
    return out


def main():
    careers = {c["id"]: c for c in load_careers()}
    failures = checked = 0
    for (pname, base), cid, work in itertools.product(PROFILES.items(), [None, *careers], [w["id"] for w in WORK_PLANS]):
        profile = {**base, "career": cid, "work": work}
        result = compute_paths(profile)
        essential = {k for k, v in (careers[cid]["projects"] if cid else {}).items() if v[0] == 3}
        for kind in ("paths", "career_paths"):
            for path in result.get(kind, []):
                checked += 1
                where = f"{pname} / {cid or 'sans domaine'} / {work} / {path['track']} ({kind})"
                bad = problems(profile, path)
                # aucun projet superflu : en retirer un seul doit casser une condition, marge de
                # securite sur le level comprise (sauf les incontournables du domaine, imposes
                # dans le chemin formateur)
                for x in path["projects"]:
                    p = BY_NAME[x["name"]]
                    if p.get("work") or (kind == "career_paths" and short(p["slug"]) in essential):
                        continue
                    lighter = {**path, "projects": [y for y in path["projects"] if y is not x]}
                    if not problems(profile, lighter, MARGIN_XP):
                        bad.append(f"{x['name']} est superflu")
                if bad:
                    failures += 1
                    print(f"ECHEC {where} : {'; '.join(bad)}")
        if len(result["paths"]) != len(CATALOG["rncp"]):
            failures += 1
            print(f"ECHEC {pname} / {cid} / {work} : {len(result['paths'])} chemins sur {len(CATALOG['rncp'])}")
    print(f"{checked} chemins verifies, {failures} en echec")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
