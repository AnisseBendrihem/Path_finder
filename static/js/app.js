/* PathFinder — golden path par titre RNCP, pour n'importe quel profil.
   Le visiteur entre son level et ses projets valides ; le serveur calcule le
   chemin le plus court (POST /api/golden) ; on coche les projets au fur et a mesure. */

(() => {
"use strict";

const STORE = "pathfinder-v4";
const COALITION = 1.042;
const BLOCKED = new Set(["forbidden", "closed"]);
const $ = id => document.getElementById(id);

let LEVELS = [], RNCP = [], PROJECTS = [], BY_ID = new Map(), BY_NAME = new Map();
let GOLDEN = null, loading = false, fetchTimer = null;

const state = {
    level: 0,           // level saisi (contient deja les projets "inclus")
    events: 0,
    workMark: 100,
    core: false,        // tronc commun termine
    bonus: false,
    track: "",
    done: [],           // [{id, mark, counted}] counted = XP ajoutee au level saisi (coche ici)
    plans: {},          // {track: [{id, mark}]}
    prefer: [],         // projets deja commences (departage a effort egal)
    snap: null,         // profil utilise pour le dernier calcul des chemins
};

// ---------- utilitaires ----------

const fmt = n => Math.round(n).toLocaleString("fr-FR");
const esc = s => String(s).replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const norm = s => s.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[\s_\-]+/g, "");
const lvl = l => (Math.floor(l * 100 + 1e-9) / 100).toFixed(2);     // 42 tronque, n'arrondit pas
const dec = n => String(Math.round(n * 10) / 10).replace(".", ",");
const duration = w => w >= 8 ? `${dec(w / 4.345)} mois` : w < 1 ? `${Math.max(1, Math.round(w * 7))} jours` : `${dec(w)} semaine${w >= 2 ? "s" : ""}`;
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
const golden = id => GOLDEN && GOLDEN.paths.find(p => p.track === id);
const plan = () => state.plans[state.track] || [];
const ownPlan = () => state.plans[state.track] || (state.plans[state.track] = []);
const maxMark = p => p.max_mark || 125;
const doneOf = id => state.done.find(d => d.id === id);
const gainOf = (p, mark) => p.xp * mark / 100 * (state.bonus ? COALITION : 1);
const coreDone = () => state.core || state.done.some(d => BY_ID.get(d.id).slug === "ft_transcendence");
const xpNow = () => levelToXp(state.level) + state.done.filter(d => d.counted).reduce((a, d) => a + gainOf(BY_ID.get(d.id), d.mark), 0);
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

function goldenItems(id) {
    const g = golden(id);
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
        validated: state.done.map(d => BY_ID.get(d.id).name).sort(),
        work_mark: state.workMark,
        prefer: state.prefer,
    };
}

/* keepChecked : on garde en tete du chemin les etapes deja cochees */
async function loadGolden({fresh = false, keepChecked = false} = {}) {
    if (fresh || !state.snap) state.snap = snapshot();
    loading = true;
    render();
    try {
        const r = await fetch("/api/golden", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(state.snap)});
        GOLDEN = r.ok ? await r.json() : null;
    } catch (e) { GOLDEN = null; }
    loading = false;

    if (GOLDEN && GOLDEN.paths.length) {
        for (const g of GOLDEN.paths) {
            if (!fresh && state.plans[g.track]) continue;      // chemin deja charge ou modifie
            const kept = keepChecked ? (state.plans[g.track] || []).filter(i => doneOf(i.id)) : [];
            const ids = new Set(kept.map(i => i.id));
            state.plans[g.track] = [...kept, ...goldenItems(g.track).filter(i => !ids.has(i.id))];
        }
        if (!RNCP.some(r => r.id === state.track)) state.track = GOLDEN.best;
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
    const nWork = counted.filter(r => r.p.work).length;
    const nSuite = counted.filter(r => r.p.suite).length;
    conds.push({label: "Valider 2 projets de groupe après le tronc commun", ok: nGroup >= 2, detail: `Tu arrives à ${nGroup}.`});
    conds.push({label: `Faire ${plural(t.experiences, "expérience")} en entreprise`, ok: nWork >= t.experiences, detail: `Tu arrives à ${nWork}.`});
    conds.push({label: `Valider ${plural(t.suite, "projet")} « Suite »`, ok: nSuite >= t.suite, detail: `Tu arrives à ${nSuite}.`});

    return {t, steps, now, endXp, endLevel, effort, work, conds};
}

// ---------- rendu ----------

const VIEWS = ["chemin", "diplomes", "conditions", "profil"];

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
    if (!VIEWS.includes(view)) view = "chemin";
    $("content").dataset.view = view;
    document.querySelectorAll(".page[data-view]").forEach(el => { el.hidden = el.dataset.view !== view; });
    document.querySelectorAll("#nav a").forEach(a => {
        if (a.getAttribute("href") === `#${view}`) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
    });
    window.scrollTo(0, 0);
}

function renderStart() {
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
    const untouched = g && JSON.stringify(plan()) === JSON.stringify(goldenItems(t.id));
    const isBest = GOLDEN && GOLDEN.best === t.id;
    const noProfile = state.level <= 0 && !state.done.length;
    const nowLevel = xpToLevel(res.now);

    renderStart();

    // En-tete
    $("kicker").textContent = untouched ? (isBest ? "Golden path" : "Chemin le plus court pour ce diplôme") : nDone ? "Chemin en cours" : "Chemin modifié";
    $("hero-title").textContent = `${t.type} — ${t.title}`;
    const parts = [];
    if (projects.length) parts.push(`<b>${plural(projects.length, "projet")}</b>`);
    if (works.length) parts.push(`<b>${plural(works.length, "expérience")} en entreprise</b>`);
    $("lead").innerHTML = noProfile ? 'Commence par indiquer ton level dans <a href="#profil">Mon profil</a> : le chemin s\'adapte à toi.'
        : loading ? "Calcul du chemin le plus court…"
        : (parts.length ? `Il te reste ${parts.join(" et ")} à valider. ` : "Tu as tout validé dans ce chemin. ") +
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

    // Diplomes
    $("tabs").innerHTML = RNCP.map(r => {
        const gp = golden(r.id);
        const best = GOLDEN && GOLDEN.best === r.id;
        return `<button class="row track" aria-pressed="${r.id === t.id}" data-track="${r.id}">
            <span class="cell main"><b>${esc(r.title)}</b><small>${esc(r.type)} · level ${r.level} · ${r.events} events</small>
                <span class="badges">${best ? '<span class="pill accent">Golden path</span>' : ""}${r.id === t.id ? '<span class="pill ok">Sélectionné</span>' : ""}</span></span>
            <span class="cell"><b>${gp ? plural(gp.n_projects, "projet") : "—"}</b><small>${gp && gp.n_works ? `+ ${plural(gp.n_works, "stage")}` : "aucun stage à faire"}</small></span>
            <span class="cell"><b>${gp ? duration(gp.effort_weeks) : loading ? "calcul…" : "—"}</b><small>de travail estimé</small></span>
            <span class="cell amount"><b class="num">${gp ? lvl(gp.final_level) : "—"}</b><small>level final</small></span>
        </button>`;
    }).join("");

    // Etapes
    $("reset").hidden = !g || (untouched && !state.done.some(d => d.counted));
    $("progress").hidden = !steps.length;
    $("progress-count").textContent = `${nDone} sur ${steps.length} validé${nDone > 1 ? "s" : ""}`;
    $("progress-next").textContent = todo.length ? ` · prochain : ${todo[0].p.name}` : " · chemin terminé";
    $("progress-fill").style.width = `${steps.length ? nDone / steps.length * 100 : 0}%`;

    const empty = $("empty");
    empty.hidden = steps.length > 0;
    empty.textContent = loading ? "Calcul du chemin le plus court…" : noProfile ? "Indique ton level dans « Mon profil » pour obtenir ton chemin." : "Aucun projet pour l'instant. Ajoute-en un ci-dessous.";

    $("steps").innerHTML = steps.map(s => {
        const u = uses(s.p, t, s);
        const team = `<span class="pill ${isSolo(s.p) ? "solo" : ""}">${esc(teamLabel(s.p))}</span>`;
        return `
        <li class="row step${s.done ? " done" : ""}">
            <button class="check" data-check="${s.p.id}" role="checkbox" aria-checked="${s.done}" aria-label="${esc(s.p.name)} validé">✓</button>
            <div class="cell main">
                <b>${esc(s.p.name)}</b>
                <small class="why">${u.length ? `Compte pour <b>${u.map(esc).join(", ")}</b>` : "Pour l'XP du level"}</small>
                ${s.warns.length ? `<small class="warn">${s.warns.map(esc).join(" · ")}</small>` : ""}
                <span class="team-inline">${team}</span>
            </div>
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

function bind() {
    $("tabs").addEventListener("click", e => {
        const b = e.target.closest("[data-track]");
        if (!b) return;
        state.track = b.dataset.track;
        render();
        location.hash = "chemin";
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

    // Theme clair / sombre, garde dans ce navigateur
    const theme = $("theme"), root = document.documentElement;
    const showTheme = () => theme.setAttribute("aria-checked", String(root.classList.contains("dark")));
    showTheme();
    theme.addEventListener("click", () => {
        const dark = root.classList.toggle("dark");
        try { localStorage.setItem("pathfinder-theme", dark ? "dark" : "light"); } catch (e) { /* tant pis */ }
        showTheme();
    });

    // Palettes : liste repliable, apercu de chaque palette dans le mode courant
    const palToggle = $("palette-toggle"), palList = $("palette-list");
    const renderPalettes = () => {
        const mode = root.classList.contains("dark") ? "dark" : "light";
        palList.innerHTML = window.PF_PALETTES.map(p => {
            const c = p[mode].split(" ").map(x => "#" + x);
            return `<button type="button" class="pal" role="radio" data-pal="${p.id}" aria-checked="${p.id === root.dataset.palette}"
                style="--pp:${c[0]};--pl:${c[3]};--pi:${c[4]};--pa:${c[7]}">${p.name}
                <span aria-hidden="true"><i style="background:${c[7]}"></i><i style="background:${c[6]}"></i><i style="background:${c[4]}"></i></span></button>`;
        }).join("");
        $("palette-name").textContent = (window.PF_PALETTES.find(p => p.id === root.dataset.palette) || {}).name || "";
    };
    const openPalettes = open => { palList.hidden = !open; palToggle.setAttribute("aria-expanded", String(open)); };
    palToggle.addEventListener("click", () => openPalettes(palList.hidden));
    palList.addEventListener("click", e => {
        const b = e.target.closest(".pal");
        if (!b) return;
        window.pfApplyPalette(b.dataset.pal);
        try { localStorage.setItem("pathfinder-palette", b.dataset.pal); } catch (e) { /* tant pis */ }
        renderPalettes();
    });
    document.addEventListener("click", e => { if (!e.target.closest(".palette")) openPalettes(false); });
    document.addEventListener("keydown", e => { if (e.key === "Escape" && !palList.hidden) { openPalettes(false); palToggle.focus(); } });
    theme.addEventListener("click", () => { window.pfApplyPalette(root.dataset.palette); renderPalettes(); });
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

    let saved = null;
    try { saved = JSON.parse(localStorage.getItem(STORE)); } catch (e) { /* rien */ }
    if (saved && typeof saved === "object") {
        Object.assign(state, saved);
        state.done = (state.done || []).filter(d => BY_ID.has(d.id));
        for (const id of Object.keys(state.plans || {})) state.plans[id] = state.plans[id].filter(i => BY_ID.has(i.id));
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

    $("f-level").value = state.level || "";
    $("f-events").value = state.events || "";
    $("f-work").value = state.workMark;
    $("f-core").checked = coreDone();
    $("f-bonus").checked = state.bonus;
    if (state.level <= 0 && !state.done.length && !location.hash) location.hash = "profil";
    showView();
    $("foot").textContent =
        "XP, prérequis et notes relevés sur l'intra 42 et GCC (novembre 2026). Les durées sont des estimations avec IA, " +
        "à prendre comme un ordre de grandeur. Ton profil est enregistré dans ce navigateur.";

    bind();
    await loadGolden();
}

init();
})();
