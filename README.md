# 🎮 42 RNCP PathFinder

Application web qui calcule, pour n'importe quel étudiant de 42, les **projets à faire pour obtenir son titre RNCP** : soit par le chemin le plus rapide, soit en passant par les projets qui forment vraiment au métier visé (cybersécurité, cloud, IA, web, mobile, système, 3D, logiciel).

---

## Table des matières

- [Installation](#installation)
- [Connexion avec l'intra 42](#connexion-avec-lintra-42)
- [Ce que fait le site](#ce-que-fait-le-site)
- [Utilisation](#utilisation)
- [Prérequis RNCP](#prérequis-rncp)
  - [RNCP 6 — Option 1 : Web + Mobile](#rncp-6--option-1--web--mobile)
  - [RNCP 6 — Option 2 : Imperative + Functional + OOP](#rncp-6--option-2--imperative--functional--oop)
  - [RNCP 7 — Option 1 : Security + Unix/Kernel + SysAdmin](#rncp-7--option-1--security--unixkernel--sysadmin)
  - [RNCP 7 — Option 2 : AI + Web-Database](#rncp-7--option-2--ai--web-database)
- [Base de données des projets](#base-de-données-des-projets)
  - [Security](#security-23-projets)
  - [Unix & Kernel](#unix--kernel-23-projets)
  - [System Administration](#system-administration-11-projets)
  - [Artificial Intelligence](#artificial-intelligence-27-projets)
  - [Web / Web-Database](#web--web-database-36-projets)
  - [Mobile](#mobile-11-projets)
  - [Imperative Programming](#imperative-programming-26-projets)
  - [Functional Programming](#functional-programming-12-projets)
  - [Object Oriented Programming](#object-oriented-programming-53-projets)
  - [Group](#group-68-projets)
  - [Work](#work-12-projets)
  - [Suite](#suite-11-projets)
- [Comment le chemin est calculé](#comment-le-chemin-est-calculé)
- [Architecture du projet](#architecture-du-projet)

---

## Installation

Il faut `git`, `make` et Python 3 (avec son module `venv`). Aucune clé API n'est nécessaire.

```bash
git clone https://github.com/AnisseBendrihem/Path_finder.git
cd Path_finder && make
```

Ouvre ensuite **http://localhost:5000**.

- La première fois, `make` crée un environnement Python dans `.venv` et y installe Flask, requests et scipy (environ 230 Mo, connexion internet requise). Les fois suivantes il lance juste le site.
- Le catalogue des projets est dans le dépôt : rien à télécharger depuis l'intra.
- Tu remplis ton profil à la main (level, events, projets validés), ou tu actives la connexion 42 ci-dessous. Il reste enregistré dans ton navigateur.
- `Ctrl+C` arrête le site. `make run` le relance, `make check` vérifie les chemins calculés, `make fclean` supprime l'environnement.

Si `make` s'arrête sur `ensurepip is not available`, il manque le module `venv` : sur Debian et Ubuntu, `sudo apt install python3-venv`.

---

## Connexion avec l'intra 42

Le bouton **Se connecter avec 42** (page Profil) remplit tout seul le level, les projets validés et les events de l'étudiant connecté. C'est la connexion OAuth de 42 : l'étudiant s'identifie sur l'intra, jamais sur PathFinder, et le serveur ne garde ni son jeton ni son profil.

Pour l'activer, il faut une application 42 :

1. Sur https://profile.intra.42.fr/oauth/applications, crée une application avec comme **Redirect URI** l'adresse du site suivie de `/auth/callback` (en local : `http://localhost:5000/auth/callback`).
2. Mets son UID et son SECRET dans `.env` à la racine :

```env
CLIENT_ID="UID_DE_L_APPLICATION"
CLIENT_SECRET="SECRET_DE_L_APPLICATION"
# en ligne seulement :
# REDIRECT_URI="https://ton-site.fr/auth/callback"
# SECRET_KEY="une longue chaine au hasard"
```

Sans ces clés, le site marche pareil : le profil se remplit à la main.

## Ce que fait le site

Le site sert à tout étudiant 42 : tu entres ton level, tes events et tes projets déjà validés, et il calcule pour chaque titre RNCP la **golden path**, c'est-à-dire la liste de projets qui remplit toutes les conditions avec le moins d'effort possible. Il marche **sans clés API 42**.

- **Parcours** : vise directement un des quatre titres RNCP (le chemin le plus rapide de chaque niveau est la « golden path »), ou choisis ton domaine (cybersécurité, cloud et DevOps, IA et data, web, mobile, système, jeu vidéo et 3D, logiciel). Tu vois les projets qui comptent pour ce métier, ce qu'on y apprend, et le titre RNCP conseillé. Deux routes au choix :
  - **la plus formatrice** : les incontournables du domaine sont dans le chemin, le reste est choisi parmi les projets les plus utiles au métier ;
  - **la plus rapide** : le moins de travail possible pour obtenir le titre.
- **RNCP 6 ou RNCP 7** : chaque domaine propose le meilleur titre à chaque niveau. Quand aucun titre du niveau voulu ne porte sur le domaine (jeu vidéo en RNCP 7, cybersécurité en RNCP 6…), c'est celui dont le chemin garde le plus de projets du domaine.
- **Expériences en entreprise** : dans « Profil », choisis ta formule (deux stages de 6 mois, alternance d'un an puis un stage, alternance de deux ans, startup puis un stage). Sa durée et son XP entrent dans le calcul : une alternance de deux ans rapporte assez d'XP pour retirer plusieurs projets du chemin.
- **Lien partageable** : `/?domaine=cyber` ouvre directement un parcours (`cyber`, `cloud`, `ia`, `web`, `mobile`, `systeme`, `graphisme`, `logiciel`), `&route=rapide` choisit la route la plus rapide, `&titre=6` ou `&titre=7` le niveau du titre.
- **Application installable** : depuis le navigateur (« Installer PathFinder »). Les chemins déjà calculés restent consultables hors ligne. Le profil s'exporte et s'importe en JSON depuis « Mon profil ».
- **Ton point de départ** : level, events, tronc commun, projets déjà validés. Le profil reste dans le navigateur.
- **Quel diplôme ?** : une carte par titre RNCP, avec le nombre de projets et la durée estimée pour ton profil.
- **Ton chemin** : les projets solo d'abord (du plus simple au plus dur), puis les projets de groupe. Coche un projet validé : ton level monte et la progression avance. Tu peux changer une note, l'ordre, ajouter ou retirer un projet, puis recalculer le chemin le plus court.
- **Conditions du diplôme** : ce que le chemin remplit, en clair.

Le calcul est fait par `scripts/golden_path.py` (programme linéaire en nombres entiers), appelé par le site via `POST /api/golden`.

Données, dans `scripts/` :

| Fichier | Contenu | Source |
|---|---|---|
| `intra_projects.txt` | XP, statut d'inscription, solo/groupe, durée officielle | pages projet de l'intra |
| `intra_marks.txt` | notes réellement obtenues (note max, taux de bonus et de réussite) | intra |
| `prereqs.json` | prérequis de chaque projet | Holy Graph |
| `gcc_rules.json` | projets comptant pour Group, Work, Suite et les options RNCP 7 | gcc.42.fr |
| `careers.json` | parcours par domaine : projets pertinents (3 = incontournable, 2 = très utile, 1 = utile) et ce qu'on y apprend | jugement éditorial, à ajuster |
| `effort.json` | effort estimé par projet, en semaines avec IA | estimation, à ajuster |

`data/profile.json` (non versionné) contient ton level, tes events et tes projets validés.

---

## Utilisation

1. **Profil** : indique ton level, tes events et tes projets validés (ou connecte-toi avec 42), puis ta formule en entreprise.
2. **Parcours** : choisis « Je vise un titre » pour le chemin le plus rapide vers un titre RNCP, ou « Je pars d'un domaine » pour choisir ton métier, le niveau du titre et ta route.
3. **Mon chemin** : la liste des projets à faire, dans l'ordre conseillé. Coche-les au fur et à mesure : ton level monte et la suite se met à jour.
4. **Conditions** : ce que demande le titre, et ce que ton chemin remplit déjà.

Commandes utiles pour qui veut modifier le projet :

```bash
make catalog      # reconstruit static/projects_catalog.json depuis les sources publiques
make check        # vérifie que les chemins calculés remplissent bien les conditions des titres
make golden       # calcule les chemins en ligne de commande pour data/profile.json
.venv/bin/python scripts/golden_path.py cyber   # idem, avec le parcours d'un domaine
```

---

## Prérequis RNCP

### RNCP 6 — Option 1 : Web + Mobile

| Condition | Seuil |
|---|---|
| **Level minimum** | 17 |
| **Events validés** | 10 |
| **Web** — XP | ≥ 15 000 XP |
| **Web** — Projets | ≥ 2 projets |
| **Mobile** — XP | ≥ 10 000 XP |
| **Mobile** — Projets | ≥ 2 projets |
| **Group** — Projets | ≥ 2 projets |
| **Work** — Projets | ≥ 2 projets (stage/alternance) |
| **Suite** — Projets | ≥ 1 projet |

---

### RNCP 6 — Option 2 : Imperative + Functional + OOP

| Condition | Seuil |
|---|---|
| **Level minimum** | 17 |
| **Events validés** | 10 |
| **Imperative Programming** — XP | ≥ 10 000 XP |
| **Imperative Programming** — Projets | ≥ 2 projets |
| **Functional Programming** — XP | ≥ 10 000 XP |
| **Functional Programming** — Projets | ≥ 2 projets |
| **Object Oriented Programming** — XP | ≥ 10 000 XP |
| **Object Oriented Programming** — Projets | ≥ 2 projets |
| **Group** — Projets | ≥ 2 projets |
| **Work** — Projets | ≥ 2 projets (stage/alternance) |
| **Suite** — Projets | ≥ 1 projet |

---

### RNCP 7 — Option 1 : Security + Unix/Kernel + SysAdmin

| Condition | Seuil |
|---|---|
| **Level minimum** | 21 |
| **Events validés** | 15 |
| **Security** — XP | ≥ 50 000 XP |
| **Security** — Projets | ≥ 3 projets |
| **Unix & Kernel** — XP | ≥ 30 000 XP |
| **Unix & Kernel** — Projets | ≥ 2 projets |
| **System Administration** — XP | ≥ 50 000 XP |
| **System Administration** — Projets | ≥ 3 projets |
| **Group** — Projets | ≥ 2 projets |
| **Work** — Projets | ≥ 2 projets (stage/alternance) |
| **Suite** — Projets | ≥ 1 projet |

---

### RNCP 7 — Option 2 : AI + Web-Database

| Condition | Seuil |
|---|---|
| **Level minimum** | 21 |
| **Events validés** | 15 |
| **Artificial Intelligence** — XP | ≥ 70 000 XP |
| **Artificial Intelligence** — Projets | ≥ 3 projets |
| **Web - Database** — XP | ≥ 50 000 XP |
| **Web - Database** — Projets | ≥ 2 projets |
| **Group** — Projets | ≥ 2 projets |
| **Work** — Projets | ≥ 2 projets (stage/alternance) |
| **Suite** — Projets | ≥ 1 projet |

---

## Base de données des projets

> **Légende** :
> - **XP** = points d'expérience gagnés à la validation
> - **Compte pour** = le projet compte à la fois pour l'XP ET pour le nombre de projets requis
> - **XP only** = le projet donne de l'XP dans cette catégorie mais ne compte PAS dans le nombre de projets validés
> - ⭐ = projet multi-tags (compte dans plusieurs catégories = très rentable)

---

### Security (23 projets)

#### Comptent pour XP + nombre de projets

| Projet | XP | Autres tags |
|---|---|---|
| override | 35 700 | ⭐ Group, Suite, Imperative |
| rainfall | 25 200 | ⭐ Group, Imperative |
| pestilence | 15 750 | ⭐ Group, Suite, Imperative |
| ft_shield | 15 750 | ⭐ Group, Imperative |
| UnleashTheBox | 15 750 | — |
| ActiveConnect | 15 750 | — |
| ActiveTechTales | 15 750 | — |
| boot2root | 11 500 | ⭐ Group, Imperative |
| snow-crash | 9 450 | ⭐ Group, Imperative |
| woody-woodpacker | 9 450 | ⭐ Group, Imperative |
| famine | 9 450 | ⭐ Group, Imperative |
| ft_ssl_md5 | 9 450 | ⭐ Imperative |
| MicroForensX | 9 450 | — |
| darkly | 6 300 | ⭐ Group, Web, Imperative, OOP |
| ft_malcolm | 6 000 | ⭐ Imperative |
| Cybersecurity - Vaccine - Web | 1 350 | — |

#### XP only (ne comptent pas pour le nombre de projets)

| Projet | XP |
|---|---|
| Cybersecurity - arachnida - Web | 1 350 |
| Cybersecurity - ft_otp - OTP | 1 350 |
| Cybersecurity - ft_onion - Web | 1 350 |
| Cybersecurity - Reverse me - Rev | 1 350 |
| Cybersecurity - Stockholm - Malware | 1 350 |
| Cybersecurity - Inquisitor - Network | 1 350 |
| (Optional) Cybersecurity - Iron Dome | 0 |

---

### Unix & Kernel (23 projets)

> Tous comptent pour XP + nombre de projets.

| Projet | XP | Autres tags |
|---|---|---|
| kfs-3 | 35 700 | ⭐ Group |
| kfs-5 | 35 700 | ⭐ Group |
| kfs-7 | 35 700 | ⭐ Group |
| kfs-x | 35 700 | ⭐ Group |
| gbmu | 31 500 | ⭐ Group, Imperative |
| kfs-4 | 25 200 | ⭐ Group |
| kfs-6 | 25 200 | ⭐ Group |
| zappy | 25 200 | ⭐ Group, Imperative |
| kfs-2 | 15 750 | ⭐ Group, Suite |
| kfs-1 | 15 750 | ⭐ Group, Imperative |
| kfs-8 | 15 750 | ⭐ Group |
| kfs-9 | 15 750 | ⭐ Group |
| taskmaster | 9 450 | ⭐ Group, SysAdmin, Imperative |
| strace | 9 450 | ⭐ Imperative |
| little-penguin-1 | 9 450 | ⭐ Imperative |
| matt-daemon | 9 450 | ⭐ Group, Imperative |
| lem-ipc | 9 450 | ⭐ Imperative |
| nm | 9 450 | ⭐ Imperative |
| malloc | 9 450 | ⭐ Imperative |
| ft_linux | 4 200 | ⭐ Imperative |
| ft_script | 4 200 | ⭐ Imperative |
| ft_select | 4 200 | ⭐ Imperative |
| libasm | 966 | ⭐ Imperative |

---

### System Administration (11 projets)

> Tous comptent pour XP + nombre de projets.

| Projet | XP | Autres tags |
|---|---|---|
| Inception-of-Things | 25 450 | ⭐ Group, Suite |
| BGP At Doors of Autonomous Systems | 22 450 | ⭐ Group, Suite |
| ft_nmap | 15 750 | ⭐ Group |
| ActiveDiscovery | 15 750 | — |
| taskmaster | 9 450 | ⭐ Group, Unix & Kernel |
| cloud-1 | 9 450 | ⭐ Group |
| AutomaticDirectory | 9 450 | ⭐ Group |
| AdministrativeDirectory | 9 450 | ⭐ Group |
| AccessibleDirectory | 9 450 | — |
| ft_ping | 4 200 | — |
| ft_traceroute | 4 200 | — |

---

### Artificial Intelligence (27 projets)

#### Comptent pour XP + nombre de projets

| Projet | XP | Autres tags |
|---|---|---|
| gomoku | 25 200 | ⭐ Group |
| Cow-Neck-TID | 20 000 | ⭐ Group |
| Leaffliction | 15 750 | ⭐ Group |
| expert-system | 9 450 | ⭐ Group |
| krpsim | 9 450 | ⭐ Group |
| multilayer-perceptron | 9 450 | — |
| total-perspective-vortex | 9 450 | ⭐ Suite |
| Learn2Slither | 9 450 | — |
| ready set boole | 7 000 | — |
| matrix | 7 000 | — |
| dslr | 6 000 | ⭐ Group |
| ft_linear_regression | 4 200 | — |
| Python - 4 - Dod | 2 545 | — |
| Data Science - 4 | 2 545 | — |
| Python Module 04 | 90 | — |

#### XP only

| Projet | XP |
|---|---|
| Python - 0 - Starting | 545 |
| Python - 1 - Array | 545 |
| Python - 2 - DataTable | 545 |
| Python - 3 - OOP | 545 |
| Data Science - 0 à 3 | 545 chacun |
| Python Module 00–03 | 70–80 chacun |

---

### Web / Web-Database (36 projets)

> Les catégories **Web** (RNCP 6 Opt1) et **Web - Database** (RNCP 7 Opt2) partagent quasiment la même liste.

#### Comptent pour XP + nombre de projets

| Projet | XP | Autres tags |
|---|---|---|
| music-room | 25 200 | ⭐ Group, Mobile, OOP |
| hypertube | 15 750 | ⭐ Group, OOP |
| red-tetris | 15 750 | ⭐ Group, OOP |
| matcha | 9 450 | ⭐ Group, OOP |
| h42n42 | 9 450 | ⭐ Functional, OOP |
| Tokenizer | 9 450 | — |
| TokenizeArt | 9 450 | — |
| darkly | 6 300 | ⭐ Group, Security, OOP |
| camagru | 4 200 | ⭐ OOP |
| RoR - 3 - Final | 3 475 | ⭐ OOP |
| Symfony - 3 - Final | 3 475 | ⭐ OOP |
| Django - 3 - Final | 3 475 | ⭐ OOP |
| Piscine Ruby on Rails | 0 | ⭐ OOP |
| Piscine Python Django | 0 | ⭐ OOP |
| Piscine PHP Symfony | 0 | ⭐ OOP |

#### XP only

| Projet | XP |
|---|---|
| RoR / Symfony / Django - 1 - Base | 3 475 chacun |
| RoR / Symfony / Django - 0 - Oob | 1 500 chacun |
| RoR / Symfony / Django - 2 - SQL | 1 000 chacun |
| Modules 0 (Initiation, Starting, etc.) | 0 |

---

### Mobile (11 projets)

#### Comptent pour XP + nombre de projets

| Projet | XP | Autres tags |
|---|---|---|
| music-room | 25 200 | ⭐ Group, Web, OOP |
| swifty-proteins | 15 750 | ⭐ Group, OOP |
| Peace_Break | 9 000 | — |
| ft_hangouts | 4 200 | ⭐ OOP |
| swifty-companion | 4 200 | ⭐ OOP |
| Mobile - 5 - Manage data and display | 3 000 | ⭐ OOP |
| Piscine Swift iOS | 0 | ⭐ Web, OOP |

#### XP only

| Projet | XP |
|---|---|
| Mobile - 3 - Design | 2 000 |
| Mobile - 4 - Auth and dataBase | 2 000 |
| Mobile - 2 - API and data | 1 000 |
| Mobile - 1 - Structure and logic | 950 |
| Mobile - 0 - Basic of the mobile application | 500 |

---

### Imperative Programming (26 projets)

> Tous comptent pour XP + nombre de projets.

| Projet | XP | Autres tags |
|---|---|---|
| override | 35 700 | ⭐ Group, Suite, Security |
| gbmu | 31 500 | ⭐ Group, Unix & Kernel |
| rainfall | 25 200 | ⭐ Group, Security |
| zappy | 25 200 | ⭐ Group, Unix & Kernel |
| kfs-2 | 15 750 | ⭐ Group, Suite, Unix & Kernel |
| kfs-1 | 15 750 | ⭐ Group, Unix & Kernel |
| pestilence | 15 750 | ⭐ Group, Suite, Security |
| ft_shield | 15 750 | ⭐ Group, Security |
| boot2root | 11 500 | ⭐ Group, Security |
| taskmaster | 9 450 | ⭐ Group, Unix & Kernel, SysAdmin |
| strace | 9 450 | ⭐ Unix & Kernel |
| snow-crash | 9 450 | ⭐ Group, Security |
| little-penguin-1 | 9 450 | ⭐ Unix & Kernel |
| woody-woodpacker | 9 450 | ⭐ Group, Security |
| matt-daemon | 9 450 | ⭐ Group, Unix & Kernel |
| famine | 9 450 | ⭐ Group, Security |
| ft_ssl_md5 | 9 450 | ⭐ Security |
| lem-ipc | 9 450 | ⭐ Unix & Kernel |
| nm | 9 450 | ⭐ Unix & Kernel |
| malloc | 9 450 | ⭐ Unix & Kernel |
| darkly | 6 300 | ⭐ Group, Security, Web, OOP |
| ft_malcolm | 6 000 | ⭐ Security |
| ft_linux | 4 200 | ⭐ Unix & Kernel |
| ft_script | 4 200 | ⭐ Unix & Kernel |
| ft_select | 4 200 | ⭐ Unix & Kernel |
| libasm | 966 | ⭐ Unix & Kernel |

---

### Functional Programming (12 projets)

#### Comptent pour XP + nombre de projets

| Projet | XP | Autres tags |
|---|---|---|
| ft_turing | 9 450 | ⭐ Group |
| h42n42 | 9 450 | ⭐ Web, OOP |
| ft_ality | 4 200 | ⭐ Group |
| OCAML - Monoids and Monads - 3 | 3 475 | — |
| Piscine OCaml | 0 | — |

#### XP only

| Projet | XP |
|---|---|
| OCAML - Functor - 1 | 2 250 |
| OCAML - Object Oriented Programming - 2 | 2 225 |
| OCAML - Pattern Matching and Data Types - 0 | 1 500 |
| OCAML - Basic syntax and semantics - 0 | 0 |
| OCAML - Recursion and higher-order functions - 0 | 0 |
| OCAML - Imperative features - 1 | 0 |
| OCAML - Object Oriented Programming - 1 | 0 |

---

### Object Oriented Programming (53 projets)

#### Comptent pour XP + nombre de projets (top projets)

| Projet | XP | Autres tags |
|---|---|---|
| bomberman | 25 200 | ⭐ Group |
| hypertube | 15 750 | ⭐ Group, Web |
| swifty-proteins | 15 750 | ⭐ Group, Mobile |
| red-tetris | 15 750 | ⭐ Group, Web |
| fix-me | 15 750 | — |
| nibbler | 9 450 | ⭐ Group |
| matcha | 9 450 | ⭐ Group, Web |
| h42n42 | 9 450 | ⭐ Web, Functional |
| swingy | 9 450 | — |
| darkly | 6 300 | ⭐ Group, Web, Security |
| ft_hangouts | 4 200 | ⭐ Mobile |
| swifty-companion | 4 200 | ⭐ Mobile |
| camagru | 4 200 | ⭐ Web |
| avaj-launcher | 4 200 | — |
| RoR / Django / Symfony - 3 - Final | 3 475 | ⭐ Web |
| Mobile - 5 - Manage data and display | 3 000 | ⭐ Mobile |
| Piscine Object - Module 05 | 1 890 | — |
| Piscine Swift iOS | 0 | ⭐ Web, Mobile |
| Piscine PHP Symfony / RoR / Django | 0 | ⭐ Web |

#### XP only (modules piscines)

> Nombreux modules RoR, Symfony, Django (0 à 3 475 XP) et modules Mobile (0 à 2 000 XP) et Piscine Object (945 à 1 890 XP).

---

### Group (68 projets)

> Les projets **Group** sont des projets de groupe. **Au moins 2** requis pour tous les RNCP. Top 20 :

| Projet | XP | Tags spécialisation |
|---|---|---|
| kfs-3 / kfs-5 / kfs-7 / kfs-x | 35 700 | Unix & Kernel |
| war / death | 35 700 | — |
| override | 35 700 | Security, Suite, Imperative |
| gbmu | 31 500 | Unix & Kernel, Imperative |
| Open Project | 31 500 | — |
| Inception-of-Things | 25 450 | SysAdmin, Suite |
| gomoku | 25 200 | AI |
| bomberman | 25 200 | OOP |
| rainfall | 25 200 | Security, Imperative |
| music-room | 25 200 | Web, Mobile, OOP |
| kfs-4 / kfs-6 | 25 200 | Unix & Kernel |
| zappy | 25 200 | Unix & Kernel, Imperative |
| BGP At Doors... | 22 450 | SysAdmin, Suite |
| rt | 20 750 | Suite |
| Cow-Neck-TID | 20 000 | AI |
| cloud-1 | 9 450 | SysAdmin |
| snow-crash | 9 450 | Security, Imperative |
| darkly | 6 300 | Security, Web, Imperative, OOP |

---

### Work (14 projets)

> Projets de stage, alternance ou startup. **Au moins 2** requis pour tous les RNCP.
> L'algorithme ne sélectionne pas les Work automatiquement — c'est l'utilisateur qui choisit son parcours pro parmi 4 options.

#### Options Work disponibles

| Option | Projets | Durée | XP total |
|---|---|---|---|
| ⚡ **2× Stage 6 mois** (recommandé) | Work Experience I + Work Experience II | 12 mois | 105 000 |
| 📋 Alternance 1 an + Stage | Alternance RNCP 7 - 1 an + Work Experience I | 18 mois | 132 000 |
| 📅 Alternance 2 ans | Alternance RNCP 7 - 2 ans (compte pour 2 Work) | 24 mois | 180 000 |
| 🚀 Startup + Stage | Startup Experience + Work Experience I | 12 mois | 105 000 |

#### Tous les projets Work du cursus

| Projet | XP | Commentaire |
|---|---|---|
| Alternance / Apprentissage RNCP 7 - 2 ans | 180 000 | Contrat 2 ans (RNCP 7) — compte pour 2 Work |
| Alternance / Apprentissage RNCP 6 - 2 ans | 150 000 | Contrat 2 ans (RNCP 6) — compte pour 2 Work |
| Alternance / Apprentissage RNCP 7 - 1 an | 90 000 | Contrat 1 an (RNCP 7) |
| Alternance / Apprentissage RNCP 6 - 1 an | 90 000 | Contrat 1 an (RNCP 6) |
| Work Experience II | 63 000 | Stage 6 mois (2ème expérience) |
| Startup Experience | 63 000 | Expérience startup (6 mois min) |
| Apprenticeship I | 42 000 | Apprentissage |
| Work Experience I | 42 000 | Stage 6 mois (1ère expérience) |

---

### Suite (11 projets)

> Projets avancés (suite d'un autre projet). **Au moins 1** requis pour tous les RNCP.

| Projet | XP | Autres tags |
|---|---|---|
| override | 35 700 | ⭐ Group, Security, Imperative |
| Inception-of-Things | 25 450 | ⭐ Group, SysAdmin |
| BGP At Doors... | 22 450 | ⭐ Group, SysAdmin |
| rt | 20 750 | ⭐ Group |
| kfs-2 | 15 750 | ⭐ Group, Unix & Kernel |
| pestilence | 15 750 | ⭐ Group, Security, Imperative |
| doom-nukem | 15 750 | ⭐ Group |
| 42sh | 15 750 | ⭐ Group |
| total-perspective-vortex | 9 450 | ⭐ AI |
| humangl | 4 200 | ⭐ Group |

---

## Comment le chemin est calculé

`scripts/golden_path.py` résout un programme linéaire en nombres entiers : il choisit les projets qui remplissent toutes les conditions du titre (level, XP et nombre de projets de chaque option, 2 projets de groupe, projet Suite, prérequis) pour le moins de semaines de travail possible. Ce que tu as déjà validé est déduit de chaque condition.

- **Route la plus rapide** : le moins de travail possible, quel que soit le sujet des projets.
- **Route la plus formatrice** : les projets incontournables du domaine choisi sont imposés, et les autres sont pris de préférence parmi ceux qui servent au métier (`scripts/careers.json`).
- **Expériences en entreprise** : la formule choisie (stages, alternance, startup) apporte son XP et sa durée.

Les durées des projets sont des estimations (`scripts/effort.json`) et les notes visées montent jusqu'à 125 quand le bonus est couramment obtenu : prends le résultat comme un ordre de grandeur.

---

## Architecture du projet

```
Path_finder/
├── Makefile                        # make = installe et lance le site
├── requirements.txt                # Flask, requests, scipy
├── app.py                          # serveur Flask : pages, calcul des chemins, connexion 42
├── .env                            # clés de l'application 42, optionnel (non versionné)
│
├── scripts/
│   ├── golden_path.py              # le calcul des chemins
│   ├── check_paths.py              # vérification indépendante des chemins (make check)
│   ├── build_catalog.py            # construit static/projects_catalog.json
│   ├── careers.json                # parcours par domaine
│   ├── effort.json                 # durée estimée de chaque projet
│   ├── prereqs.json                # prérequis du Holy Graph
│   ├── gcc_rules.json              # règles Group / Work / Suite
│   ├── intra_projects.txt          # XP, statut, solo ou groupe
│   ├── intra_marks.txt             # notes réellement obtenues
│   ├── fetch_data.py               # ancien outil : lit un profil par l'API 42
│   └── patch_tags.py               # ancien outil : tags RNCP de data/data.json
│
├── templates/
│   └── index.html                  # la page
│
└── static/
    ├── projects_catalog.json       # catalogue des projets et des titres RNCP
    ├── css/app.css                 # styles
    ├── js/app.js                   # logique de l'interface
    ├── js/ferro.js                 # interrupteur de thème et vague d'encre
    ├── js/theme.js                 # palettes de couleur
    ├── sw.js, manifest.webmanifest # application installable
    └── css/style.css, js/main.js   # ancienne interface, plus utilisée
```

---

*Développé par un étudiant 42 Paris — abendrih*
