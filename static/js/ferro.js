/* L'interrupteur de theme et la vague d'encre qui change la page.
   Porte depuis GNR-Onde (lib/ferro.ts, lib/theme.ts, lib/page-swap.ts), en JavaScript simple.

   L'interrupteur est une goutte de ferrofluide dans une rainure. En clair elle repose a gauche,
   lisse. Allumee, elle s'etire a travers la rainure, l'eclaire derriere elle, laisse deux
   gouttelettes en chemin et se herisse de pointes a l'arrivee, comme le liquide au-dessus d'un
   aimant. On peut aussi la tenir et la faire glisser.
   Tout est dessine a la main sur un petit canvas : le liquide est un champ de distances (la
   goutte, ses gouttelettes et ses pointes fondent les unes dans les autres), eclaire comme un
   dome noir brillant. Ni librairie ni WebGL.

   La vague : la page change sous une "view transition". Le navigateur garde une image de
   l'ancienne page et pose la nouvelle par-dessus ; on dessine, image par image, le contour
   d'une flaque d'encre qui s'etale depuis l'interrupteur (ou s'y retire), avec ses coulures et
   ses eclaboussures. Dedans on voit une page, dehors l'autre, et le mince ecart entre les deux
   laisse voir un lisere de la couleur d'accent. */

(() => {
"use strict";

// ---------- l'interrupteur ----------

// Taille du canvas en pixels CSS : plus grand que la rainure, car les pointes la depassent.
const WIDTH = 56, HEIGHT = 38;
// La rainure est une pilule ; la goutte va du centre d'un bout au centre de l'autre.
const TRACK_LEFT = 9, TRACK_RIGHT = 47, TRACK_MIDDLE = 19, TRACK_RADIUS = 10;
const HOME = TRACK_LEFT + TRACK_RADIUS, AWAY = TRACK_RIGHT - TRACK_RADIUS, DROP_RADIUS = 7.4;
const DARK_END = AWAY / WIDTH;          // d'ou part la vague, en part de la largeur du canvas
const TRAVEL = AWAY - HOME;             // un glisser de cette longueur traverse la rainure
// Douceur de la fusion entre deux formes, et distance au bord ou le liquide atteint sa hauteur.
const MELT = 1.7, BEVEL = 4.4;
// Les gouttelettes laissees sur la rainure eclairee : [x, y, rayon].
const DROPLETS = [[14.2, 21.4, 1.5], [20.6, 17.2, 2]];
// Les pointes : [direction en radians, longueur], en eventail vers le haut, plus longues au sommet.
const SPIKES = Array.from({length: 13}, (_, index) => {
    const share = (index + 0.5) / 13;
    const jitter = Math.sin(index * 12.9898) * 43758.5453;
    const random = jitter - Math.floor(jitter);
    return [-(Math.PI * (0.04 + share * 0.92)) + (random - 0.5) * 0.16, (4.6 + 4.6 * Math.sin(Math.PI * share)) * (0.78 + random * 0.4)];
});
const HOVER_SPIKES = 0.3;               // pointes au survol, en clair : l'interrupteur reagit
const FLUID = [7, 7, 8];

const clamp = (value, low, high) => (value < low ? low : value > high ? high : value);
const channels = hex => { const v = parseInt(hex.replace("#", ""), 16); return [v >> 16, (v >> 8) & 255, v & 255]; };

// Distance d'un point a un segment dont l'epaisseur va de startRadius a endRadius : une goutte, ou une pointe.
const distance = (x, y, shape) => {
    const alongX = shape[2] - shape[0], alongY = shape[3] - shape[1];
    const length = alongX * alongX + alongY * alongY;
    const share = length > 0.0001 ? clamp(((x - shape[0]) * alongX + (y - shape[1]) * alongY) / length, 0, 1) : 0;
    const offX = x - (shape[0] + alongX * share), offY = y - (shape[1] + alongY * share);
    return Math.sqrt(offX * offX + offY * offY) - (shape[4] + (shape[5] - shape[4]) * share);
};

/* colors() rend {ember, slot, slotDark} : la lueur de la rainure et sa couleur vide, en clair et en sombre. */
function mountFerro(canvas, dark, colors) {
    const context = canvas.getContext("2d");
    const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
    const liquid = document.createElement("canvas");
    const liquidContext = liquid.getContext("2d");
    const waiting = [];

    // Ou sont l'avant de la goutte et le reste, de 0 (clair) a 1 (sombre), avec leurs vitesses ;
    // de combien sortent les pointes ; quelle part de chaque gouttelette est la.
    let target = dark ? 1 : 0;
    let head = target, headSpeed = 0, tail = target, tailSpeed = 0, spikes = target, spikeSpeed = 0;
    let droplets = [target, target];
    let hovered = false, held = false, time = 0, last = 0, scale = 1, frame = 0;
    let image = null, field = new Float32Array(0), relief = new Float32Array(0);
    let ember = [255, 106, 61], slot = [228, 231, 236], slotDark = [51, 49, 46];

    const recolor = () => {
        const c = colors();
        ember = channels(c.ember); slot = channels(c.slot); slotDark = channels(c.slotDark);
    };

    const resize = () => {
        scale = Math.min(window.devicePixelRatio || 1, 3);
        canvas.width = Math.round(WIDTH * scale);
        canvas.height = Math.round(HEIGHT * scale);
        liquid.width = canvas.width;
        liquid.height = canvas.height;
        image = liquidContext ? liquidContext.createImageData(canvas.width, canvas.height) : null;
        field = new Float32Array(canvas.width * canvas.height);
        relief = new Float32Array(canvas.width * canvas.height);
    };

    const pill = ctx => {
        ctx.beginPath();
        ctx.arc(HOME, TRACK_MIDDLE, TRACK_RADIUS, Math.PI / 2, -Math.PI / 2);
        ctx.arc(AWAY, TRACK_MIDDLE, TRACK_RADIUS, -Math.PI / 2, Math.PI / 2);
        ctx.closePath();
    };

    const paintTrack = (ctx, lit) => {
        const glowColor = `${ember[0]}, ${ember[1]}, ${ember[2]}`;
        const empty = slot.map((channel, index) => Math.round(channel + (slotDark[index] - channel) * lit));

        // La lueur de la rainure eclairee sur la page autour.
        if (lit > 0.02) {
            ctx.save();
            ctx.shadowColor = `rgba(${glowColor}, ${0.6 * lit * lit})`;
            ctx.shadowBlur = 8;
            ctx.fillStyle = `rgba(${glowColor}, ${lit * lit})`;
            pill(ctx);
            ctx.fill();
            ctx.restore();
        }

        ctx.save();
        pill(ctx);
        ctx.clip();
        ctx.fillStyle = `rgb(${empty[0]}, ${empty[1]}, ${empty[2]})`;
        ctx.fillRect(TRACK_LEFT, TRACK_MIDDLE - TRACK_RADIUS, TRACK_RIGHT - TRACK_LEFT, TRACK_RADIUS * 2);

        // La part de rainure que la goutte a deja quittee : eclairee, un peu plus claire au milieu.
        if (lit > 0.001) {
            const glow = ctx.createLinearGradient(0, TRACK_MIDDLE - TRACK_RADIUS, 0, TRACK_MIDDLE + TRACK_RADIUS);
            const bright = ember.map(channel => Math.round(channel + (255 - channel) * 0.28));
            glow.addColorStop(0, `rgb(${glowColor})`);
            glow.addColorStop(0.5, `rgb(${bright[0]}, ${bright[1]}, ${bright[2]})`);
            glow.addColorStop(1, `rgb(${glowColor})`);
            ctx.fillStyle = glow;
            ctx.fillRect(TRACK_LEFT, TRACK_MIDDLE - TRACK_RADIUS, (TRACK_RIGHT - TRACK_LEFT) * lit, TRACK_RADIUS * 2);
        }

        // La rainure est creusee dans la page : son bord haut y porte une ombre.
        const shade = ctx.createLinearGradient(0, TRACK_MIDDLE - TRACK_RADIUS, 0, TRACK_MIDDLE + TRACK_RADIUS);
        shade.addColorStop(0, "rgba(0, 0, 0, 0.2)");
        shade.addColorStop(0.42, "rgba(0, 0, 0, 0)");
        ctx.fillStyle = shade;
        ctx.fillRect(TRACK_LEFT, TRACK_MIDDLE - TRACK_RADIUS, TRACK_RIGHT - TRACK_LEFT, TRACK_RADIUS * 2);
        ctx.restore();
    };

    // Le liquide, en liste de formes : la goutte etiree entre son avant et son reste, puis gouttelettes et pointes.
    const shapes = () => {
        const headX = HOME + (AWAY - HOME) * head, tailX = HOME + (AWAY - HOME) * tail;
        const stretch = Math.abs(headX - tailX) / (DROP_RADIUS * 2);
        // Une goutte etiree s'amincit : elle garde a peu pres la meme quantite de liquide.
        const radius = DROP_RADIUS / Math.sqrt(1 + 1.15 * stretch);
        const list = [[tailX, TRACK_MIDDLE, headX, TRACK_MIDDLE, radius * 0.92, radius * 1.04]];

        DROPLETS.forEach(([x, y, size], index) => {
            if (droplets[index] > 0.02) list.push([x, y, x, y, size * droplets[index], size * droplets[index]]);
        });

        if (spikes > 0.02) {
            SPIKES.forEach(([direction, length], index) => {
                const sway = direction + Math.sin(time * 2.3 + index * 1.9) * 0.05;
                const reach = length * spikes * (1 + Math.sin(time * 3.1 + index * 2.7) * 0.07);
                const x = Math.cos(sway), y = Math.sin(sway);
                list.push([headX + x * radius * 0.5, TRACK_MIDDLE + y * radius * 0.5, headX + x * (radius + reach), TRACK_MIDDLE + y * (radius + reach), 2.3 * Math.min(1, spikes), 0.2]);
            });
        }
        return list;
    };

    const paintLiquid = lit => {
        if (!image || !liquidContext) return;
        const width = canvas.width, height = canvas.height;
        const list = shapes();
        const pixels = image.data;

        for (let row = 0, index = 0; row < height; row++) {
            const y = (row + 0.5) / scale;
            for (let col = 0; col < width; col++, index++) {
                const x = (col + 0.5) / scale;
                let nearest = distance(x, y, list[0]);
                for (let shape = 1; shape < list.length; shape++) {
                    const other = distance(x, y, list[shape]);
                    const overlap = Math.max(MELT - Math.abs(nearest - other), 0) / MELT;
                    nearest = Math.min(nearest, other) - overlap * overlap * MELT * 0.25;
                }
                field[index] = nearest;
                // La hauteur du liquide : il monte depuis son bord comme un dome, plat au sommet.
                const inside = clamp(-nearest / BEVEL, 0, 1);
                relief[index] = Math.sqrt(1 - (1 - inside) * (1 - inside)) * BEVEL;
            }
        }

        for (let row = 0, index = 0; row < height; row++) {
            for (let col = 0; col < width; col++, index++) {
                const offset = index * 4;
                const cover = clamp(0.5 - field[index] * scale, 0, 1);
                if (cover <= 0) { pixels[offset + 3] = 0; continue; }

                const left = relief[col > 0 ? index - 1 : index], right = relief[col < width - 1 ? index + 1 : index];
                const above = relief[row > 0 ? index - width : index], below = relief[row < height - 1 ? index + width : index];

                // L'orientation de la surface en ce pixel, d'apres la pente de sa hauteur.
                let normalX = -(right - left) * scale * 0.5, normalY = -(below - above) * scale * 0.5;
                const normalLength = Math.sqrt(normalX * normalX + normalY * normalY + 1);
                normalX /= normalLength;
                normalY /= normalLength;
                const normalZ = 1 / normalLength;

                // Un reflet net d'une lampe en haut a gauche, une bande de ciel sur ce qui regarde vers le
                // haut, une faible lumiere de bord, et la lueur de la rainure sur ce qui regarde vers le bas.
                const glint = Math.pow(Math.max(0, normalX * -0.36 + normalY * -0.58 + normalZ * 0.73), 34);
                const sky = clamp((-normalY - 0.18) / 0.62, 0, 1) * 0.3;
                const edge = Math.pow(1 - normalZ, 3) * 0.22;
                const bounce = clamp((normalY - 0.1) / 0.7, 0, 1) * lit * 0.62;
                const light = glint * 1.05 + sky + edge;

                pixels[offset] = clamp(FLUID[0] + 255 * light + ember[0] * bounce, 0, 255);
                pixels[offset + 1] = clamp(FLUID[1] + 255 * light + ember[1] * bounce, 0, 255);
                pixels[offset + 2] = clamp(FLUID[2] + 255 * light + ember[2] * bounce, 0, 255);
                pixels[offset + 3] = cover * 255;
            }
        }
        liquidContext.putImageData(image, 0, 0);
    };

    const paint = () => {
        if (!context) return;
        // La rainure est eclairee jusqu'au bout de la goutte qui traine derriere.
        const lit = clamp(Math.min(head, tail), 0, 1);
        context.clearRect(0, 0, canvas.width, canvas.height);
        context.save();
        context.scale(scale, scale);
        paintTrack(context, lit);
        context.restore();
        paintLiquid(lit);
        // Le liquide porte une courte ombre sur la rainure.
        context.save();
        context.shadowColor = "rgba(0, 0, 0, 0.38)";
        context.shadowBlur = 2.2 * scale;
        context.shadowOffsetY = 0.9 * scale;
        context.drawImage(liquid, 0, 0);
        context.restore();
    };

    const spikeTarget = () => {
        // Tenue, la goutte se herisse de plus en plus en approchant du bout sombre, ou est l'aimant.
        if (held) return clamp((head - 0.62) / 0.38, 0, 1);
        if (target === 1) return head > 0.94 ? 1 : 0;
        return hovered && head < 0.03 ? HOVER_SPIKES : 0;
    };

    const settled = () =>
        Math.abs(head - target) < 0.002 && Math.abs(tail - target) < 0.002 && Math.abs(spikes - spikeTarget()) < 0.004 &&
        Math.abs(headSpeed) < 0.01 && Math.abs(tailSpeed) < 0.01 && Math.abs(spikeSpeed) < 0.02;

    const arrived = () => { while (waiting.length) waiting.shift()(); };
    const stop = () => { if (frame) cancelAnimationFrame(frame); frame = 0; last = 0; };

    const tick = now => {
        frame = 0;
        const step = last ? Math.min((now - last) / 1000, 1 / 30) : 1 / 60;
        last = now;
        time += step;

        // L'avant de la goutte est tire vers son bout, et le reste vers l'avant, un peu en retard.
        // Tenue, elle est tiree plus fort : elle reste sous le doigt.
        headSpeed += ((target - head) * (held ? 520 : 250) - headSpeed * (held ? 42 : 29)) * step;
        head += headSpeed * step;
        tailSpeed += ((head - tail) * 130 - tailSpeed * 17) * step;
        tail += tailSpeed * step;

        // Les pointes jaillissent avec un rebond, et rentrent sans.
        const wanted = spikeTarget();
        spikeSpeed += ((wanted - spikes) * 300 - spikeSpeed * (wanted > spikes ? 12 : 30)) * step;
        spikes = Math.max(0, spikes + spikeSpeed * step);

        // Une gouttelette est seule une fois la goutte passee, et refond en elle a son retour.
        const trailing = HOME + (AWAY - HOME) * Math.min(head, tail) - DROP_RADIUS;
        droplets = droplets.map((amount, index) => {
            const free = trailing > DROPLETS[index][0] + DROPLETS[index][2] + 0.6 ? 1 : 0;
            return amount + (free - amount) * Math.min(1, step * 16);
        });

        if (Math.abs(head - target) < 0.1) arrived();
        paint();
        if (settled() && !hovered && !held) { last = 0; return; }
        frame = requestAnimationFrame(tick);
    };

    const start = () => { if (!frame && !still) frame = requestAnimationFrame(tick); };

    const jump = () => {
        head = tail = target;
        headSpeed = tailSpeed = spikeSpeed = 0;
        spikes = target;
        droplets = [target, target];
        paint();
        arrived();
    };

    const onResize = () => {
        if (Math.min(window.devicePixelRatio || 1, 3) === scale) return;
        resize();
        paint();
    };

    recolor();
    resize();
    paint();
    window.addEventListener("resize", onResize);

    return {
        // Envoie la goutte au bout sombre ou la ramene. Resolue a l'arrivee (tout de suite sans animation).
        set(toDark, animate) {
            target = toDark ? 1 : 0;
            held = false;
            if (!animate || still) { stop(); jump(); return Promise.resolve(); }
            return new Promise(resolve => { waiting.push(resolve); start(); });
        },
        position: () => head,
        // Tenue, la goutte suit cette position le long de la rainure.
        drag(position) {
            held = true;
            target = clamp(position, 0, 1);
            if (still) { head = tail = target; paint(); }
            start();
        },
        hover(over) { hovered = over; if (over) start(); },
        recolor() { recolor(); paint(); },
    };
}

// ---------- la vague d'encre ----------

// L'encre sort de l'interrupteur un peu plus lentement qu'elle n'y rentre.
const FLOOD_MS = 1050, EBB_MS = 820;
// Le contour : ce nombre de points autour du centre, et ce nombre de dessins du debut a la fin.
const POINTS = 96, FRAMES = 36;          // points de base ; chaque coulure en ajoute, serres autour d'elle
// Les ondulations lentes du contour : [lobes autour du cercle, hauteur en part du rayon, deplacement].
const RIPPLES = [[2, 0.07, 1.4], [3, 0.06, -2.2], [5, 0.04, 3.1], [8, 0.025, -4.3], [13, 0.014, 6.2]];
const RIPPLE_REACH = RIPPLES.reduce((sum, ripple) => sum + ripple[1], 0);
// Les coulures : des doigts d'encre etroits qui devancent le bord, et les gouttes projetees devant eux.
const FINGERS = 14, DRIPS = 26, SPLASHES = 18;
const RIM = 3;                           // largeur du lisere de couleur entre les deux pages
const SETTLE_MS = 120;                   // le temps que les nouvelles couleurs soient dessinees une fois

const round = value => Math.round(value * 10) / 10;
// Lente a quitter l'interrupteur, puis rapide a travers la page, puis elle se pose : un liquide qui se repand.
const spill = progress => (progress < 0.5 ? 2 * progress * progress : 1 - Math.pow(-2 * progress + 2, 2) / 2);

/* Une eclaboussure differente a chaque fois : de larges langues d'encre, de fines coulures entre
   elles, et les gouttes projetees devant. Les points du contour sont serres autour de chaque coulure,
   pour qu'elle reste fine meme quand la flaque est grande. */
function splatter() {
    const spread = (count, make) => Array.from({length: count}, (_, index) => ({
        angle: ((index + Math.random() * 0.9) / count) * Math.PI * 2,
        speed: 1.5 + Math.random() * 3,
        seed: Math.random() * 6.28,
        ...make(),
    }));
    const fingers = [
        // quelques-unes sont des creux : le bord a aussi des baies
        ...spread(FINGERS, () => ({height: (Math.random() < 0.22 ? -0.45 : 1) * (0.35 + Math.random() * 0.65), width: 0.04 + Math.random() * 0.06})),
        ...spread(DRIPS, () => ({height: 0.18 + Math.random() * 0.5, width: 0.013 + Math.random() * 0.017, fine: true})),
    ];
    const tips = fingers.filter(f => f.height > 0.4).sort(() => Math.random() - 0.5);
    const splashes = Array.from({length: SPLASHES}, (_, index) => {
        const tip = tips[index % Math.max(1, tips.length)] || fingers[0];
        return {finger: tip, gap: 6 + Math.random() * 52, size: 1.6 + Math.random() * 6.4, turn: (Math.random() - 0.5) * 0.04};
    });
    const angles = Array.from({length: POINTS}, (_, index) => (index / POINTS) * Math.PI * 2);
    for (const f of fingers) for (const step of [-1.7, -1.2, -0.8, -0.4, 0, 0.4, 0.8, 1.2, 1.7]) angles.push((f.angle + step * f.width + Math.PI * 4) % (Math.PI * 2));
    angles.sort((a, b) => a - b);
    return {fingers, splashes, angles};
}

/* De combien le bord s'ecarte du cercle dans une direction, en pixels. Les ondulations suivent
   le rayon ; les coulures gardent a peu pres la meme taille quelle que soit la flaque. */
function swell(shape, angle, radius, phase) {
    let ripple = 0;
    for (const [lobes, height, travel] of RIPPLES) ripple += height * Math.sin(lobes * angle + lobes * 1.7 + travel * phase);
    let finger = 0;
    for (const f of shape.fingers) {
        let turn = angle - f.angle;
        turn -= Math.round(turn / (Math.PI * 2)) * Math.PI * 2;
        const share = turn / f.width;
        if (share < -3 || share > 3) continue;
        // une coulure a le bout rond (profil aplati) et ne sort qu'une fois la flaque assez grande ;
        // une langue est une bosse douce
        const profile = f.fine ? Math.exp(-share * share * share * share) * clamp((radius - 60) / 240, 0, 1) : Math.exp(-share * share);
        finger += f.height * profile * (0.72 + 0.28 * Math.sin(phase * f.speed + f.seed));
    }
    return radius * ripple + Math.min(radius * 0.7, 30 + radius * 0.085) * finger;
}

/* Le contour ferme de la flaque autour de l'origine, puis ses eclaboussures. */
function ring(shape, origin, radius, phase, grow) {
    const points = [];
    for (const angle of shape.angles) {
        const reach = Math.max(0, radius + swell(shape, angle, radius, phase) + grow);
        points.push([origin.x + Math.cos(angle) * reach, origin.y + Math.sin(angle) * reach]);
    }
    // Les gouttes volent devant la pointe de leur coulure ; elles naissent avec la flaque.
    const born = clamp(radius / 90, 0, 1);
    const drops = shape.splashes.map(s => {
        const angle = s.finger.angle + s.turn;
        const tip = Math.max(0, radius + swell(shape, s.finger.angle, radius, phase));
        const size = s.size * born;
        const far = tip + (s.gap + s.size + RIM + 4) * born * (1 + phase * 0.35);
        return [origin.x + Math.cos(angle) * far, origin.y + Math.sin(angle) * far, Math.max(0, size + (size > 0 ? grow : 0))];
    });
    return {points, drops};
}

/* La courbe qui passe par ces points, en donnees de chemin SVG : chaque point tire la courbe vers lui
   et elle passe a mi-chemin entre deux points, ce qui arrondit chaque lobe. Puis un cercle par goutte. */
function trace({points, drops}) {
    const middle = (first, second) => `${round((first[0] + second[0]) / 2)} ${round((first[1] + second[1]) / 2)}`;
    const count = points.length;
    let path = `M${middle(points[count - 1], points[0])}`;
    for (let index = 0; index < count; index++) {
        const point = points[index];
        path += `Q${round(point[0])} ${round(point[1])} ${middle(point, points[(index + 1) % count])}`;
    }
    path += "Z";
    for (const [x, y, r] of drops) {
        const size = round(r);
        path += `M${round(x - r)} ${round(y)}A${size} ${size} 0 1 0 ${round(x + r)} ${round(y)}A${size} ${size} 0 1 0 ${round(x - r)} ${round(y)}Z`;
    }
    return path;
}

/* Les dessins de la vague : dedans une page, autour l'autre. flood = la flaque grandit depuis
   l'origine ; sinon elle s'y retire. */
function drawing(origin, flood, delay) {
    const width = window.innerWidth, height = window.innerHeight;
    const far = Math.hypot(Math.max(origin.x, width - origin.x), Math.max(origin.y, height - origin.y));
    const full = (far + 60) / (1 - RIPPLE_REACH) + RIM + 24;
    const page = `M-40 -40H${width + 40}V${height + 40}H-40Z`;
    const shape = splatter();
    const inside = [], around = [];
    for (let frame = 0; frame <= FRAMES; frame++) {
        const progress = frame / FRAMES;
        const size = spill(flood ? progress : 1 - progress) * full;
        const phase = progress * 1.6;
        inside.push(`path("${trace(ring(shape, origin, size, phase, 0))}")`);
        around.push(`path(evenodd, "${page}${trace(ring(shape, origin, size, phase, RIM))}")`);
    }
    // La page qui se repand est la nouvelle ; celle qui se retire est l'ancienne.
    return {inside, around, within: flood ? "new" : "old", duration: flood ? FLOOD_MS : EBB_MS, delay};
}

const canSwap = () =>
    "startViewTransition" in document && !matchMedia("(prefers-reduced-motion: reduce)").matches &&
    CSS.supports("clip-path", 'path("M0 0H1V1Z")') && CSS.supports("clip-path", 'path(evenodd, "M0 0H1V1Z")');

let swapping = false;

/* Quelques rides sur l'encre fraiche, autour de l'origine, une fois la page inondee. */
function ripples(origin) {
    const box = document.createElement("div");
    box.className = "ink-rings";
    box.style.left = `${origin.x}px`;
    box.style.top = `${origin.y}px`;
    box.innerHTML = "<i></i><i></i><i></i>";
    document.body.appendChild(box);
    setTimeout(() => box.remove(), 2600);
}

/* Change la page (update) sous la vague. mark = classe gardee sur <html> pendant le passage,
   edge = couleur du lisere, rings = rides apres l'inondation. Resolue quand tout est fini. */
async function swap({origin, flood = true, delay = 0, update, mark = "", edge = "#ff6a3d", rings = false}) {
    const root = document.documentElement;
    const settle = () => {
        // Les couleurs arrivent d'un coup : avec leurs transitions, boutons et cartes seraient encore
        // en train de quitter l'ancien theme la ou la vague est deja passee.
        root.classList.add("theme-settling");
        update();
        setTimeout(() => root.classList.remove("theme-settling"), SETTLE_MS);
    };
    if (swapping || !origin || !canSwap()) { settle(); return; }

    swapping = true;
    const plan = drawing(origin, flood, delay);
    root.style.setProperty("--page-swap-edge", edge);
    root.classList.add("page-swap");
    if (mark) root.classList.add(mark);

    const transition = document.startViewTransition(() => {
        settle();
        if (rings) ripples(origin);
    });
    let animations = [];
    try {
        await transition.ready;
        const outside = plan.within === "new" ? "old" : "new";
        const timing = {duration: plan.duration, delay: plan.delay, easing: "linear", fill: "both"};
        animations = [
            root.animate({clipPath: plan.inside}, {...timing, pseudoElement: `::view-transition-${plan.within}(root)`}),
            root.animate({clipPath: plan.around}, {...timing, pseudoElement: `::view-transition-${outside}(root)`}),
        ];
        await Promise.all(animations.map(animation => animation.finished));
        await transition.finished;
    } catch (e) {
        // Le navigateur a saute la transition (onglet cache, autre transition) : la page a change quand meme.
    } finally {
        // Elles tiennent leur dernier contour tant qu'elles existent : on les lache une fois les images parties.
        animations.forEach(animation => animation.cancel());
        swapping = false;
        root.classList.remove("page-swap");
        if (mark) root.classList.remove(mark);
        root.style.removeProperty("--page-swap-edge");
    }
}

// ---------- le bouton : clic, glisser, clavier ----------

const DRAG_START = 3;            // un appui qui bouge moins que ca est un clic
const DRAG_CLICK_MS = 350;       // apres un glisser, le clic que le navigateur envoie encore est ignore
const FLOOD_DELAY_MS = 230;      // vers le sombre, la vague attend que la goutte traverse
const EBB_HEAD_START_MS = 260;   // vers le clair, la page commence a se retirer avant que la goutte parte

const pause = ms => new Promise(resolve => setTimeout(resolve, ms));

/* Branche l'interrupteur. isDark() lit le theme ; apply(dark) le change (classe, couleurs) ;
   colors() et edge() donnent les couleurs de la rainure et du lisere. */
function themeSwitch(button, canvas, {isDark, apply, colors, edge}) {
    const drop = mountFerro(canvas, isDark(), colors);
    let grip = null, busy = false, dragged = false;
    button.classList.add("ready");

    // Envoie la goutte a un bout et, si ca change le theme, repand le nouveau theme sur la page.
    const change = async dark => {
        if (busy) return;                               // un changement a la fois
        if (dark === isDark()) { drop.set(dark, true); return; }   // lachee du cote d'ou elle venait
        busy = true;
        try {
            // La vague part du bout sombre de la rainure, la ou la goutte se herisse, et y revient.
            const box = canvas.getBoundingClientRect();
            const origin = {x: box.left + box.width * DARK_END, y: box.top + box.height / 2};
            const position = drop.position();
            const go = (flood, delay) => swap({origin, flood, delay, update: () => apply(dark), mark: "theme-wave", edge: edge(dark), rings: dark});
            if (dark) {
                // La page se fige tout de suite, et la vague attend que la goutte finisse de traverser.
                await Promise.all([go(true, FLOOD_DELAY_MS * (1 - position)), drop.set(true, true)]);
            } else {
                const wave = go(false, 0);
                await pause(EBB_HEAD_START_MS * position);
                await Promise.all([wave, drop.set(false, true)]);
            }
        } finally {
            busy = false;
            drop.recolor();
        }
    };

    button.addEventListener("click", () => {
        // Le clic qui termine un glisser a deja ete traite au lacher.
        if (dragged) { dragged = false; return; }
        change(!isDark());
    });
    button.addEventListener("pointerdown", event => {
        dragged = false;
        if (busy || event.button !== 0) return;
        // Capturer le pointeur garde le glisser en vie quand le doigt sort de l'interrupteur.
        try { button.setPointerCapture(event.pointerId); } catch (e) { /* rien a faire */ }
        const from = drop.position();
        grip = {pointer: event.pointerId, x: event.clientX, from, at: from, moved: false};
    });
    button.addEventListener("pointermove", event => {
        if (!grip || grip.pointer !== event.pointerId) return;
        const shift = event.clientX - grip.x;
        if (!grip.moved && Math.abs(shift) < DRAG_START) return;
        grip.moved = true;
        grip.at = clamp(grip.from + shift / TRAVEL, 0, 1);
        drop.drag(grip.at);
    });
    // Lachee : la goutte se pose au bout le plus proche, et le theme la suit.
    const release = settle => event => {
        const held = grip;
        if (!held || held.pointer !== event.pointerId) return;
        grip = null;
        if (!held.moved) return;
        dragged = true;
        setTimeout(() => { dragged = false; }, DRAG_CLICK_MS);
        change(settle(held.at));
    };
    button.addEventListener("pointerup", release(position => position > 0.5));
    button.addEventListener("pointercancel", release(() => isDark()));
    button.addEventListener("pointerenter", () => drop.hover(true));
    button.addEventListener("pointerleave", () => drop.hover(false));

    return {
        // Le theme a change sans passer par l'interrupteur : la goutte prend sa place sans le spectacle.
        sync() { if (!busy) drop.set(isDark(), false); drop.recolor(); },
        recolor: () => drop.recolor(),
    };
}

window.PFInk = {themeSwitch, swap};
})();
