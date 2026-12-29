<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Portfolio</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,400;12..96,700&display=swap">
<style>
:root{--bg:#eef1f6;--ink:#121a33;--soft:#4a5578;--line:#c3cbdf;--link:#2743d6;color-scheme:light dark}
@media(prefers-color-scheme:dark){:root{--bg:#101631;--ink:#e8ecfa;--soft:#a7b0d1;--line:#2b3460;--link:#93a8ff}}
body{margin:0;background:var(--bg);color:var(--ink);font:1.05rem/1.55 "Bricolage Grotesque",system-ui,sans-serif}
header{position:relative;height:92vh;min-height:32rem;overflow:hidden;background:#0b0f2a;color:#eef0ff}
canvas{position:absolute;inset:0;width:100%;height:100%}
.title{position:relative;padding:clamp(1.25rem,5vw,4rem);pointer-events:none}
h1{font-size:clamp(3rem,11vw,8rem);line-height:.92;letter-spacing:-.035em;margin:0;overflow-wrap:anywhere}
.title p{max-width:32rem;color:#b9c0ee}
.peak{position:absolute;left:0;top:0;color:#ffd89a;font-weight:700;font-size:.9rem;white-space:nowrap;text-shadow:0 0 8px #0b0f2a}
main{max-width:60rem;margin:auto;padding:2rem 1.25rem 4rem}
h2{font-size:2rem;margin:3rem 0 1rem}
h3{margin:0;font-size:1.4rem}
article,li{border-top:1px solid var(--line);padding:1rem 0;list-style:none}
ul{padding:0}
p{margin:.35rem 0;color:var(--soft)}
a{color:var(--link)}
#projects{display:grid;grid-template-columns:repeat(auto-fit,minmax(17rem,1fr));gap:1rem}
#projects article{border:1px solid var(--line);border-radius:14px;padding:1.25rem}
@media(prefers-reduced-motion:no-preference){#projects article,main h2{animation:rise linear both;animation-timeline:view();animation-range:entry}}
@keyframes rise{from{transform:translateY(24px)}}
body[data-layout="1"] #projects{display:block}
body[data-layout="2"] #projects article:first-child{grid-column:1/-1;font-size:1.3rem}
body[data-layout="3"] #projects{display:block;border-left:3px solid var(--line);padding-left:1.25rem}
body[data-layout="3"] #projects article{border-width:0 0 1px;border-radius:0}
h2{width:fit-content}
</style>
<header><canvas aria-hidden="true"></canvas><div class="title"><h1 id="name"></h1><p id="bio"></p></div></header>
<main>
<h2>Selected projects</h2><div id="projects"></div>
<h2>Skills</h2><p id="skills"></p>
<h2>Agent activity</h2><p id="stats"></p><ul id="activity"></ul>
<p><a id="gh">All repositories on GitHub</a></p>
</main>
<script>
window.D = __DATA__;
const $ = id => document.getElementById(id);
const add = (parent, tag, text, href) => {
  const e = parent.appendChild(document.createElement(tag));
  e.textContent = text || "";
  if (href) e.href = href;
  return e;
};
document.title = $("name").textContent = D.name;
document.body.dataset.layout = D.layout;
const [bg, , , accent, ink] = D.theme, hero = document.querySelector("header");
hero.style.background = bg;
hero.style.color = $("bio").style.color = ink;
for (const h of document.querySelectorAll("h2")) h.style.borderBottom = `3px solid ${accent}`;
$("bio").textContent = D.bio;
$("gh").href = D.url;
for (const r of D.projects) {
  const card = add($("projects"), "article");
  add(add(card, "h3"), "a", r.name, r.url);
  add(card, "p", r.description);
  const meta = add(card, "p", r.language + " ");
  if (r.demo) add(meta, "a", "Live demo", r.demo);
}
$("skills").textContent = D.skills.join(", ");
$("stats").textContent = `${D.commits} automated commits across ${D.repos} repositories.`;
for (const c of D.activity) add(add($("activity"), "li", `${c.date}, ${c.repo}: `), "a", c.message, c.url);
</script>
<script type="module">
// A different 3D scene and palette each month, matching the profile banner.
import * as THREE from "https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js";
const D = window.D, [bg, far, near, accent] = D.theme, N = 6000;
const header = document.querySelector("header");
const renderer = new THREE.WebGLRenderer({ canvas: header.querySelector("canvas"), antialias: true, alpha: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(45, 1, 0.1, 200);
const peaks = D.projects.map((r, i, all) => ({ r, x: (i - (all.length - 1) / 2) * 3.4, z: i % 2 ? 2 : -1, h: 2.6 - i * 0.3 }));
const random = i => { const v = Math.sin(i * 127.1) * 43758.5453; return v - Math.floor(v); };
const shapes = [
  (i, t) => { // terrain
    const x = (i % 100) / 99 * 26 - 13, z = Math.floor(i / 100) / 59 * 14 - 7;
    let y = 0.18 * Math.sin(x * 0.7 + t) * Math.cos(z * 0.8 + t * 0.6);
    for (const p of peaks) {
      const d = Math.hypot(x - p.x, z - p.z);
      y += p.h * Math.exp(-d * d) + 0.12 * Math.sin(d * 5 - t * 3) * Math.exp(-d * 0.7);
    }
    return [x, y, z];
  },
  (i, t) => { // star sphere
    const up = 1 - 2 * (i + 0.5) / N, ring = Math.sqrt(1 - up * up), a = i * 2.39996 + t * 0.25;
    return [ring * Math.cos(a) * 5, up * 3.8 + 2.3, ring * Math.sin(a) * 5];
  },
  (i, t) => { // tower city
    const col = i % 20, row = Math.floor(i / 20) % 8, level = Math.floor(i / 160) / 37;
    const height = 0.6 + 3 * Math.abs(Math.sin(col * 1.7 + row * 2.3)) * (1 + 0.15 * Math.sin(t + col + row));
    return [(col - 9.5) * 1.1 + (i % 3 - 1) * 0.12, level * height, (row - 3.5) * 1.2 + (i % 5 - 2) * 0.08];
  },
  (i, t) => { // warp tunnel
    const a = (i % 100) / 100 * Math.PI * 2, z = (Math.floor(i / 100) * 0.5 + t * 2) % 30 - 22;
    return [Math.cos(a) * 5.5, 2.5 + Math.sin(a) * 3.4, z];
  },
  (i, t) => { // double helix
    const x = i / N * 24 - 12, a = x * 1.2 + t + (i % 2) * Math.PI;
    return [x, 2.3 + 2.2 * Math.sin(a) + (random(i) - 0.5) * 0.3, 2.2 * Math.cos(a) + (random(i + 1) - 0.5) * 0.3];
  },
];
const shape = shapes[D.scene], pos = new Float32Array(N * 3), col = new Float32Array(N * 3), colour = new THREE.Color();
for (let i = 0; i < N; i++) {
  const [x, , z] = shape(i, 0);
  const lit = D.scene === 0 ? peaks.some(p => Math.hypot(x - p.x, z - p.z) < 0.9) : random(i + 7) > 0.92;
  colour.set(lit ? accent : random(i) > 0.5 ? near : far).toArray(col, i * 3);
}
const geometry = new THREE.BufferGeometry();
geometry.setAttribute("position", new THREE.BufferAttribute(pos, 3));
geometry.setAttribute("color", new THREE.BufferAttribute(col, 3));
const cloud = new THREE.Points(geometry, new THREE.PointsMaterial({ size: 0.09, vertexColors: true }));
cloud.frustumCulled = false;
scene.add(cloud);
const labels = peaks.map(p => {
  const a = header.appendChild(document.createElement("a"));
  Object.assign(a, { className: "peak", textContent: p.r.name, href: p.r.url });
  Object.assign(a.style, { color: accent, textShadow: `0 0 8px ${bg}` });
  return a;
});
const point = new THREE.Vector3();
let drift = 0;
addEventListener("pointermove", e => drift = e.clientX / innerWidth - 0.5);

function draw(ms = 0) {
  const t = ms / 1000;
  for (let i = 0; i < N; i++) pos.set(shape(i, t), i * 3);
  geometry.attributes.position.needsUpdate = true;
  const back = Math.max(1, 1.3 / camera.aspect);
  camera.position.set(drift * 3, D.scene === 3 ? 2.5 : 7 * back, 13 * back);
  camera.lookAt(0, 2.5, 0);
  renderer.render(scene, camera);
  peaks.forEach((p, i) => {
    point.set(p.x, D.scene === 0 ? p.h + 0.5 : 5 - (i % 2), D.scene === 0 ? p.z : 0).project(camera);
    const x = (point.x + 1) / 2 * header.clientWidth, y = (1 - point.y) / 2 * header.clientHeight;
    labels[i].style.transform = `translate(${x}px, ${y}px) translate(-50%, -100%)`;
  });
}

function resize() {
  renderer.setSize(header.clientWidth, header.clientHeight, false);
  camera.aspect = header.clientWidth / header.clientHeight;
  camera.updateProjectionMatrix();
  draw();
}
addEventListener("resize", resize);
resize();
if (!matchMedia("(prefers-reduced-motion: reduce)").matches) renderer.setAnimationLoop(draw);
</script>
</html>
