# 🎮 42 RNCP PathFinder — Prompt & Spécification Complète

## Contexte

Je suis étudiant à l'École 42 Paris. J'ai terminé le tronc commun (common core) et je suis maintenant en phase de spécialisation (mastery). Pour obtenir mon diplôme RNCP (reconnu par l'État français), je dois valider un ensemble de conditions spécifiques : accumuler un certain nombre d'XP dans des catégories précises (Security, Unix/Kernel, System Administration...), valider un nombre minimum de projets par catégorie, atteindre le niveau 21, et valider des projets de groupe, de travail (stages), et de suite.

Le problème : il y a des dizaines de projets disponibles, chacun avec des tags différents (certains comptent pour plusieurs catégories à la fois), des XP différents, et des niveaux de difficulté/temps variés. Choisir manuellement les bons projets sans en faire trop ni trop peu est très complexe.

## L'application : 42 RNCP PathFinder

### Objectif

Une application web qui se connecte à l'API de l'intra 42, récupère toutes les données de l'étudiant et des projets disponibles, puis calcule le chemin optimal de projets à faire pour valider un diplôme RNCP donné selon 3 stratégies différentes.

### Fonctionnement

#### Étape 1 — Connexion à l'API 42
- L'étudiant se connecte via OAuth2 avec ses identifiants API 42 (CLIENT_ID + CLIENT_SECRET générés sur https://profile.intra.42.fr/oauth/applications)
- L'app récupère automatiquement :
  - Le profil de l'étudiant (niveau actuel, cursus)
  - Tous les projets déjà validés par l'étudiant
  - L'XP accumulée par catégorie/tag
  - Tous les projets disponibles dans le cursus 21 avec leurs détails :
    - XP (champ "difficulty" dans l'API)
    - Tags (Security, Unix & Kernel, System Administration, Group, Work, Suite, etc.)
    - Nom, slug, description
  - Les conditions RNCP depuis la page GCC (Grand Cursus Checker) si accessible via API, sinon hardcodées

#### Étape 2 — Sélection du diplôme visé
L'étudiant choisit parmi :
- RNCP 6 - Option 1
- RNCP 6 - Option 2
- RNCP 7 - Option 1
- RNCP 7 - Option 2

Chaque RNCP a ses propres conditions (seuils d'XP par tag, nombre de projets par catégorie, niveau minimum, etc.)

#### Étape 3 — Sélection du mode de run

##### 🏎️ Fast Run — "Je veux le diplôme le plus vite possible"
- Algorithme : maximiser le ratio XP/temps pour chaque condition
- Priorité absolue aux projets multi-tags (un projet qui compte pour Security + Group + Suite = jackpot)
- Sélectionner le nombre minimum absolu de projets pour cocher TOUTES les cases
- Trier par facilité/rapidité d'exécution
- Résultat : le plan le plus court vers le diplôme

##### 🎯 Opti Run — "Je veux le diplôme + un profil métier concret"
- L'étudiant sélectionne son orientation métier parmi :
  - DevOps / Cloud
  - Intelligence Artificielle / Data Science
  - Développement Web (Frontend / Backend / Fullstack)
  - Cybersécurité
  - Systèmes / Embarqué / Kernel
  - Product Management / PO technique
  - (autres si pertinent)
- Algorithme : parmi tous les projets qui valident les conditions RNCP, sélectionner ceux qui sont les plus pertinents et valorisés sur le marché du travail en 2025-2026 pour le métier choisi
- Prendre en compte :
  - Les technologies utilisées dans chaque projet et leur pertinence actuelle
  - La valeur CV de chaque projet (ce qui impressionne les recruteurs)
  - Les certifications ou compétences connexes que le projet aide à préparer
- Résultat : un plan qui te donne le diplôme ET un profil employable dans ton domaine

##### 🏆 I Have Time Run — "Je veux le profil le plus puissant possible"
- Pas de contrainte de temps
- Sélectionner les projets les plus formateurs et impressionnants techniquement
- Prioriser :
  - Les projets qui enseignent des skills rares et recherchés
  - Les projets complexes qui montrent une vraie maîtrise (kernel, compilateurs, systèmes distribués, etc.)
  - Les projets qui font la différence sur un CV face à d'autres candidats
  - La diversité des compétences (pas juste aller en profondeur dans un seul domaine)
- Résultat : le profil technique le plus solide et impressionnant, tout en validant le RNCP

#### Calcul basé sur l'état actuel de l'étudiant
Avant de proposer un plan, l'app doit d'abord calculer **où en est l'étudiant** :
- **Niveau actuel** (ex: 11.44) → combien d'XP totale il faut encore pour atteindre le niveau 21
- **XP déjà accumulée par tag** : pour chaque catégorie RNCP (Security, Unix/Kernel, SysAdmin...), calculer combien d'XP l'étudiant a déjà grâce à ses projets validés. L'app doit croiser la liste des projets validés avec les tags de chaque projet pour savoir par exemple "tu as déjà 12 000 XP en Security, il t'en manque 38 000"
- **Projets déjà validés par tag** : compter combien de projets sont déjà validés dans chaque catégorie (ex: "1/3 projets Security validés")
- **Projets Group/Work/Suite déjà validés** : même logique
- L'algorithme de sélection ne doit proposer que les projets **restants** nécessaires pour combler les gaps, pas repartir de zéro

Cela signifie que le plan est **100% personnalisé** : deux étudiants avec des parcours différents auront des recommandations différentes, car leurs gaps à combler ne sont pas les mêmes.

#### Étape 4 — Affichage du plan de route personnalisé
L'app affiche :
- **Dashboard état actuel** :
  - Niveau actuel → niveau cible (barre de progression)
  - Pour chaque condition RNCP : XP actuelle / XP requise + nombre de projets validés / requis
  - Pourcentage global de complétion du RNCP
- La liste des projets recommandés, triés par ordre de priorité
- Pour chaque projet : nom, XP, tags couverts, pourquoi il est recommandé
- Le total d'XP que ça donne par catégorie (pour vérifier que toutes les conditions sont couvertes)
- Les projets multi-tags mis en avant visuellement (ils sont les plus rentables)
- Une visualisation type roadmap / timeline
- **Simulation** : montrer l'état des conditions RNCP APRÈS avoir fait tous les projets recommandés (pour prouver que le plan fonctionne)

### Conditions RNCP connues (exemple pour RNCP 7 — à compléter avec les autres options)

```
RNCP 7 - Conditions :
- Has at least 50k XP in Security (tag: Security)
- Validate 3 Security Projects (tag: Security)
- Has at least 30k XP in Unix/Kernel (tag: Unix & Kernel)
- Validate 2 Unix/Kernel Projects (tag: Unix & Kernel)
- Has at least 50k XP in System Administration (tag: System Administration)
- Validate 3 System Administration Projects (tag: System Administration)
- Must be at least level 21 (cursus 21)
- Validate 2 Group Projects (tag: Group)
- Validate 2 Work Projects (tag: Work)
- Validate 1 Suite Project (tag: Suite)
```

### API 42 — Endpoints utiles

Base URL : `https://api.intra.42.fr/v2`
Auth : OAuth2 client_credentials → POST `/oauth/token`

Endpoints clés :
- `GET /v2/users/{login}` — Profil étudiant (niveau, cursus)
- `GET /v2/users/{user_id}/projects_users` — Projets de l'étudiant (validés ou non, avec le status "finished" et "validated?" pour savoir lesquels sont validés)
- `GET /v2/cursus/{cursus_id}/projects` — Tous les projets du cursus (cursus_id = 21)
- `GET /v2/projects/{project_id}` — Détails d'un projet (XP = champ "difficulty", tags, sessions)
- `GET /v2/projects/{project_id}/tags` — Tags d'un projet
- `GET /v2/project_data` — Data des projets pour le graph
- `GET /v2/project_sessions` — Sessions de projets (peut contenir l'XP)
- `GET /v2/tags` — Liste de tous les tags
- `GET /v2/cursus_users` filtré sur l'étudiant — Contient le level exact et l'XP totale dans le cursus

Calcul de l'XP par tag :
- Il n'y a PAS d'endpoint direct "XP par tag" — il faut le calculer manuellement :
  1. Récupérer tous les projets validés de l'étudiant (`projects_users` avec status=finished + validated=true)
  2. Pour chaque projet validé, récupérer ses tags et son XP (difficulty)
  3. Additionner l'XP par tag pour obtenir le total par catégorie
- C'est ce croisement de données qui rend l'app utile : elle fait automatiquement un calcul que personne ne fait à la main

Notes API :
- Rate limit : ~2 requêtes/seconde
- Pagination : `page[size]=100&page[number]=X`
- L'XP d'un projet se trouve dans le champ "difficulty" du projet ou de sa project_session
- Les tags indiquent les catégories (Security, Unix & Kernel, System Administration, Group, Work, Suite)
- Cursus ID principal = 21

### Stack technique suggérée

- **Backend** : Python (requests pour l'API, Flask ou FastAPI pour servir l'app)
- **Frontend** : HTML/CSS/JS ou React (interface de sélection + affichage des résultats)
- **Algorithme** : Optimisation combinatoire (sélection de sous-ensemble avec contraintes multiples)
- **Data** : Cache JSON des projets pour éviter de spammer l'API à chaque utilisation

### Profil de l'étudiant qui construit ce projet

- Étudiant 42 Paris, tronc commun terminé, niveau 11.44
- Connaissances : C, Java, C++, Python, Docker, networking
- En cours d'apprentissage : Spring Boot, Spring Batch (stage Société Générale)
- Orientation carrière : Cloud/DevOps ou Product Owner technique
- Niveau en développement web/API : débutant (besoin d'explications claires et simples)

### Contraintes

- L'étudiant doit créer une application OAuth2 sur l'intra 42 pour obtenir les identifiants API
- Les données de la page GCC (Grand Cursus Checker) ne sont peut-être pas accessibles directement via API — dans ce cas, hardcoder les conditions RNCP connues et permettre de les mettre à jour manuellement
- Le script doit être bien commenté en français
- Interface simple et claire, pas besoin d'un design ultra poussé mais fonctionnel et lisible
