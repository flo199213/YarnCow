// Rendert eine Szene (STL-Teile mit Farben) aus mehreren Blickwinkeln zu PNG.
// Aufruf: node render.js <scene.json> <out_prefix> [breite] [hoehe]
// scene.json: { "parts": [{"stl": "abs/pfad.stl", "color": "#aabbcc"}],
//               "views": [{"name": "front", "dir": [x,y,z], "up": [0,0,1]}] }
const http = require('http');
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const [, , sceneFile, outPrefix, W = '1200', H = '900'] = process.argv;
const scene = JSON.parse(fs.readFileSync(sceneFile, 'utf8'));
const threeDir = path.join(__dirname, 'node_modules', 'three');

const html = `<!DOCTYPE html><html><head><style>body{margin:0;background:#f4f4f4}</style>
<script type="importmap">{"imports":{"three":"/three/build/three.module.js","three/addons/":"/three/examples/jsm/"}}</script>
</head><body><script type="module">
import * as THREE from 'three';
import { STLLoader } from 'three/addons/loaders/STLLoader.js';
import { toCreasedNormals } from 'three/addons/utils/BufferGeometryUtils.js';
const scene = await (await fetch('/scene.json')).json();
const W=${W}, H=${H};
const renderer = new THREE.WebGLRenderer({antialias:true, preserveDrawingBuffer:true});
renderer.setSize(W,H); renderer.setPixelRatio(1);
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
document.body.appendChild(renderer.domElement);
const s = new THREE.Scene(); s.background = new THREE.Color(0xf2f2f2);
s.add(new THREE.HemisphereLight(0xffffff, 0x8a7a6a, 1.4));
const key = new THREE.DirectionalLight(0xffffff, 2.2); key.castShadow = true;
key.shadow.mapSize.set(2048,2048); s.add(key); s.add(key.target);
const fill = new THREE.DirectionalLight(0xffffff, 0.6); s.add(fill);
const loader = new STLLoader();
const group = new THREE.Group(); s.add(group);
for (const p of scene.parts) {
  const g = loader.parse(await (await fetch('/f?'+encodeURIComponent(p.stl))).arrayBuffer());
  const gg = toCreasedNormals(g, Math.PI/5);
  const m = new THREE.Mesh(gg, new THREE.MeshStandardMaterial({color:p.color, roughness:p.rough??0.55, metalness:0, flatShading:false}));
  m.castShadow = true; m.receiveShadow = true; group.add(m);
}
const box = new THREE.Box3().setFromObject(group);
const c = box.getCenter(new THREE.Vector3()); const size = box.getSize(new THREE.Vector3());
const rad = size.length()/2;
const ground = new THREE.Mesh(new THREE.PlaneGeometry(4000,4000), new THREE.ShadowMaterial({opacity:0.18}));
ground.position.z = box.min.z - 0.01; ground.receiveShadow = true; s.add(ground);
const cam = new THREE.PerspectiveCamera(scene.fov ?? 30, W/H, 1, 10000);
window.renderView = (v) => {
  const d = new THREE.Vector3(...v.dir).normalize();
  const target = v.target ? new THREE.Vector3(...v.target) : c;
  const zoom = v.zoom ?? 1;
  const dist = rad / Math.sin(THREE.MathUtils.degToRad(cam.fov/2)) * 1.02 / zoom;
  cam.position.copy(target).addScaledVector(d, dist);
  cam.up.set(...(v.up ?? [0,0,1])); cam.lookAt(target);
  const kd = new THREE.Vector3(...(v.light ?? [0.6,0.9,1.4])).normalize();
  key.position.copy(c).addScaledVector(kd, rad*3); key.target.position.copy(c);
  const sc = key.shadow.camera; sc.left=-rad*1.5; sc.right=rad*1.5; sc.top=rad*1.5; sc.bottom=-rad*1.5; sc.far=rad*8; sc.updateProjectionMatrix();
  fill.position.copy(c).addScaledVector(new THREE.Vector3(-kd.x,-kd.y,0.3), rad*3);
  renderer.render(s, cam);
  return renderer.domElement.toDataURL('image/png');
};
window.ready = true;
</script></body></html>`;

const server = http.createServer((req, res) => {
  const u = new URL(req.url, 'http://x');
  try {
    if (u.pathname === '/') { res.setHeader('Content-Type', 'text/html'); return res.end(html); }
    if (u.pathname === '/scene.json') { res.setHeader('Content-Type', 'application/json'); return res.end(JSON.stringify(scene)); }
    if (u.pathname === '/f') { return res.end(fs.readFileSync(decodeURIComponent(u.search.slice(1)))); }
    if (u.pathname.startsWith('/three/')) {
      res.setHeader('Content-Type', 'text/javascript');
      return res.end(fs.readFileSync(path.join(threeDir, u.pathname.slice(7))));
    }
  } catch (e) { res.statusCode = 404; return res.end(String(e)); }
  res.statusCode = 404; res.end();
});

server.listen(0, async () => {
  const port = server.address().port;
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const page = await browser.newPage({ viewport: { width: +W, height: +H } });
  page.on('console', m => { if (m.type() === 'error') console.error('PAGE:', m.text()); });
  page.on('pageerror', e => console.error('PAGEERR:', e.message));
  await page.goto(`http://127.0.0.1:${port}/`);
  await page.waitForFunction(() => window.ready === true, null, { timeout: 600000 });
  for (const v of scene.views) {
    const data = await page.evaluate(v => window.renderView(v), v);
    fs.writeFileSync(`${outPrefix}_${v.name}.png`, Buffer.from(data.split(',')[1], 'base64'));
  }
  await browser.close(); server.close();
});
