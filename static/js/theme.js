// Applique le mode (clair/sombre) et la palette avant le premier affichage, pour eviter un flash.
// Chaque palette definit papier, encre et accent, en clair et en sombre.
// Ordre : paper, card, mist, line, ink, muted, accent-300, accent-500, accent-600, texte sur accent
window.PF_PALETTES = [
    {id: "42", name: "42",
     light: "eceef1 f7f8fa e2e5e9 d3d7dd 0f1114 5d646e b5e4e4 00868a 006a6d fff",
     dark:  "0c0e11 14171b 1a1e23 2a2f36 eef0f3 939aa5 0f4a4c 2fd4d6 74e7e8 04191a"},
    {id: "menthe", name: "Menthe",
     light: "f5f0e4 fbf8f0 ebe5d6 dcd4c1 2a2723 6b6558 bfe3d5 23876b 1b6e57 fff",
     dark:  "201f1b 272521 2b2925 3a3731 e4ded1 a39c8d 2c5a4c 7fdcbc a3e8cf 13261f"},
    {id: "pastel", name: "Vert pastel",
     light: "f3f2e6 fafaf1 e7e8d8 d6d9c3 2a2c25 676a5a d4e7c6 5a8c45 477236 fff",
     dark:  "1e201b 252821 292c25 373b31 e0e3d5 9da190 3c5334 b0dc9f c8e8bb 1a2615"},
    {id: "cyberpunk", name: "Cyberpunk",
     light: "f6f0f2 fcf8f9 efe4e9 e1d1d9 2a2228 6e5f68 f4c3dc d02a7a ae1f64 fff",
     dark:  "17141c 1e1a25 241f2c 352d40 ece3f0 a597ad 66274a ff4fa3 ff86c1 2a0f1d"},
    {id: "synthwave", name: "Synthwave",
     light: "eef3f6 f7fafb e2eaef cfdae2 1f2a33 5d6b77 bde8f0 0e8aa3 0b7085 fff",
     dark:  "15131f 1c1a29 221f31 312c45 e6e2f3 9e98b6 1f5260 3fe0f5 86eefb 08222a"},
    {id: "lagon", name: "Lagon",
     light: "eef4f2 f8fbfa e1ebe8 cde0db 1e2b29 5a6d69 bfe6e3 13877f 0e6e67 fff",
     dark:  "151d1c 1b2524 202b2a 2d3c3a dce9e6 92a7a3 1f4f4b 5fd9cf 92e6df 0b2220"},
    {id: "ocean", name: "Océan",
     light: "eef2f4 f8fafb e1e8ec cdd8df 1f2930 5b6871 c4d8ef 2f68b5 255596 fff",
     dark:  "161c22 1c232a 212932 2f3a45 dfe7ee 94a3b0 2a4466 7fb2f5 a5c9f8 0f1c2d"},
    {id: "nordique", name: "Nordique",
     light: "eceff4 f6f7fa e3e7ee d3d9e3 2e3440 5f6a7d c9dbe6 4c7e9a 3e6982 fff",
     dark:  "2e3440 353c4a 3b4252 4c566a e5e9f0 a3adbf 41597a 88c0d0 a9d3df 1d2530"},
    {id: "foret", name: "Forêt",
     light: "f1efe6 f9f8f1 e6e5d8 d4d3c0 23291f 61685a c7dcc4 2f6b3a 25562e fff",
     dark:  "1a1d18 20241e 252a22 333a2f dde3d3 98a08e 2b4a2f 86c98f a8dcae 122015"},
    {id: "matcha", name: "Matcha",
     light: "f3f1e3 faf9ef e8e6d3 d8d5bb 2b2b20 69684f dce5b5 6b7f1f 576819 fff",
     dark:  "1d1e17 24251d 292a21 37392c e2e3cf a0a18a 49522a c2d77a d3e39c 1b200a"},
    {id: "sakura", name: "Sakura",
     light: "f8f1ef fdf9f8 f1e4e1 e4d2ce 2d2426 72625f f3cdd6 c2557a a64265 fff",
     dark:  "1f1a1b 262021 2c2526 3d3335 efe2e3 aa989a 5a2f3d f2a0b8 f6bfd0 2a1219"},
    {id: "cerise", name: "Cerise",
     light: "f6f0ec fcf8f6 eee3de e0d1ca 2b2322 6f605d f1c6c8 b8323f 99263a fff",
     dark:  "1f1918 262020 2c2524 3d3231 eee1df a99795 5c2a2e f58a93 f8aeb4 2c1012"},
    {id: "moutarde", name: "Moutarde",
     light: "f4efe1 fbf8ee eae3cf dbd1b5 2b2720 6c6553 ecdca6 8f6c0c 74580a fff",
     dark:  "1f1d17 26231c 2b2820 3a362b e6dfcc a29a85 584a1e e8c35a f0d486 241c05"},
    {id: "graphite", name: "Graphite",
     light: "f2f1ee faf9f7 e7e6e2 d6d4ce 252524 666460 d2d2d0 3d3d3b 2a2a29 fff",
     dark:  "1b1b1a 222221 272726 363634 e6e5e1 a09f9a 4a4a48 e0dfda f2f1ee 1b1b1a"},
]

window.pfApplyPalette = function (id) {
    const root = document.documentElement
    const pal = window.PF_PALETTES.find(p => p.id === id) || window.PF_PALETTES[0]
    const vals = pal[root.classList.contains('dark') ? 'dark' : 'light'].split(' ').map(c => '#' + c)
    const vars = ['paper', 'card', 'mist', 'line', 'ink', 'muted', 'accent-300', 'accent-500', 'accent-600', 'on-accent']
    vars.forEach((v, i) => root.style.setProperty('--' + v, vals[i]))
    root.dataset.palette = pal.id
    return pal
}

{
    let mode = null, palette = null
    try {
        mode = localStorage.getItem('pathfinder-theme')
        palette = localStorage.getItem('pathfinder-palette')
    } catch { /* pas de choix enregistre : clair, menthe */ }
    // sans choix enregistre, on suit le reglage du systeme
    if (mode === 'dark' || (!mode && matchMedia('(prefers-color-scheme: dark)').matches)) document.documentElement.classList.add('dark')
    window.pfApplyPalette(palette)
}
