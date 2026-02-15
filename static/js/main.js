/* ================================================
   42 RNCP PathFinder — Frontend Logic
   ================================================ */

// --- État global ---
let selectedRncp = null;
let selectedMode = null;
let selectedOrientation = "DevOps / Cloud";
let selectedWorkChoice = "2x-stage-6mois";
let dashboardData = null;
let workOptions = [];

// Tag → CSS class mapping
const TAG_CLASSES = {
    "Security": "security",
    "Unix & Kernel": "unix",
    "System Administration": "sysadmin",
    "Group": "group",
    "Work": "work",
    "Suite": "suite",
    "Artificial Intelligence": "ai",
    "Web - Database": "web",
    "Web": "web",
    "Mobile": "mobile",
    "Imperative Programming": "imperative",
    "Functional Programming": "functional",
    "Object Oriented Programming": "oop",
};


// --- Dashboard ---

async function loadDashboard() {
    try {
        const res = await fetch("/api/dashboard");
        dashboardData = await res.json();
        renderDashboard();
    } catch (e) {
        document.getElementById("dashboard-grid").innerHTML =
            '<div class="loading">[ERR] Erreur de chargement. Verifie que data.json existe.</div>';
    }
}

function renderDashboard() {
    const d = dashboardData;

    // Student info
    document.getElementById("student-login").textContent = d.etudiant.login;
    document.getElementById("student-level").textContent = `Lv. ${d.etudiant.niveau}`;
    document.getElementById("student-projects").textContent = `${d.projets_valides} projets validés`;

    // RNCP cards
    const grid = document.getElementById("dashboard-grid");
    grid.innerHTML = "";

    for (const [name, prog] of Object.entries(d.progressions)) {
        const card = document.createElement("div");
        card.className = "rncp-card";
        card.dataset.rncp = name;
        card.onclick = () => selectRncp(name);

        const barClass = prog.percent >= 80 ? "green" : prog.percent >= 40 ? "orange" : "red";

        let conditionsHtml = "";
        for (const c of prog.conditions) {
            const icon = c.ok ? "[OK]" : "[--]";
            const miniBarClass = c.percent >= 100 ? "green" : c.percent >= 50 ? "orange" : "red";
            conditionsHtml += `
                <li>
                    <span class="icon">${icon}</span>
                    <span style="flex:1">${c.label}</span>
                    <div class="mini-bar">
                        <div class="mini-bar-fill progress-fill ${miniBarClass}" style="width:${c.percent}%"></div>
                    </div>
                </li>`;
        }

        card.innerHTML = `
            <h3>${name}</h3>
            <div class="percent">${prog.percent}%</div>
            <div class="progress-bar">
                <div class="progress-fill ${barClass}" style="width:${prog.percent}%"></div>
            </div>
            <ul class="condition-list">${conditionsHtml}</ul>
            <div style="margin-top:12px; font-size:12px; color:#666">${prog.ok}/${prog.total} conditions validées</div>
        `;
        grid.appendChild(card);
    }
}


// --- Sélection RNCP / Mode / Orientation ---

function selectRncp(name) {
    selectedRncp = name;
    document.querySelectorAll(".rncp-card").forEach(c => {
        c.classList.toggle("selected", c.dataset.rncp === name);
    });
    updateGenerateBtn();
}

function selectMode(mode) {
    selectedMode = mode;
    document.querySelectorAll(".mode-card").forEach(c => {
        c.classList.toggle("selected", c.dataset.mode === mode);
    });
    document.getElementById("orientation-section").classList.toggle("visible", mode === "opti");
    updateGenerateBtn();
}

function selectOrientation(btn) {
    selectedOrientation = btn.dataset.value;
    document.querySelectorAll(".orientation-btn").forEach(b => b.classList.remove("selected"));
    btn.classList.add("selected");
}

function updateGenerateBtn() {
    document.getElementById("generate-btn").disabled = !(selectedRncp && selectedMode);
}


// --- Work Selector ---

async function loadWorkOptions() {
    try {
        const res = await fetch("/api/work-options");
        workOptions = await res.json();
        renderWorkOptions();
    } catch (e) {
        document.getElementById("work-grid").innerHTML =
            '<div class="loading">[ERR] Erreur de chargement des options Work.</div>';
    }
}

function renderWorkOptions() {
    const grid = document.getElementById("work-grid");
    grid.innerHTML = "";

    workOptions.forEach(opt => {
        const card = document.createElement("div");
        card.className = "work-card" + (opt.id === selectedWorkChoice ? " selected" : "");
        card.dataset.id = opt.id;
        card.onclick = () => selectWorkChoice(opt.id);

        const projList = opt.projects.map(p =>
            `<li>${p.name} <span class="work-dur">${Math.round(p.duration_weeks / 4.33)} mois</span></li>`
        ).join("");

        card.innerHTML = `
            <div class="work-icon">${opt.icon}</div>
            <h4>${opt.label}</h4>
            <p>${opt.description}</p>
            <div class="work-duration">${opt.total_duration_months} mois au total</div>
            <ul class="work-proj-list">${projList}</ul>
        `;
        grid.appendChild(card);
    });
}

function selectWorkChoice(id) {
    selectedWorkChoice = id;
    document.querySelectorAll(".work-card").forEach(c => {
        c.classList.toggle("selected", c.dataset.id === id);
    });
}


// --- Génération du plan ---

async function generatePlan() {
    const btn = document.getElementById("generate-btn");
    btn.disabled = true;
    btn.textContent = "[...] Calcul en cours...";

    try {
        const res = await fetch("/api/plan", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                rncp: selectedRncp,
                mode: selectedMode,
                orientation: selectedOrientation,
                work_choice: selectedWorkChoice,
            }),
        });
        const plan = await res.json();
        renderResults(plan);
    } catch (e) {
        alert("Erreur lors du calcul : " + e.message);
    }

    btn.disabled = false;
    btn.textContent = "[RUN] Generer mon plan de route";
}


// --- Affichage des résultats ---

function renderResults(plan) {
    const resultsDiv = document.getElementById("results");
    resultsDiv.classList.add("visible");

    // Title
    const modeLabels = { fast: "> Fast Run", opti: "> Opti Run", iht: "> I Have Time" };
    document.getElementById("results-title").textContent =
        `[OK] Plan -- ${plan.rncp} -- ${modeLabels[plan.mode]}`;

    // Header stats
    const header = document.getElementById("results-header");
    const statusBadge = plan.all_conditions_met
        ? '<span class="all-ok">[OK] Toutes les conditions couvertes</span>'
        : '<span class="not-ok">[!!] Conditions non entierement couvertes</span>';

    header.innerHTML = `
        <div class="stat">
            <div class="stat-value">${plan.nb_projets}</div>
            <div class="stat-label">Projets techniques</div>
        </div>
        <div class="stat">
            <div class="stat-value">${plan.total_xp.toLocaleString()}</div>
            <div class="stat-label">XP Total</div>
        </div>
        <div class="stat">
            <div class="stat-value">${plan.total_duration_label}</div>
            <div class="stat-label">Duree estimee</div>
        </div>
        <div class="stat">
            <div class="stat-value" style="font-size:16px">&gt;</div>
            <div class="stat-label">${plan.work_choice.label}</div>
        </div>
        ${plan.orientation ? `<div class="stat"><div class="stat-value" style="font-size:16px">&gt;</div><div class="stat-label">${plan.orientation}</div></div>` : ""}
        ${statusBadge}
    `;

    // Work projects table
    const workBody = document.getElementById("work-body");
    workBody.innerHTML = "";
    plan.work_projects.forEach((wp, i) => {
        const tr = document.createElement("tr");
        tr.classList.add("work-row");
        const months = Math.round(wp.duration_weeks / 4.33);
        tr.innerHTML = `
            <td>${i + 1}</td>
            <td><strong>${wp.name}</strong><br><span style="color:#666;font-size:12px">${wp.slug}</span></td>
            <td><span class="xp-value">${wp.xp.toLocaleString()}</span></td>
            <td><span class="duration-badge">${months} mois</span></td>
        `;
        workBody.appendChild(tr);
    });

    // Technical projects table
    const tbody = document.getElementById("projects-body");
    tbody.innerHTML = "";

    plan.projets.forEach((p, i) => {
        const tr = document.createElement("tr");
        if (p.is_multi_tag) tr.classList.add("multi-tag");

        const tagsHtml = p.tags.map(t => {
            const cls = TAG_CLASSES[t] || "web";
            return `<span class="tag-badge ${cls}">${t}</span>`;
        }).join("");

        const starHtml = p.is_multi_tag ? ' <span class="star">★</span>' : "";
        const weeks = p.duration_weeks || 3;
        const durLabel = weeks >= 8 ? `${Math.round(weeks / 4.33)} mois` : `${weeks} sem.`;

        tr.innerHTML = `
            <td>${i + 1}</td>
            <td><strong>${p.name}</strong>${starHtml}<br><span style="color:#666;font-size:12px">${p.slug}</span></td>
            <td><span class="xp-value">${p.xp.toLocaleString()}</span></td>
            <td><span class="duration-badge small">${durLabel}</span></td>
            <td>${tagsHtml}</td>
            <td>${p.difficulty}</td>
            <td><span style="color:#aaa">${p.tech}</span><br><span style="color:#00d4aa;font-size:12px">${p.cv_value}</span></td>
        `;
        tbody.appendChild(tr);
    });

    // Simulation
    const simGrid = document.getElementById("sim-grid");
    simGrid.innerHTML = "";

    plan.simulation.forEach(s => {
        const icon = s.ok ? "[OK]" : "[--]";
        const typeLabel = s.type === "xp" ? "XP" : "projets";
        const div = document.createElement("div");
        div.className = "sim-item";
        div.innerHTML = `
            <span class="icon">${icon}</span>
            <span class="sim-label">${s.tag} (${typeLabel})</span>
            <span class="sim-value" style="color:${s.ok ? '#00d4aa' : '#e74c3c'}">${s.current.toLocaleString()} / ${s.required.toLocaleString()}</span>
        `;
        simGrid.appendChild(div);
    });

    // Scroll to results
    resultsDiv.scrollIntoView({ behavior: "smooth" });
}


// --- Init ---
loadDashboard();
loadWorkOptions();
