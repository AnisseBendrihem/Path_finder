/* PathFinder — golden path par titre RNCP, pour n'importe quel profil.
   Le visiteur entre son level et ses projets valides ; le serveur calcule le
   chemin le plus court (POST /api/golden) ; on coche les projets au fur et a mesure. */

(() => {
"use strict";

const STORE = "pathfinder-v4";
const COALITION = 1.042;
const BLOCKED = new Set(["forbidden", "closed"]);
const $ = id => document.getElementById(id);

const REL = {3: "Incontournable", 2: "Très utile", 1: "Utile"};

let LEVELS = [], RNCP = [], PROJECTS = [], CAREERS = [], BY_ID = new Map(), BY_NAME = new Map(), BY_SHORT = new Map();
const DEGREE = {6: "bac+3/4", 7: "bac+5"};

let GOLDEN = null, loading = false, fetchTimer = null, requestNo = 0;
let AUTH = {configured: false, login: null}, BY_SLUG = new Map(), WORK_PLANS = [];

const state = {
    level: 0,           // level saisi (contient deja les projets "inclus")
    events: 0,
    workMark: 100,
    work: "stages",     // formule en entreprise : stages, alt1, alt2, startup
    core: false,        // tronc commun termine
    bonus: false,
    track: "",
    career: "",         // domaine vise (cyber, cloud, ia...), "" = aucun
    goal: "",           // niveau de titre vise avec ce domaine : "6" ou "7"
    mode: "career",     // "career" = chemin le plus formateur, "fast" = le plus rapide
    tab: "",            // onglet de la page Parcours : "titre" ou "domaine"
    done: [],           // [{id, mark, counted}] counted = XP ajoutee au level saisi (coche ici)
    plans: {},          // {track ou track@domaine: [{id, mark}]}
    login: "",          // login intra, si le profil vient d'une connexion 42
    prefer: [],         // projets deja commences (departage a effort egal)
    snap: null,         // profil utilise pour le dernier calcul des chemins
};

// ---------- utilitaires ----------

const fmt = n => Math.round(n).toLocaleString("fr-FR");
const esc = s => String(s).replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const norm = s => s.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[\s_\-]+/g, "");
const lvl = l => (Math.floor(l * 100 + 1e-9) / 100).toFixed(2);     // 42 tronque, n'arrondit pas
const dec = n => String(Math.round(n * 10) / 10).replace(".", ",");
const duration = w => w >= 50 ? `${dec(w / 52)} an${w >= 78 ? "s" : ""}` : w >= 8 ? `${dec(w / 4.345)} mois` : w < 1 ? `${Math.max(1, Math.round(w * 7))} jours` : `${dec(w)} semaine${w >= 2 ? "s" : ""}`;
const plural = (n, w) => `${n} ${w}${n > 1 ? "s" : ""}`;

function levelToXp(level) {
    const max = LEVELS.length - 1;
    if (level <= 0) return 0;
    if (level >= max) return LEVELS[max];
    const b = Math.floor(level);
    return LEVELS[b] + (level - b) * (LEVELS[b + 1] - LEVELS[b]);
}

function xpToLevel(xp) {
    const max = LEVELS.length - 1;
    if (xp >= LEVELS[max]) return max;
    let l = 0;
    while (l < max && LEVELS[l + 1] <= xp) l++;
    return l + (xp - LEVELS[l]) / (LEVELS[l + 1] - LEVELS[l]);
}

const track = () => RNCP.find(r => r.id === state.track) || RNCP[0];
const shortSlug = p => p.slug.replace(/^42cursus-/, "");
const career = () => CAREERS.find(c => c.id === state.career) || null;
const formative = () => !!career() && state.mode === "career";
const low = s => /^[A-Z][a-zà-ÿ]/.test(s) ? s[0].toLowerCase() + s.slice(1) : s;    // garde "IA", "3D", "DevOps"
const rncpLevel = r => r.type.replace(/\D/g, "");
/* Le meilleur titre d'un domaine a un niveau donne : le titre du domaine a son
   propre niveau, sinon celui que le serveur a trouve le plus proche du domaine */
function bestTrack(c, level) {
    const natural = RNCP.find(r => r.id === c.track);
    if (natural && rncpLevel(natural) === level) return natural.id;
    const found = GOLDEN && GOLDEN.career === c.id && GOLDEN.career_best && GOLDEN.career_best[level];
    return found || (RNCP.find(r => rncpLevel(r) === level) || natural || RNCP[0]).id;
}
/* Sans domaine : le titre le plus rapide a obtenir a un niveau donne */
function fastestTrack(level) {
    const best = (GOLDEN ? GOLDEN.paths : []).filter(p => rncpLevel(p) === level).sort((a, b) => a.effort_weeks - b.effort_weeks)[0];
    return best ? best.track : "";
}
function chooseCareer(id, level) {
    state.career = id;
    const c = career();
    if (!c) return;
    const natural = RNCP.find(r => r.id === c.track);
    state.goal = level || (natural ? rncpLevel(natural) : "7");
    state.track = bestTrack(c, state.goal);
}
const relOf = p => { const c = career(), r = c && c.projects[shortSlug(p)]; return r ? {score: r[0], why: r[1]} : null; };
// Chemin calcule par le serveur : le plus rapide, ou le plus formateur pour le domaine
const goldenIn = (id, forCareer) => {
    const list = GOLDEN && (forCareer ? (GOLDEN.career === state.career ? GOLDEN.career_paths : null) : GOLDEN.paths);
    return list ? list.find(p => p.track === id) : undefined;
};
const golden = id => goldenIn(id, formative());
const planKey = () => formative() ? `${state.track}@${state.career}` : state.track;
const plan = () => state.plans[planKey()] || [];
const ownPlan = () => state.plans[planKey()] || (state.plans[planKey()] = []);
const maxMark = p => p.max_mark || 125;
const doneOf = id => state.done.find(d => d.id === id);
const gainOf = (p, mark) => p.xp * mark / 100 * (state.bonus ? COALITION : 1);
const coreDone = () => state.core || state.done.some(d => BY_ID.get(d.id).slug === "ft_transcendence");
const xpNow = () => levelToXp(state.level) + state.done.filter(d => d.counted).reduce((a, d) => a + gainOf(BY_ID.get(d.id), d.mark), 0);
const workCount = p => /2 ans/.test(p.name) ? 2 : 1;      // un contrat de 2 ans compte pour 2 experiences
const workPlan = () => WORK_PLANS.find(w => w.id === state.work) || WORK_PLANS[0];
/* Experiences qu'il reste a faire avec une formule, pour un titre (meme regle que le serveur) */
function worksFor(plan, t) {
    const done = new Set(state.done.map(d => d.id));
    let need = t.experiences - state.done.map(d => BY_ID.get(d.id)).filter(p => p.work).reduce((a, p) => a + workCount(p), 0);
    const out = [];
    for (const raw of plan.projects) {
        const p = BY_NAME.get(raw.replace("{n}", rncpLevel(t)).toLowerCase());
        if (need <= 0) break;
        if (p && !done.has(p.id)) { out.push(p); need -= workCount(p); }
    }
    return out;
}
const isSolo = p => !p.work && (p.solo === true || (!p.team && !p.group));

function teamLabel(p) {
    if (p.work) return "En entreprise";
    if (p.solo === true) return "Solo";
    if (p.team) {
        const [a, b] = p.team.split("-");
        return a === b ? `Groupe de ${a}` : `Groupe de ${a} à ${b}`;
    }
    return p.group ? "En groupe" : "Solo";
}

function goldenItems(g) {
    if (!g) return [];
    return g.projects.map(x => ({p: BY_NAME.get(x.name.toLowerCase()), mark: x.mark}))
        .filter(x => x.p).map(x => ({id: x.p.id, mark: x.mark}));
}

function save() {
    try { localStorage.setItem(STORE, JSON.stringify(state)); } catch (e) { /* stockage indisponible */ }
}

// ---------- chemins calcules par le serveur ----------

function snapshot() {
    return {
        level: Number(lvl(xpToLevel(xpNow()))),
        validated: state.done.map(d => ({name: BY_ID.get(d.id).name, mark: d.mark})).sort((a, b) => a.name.localeCompare(b.name)),
        work_mark: state.workMark,
        prefer: state.prefer,
        career: state.career,
        work: state.work,
    };
}

/* keepChecked : on garde en tete du chemin les etapes deja cochees */
async function loadGolden({fresh = false, keepChecked = false, sync = false} = {}) {
    // sync : si le profil a bouge depuis le dernier calcul (projets coches), on repart de la situation actuelle
    if (sync && state.snap && JSON.stringify({...snapshot(), career: 0}) !== JSON.stringify({...state.snap, career: 0})) fresh = keepChecked = true;
    if (fresh || !state.snap) state.snap = snapshot();
    state.snap.career = state.career;
    const no = ++requestNo;
    loading = true;
    render();
    let result = null;
    try {
        const r = await fetch("/api/golden", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(state.snap)});
        result = r.ok ? await r.json() : null;
    } catch (e) { /* hors ligne : on garde les chemins deja enregistres */ }
    if (no !== requestNo) return;       // une demande plus recente est partie entre-temps
    GOLDEN = result;
    loading = false;

    if (GOLDEN && GOLDEN.paths.length) {
        const variants = [[GOLDEN.paths, ""]];
        if (GOLDEN.career_paths) variants.push([GOLDEN.career_paths, `@${GOLDEN.career}`]);
        const fresh_keys = new Set();
        for (const [list, suffix] of variants) for (const g of list) {
            const key = g.track + suffix;
            fresh_keys.add(key);
            if (!fresh && state.plans[key]) continue;          // chemin deja charge ou modifie
            const kept = keepChecked ? (state.plans[key] || []).filter(i => doneOf(i.id)) : [];
            const ids = new Set(kept.map(i => i.id));
            state.plans[key] = [...kept, ...goldenItems(g).filter(i => !ids.has(i.id))];
        }
        // Les chemins d'un autre domaine dataient de l'ancien profil
        if (fresh) for (const key of Object.keys(state.plans)) if (!fresh_keys.has(key)) delete state.plans[key];
        // Le meilleur titre de l'autre niveau n'est connu qu'une fois les chemins calcules
        if (career() && state.goal && GOLDEN.career === state.career && rncpLevel(track()) === state.goal
            && (state.followGoal || !RNCP.some(r => r.id === state.track))) state.track = bestTrack(career(), state.goal);
        state.followGoal = false;
        if (!RNCP.some(r => r.id === state.track)) state.track = career() ? career().track : GOLDEN.best;
    }
    if (!RNCP.some(r => r.id === state.track)) state.track = RNCP[RNCP.length - 2].id;
    render();
}

function profileChanged() {
    clearTimeout(fetchTimer);
    render();
    fetchTimer = setTimeout(() => loadGolden({fresh: true}), 500);
}

// ---------- calcul ----------

function compute() {
    const t = track();
    const now = xpNow();
    const core = coreDone();
    let xp = now, effort = 0, work = 0;
    const seen = new Set(state.done.map(d => BY_ID.get(d.id).name.toLowerCase()));

    const steps = plan().map((it, i) => {
        const p = BY_ID.get(it.id);
        const d = doneOf(it.id);
        if (d) return {i, it, p, done: true, mark: d.mark, gain: d.counted ? gainOf(p, d.mark) : 0, counted: true, groupOk: p.group && !p.core && core, warns: []};

        const mark = Math.min(it.mark, maxMark(p));
        const gain = gainOf(p, mark);
        const before = xpToLevel(xp);
        xp += gain;
        if (p.work) work += p.weeks || 0; else effort += p.weeks || 0;

        const warns = [];
        if (it.mark > maxMark(p)) warns.push(`Personne n'a eu plus de ${maxMark(p)} sur ce projet : compté à ${maxMark(p)}`);
        else if (it.mark > 100 && p.bonus_rate != null && p.bonus_rate < 0.3) warns.push(`Bonus difficile : seulement ${Math.round(p.bonus_rate * 100)} % l'obtiennent`);
        if (p.pass_rate != null && p.pass_rate < 0.65) warns.push(`Projet exigeant : ${Math.round(p.pass_rate * 100)} % de réussite`);
        if (p.min_level && before < p.min_level) warns.push(`Il faut être level ${p.min_level} pour s'inscrire`);
        const missing = (p.requires || []).filter(g => !g.some(n => seen.has(n.toLowerCase())));
        if (missing.length) warns.push(`L'intra conseille de faire avant : ${missing.map(g => g.join(" ou ")).join(", ")}`);
        seen.add(p.name.toLowerCase());
        return {i, it, p, done: false, mark, gain, after: xpToLevel(xp), warns, counted: mark >= 50, groupOk: p.group && !p.core && core};
    });

    const endXp = xp;
    const endLevel = xpToLevel(endXp);
    const inPlan = new Set(plan().map(i => i.id));
    // Tout ce qui compte pour le diplome : deja valide (dans le chemin ou non) + prevu
    const counted = [
        ...state.done.filter(d => !inPlan.has(d.id)).map(d => { const p = BY_ID.get(d.id); return {p, gain: p.xp * d.mark / 100, groupOk: p.group && !p.core && core}; }),
        ...steps.filter(s => s.counted).map(s => ({p: s.p, gain: s.done ? s.p.xp * s.mark / 100 : s.gain, groupOk: s.groupOk})),
    ];

    const conds = [
        {label: "Avoir fini le tronc commun", ok: core, detail: core ? "C'est fait." : "ft_transcendence n'est pas encore validé."},
        {label: `Atteindre le level ${t.level}`, ok: Number(lvl(endLevel)) >= t.level, detail: `Avec ce chemin tu finis au level ${lvl(endLevel)}.`},
        {label: `Avoir validé ${t.events} events`, ok: state.events >= t.events, detail: `Tu en as ${state.events}.`},
    ];
    for (const o of t.options) {
        const oxp = counted.filter(r => r.p.tags.includes(o.key)).reduce((a, r) => a + r.gain, 0);
        const n = counted.filter(r => r.p.count_tags.includes(o.key)).length;
        conds.push({label: `${o.key} : ${plural(o.count, "projet")} et ${fmt(o.xp)} XP`, ok: oxp >= o.xp && n >= o.count,
            detail: `Tu arrives à ${plural(n, "projet")} et ${fmt(oxp)} XP.`});
    }
    const nGroup = counted.filter(r => r.groupOk).length;
    const nWork = counted.filter(r => r.p.work).reduce((a, r) => a + workCount(r.p), 0);
    const nSuite = counted.filter(r => r.p.suite).length;
    conds.push({label: "Valider 2 projets de groupe après le tronc commun", ok: nGroup >= 2, detail: `Tu arrives à ${nGroup}.`});
    conds.push({label: `Faire ${plural(t.experiences, "expérience")} en entreprise`, ok: nWork >= t.experiences, detail: `Tu arrives à ${nWork}.`});
    conds.push({label: `Valider ${plural(t.suite, "projet")} « Suite »`, ok: nSuite >= t.suite, detail: `Tu arrives à ${nSuite}.`});

    return {t, steps, now, endXp, endLevel, effort, work, conds};
}

// ---------- rendu ----------

const VIEWS = ["chemin", "parcours", "conditions", "profil"];

/* Parcours : les 4 titres avec leur chemin le plus rapide, puis les domaines */
function renderChoice(t, noProfile) {
    const c = career();
    const title = r => `${r.type} — ${r.title}`;
    const stat = g => g ? `${plural(g.n_projects, "projet")} · ${duration(g.effort_weeks)} · ${g.n_relevant} dans ton domaine` : loading ? "calcul…" : "—";

    $("choice-lead").innerHTML = noProfile
        ? 'Les durées partent du level 0 : indique ton level dans <a href="#profil">Profil</a> pour un calcul à ta mesure.'
        : "Deux façons de choisir : viser directement un titre, ou partir du métier qui t'intéresse.";

    // Le choix en cours, en une ligne
    const g = golden(t.id);
    $("current").innerHTML = `
        <div><small>Ton choix actuel</small>
            <b>${c ? `${esc(c.name)} · route la plus ${formative() ? "formatrice" : "rapide"}` : "Chemin le plus rapide"}</b>
            <span>${esc(title(t))}${g ? ` · ${plural(g.n_projects, "projet")} · ${duration(g.effort_weeks)}${g.work_weeks ? ` + ${duration(g.work_weeks)} en entreprise` : ""}` : ""}</span></div>
        <a class="btn" href="#chemin">Voir mon chemin</a>`;

    // Un seul onglet a la fois : par titre, ou par domaine
    const tab = state.tab || (c ? "domaine" : "titre");
    $("by-title").hidden = tab !== "titre";
    $("by-domain").hidden = tab !== "domaine";
    document.querySelectorAll("#choice-tabs [data-tab]").forEach(b => b.setAttribute("aria-selected", String(b.dataset.tab === tab)));

    // 1. Les quatre titres : pour chacun, le chemin le plus rapide. Le plus rapide de chaque niveau est la golden path.
    $("titles").innerHTML = RNCP.map(r => {
        const g = goldenIn(r.id, false);
        const level = rncpLevel(r);
        const chosen = !c && r.id === t.id, mine = c && r.id === t.id;
        return `<div class="opt${chosen || mine ? " on" : ""}">
            <span class="over">${esc(r.type)} · ${DEGREE[level]} · level ${r.level}</span>
            <b>${esc(r.title)}</b>
            <span class="big">${g ? duration(g.effort_weeks) : loading ? "…" : "—"}</span>
            <small>${g ? `${plural(g.n_projects, "projet")}${g.work_weeks ? ` + ${duration(g.work_weeks)} en entreprise` : ""} · level final ${lvl(g.final_level)}` : "&nbsp;"}</small>
            <div class="push">
                <span class="badges">${fastestTrack(level) === r.id ? `<span class="pill gold">Golden path ${esc(r.type)}</span>` : ""}${mine ? '<span class="pill accent">Titre de ton parcours</span>' : ""}</span>
                <button class="btn ${chosen ? "primary" : "ghost"} small" data-track="${r.id}">${chosen ? "Chemin choisi" : "Chemin le plus rapide"}</button>
            </div>
        </div>`;
    }).join("");

    // 2. Les domaines
    $("no-career").hidden = !c;
    $("domains").innerHTML = CAREERS.map(d => `<button class="opt" data-career="${d.id}" aria-pressed="${d.id === state.career}">
            <b>${esc(d.name)}</b><span>${esc(d.pitch)}</span>
            <small class="jobs">${d.jobs.map(esc).join(" · ")}</small>
        </button>`).join("");

    $("goals-section").hidden = $("routes-section").hidden = $("picks-section").hidden = !c;
    if (!c) return;

    // 3. Le meilleur titre du domaine a chaque niveau
    $("goals-title").innerHTML = `<span class="step-no">2</span>Le niveau du titre`;
    $("goals").innerHTML = ["6", "7"].map(level => {
        const r = RNCP.find(x => x.id === bestTrack(c, level));
        return `<button class="opt" data-goal="${level}" aria-pressed="${t.id === r.id}">
            <span class="over">${esc(r.type)} · ${DEGREE[level]} · level ${r.level} · ${r.events} events</span>
            <b>${esc(r.title)}</b>
            <span>${r.id === c.track
                ? "Le titre le plus proche de ce domaine : ses projets comptent directement pour le diplôme."
                : `Aucun titre RNCP ${level} ne porte sur ce domaine : c'est celui qui laisse le plus de place à ses projets.`}</span>
            <small class="tail">${stat(goldenIn(r.id, true))}</small>
        </button>`;
    }).join("");

    // 4. La route : formatrice ou rapide
    const route = (mode, name, text, g) => `<button class="opt" data-mode="${mode}" aria-pressed="${state.mode === mode}">
        <b>${name}</b><span>${text}</span><small class="tail">${stat(g)}</small>
    </button>`;
    $("routes-title").innerHTML = `<span class="step-no">3</span>La route vers le ${esc(t.type)}`;
    $("routes").innerHTML =
        route("career", "La plus formatrice", `Les incontournables en ${esc(low(c.name))}, puis les projets les plus utiles au métier pour remplir les conditions du titre.`, goldenIn(t.id, true)) +
        route("fast", "La plus rapide", "Le moins de travail possible pour obtenir le titre, quel que soit le sujet des projets.", goldenIn(t.id, false));

    const mine = golden(t.id);
    $("routes-sum").innerHTML = `<b>${esc(c.name)}</b> · ${esc(title(t))} · route la plus ${formative() ? "formatrice" : "rapide"}` +
        (mine ? ` — ${plural(mine.n_projects, "projet")}, ${duration(mine.effort_weeks)}${mine.work_weeks ? ` + ${duration(mine.work_weeks)} en entreprise` : ""}` : "");

    const inPlan = new Set(plan().map(i => i.id));
    $("picks-title").textContent = `Les ${Object.keys(c.projects).length} projets qui comptent en ${low(c.name)}`;
    $("picks").innerHTML = Object.entries(c.projects)
        .map(([key, [score, why]]) => ({p: BY_SHORT.get(key), score, why})).filter(x => x.p)
        .sort((a, b) => b.score - a.score || (a.p.weeks || 9) - (b.p.weeks || 9))
        .map(({p, score, why}) => `<div class="row pick">
            <div class="cell main"><b>${esc(p.name)}</b><small class="learn"><span class="rel r${score}">${REL[score]}</span>${esc(why)}</small></div>
            <div class="cell"><b class="num">${fmt(p.xp)} XP</b><small>${esc(teamLabel(p))}${p.weeks ? ` · ${duration(p.weeks)}` : ""}</small></div>
            <div class="cell amount">${doneOf(p.id) ? '<span class="pill ok">Validé</span>'
                : inPlan.has(p.id) ? '<span class="pill accent">Dans ton chemin</span>'
                : `<button class="btn ghost small" data-add="${p.id}">Ajouter</button>`}</div>
        </div>`).join("");
}

function uses(p, t, s) {
    const keys = t.options.map(o => o.key);
    const out = p.tags.filter(k => keys.includes(k));
    if (s.groupOk) out.push("projet de groupe");
    if (p.suite) out.push("projet Suite");
    if (p.work) out.push("expérience en entreprise");
    return out;
}

function showView() {
    let view = location.hash.replace("#", "");
    if (view === "objectif" || view === "diplomes") view = "parcours";      // anciens liens
    if (!VIEWS.includes(view)) view = "chemin";
    $("content").dataset.view = view;
    document.querySelectorAll(".page[data-view]").forEach(el => { el.hidden = el.dataset.view !== view; });
    document.querySelectorAll("#nav a").forEach(a => {
        if (a.getAttribute("href") === `#${view}`) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
    });
    window.scrollTo(0, 0);
}

/* Profil lu sur l'intra apres une connexion 42 : il remplace le profil saisi a la main */
function applyIntra(profile) {
    state.login = profile.login || "";
    state.level = profile.level || 0;
    if (profile.events != null) state.events = profile.events;
    state.prefer = profile.in_progress || [];
    state.done = (profile.validated || [])
        .map(v => ({p: BY_SLUG.get(v.slug) || BY_NAME.get(String(v.name).toLowerCase()), mark: v.mark}))
        .filter(x => x.p).map(x => ({id: x.p.id, mark: x.mark, counted: false}));
    state.core = state.done.some(d => BY_ID.get(d.id).slug === "ft_transcendence");
    state.plans = {};
    state.snap = null;
}

function renderAuth() {
    const on = !!state.login;
    $("login-chip").hidden = on || !AUTH.configured;
    $("auth-logout").hidden = !on;
    $("auth-login-label").textContent = on ? "Actualiser depuis l'intra" : "Se connecter avec 42";
    $("auth-login").toggleAttribute("aria-disabled", !AUTH.configured);
    $("auth-text").textContent = on
        ? `Profil de ${state.login}, lu sur l'intra : level, projets validés et events. Reconnecte-toi pour le mettre à jour après une validation.`
        : AUTH.configured
            ? "Connecte-toi avec ton compte 42 : ton level, tes projets validés et tes events sont remplis tout seuls. Rien n'est gardé sur le serveur."
            : "La connexion 42 n'est pas encore réglée sur ce serveur : il faut les clés d'une application 42 dans le fichier .env (voir le README). En attendant, remplis ton profil à la main ci-dessous.";
}

function renderWorks(t) {
    const plan = workPlan();
    if (!plan) return;
    $("work-note").textContent = `Pour le ${t.type}`;
    $("titles-note").innerHTML = `Le chemin le plus rapide de chacun, avec : ${esc(plan.label.toLowerCase())}. <a href="#profil">Changer</a>`;
    $("works").innerHTML = WORK_PLANS.map(w => {
        const list = worksFor(w, t);
        const weeks = list.reduce((a, p) => a + (p.weeks || 0), 0);
        const xp = list.reduce((a, p) => a + p.xp * state.workMark / 100, 0);
        return `<button class="opt" data-work="${w.id}" aria-pressed="${w.id === plan.id}">
            <b>${esc(w.label)}</b><span>${esc(w.text)}</span>
            <span class="big">${list.length ? duration(weeks) : "Fait"}</span>
            <small>${list.length ? `${list.map(p => esc(p.name)).join(" + ")} · ${fmt(xp)} XP` : "Tu as déjà les expériences demandées."}</small>
        </button>`;
    }).join("");
}

function renderStart() {
    renderAuth();
    const n = state.done.filter(d => !d.counted).length;
    $("start-line").textContent = state.level <= 0 && !state.done.length
        ? "Entre ton level actuel : les chemins se calculent pour toi. Ton profil est enregistré dans ce navigateur."
        : `Level ${lvl(state.level)}, ${plural(state.events, "event")}, ${plural(n, "projet")} déjà validé${n > 1 ? "s" : ""}. Modifie ces valeurs et les chemins se recalculent.`;
    $("done-chips").innerHTML = state.done.filter(d => !d.counted).map(d => {
        const p = BY_ID.get(d.id);
        return `<span class="done-chip">${esc(p.name)}<button data-undone="${p.id}" aria-label="Retirer ${esc(p.name)}">×</button></span>`;
    }).join("") || '<span class="hint">Aucun pour l\'instant.</span>';
}

function render() {
    if (!RNCP.length) return;
    const res = compute();
    const {t, steps} = res;
    const g = golden(t.id);
    const todo = steps.filter(s => !s.done);
    const projects = todo.filter(s => !s.p.work);
    const works = todo.filter(s => s.p.work);
    const nSolo = projects.filter(s => isSolo(s.p)).length;
    const nDone = steps.length - todo.length;
    const okCount = res.conds.filter(c => c.ok).length;
    const allOk = okCount === res.conds.length;
    const missing = LEVELS[t.level] - res.endXp;
    const reached = Number(lvl(res.endLevel)) >= t.level;
    const untouched = g && JSON.stringify(plan()) === JSON.stringify(goldenItems(g));
    const c = career();
    const isBest = fastestTrack(rncpLevel(t)) === t.id;
    const noProfile = state.level <= 0 && !state.done.length;
    const nowLevel = xpToLevel(res.now);

    renderStart();
    renderChoice(t, noProfile);
    renderWorks(t);

    // En-tete
    const status = untouched ? "" : nDone ? "en cours" : "modifié";
    $("kicker").textContent = c
        ? `Parcours ${c.name} · ${formative() ? "route la plus formatrice" : "route la plus rapide"}${status ? ` · ${status}` : ""}`
        : `${isBest ? `Golden path ${t.type}` : "Chemin le plus rapide pour ce titre"}${status ? ` · ${status}` : ""}`;
    const sw = $("mode-switch");
    sw.hidden = !c;
    sw.innerHTML = `<button data-mode="career" aria-pressed="${state.mode === "career"}">Formateur</button><button data-mode="fast" aria-pressed="${state.mode === "fast"}">Rapide</button>`;
    const nRel = c ? projects.filter(s => relOf(s.p)).length : 0;
    $("hero-title").innerHTML = `${esc(t.type)}<span class="soft">${esc(t.title)}</span>`;
    const parts = [];
    if (projects.length) parts.push(`<b>${plural(projects.length, "projet")}</b>`);
    if (works.length) parts.push(`<b>${plural(works.length, "expérience")} en entreprise</b>`);
    $("lead").innerHTML = noProfile ? 'Commence par indiquer ton level dans <a href="#profil">Mon profil</a> : le chemin s\'adapte à toi.'
        : loading ? "Calcul du chemin le plus court…"
        : (parts.length ? `Il te reste ${parts.join(" et ")} à valider. ` : "Tu as tout validé dans ce chemin. ") +
          (c && projects.length ? `${nRel} sur ${projects.length} ${nRel > 1 ? "sont" : "est"} dans ton domaine. ` : "") +
          (allOk ? "Avec ça, toutes les conditions du diplôme sont remplies."
            : !reached ? `<span class="short">Il manque encore ${fmt(missing)} XP pour le level ${t.level}.</span>`
            : `<span class="short">${plural(res.conds.length - okCount, "condition")} du diplôme ${res.conds.length - okCount > 1 ? "restent" : "reste"} à remplir.</span>`);

    // Chiffres
    $("tiles").innerHTML = `
        <div class="figure"><span class="figure-label">Level actuel</span><span class="figure-value">${lvl(nowLevel)}</span><span class="figure-note">level ${t.level} requis</span></div>
        <div class="figure ${reached ? "ok" : "alert"}"><span class="figure-label">Level à la fin</span><span class="figure-value">${lvl(res.endLevel)}</span><span class="figure-note">${reached ? "objectif atteint" : `encore ${fmt(missing)} XP`}</span></div>
        <div class="figure"><span class="figure-label">Projets restants</span><span class="figure-value">${projects.length}</span><span class="figure-note">${projects.length - nSolo} en groupe, ${nSolo} en solo</span></div>
        <div class="figure"><span class="figure-label">Temps estimé</span><span class="figure-value">${res.effort ? duration(res.effort) : "—"}</span><span class="figure-note">${res.work ? `+ ${duration(res.work)} en entreprise` : "hors entreprise"}</span></div>`;

    const scale = Math.max(t.level * 1.06, res.endLevel * 1.02, 1);
    $("bar-fill").style.width = `${Math.min(100, nowLevel / scale * 100)}%`;
    $("bar-plan").style.width = `${Math.min(100, res.endLevel / scale * 100)}%`;
    $("bar-goal").style.left = `${t.level / scale * 100}%`;
    $("bar-goal-label").textContent = `level ${t.level} requis`;

    // Rail
    $("rail-level").textContent = lvl(nowLevel);
    $("rail-bar").style.width = `${Math.min(100, nowLevel / t.level * 100)}%`;
    $("rail-goal").textContent = nowLevel >= t.level ? `level ${t.level} atteint` : `objectif ${t.level} · ${t.type}`;
    $("nav-left").hidden = !todo.length;
    $("nav-left").textContent = todo.length;
    $("nav-conds").textContent = `${okCount}/${res.conds.length}`;

    // Etapes
    $("reset").hidden = !g || (untouched && !state.done.some(d => d.counted));
    $("progress").hidden = !steps.length;
    $("progress-count").textContent = `${nDone} sur ${steps.length} validé${nDone > 1 ? "s" : ""}`;
    $("progress-next").textContent = todo.length ? ` · prochain : ${todo[0].p.name}` : " · chemin terminé";
    $("progress-fill").style.width = `${steps.length ? nDone / steps.length * 100 : 0}%`;

    const empty = $("empty");
    empty.hidden = steps.length > 0;
    empty.textContent = loading ? "Calcul du chemin le plus court…" : noProfile ? "Indique ton level dans « Profil » pour obtenir ton chemin." : "Aucun projet pour l'instant. Ajoute-en un ci-dessous.";

    $("steps").innerHTML = steps.map(s => {
        const u = uses(s.p, t, s);
        const team = `<span class="pill ${isSolo(s.p) ? "solo" : ""}">${esc(teamLabel(s.p))}</span>`;
        const rel = relOf(s.p);
        return `
        <li class="row step${s.done ? " done" : ""}">
            <button class="check" data-check="${s.p.id}" role="checkbox" aria-checked="${s.done}" aria-label="${esc(s.p.name)} validé">✓</button>
            <details class="cell main">
                <summary><b>${esc(s.p.name)}</b>${rel ? `<span class="rel r${rel.score}">${REL[rel.score]}</span>` : ""}${s.warns.length ? '<span class="rel alert">À savoir</span>' : ""}
                    <small class="why">${u.length ? u.map(esc).join(" · ") : "Pour l'XP du level"}</small></summary>
                ${rel ? `<small class="learn">${esc(rel.why)}</small>` : ""}
                ${s.warns.map(w => `<small class="warn">${esc(w)}</small>`).join("")}
                ${!rel && !s.warns.length ? `<small class="learn">${u.length ? `Ce projet compte pour : ${u.map(esc).join(", ")}.` : "Ce projet sert seulement à faire monter ton level."}</small>` : ""}
                <span class="team-inline">${team}</span>
            </details>
            <div class="cell team">${team}<small>${s.done ? "validé" : s.p.weeks ? `environ ${duration(s.p.weeks)}` : ""}</small></div>
            <label class="mark"><input type="number" min="0" max="125" value="${s.done ? s.mark : s.it.mark}" data-mark="${s.i}" aria-label="${s.done ? "Note obtenue" : "Note visée"} pour ${esc(s.p.name)}">%</label>
            <div class="cell amount">${s.done
                ? `<b class="hit">Validé</b><small>${s.gain ? `+${fmt(s.gain)} XP` : "déjà compté"}</small>`
                : `<b class="${s.after >= t.level ? "hit" : ""}">${lvl(s.after)}</b><small>+${fmt(s.gain)} XP</small>`}</div>
            <div class="tools">${s.done ? "" : `
                <button class="icon-btn" data-act="up" data-i="${s.i}" ${s.i === 0 ? "disabled" : ""} aria-label="Monter" title="Monter">↑</button>
                <button class="icon-btn" data-act="down" data-i="${s.i}" ${s.i === steps.length - 1 ? "disabled" : ""} aria-label="Descendre" title="Descendre">↓</button>
                <button class="icon-btn danger" data-act="rm" data-i="${s.i}" aria-label="Retirer" title="Retirer du chemin">×</button>`}</div>
        </li>`;
    }).join("");

    // Conditions
    $("conds-title").textContent = `Ce qu'il faut pour le ${t.type}`;
    $("conds-hint").textContent = `${t.title}. ` + (allOk ? `Ton chemin remplit les ${res.conds.length} conditions.` : `Ton chemin remplit ${okCount} conditions sur ${res.conds.length}.`);
    $("conds").innerHTML = res.conds.map(c => `
        <li>
            <span class="item-label">${esc(c.label)}<small>${esc(c.detail)}</small></span>
            <span class="pill ${c.ok ? "ok" : "warn"}">${c.ok ? "Rempli" : "À faire"}</span>
        </li>`).join("");

    save();
}

// ---------- recherche de projet ----------

function makeSearch(inputId, boxId, exclude, onPick) {
    const input = $(inputId), box = $(boxId);
    const draw = () => {
        const q = norm(input.value.trim());
        if (!q) { box.hidden = true; return; }
        const skip = exclude();
        const hits = PROJECTS
            .filter(p => !skip.has(p.id))
            .map(p => ({p, r: norm(p.name).startsWith(q) ? 0 : norm(p.name).includes(q) ? 1 : norm(p.slug).includes(q) ? 2 : -1}))
            .filter(x => x.r >= 0)
            .sort((a, b) => a.r - b.r || b.p.completions - a.p.completions)
            .slice(0, 10);
        box.innerHTML = hits.length
            ? hits.map(({p}, i) => `<div class="sug${i ? "" : " active"}" data-id="${p.id}">
                <span>${esc(p.name)}<small>${esc(teamLabel(p))}</small></span>
                <span>${fmt(p.xp)} XP${p.max_mark ? ` · note max ${p.max_mark}` : ""}</span></div>`).join("")
            : '<div class="sug-none">Aucun projet trouvé</div>';
        box.hidden = false;
    };
    const pick = id => { input.value = ""; box.hidden = true; onPick(id); };
    input.addEventListener("input", draw);
    input.addEventListener("focus", draw);
    input.addEventListener("blur", () => { box.hidden = true; });
    input.addEventListener("keydown", e => {
        const items = [...box.querySelectorAll(".sug")];
        const cur = items.findIndex(x => x.classList.contains("active"));
        if (e.key === "ArrowDown" || e.key === "ArrowUp") {
            e.preventDefault();
            if (!items.length) return;
            const next = (cur + (e.key === "ArrowDown" ? 1 : -1) + items.length) % items.length;
            items.forEach((x, i) => x.classList.toggle("active", i === next));
            items[next].scrollIntoView({block: "nearest"});
        } else if (e.key === "Enter" && items.length) {
            e.preventDefault();
            pick(Number(items[Math.max(0, cur)].dataset.id));
        } else if (e.key === "Escape") { input.value = ""; input.blur(); }
    });
    box.addEventListener("mousedown", e => {
        const el = e.target.closest(".sug");
        if (!el) return;
        e.preventDefault();
        pick(Number(el.dataset.id));
    });
}

// ---------- evenements ----------

function toggleDone(id) {
    const i = state.done.findIndex(d => d.id === id);
    if (i >= 0) { state.done.splice(i, 1); render(); return; }
    const it = plan().find(x => x.id === id);
    const p = BY_ID.get(id);
    state.done.push({id, mark: Math.min(it ? it.mark : 100, maxMark(p)), counted: true});
    render();
}

function downloadProfile() {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([JSON.stringify(state, null, 1)], {type: "application/json"}));
    a.download = "pathfinder-profil.json";
    a.click();
    URL.revokeObjectURL(a.href);
}

async function importProfile(file) {
    const msg = $("import-msg");
    try {
        const data = JSON.parse(await file.text());
        if (!data || typeof data !== "object" || !Array.isArray(data.done) || typeof data.plans !== "object") throw new Error();
        localStorage.setItem(STORE, JSON.stringify(data));
        location.reload();
    } catch (e) {
        msg.textContent = "Ce fichier n'est pas un profil PathFinder. Choisis un fichier exporté depuis cette page.";
    }
}

function bind() {
    // Domaine vise et type de route
    $("domains").addEventListener("click", e => {
        const b = e.target.closest("[data-career]");
        if (!b) return;
        chooseCareer(b.dataset.career);
        state.tab = "domaine";
        loadGolden({sync: true});
    });
    $("goals").addEventListener("click", e => {
        const b = e.target.closest("[data-goal]");
        if (!b) return;
        chooseCareer(state.career, b.dataset.goal);
        state.followGoal = loading;      // chemins pas encore la : on ajustera a leur arrivee
        render();
    });
    // La route : formatrice ou rapide (tuiles de la page Parcours, bascule de la page Mon chemin)
    document.addEventListener("click", e => {
        const b = e.target.closest("[data-mode]");
        if (!b) return;
        const last = !!b.closest("#routes");     // a lire avant render(), qui remplace les tuiles
        state.mode = b.dataset.mode;
        render();
        // sur la page Parcours c'est le dernier choix : on ouvre la roadmap
        if (last) location.hash = "chemin";
    });
    $("picks").addEventListener("click", e => {
        const b = e.target.closest("[data-add]");
        if (!b) return;
        const p = BY_ID.get(Number(b.dataset.add));
        ownPlan().push({id: p.id, mark: Math.min(100, maxMark(p))});
        render();
    });
    $("works").addEventListener("click", e => {
        const b = e.target.closest("[data-work]");
        if (!b || b.dataset.work === state.work) return;
        state.work = b.dataset.work;
        profileChanged();
    });
    $("auth-login").addEventListener("click", e => { if (!AUTH.configured) e.preventDefault(); });
    $("auth-logout").addEventListener("click", async () => {
        try { await fetch("/auth/logout", {method: "POST"}); } catch (e) { /* hors ligne */ }
        state.login = "";
        render();
    });
    $("export").addEventListener("click", downloadProfile);
    $("import").addEventListener("click", () => $("import-file").click());
    $("import-file").addEventListener("change", e => { if (e.target.files[0]) importProfile(e.target.files[0]); });

$("titles").addEventListener("click", e => {
        const b = e.target.closest("[data-track]");
        if (!b) return;
        state.tab = "titre";
        state.career = "";          // un titre choisi directement = son chemin le plus rapide
        state.track = b.dataset.track;
        render();
        location.hash = "chemin";
    });
    $("no-career").addEventListener("click", () => { state.career = ""; render(); });
    $("choice-tabs").addEventListener("click", e => {
        const b = e.target.closest("[data-tab]");
        if (!b) return;
        state.tab = b.dataset.tab;
        render();
    });

    $("steps").addEventListener("click", e => {
        const c = e.target.closest("[data-check]");
        if (c) { toggleDone(Number(c.dataset.check)); return; }
        const b = e.target.closest("button[data-act]");
        if (!b) return;
        const i = Number(b.dataset.i), items = ownPlan();
        if (b.dataset.act === "rm") items.splice(i, 1);
        if (b.dataset.act === "up" && i > 0) [items[i - 1], items[i]] = [items[i], items[i - 1]];
        if (b.dataset.act === "down" && i < items.length - 1) [items[i + 1], items[i]] = [items[i], items[i + 1]];
        render();
    });
    $("steps").addEventListener("change", e => {
        if (e.target.dataset.mark === undefined) return;
        const it = plan()[Number(e.target.dataset.mark)];
        const v = Math.max(0, Math.min(125, Math.round(Number(e.target.value) || 0)));
        const d = doneOf(it.id);
        if (d) d.mark = v; else it.mark = v;
        render();
    });
    $("steps").addEventListener("keydown", e => {
        if (e.target.dataset.mark !== undefined && e.key === "Enter") e.target.blur();
    });

    // Recalcul : on repart de la situation actuelle, en gardant les etapes cochees
    $("reset").addEventListener("click", () => loadGolden({fresh: true, keepChecked: true}));

    makeSearch("search", "suggest",
        () => new Set([...plan().map(i => i.id), ...state.done.map(d => d.id)]),
        id => { const p = BY_ID.get(id); ownPlan().push({id, mark: Math.min(125, maxMark(p))}); render(); });

    // Point de depart
    makeSearch("search-done", "suggest-done",
        () => new Set(state.done.map(d => d.id)),
        id => { state.done.push({id, mark: 100, counted: false}); profileChanged(); });
    $("done-chips").addEventListener("click", e => {
        const b = e.target.closest("[data-undone]");
        if (!b) return;
        state.done = state.done.filter(d => d.id !== Number(b.dataset.undone));
        profileChanged();
    });
    $("f-level").addEventListener("input", e => {
        const v = parseFloat(e.target.value);
        state.level = Number.isFinite(v) ? Math.max(0, Math.min(30, v)) : 0;
        // Le level saisi contient tout ce qui est valide jusqu'ici
        state.done.forEach(d => { d.counted = false; });
        profileChanged();
    });
    $("f-events").addEventListener("input", e => { state.events = Math.max(0, parseInt(e.target.value, 10) || 0); render(); });
    $("f-work").addEventListener("input", e => { state.workMark = Math.max(0, Math.min(125, parseInt(e.target.value, 10) || 100)); profileChanged(); });
    $("f-core").addEventListener("change", e => { state.core = e.target.checked; render(); });
    $("f-bonus").addEventListener("change", e => { state.bonus = e.target.checked; render(); });

    // Theme clair / sombre et palettes, gardes dans ce navigateur. Le changement se repand en vague d'encre (ferro.js).
    const theme = $("theme"), root = document.documentElement;
    const palToggle = $("palette-toggle"), palList = $("palette-list");
    const remember = (key, value) => { try { localStorage.setItem(key, value); } catch (e) { /* tant pis */ } };
    // Couleurs d'une palette dans un mode : papier, carte, brume, filet, encre, gris, accents...
    const tones = (id, mode) => (window.PF_PALETTES.find(p => p.id === id) || window.PF_PALETTES[0])[mode].split(" ").map(x => "#" + x);
    const renderPalettes = () => {
        const mode = root.classList.contains("dark") ? "dark" : "light";
        palList.innerHTML = window.PF_PALETTES.map(p => {
            const c = p[mode].split(" ").map(x => "#" + x);
            return `<button type="button" class="pal" role="radio" data-pal="${p.id}" aria-checked="${p.id === root.dataset.palette}"
                style="--pp:${c[0]};--pl:${c[3]};--pi:${c[4]};--pa:${c[7]}">${p.name}
                <span aria-hidden="true"><i style="background:${c[7]}"></i><i style="background:${c[6]}"></i><i style="background:${c[4]}"></i></span></button>`;
        }).join("");
        $("palette-name").textContent = (window.PF_PALETTES.find(p => p.id === root.dataset.palette) || {}).name || "";
        theme.setAttribute("aria-checked", String(root.classList.contains("dark")));
    };
    // L'interrupteur : la rainure s'allume de la couleur d'accent de la palette, en version sombre.
    const ink = window.PFInk.themeSwitch(theme, $("theme-canvas"), {
        isDark: () => root.classList.contains("dark"),
        apply: dark => {
            root.classList.toggle("dark", dark);
            window.pfApplyPalette(root.dataset.palette);
            remember("pathfinder-theme", dark ? "dark" : "light");
            renderPalettes();
        },
        colors: () => ({ember: tones(root.dataset.palette, "dark")[7], slot: tones(root.dataset.palette, "light")[3], slotDark: tones(root.dataset.palette, "dark")[3]}),
        edge: () => tones(root.dataset.palette, "dark")[7],
    });
    const openPalettes = open => { palList.hidden = !open; palToggle.setAttribute("aria-expanded", String(open)); };
    palToggle.addEventListener("click", () => openPalettes(palList.hidden));
    palList.addEventListener("click", e => {
        const b = e.target.closest(".pal");
        if (!b || b.dataset.pal === root.dataset.palette) return;
        // La nouvelle couleur se repand depuis la pastille cliquee, comme l'encre depuis l'interrupteur.
        const box = b.getBoundingClientRect();
        const mode = root.classList.contains("dark") ? "dark" : "light";
        window.PFInk.swap({
            origin: {x: box.left + box.width / 2, y: box.top + box.height / 2},
            edge: tones(b.dataset.pal, mode)[7],
            update: () => {
                window.pfApplyPalette(b.dataset.pal);
                remember("pathfinder-palette", b.dataset.pal);
                renderPalettes();
                ink.recolor();
            },
        });
    });
    document.addEventListener("click", e => { if (!e.target.closest(".palette")) openPalettes(false); });
    document.addEventListener("keydown", e => { if (e.key === "Escape" && !palList.hidden) { openPalettes(false); palToggle.focus(); } });
    renderPalettes();
    window.addEventListener("hashchange", showView);

    document.addEventListener("keydown", e => {
        if (e.key === "/" && !["INPUT", "TEXTAREA"].includes(document.activeElement.tagName)) {
            e.preventDefault();
            location.hash = "chemin";
            $("search").focus();
        }
    });
}

// ---------- demarrage ----------

async function getJson(url) {
    try {
        const r = await fetch(url);
        return r.ok ? await r.json() : null;
    } catch (e) { return null; }
}

async function init() {
    const cat = await getJson("/static/projects_catalog.json");
    if (!cat) {
        $("hero-title").textContent = "Catalogue introuvable — lance : make catalog";
        return;
    }
    LEVELS = cat.levels; RNCP = cat.rncp; PROJECTS = cat.projects;
    BY_ID = new Map(PROJECTS.map(p => [p.id, p]));
    BY_NAME = new Map(PROJECTS.map(p => [p.name.toLowerCase(), p]));
    BY_SHORT = new Map(PROJECTS.map(p => [shortSlug(p), p]));
    BY_SLUG = new Map(PROJECTS.map(p => [p.slug, p]));
    AUTH = await getJson("/api/auth") || AUTH;
    WORK_PLANS = await getJson("/api/work-plans") || [];
    CAREERS = await getJson("/api/careers") || [];

    let saved = null;
    try { saved = JSON.parse(localStorage.getItem(STORE)); } catch (e) { /* rien */ }
    if (saved && typeof saved === "object") {
        Object.assign(state, saved);
        state.done = (state.done || []).filter(d => BY_ID.has(d.id));
        state.plans = state.plans || {};
        for (const id of Object.keys(state.plans)) state.plans[id] = state.plans[id].filter(i => BY_ID.has(i.id));
        if (!career()) state.career = "";
    } else {
        // Premiere visite : si un profil local existe (data/profile.json), on part de lui
        const profile = await getJson("/api/profile");
        if (profile) {
            state.level = profile.level || 0;
            state.events = profile.events || 0;
            state.workMark = profile.work_mark || 100;
            state.prefer = profile.in_progress || [];
            state.done = (profile.validated || [])
                .map(v => ({p: BY_NAME.get(v.name.toLowerCase()), mark: v.mark}))
                .filter(x => x.p).map(x => ({id: x.p.id, mark: x.mark, counted: false}));
            state.core = state.done.some(d => BY_ID.get(d.id).slug === "ft_transcendence");
        }
    }

    // Retour de la connexion 42 : le serveur remet le profil lu sur l'intra, une seule fois
    const query = new URLSearchParams(location.search);
    let authMsg = "";
    if (query.get("connexion") === "ok") {
        const profile = await getJson("/api/me");
        if (profile) applyIntra(profile); else authMsg = "La connexion a réussi mais le profil n'a pas pu être lu. Réessaie.";
    } else if (query.get("connexion") === "erreur") authMsg = "La connexion avec l'intra n'a pas abouti. Réessaie, ou remplis ton profil à la main.";
    else if (query.get("connexion") === "absente") authMsg = "La connexion 42 n'est pas réglée sur ce serveur.";
    if (query.has("connexion")) history.replaceState(null, "", location.pathname + (location.hash || "#chemin"));
    $("auth-msg").textContent = authMsg;

    // Lien partageable : /?domaine=cyber&route=rapide ouvre directement ce parcours
    if (CAREERS.some(c => c.id === query.get("domaine"))) {
        chooseCareer(query.get("domaine"), ["6", "7"].includes(query.get("titre")) ? query.get("titre") : "");
        state.followGoal = true;
        if (query.get("route")) state.mode = query.get("route") === "rapide" ? "fast" : "career";
        history.replaceState(null, "", location.pathname + (location.hash || "#chemin"));
    }

    $("f-level").value = state.level || "";
    $("f-events").value = state.events || "";
    $("f-work").value = state.workMark;
    $("f-core").checked = coreDone();
    $("f-bonus").checked = state.bonus;
    // Premiere visite : on choisit d'abord son domaine, puis on donne son level
    if (state.level <= 0 && !state.done.length && !location.hash) location.hash = "parcours";
    if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => { /* pas grave */ });
    showView();
    $("foot").textContent =
        "XP, prérequis et notes relevés sur l'intra 42 et GCC (novembre 2026). Les durées sont des estimations avec IA, " +
        "à prendre comme un ordre de grandeur. Ton profil est enregistré dans ce navigateur. " +
        "PathFinder est un outil d'étudiants, sans lien officiel avec l'école 42.";

    bind();
    await loadGolden();
}

init();
})();
