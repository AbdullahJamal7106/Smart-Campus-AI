# ui_components.py - Member 3: Realistic 3D University Campus & First-Person Navigation

import base64
import json
import os
import sys

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from search_nav import (
    find_route,
    get_all_locations,
    compare_all_algorithms,
    CAMPUS_COORDINATES,
    CAMPUS_CONNECTIONS,
    has_valid_coordinates,
)
from response_layer import build_demo_response
from ui_theme import apply_custom_theme, render_hero_header, render_status_pill

ROUTE_TYPES = {"Shortest walk (A*)": "shortest_walk", "Fewest roads (BFS)": "fewest_roads"}


@st.cache_data(show_spinner=False)
def _load_embedded_static_assets():
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    hdr_b64 = ""
    hdr_path = os.path.join(root_dir, "static", "hdr", "campus_sky.hdr")
    if os.path.isfile(hdr_path):
        with open(hdr_path, "rb") as f:
            hdr_b64 = base64.b64encode(f.read()).decode("ascii")

    models_b64 = {}
    models_dir = os.path.join(root_dir, "static", "models")
    if os.path.isdir(models_dir):
        for fname in sorted(os.listdir(models_dir)):
            if fname.lower().endswith(".glb"):
                fpath = os.path.join(models_dir, fname)
                with open(fpath, "rb") as f:
                    models_b64[fname] = base64.b64encode(f.read()).decode("ascii")

    return hdr_b64, models_b64


def _build_threejs_campus_html(path=None):
    path = path or []
    hdr_b64, models_b64 = _load_embedded_static_assets()
    payload = json.dumps({
        "coordinates": CAMPUS_COORDINATES,
        "connections": CAMPUS_CONNECTIONS,
        "path": path,
        "hdr_b64": hdr_b64,
        "models_b64": models_b64,
    })

    html_template = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&display=swap" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'IBM Plex Sans', 'Segoe UI', system-ui, sans-serif; }
  body { background: #f5f3ee; overflow: hidden; color: #1f2430; }
  #canvas-container { width: 100vw; height: 650px; position: relative; }

  .hud-top {
    position: absolute; top: 12px; left: 12px; right: 12px;
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
    gap: 8px; pointer-events: none; z-index: 10;
  }
  .hud-group {
    display: flex; flex-wrap: wrap; gap: 4px; pointer-events: auto;
    background: rgba(255, 254, 251, 0.92);
    border: 1px solid #e2ded2; border-radius: 8px; padding: 4px;
    box-shadow: 0 2px 10px rgba(31, 36, 48, 0.14);
  }
  .cam-btn {
    background: transparent; color: #4a5160;
    border: 1px solid transparent; border-radius: 5px;
    padding: 6px 11px; font-size: 12px; font-weight: 500; cursor: pointer;
    transition: background 0.12s ease, color 0.12s ease;
  }
  .cam-btn:hover { background: #eceff9; color: #1f2430; }
  .cam-btn.active { background: #3454d1; color: #ffffff; font-weight: 600; }

  .hud-bottom {
    position: absolute; bottom: 14px; left: 14px; right: 14px;
    display: flex; justify-content: space-between; align-items: flex-end;
    gap: 12px; pointer-events: none; z-index: 10;
  }
  .radar-frame {
    pointer-events: auto;
    width: 136px; height: 136px; border-radius: 50%;
    background: #f5f3ee;
    border: 3px solid #fffefb;
    box-shadow: 0 0 0 1px #e2ded2, 0 4px 14px rgba(31, 36, 48, 0.28);
    overflow: hidden; position: relative; flex-shrink: 0;
  }
  #radar-canvas { width: 100%; height: 100%; display: block; }
  .radar-tag {
    position: absolute; top: 4px; left: 50%; transform: translateX(-50%);
    background: #fffefb; color: #1f2430; border: 1px solid #e2ded2;
    font-size: 9px; font-weight: 700; padding: 1px 6px; border-radius: 3px;
  }

  .telemetry-wrap { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
  .telemetry-box {
    pointer-events: auto;
    background: rgba(255, 254, 251, 0.94);
    border: 1px solid #e2ded2; border-radius: 8px;
    padding: 9px 15px; display: flex; align-items: center; gap: 18px;
    box-shadow: 0 2px 10px rgba(31, 36, 48, 0.16);
  }
  .stat-item { display: flex; flex-direction: column; gap: 1px; }
  .stat-label { font-size: 10.5px; font-weight: 500; color: #7b8191; }
  .stat-val { font-size: 13.5px; font-weight: 600; color: #3454d1; }
  .progress-wrap { width: 125px; height: 7px; background: #e6e3d8; border-radius: 99px; overflow: hidden; margin-top: 5px; }
  .progress-fill { height: 100%; width: 0%; background: #3454d1; transition: width 0.1s; }
  .speed-wrap { display: flex; align-items: center; gap: 8px; font-size: 12px; color: #4a5160; }
  input[type="range"] { accent-color: #3454d1; width: 75px; cursor: pointer; }
</style>
</head>
<body>
<div id="canvas-container">
  <div class="hud-top">
    <div class="hud-group" id="camera-buttons">
      <button class="cam-btn active" data-mode="chase">Follow</button>
      <button class="cam-btn" data-mode="first">First person</button>
      <button class="cam-btn" data-mode="top">Aerial</button>
      <button class="cam-btn" data-mode="orbit">Orbit</button>
    </div>

    <div class="hud-group" id="env-buttons">
      <button class="cam-btn active" data-time="day">Afternoon</button>
      <button class="cam-btn" data-time="golden">Golden hour</button>
      <button class="cam-btn" data-time="night">Night</button>
    </div>

    <div class="hud-group" id="playback-buttons">
      <button class="cam-btn active" id="btn-costs">Road costs: on</button>
      <button class="cam-btn active" id="btn-play">Walk</button>
      <button class="cam-btn" id="btn-pause">Pause</button>
      <button class="cam-btn" id="btn-restart">Restart</button>
    </div>
  </div>

  <div class="hud-bottom">
    <div class="radar-frame">
      <span class="radar-tag">N</span>
      <canvas id="radar-canvas" width="136" height="136"></canvas>
    </div>

    <div class="telemetry-wrap">
      <div class="telemetry-box">
        <div class="stat-item">
          <span class="stat-label">Current leg</span>
          <span class="stat-val" id="hud-leg">Campus overview</span>
        </div>
        <div class="stat-item">
          <span class="stat-label">Destination</span>
          <span class="stat-val" id="hud-dest" style="color:#c4502f;">None selected</span>
        </div>
        <div class="stat-item">
          <span class="stat-label">Progress</span>
          <div class="progress-wrap"><div class="progress-fill" id="hud-bar"></div></div>
        </div>
      </div>
      <div class="telemetry-box speed-wrap">
        <span>Walk speed</span>
        <input type="range" id="speed-slider" min="0.4" max="2.5" step="0.1" value="1.0" />
        <span id="speed-val">1.0x</span>
      </div>
    </div>
  </div>
</div>

<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/controls/OrbitControls.js"></script>
<script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/loaders/GLTFLoader.js"></script>
<script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/loaders/RGBELoader.js"></script>

<script>
const DATA = __PAYLOAD_JSON__;
const container = document.getElementById("canvas-container");

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x93c5fd);
scene.fog = new THREE.FogExp2(0xdbeafe, 0.0018);

const camera = new THREE.PerspectiveCamera(52, container.clientWidth / container.clientHeight, 0.2, 950);
const renderer = new THREE.WebGLRenderer({
  antialias: false,
  powerPreference: "high-performance",
  stencil: false,
});
renderer.setSize(container.clientWidth, container.clientHeight);
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.25));
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.BasicShadowMap;
renderer.shadowMap.autoUpdate = false;
renderer.shadowMap.needsUpdate = true;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.95;
renderer.outputEncoding = THREE.sRGBEncoding;
container.appendChild(renderer.domElement);

const controls = new THREE.OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.06;
controls.maxPolarAngle = Math.PI / 2.04;

const skyCanvas = document.createElement("canvas");
skyCanvas.width = 32; skyCanvas.height = 256;
const skyCtx = skyCanvas.getContext("2d");
const skyTex = new THREE.CanvasTexture(skyCanvas);
const skyDome = new THREE.Mesh(
  new THREE.SphereGeometry(500, 24, 16),
  new THREE.MeshBasicMaterial({ map: skyTex, side: THREE.BackSide, fog: false })
);
scene.add(skyDome);

let hasCustomHDR = false;
if (DATA.hdr_b64) {
  const pmremGenerator = new THREE.PMREMGenerator(renderer);
  pmremGenerator.compileEquirectangularShader();
  new THREE.RGBELoader()
    .setDataType(THREE.UnsignedByteType)
    .load(
      "data:application/octet-stream;base64," + DATA.hdr_b64,
      (hdrTexture) => {
        const envMap = pmremGenerator.fromEquirectangular(hdrTexture).texture;
        scene.environment = envMap;
        scene.background = envMap;
        skyDome.visible = false;
        hasCustomHDR = true;
        hdrTexture.dispose();
        pmremGenerator.dispose();
      }
    );
}

const clouds = [];
const cloudMat = new THREE.MeshLambertMaterial({ color: 0xffffff, transparent: true, opacity: 0.9, fog: false });
for (let c = 0; c < 10; c++) {
  const grp = new THREE.Group();
  const puffs = 3 + (c % 2);
  for (let p = 0; p < puffs; p++) {
    const r = 4.6 + ((c + p) % 4) * 1.5;
    const puff = new THREE.Mesh(new THREE.DodecahedronGeometry(r, 0), cloudMat);
    puff.position.set(p * 4.8 - puffs * 2, (p % 2) * 1.2, ((c * p) % 3) * 2.0);
    puff.scale.set(1.4, 0.56, 1.0);
    grp.add(puff);
  }
  grp.position.set(-220 + c * 48, 84 + (c % 4) * 10, -155 + ((c * 47) % 310));
  scene.add(grp);
  clouds.push(grp);
}

const hemiLight = new THREE.HemisphereLight(0xe0f2fe, 0x3f6212, 0.9);
scene.add(hemiLight);

const dirLight = new THREE.DirectionalLight(0xfffbeb, 1.3);
dirLight.position.set(80, 125, 65);
dirLight.castShadow = true;
dirLight.shadow.mapSize.width = 1024;
dirLight.shadow.mapSize.height = 1024;
dirLight.shadow.bias = -0.0005;
dirLight.shadow.camera.near = 10;
dirLight.shadow.camera.far = 310;
const d = 98;
dirLight.shadow.camera.left = -d;
dirLight.shadow.camera.right = d;
dirLight.shadow.camera.top = d;
dirLight.shadow.camera.bottom = -d;
scene.add(dirLight);

function createGrassMaps() {
  const c = document.createElement("canvas");
  c.width = 256; c.height = 256;
  const ctx = c.getContext("2d");
  ctx.fillStyle = "#36682c";
  ctx.fillRect(0, 0, 256, 256);
  const tones = ["#3f7834", "#2d5924", "#47853b", "#336329", "#519144"];
  for (let i = 0; i < 6000; i++) {
    ctx.fillStyle = tones[i % tones.length];
    ctx.fillRect((i * 97) % 256, (i * 193) % 256, 2, 4);
  }
  const map = new THREE.CanvasTexture(c);
  map.wrapS = map.wrapT = THREE.RepeatWrapping;
  map.repeat.set(80, 80);
  return map;
}

function createAsphaltMaps() {
  const c = document.createElement("canvas");
  c.width = 128; c.height = 128;
  const ctx = c.getContext("2d");
  ctx.fillStyle = "#2b313c";
  ctx.fillRect(0, 0, 128, 128);
  for (let i = 0; i < 2000; i++) {
    const s = 34 + (i % 26);
    ctx.fillStyle = `rgb(${s},${s + 2},${s + 5})`;
    ctx.fillRect((i * 53) % 128, (i * 113) % 128, 2, 2);
  }
  const map = new THREE.CanvasTexture(c);
  map.wrapS = map.wrapT = THREE.RepeatWrapping;
  map.repeat.set(2, 14);
  return map;
}

function createBrickWallTexture(baseHex, mortarHex) {
  const c = document.createElement("canvas");
  c.width = 128; c.height = 128;
  const ctx = c.getContext("2d");
  ctx.fillStyle = mortarHex;
  ctx.fillRect(0, 0, 128, 128);

  const rows = 16;
  const cols = 8;
  const bh = 128 / rows;
  const bw = 128 / cols;
  for (let r = 0; r < rows; r++) {
    const offset = (r % 2) * (bw / 2);
    for (let col = -1; col <= cols; col++) {
      ctx.fillStyle = baseHex;
      ctx.fillRect(col * bw + offset + 1, r * bh + 1, bw - 2, bh - 2);
    }
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(2, 2);
  return tex;
}

const ground = new THREE.Mesh(
  new THREE.PlaneGeometry(980, 980),
  new THREE.MeshStandardMaterial({ map: createGrassMaps(), roughness: 0.94, metalness: 0.0 })
);
ground.rotation.x = -Math.PI / 2;
ground.receiveShadow = true;
scene.add(ground);

for (let h = 0; h < 20; h++) {
  const ang = (h / 20) * Math.PI * 2;
  const dist = 295 + (h % 3) * 24;
  const hill = new THREE.Mesh(
    new THREE.ConeGeometry(62 + (h % 4) * 14, 32 + (h % 3) * 12, 8),
    new THREE.MeshStandardMaterial({ color: 0x3f6212, roughness: 0.96 })
  );
  hill.position.set(Math.cos(ang) * dist, 12, Math.sin(ang) * dist);
  scene.add(hill);
}

const perimeterTex = createBrickWallTexture("#9a3412", "#cbd5e1");
const wallMat = new THREE.MeshStandardMaterial({ map: perimeterTex, roughness: 0.8 });
[
  [0, 1.4, -49, 166, 2.8, 1.2],
  [0, 1.4, 49, 166, 2.8, 1.2],
  [-83, 1.4, 0, 1.2, 2.8, 98],
  [83, 1.4, 0, 1.2, 2.8, 98],
].forEach(([wx, wy, wz, ww, wh, wd]) => {
  const m = new THREE.Mesh(new THREE.BoxGeometry(ww, wh, wd), wallMat);
  m.position.set(wx, wy, wz);
  m.castShadow = true;
  m.receiveShadow = true;
  scene.add(m);
});

function toWorld(name) {
  const [gx, gy] = DATA.coordinates[name];
  return new THREE.Vector3((gx - 5.0) * 13.5, 0, (2.5 - gy) * 13.5);
}

function drawRoundRect(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.lineTo(x + w - r, y);
  ctx.quadraticCurveTo(x + w, y, x + w, y + r);
  ctx.lineTo(x + w, y + h - r);
  ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  ctx.lineTo(x + r, y + h);
  ctx.quadraticCurveTo(x, y + h, x, y + h - r);
  ctx.lineTo(x, y + r);
  ctx.quadraticCurveTo(x, y, x + r, y);
  ctx.closePath();
}

function createLabelSprite(text, bgColor = "rgba(255, 254, 251, 0.95)", borderColor = "#3454d1") {
  const canvas = document.createElement("canvas");
  canvas.width = 360; canvas.height = 76;
  const ctx = canvas.getContext("2d");
  ctx.fillStyle = bgColor;
  drawRoundRect(ctx, 12, 12, 336, 52, 12);
  ctx.fill();
  ctx.lineWidth = 3;
  ctx.strokeStyle = borderColor;
  ctx.stroke();
  ctx.fillStyle = "#1f2430";
  ctx.font = "600 22px IBM Plex Sans, Segoe UI, sans-serif";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(text.replace(/_/g, " "), 180, 39);
  const tex = new THREE.CanvasTexture(canvas);
  const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true }));
  sprite.scale.set(5.2, 1.1, 1);
  return sprite;
}

function createCostBadgeSprite(cost, isRoute) {
  const canvas = document.createElement("canvas");
  canvas.width = 128; canvas.height = 128;
  const ctx = canvas.getContext("2d");

  ctx.beginPath();
  ctx.arc(64, 64, 44, 0, Math.PI * 2);
  ctx.fillStyle = isRoute ? "#3454d1" : "#fffefb";
  ctx.fill();

  ctx.lineWidth = 7;
  ctx.strokeStyle = isRoute ? "#d9a441" : "#a39b86";
  ctx.stroke();

  ctx.fillStyle = isRoute ? "#ffffff" : "#1f2430";
  ctx.font = "600 48px IBM Plex Sans, Segoe UI, sans-serif";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(String(cost), 64, 67);

  const tex = new THREE.CanvasTexture(canvas);
  const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true }));
  sprite.scale.set(isRoute ? 2.1 : 1.7, isRoute ? 2.1 : 1.7, 1);
  return sprite;
}

const asphaltTex = createAsphaltMaps();
const activeEdges = new Set();
for (let i = 0; i < DATA.path.length - 1; i++) {
  activeEdges.add([DATA.path[i], DATA.path[i + 1]].sort().join("__"));
}

const costSprites = [];

DATA.connections.forEach(([locA, locB, cost]) => {
  const pA = toWorld(locA);
  const pB = toWorld(locB);
  const dist = pA.distanceTo(pB);
  const mid = pA.clone().add(pB).multiplyScalar(0.5);
  const angle = Math.atan2(pB.x - pA.x, pB.z - pA.z);
  const isRoute = activeEdges.has([locA, locB].sort().join("__"));

  const sidewalk = new THREE.Mesh(
    new THREE.BoxGeometry(isRoute ? 4.8 : 4.2, 0.08, dist + 1.6),
    new THREE.MeshStandardMaterial({ color: 0xd6d3d1, roughness: 0.88 })
  );
  sidewalk.position.set(mid.x, 0.04, mid.z);
  sidewalk.rotation.y = angle;
  sidewalk.receiveShadow = true;
  scene.add(sidewalk);

  const roadMesh = new THREE.Mesh(
    new THREE.BoxGeometry(isRoute ? 3.4 : 2.9, 0.14, dist),
    new THREE.MeshStandardMaterial({
      map: asphaltTex,
      color: isRoute ? 0xc3cef2 : 0xffffff,
      roughness: 0.82
    })
  );
  roadMesh.position.set(mid.x, 0.08, mid.z);
  roadMesh.rotation.y = angle;
  roadMesh.receiveShadow = true;
  scene.add(roadMesh);

  const stripe = new THREE.Mesh(
    new THREE.BoxGeometry(isRoute ? 0.68 : 0.16, 0.18, dist * 0.92),
    new THREE.MeshBasicMaterial({ color: isRoute ? 0xd9a441 : 0xf8f5ec })
  );
  stripe.position.set(mid.x, 0.11, mid.z);
  stripe.rotation.y = angle;
  scene.add(stripe);

  const perpX = Math.cos(angle) * 2.35;
  const perpZ = -Math.sin(angle) * 2.35;
  const pole = new THREE.Mesh(
    new THREE.CylinderGeometry(0.09, 0.13, 4.6, 6),
    new THREE.MeshStandardMaterial({ color: 0x334155, metalness: 0.6, roughness: 0.4 })
  );
  pole.position.set(mid.x + perpX, 2.3, mid.z + perpZ);

  const bulb = new THREE.Mesh(
    new THREE.SphereGeometry(0.28, 8, 8),
    new THREE.MeshBasicMaterial({ color: 0xfef9c3 })
  );
  bulb.position.set(mid.x + perpX, 4.65, mid.z + perpZ);
  scene.add(pole, bulb);

  const costBadge = createCostBadgeSprite(cost, isRoute);
  costBadge.position.set(mid.x, isRoute ? 3.4 : 2.6, mid.z);
  scene.add(costBadge);
  costSprites.push(costBadge);
});

const gltfLoader = new THREE.GLTFLoader();

const BUILDING_SPECS = {
  AI_Lab:           { w: 7.2, h: 9.0, d: 5.8, wall: "#cbd5e1", accent: "#1e3a8a", brick: false, floors: 3 },
  Admin_Block:      { w: 8.2, h: 10.0, d: 6.4, wall: "#9a3412", accent: "#f8fafc", brick: true,  floors: 3 },
  Library:          { w: 7.8, h: 8.2, d: 6.8, wall: "#b45309", accent: "#fef3c7", brick: true,  floors: 2 },
  Science_Block:    { w: 8.4, h: 10.6, d: 6.4, wall: "#e2e8f0", accent: "#0f766e", brick: false, floors: 3 },
  Exam_Hall:        { w: 8.6, h: 8.0, d: 6.6, wall: "#7c2d12", accent: "#f1f5f9", brick: true,  floors: 2 },
  Seminar_Room:     { w: 6.4, h: 6.8, d: 5.4, wall: "#cbd5e1", accent: "#0369a1", brick: false, floors: 2 },
  Student_Services: { w: 6.8, h: 7.0, d: 5.4, wall: "#a8a29e", accent: "#1e293b", brick: false, floors: 2 },
  Hostel:           { w: 8.2, h: 11.2, d: 6.6, wall: "#9a3412", accent: "#e2e8f0", brick: true,  floors: 4 },
  Cafeteria:        { w: 7.2, h: 5.4, d: 5.8, wall: "#d6d3d1", accent: "#b45309", brick: false, floors: 1 },
  Medical_Center:   { w: 7.0, h: 6.6, d: 5.8, wall: "#f8fafc", accent: "#dc2626", brick: false, floors: 2 },
  Bus_Stop:         { w: 5.6, h: 3.5, d: 3.6, wall: "#475569", accent: "#3454d1", brick: false, floors: 1 },
  Parking:          { w: 8.0, h: 0.3, d: 6.4, wall: "#1e293b", accent: "#d9a441", brick: false, floors: 0 },
};

const glassMaterials = [];

function buildFallbackBuilding(name, bx, bz, facingDir, spec) {
  const bGroup = new THREE.Group();
  bGroup.position.set(bx, 0, bz);

  const plinth = new THREE.Mesh(
    new THREE.BoxGeometry(spec.w + 0.8, 0.45, spec.d + 0.8),
    new THREE.MeshStandardMaterial({ color: 0x94a3b8, roughness: 0.85 })
  );
  plinth.position.y = 0.22;
  plinth.receiveShadow = true;
  bGroup.add(plinth);

  const wallTex = spec.brick ? createBrickWallTexture(spec.wall, "#d6d3d1") : null;
  const wallMat = new THREE.MeshStandardMaterial({
    color: spec.brick ? 0xffffff : spec.wall,
    map: wallTex,
    roughness: spec.brick ? 0.82 : 0.55,
  });

  const mainMass = new THREE.Mesh(new THREE.BoxGeometry(spec.w, spec.h, spec.d), wallMat);
  mainMass.position.y = spec.h / 2 + 0.4;
  mainMass.castShadow = true;
  mainMass.receiveShadow = true;
  bGroup.add(mainMass);

  const cornice = new THREE.Mesh(
    new THREE.BoxGeometry(spec.w + 0.6, 0.5, spec.d + 0.6),
    new THREE.MeshStandardMaterial({ color: spec.accent, roughness: 0.5 })
  );
  cornice.position.y = spec.h + 0.65;
  cornice.castShadow = true;
  bGroup.add(cornice);

  const glassMat = new THREE.MeshStandardMaterial({
    color: 0x38bdf8,
    roughness: 0.12,
    metalness: 0.75,
    emissive: new THREE.Color(0xfef08a),
    emissiveIntensity: 0.0
  });
  glassMaterials.push(glassMat);
  const frameMat = new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.4, metalness: 0.5 });

  const cols = 3;
  for (let fl = 0; fl < spec.floors; fl++) {
    const wy = 2.4 + fl * ((spec.h - 2.2) / Math.max(spec.floors, 1));
    for (let c = 0; c < cols; c++) {
      const wx = (c - (cols - 1) / 2) * (spec.w * 0.28);
      [1, -1].forEach((side) => {
        if (fl === 0 && side === facingDir && c === 1) return;
        const wz = side * (spec.d / 2 + 0.04);
        const frame = new THREE.Mesh(new THREE.BoxGeometry(1.35, 1.55, 0.14), frameMat);
        frame.position.set(wx, wy, wz);
        const pane = new THREE.Mesh(new THREE.BoxGeometry(1.15, 1.35, 0.18), glassMat);
        pane.position.set(wx, wy, wz);
        bGroup.add(frame, pane);
      });
    }
  }
  scene.add(bGroup);
  renderer.shadowMap.needsUpdate = true;
}

function buildArchitecturalBuilding(name, bx, bz, facingDir, spec) {
  const glbB64 = DATA.models_b64 ? DATA.models_b64[name + ".glb"] : null;
  if (glbB64) {
    gltfLoader.load(
      "data:model/gltf-binary;base64," + glbB64,
      (gltf) => {
        const customModel = gltf.scene;
        customModel.updateMatrixWorld(true);
        const box = new THREE.Box3().setFromObject(customModel);
        const size = new THREE.Vector3();
        box.getSize(size);
        const maxHoriz = Math.max(size.x, size.z, 0.01);
        const scaleFactor = (spec.w * 1.1) / maxHoriz;
        customModel.scale.multiplyScalar(scaleFactor);

        customModel.updateMatrixWorld(true);
        const scaledBox = new THREE.Box3().setFromObject(customModel);
        const center = new THREE.Vector3();
        scaledBox.getCenter(center);

        customModel.position.set(bx - center.x, -scaledBox.min.y, bz - center.z);
        customModel.traverse((o) => {
          if (o.isMesh) {
            o.castShadow = true;
            o.receiveShadow = true;
          }
        });
        scene.add(customModel);
        renderer.shadowMap.needsUpdate = true;
      },
      undefined,
      () => buildFallbackBuilding(name, bx, bz, facingDir, spec)
    );
  } else {
    buildFallbackBuilding(name, bx, bz, facingDir, spec);
  }
}

Object.keys(DATA.coordinates).forEach((name) => {
  const pos = toWorld(name);
  const isStart = DATA.path.length > 0 && DATA.path[0] === name;
  const isDest = DATA.path.length > 0 && DATA.path[DATA.path.length - 1] === name;
  const isOnPath = DATA.path.includes(name);

  const plaza = new THREE.Mesh(
    new THREE.CylinderGeometry(2.7, 2.9, 0.16, 20),
    new THREE.MeshStandardMaterial({
      color: isStart ? 0x2f8a5b : isDest ? 0xc4502f : isOnPath ? 0x3454d1 : 0x8d8777,
      roughness: 0.7
    })
  );
  plaza.position.set(pos.x, 0.08, pos.z);
  plaza.receiveShadow = true;
  scene.add(plaza);

  if (name === "Main_Gate") {
    const gateWallMat = new THREE.MeshStandardMaterial({ color: 0xcfc6b0, roughness: 0.85 });
    const leftPillar = new THREE.Mesh(new THREE.BoxGeometry(1.8, 7.2, 1.8), gateWallMat);
    leftPillar.position.set(pos.x - 3.5, 3.6, pos.z);
    leftPillar.castShadow = true;
    const rightPillar = new THREE.Mesh(new THREE.BoxGeometry(1.8, 7.2, 1.8), gateWallMat);
    rightPillar.position.set(pos.x + 3.5, 3.6, pos.z);
    rightPillar.castShadow = true;

    const archBeam = new THREE.Mesh(
      new THREE.BoxGeometry(9.4, 1.8, 2.1),
      new THREE.MeshStandardMaterial({ color: 0x1e3a8a, roughness: 0.4 })
    );
    archBeam.position.set(pos.x, 7.6, pos.z);
    archBeam.castShadow = true;
    scene.add(leftPillar, rightPillar, archBeam);

    const sign = createLabelSprite("MAIN GATE", "rgba(255, 254, 251, 0.96)", "#2f8a5b");
    sign.position.set(pos.x, 10.6, pos.z);
    scene.add(sign);
    return;
  }

  const offsetZ = pos.z < 0 ? -5.2 : 5.2;
  const facingDir = pos.z < 0 ? 1 : -1;
  const bx = pos.x;
  const bz = pos.z + offsetZ;
  const spec = BUILDING_SPECS[name] || { w: 7, h: 8, d: 5.6, wall: "#cbd5e1", accent: "#1e3a8a", brick: false, floors: 2 };

  if (name === "Parking") {
    const lot = new THREE.Mesh(
      new THREE.BoxGeometry(spec.w, 0.25, spec.d),
      new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.85 })
    );
    lot.position.set(bx, 0.12, bz);
    lot.receiveShadow = true;
    scene.add(lot);
    [0xdc2626, 0x0284c7, 0xf8fafc].forEach((carCol, idx) => {
      const carGrp = new THREE.Group();
      const body = new THREE.Mesh(
        new THREE.BoxGeometry(1.75, 0.72, 3.4),
        new THREE.MeshStandardMaterial({ color: carCol, roughness: 0.22, metalness: 0.5 })
      );
      body.position.y = 0.52;
      body.castShadow = true;
      const cabin = new THREE.Mesh(
        new THREE.BoxGeometry(1.4, 0.56, 1.7),
        new THREE.MeshStandardMaterial({ color: 0x0f172a, roughness: 0.12 })
      );
      cabin.position.set(0, 1.1, -0.15);
      carGrp.add(body, cabin);
      carGrp.position.set(bx - 2.3 + idx * 2.3, 0, bz);
      scene.add(carGrp);
    });
  } else {
    buildArchitecturalBuilding(name, bx, bz, facingDir, spec);
  }

  const borderCol = isStart ? "#2f8a5b" : isDest ? "#c4502f" : isOnPath ? "#3454d1" : "#a39b86";
  const label = createLabelSprite(name, "rgba(255, 254, 251, 0.95)", borderCol);
  label.position.set(bx, spec.h + 1.8, bz);
  scene.add(label);
});

const treeCoords = [
  [-56, -22], [-34, -35], [-8, -28], [20, -32], [50, -26],
  [-58, 12], [-24, 24], [6, 22], [36, 26], [64, 14],
  [-74, -38], [74, -38], [-74, 38], [74, 38]
];
const trunkMat = new THREE.MeshStandardMaterial({ color: 0x5c3a21, roughness: 0.9 });
const leafMat1 = new THREE.MeshStandardMaterial({ color: 0x166534, roughness: 0.85 });
const leafMat2 = new THREE.MeshStandardMaterial({ color: 0x15803d, roughness: 0.8 });

treeCoords.forEach(([tx, tz]) => {
  const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.48, 2.5, 6), trunkMat);
  trunk.position.set(tx, 1.25, tz);
  trunk.castShadow = true;

  const canopy1 = new THREE.Mesh(new THREE.DodecahedronGeometry(2.2, 0), leafMat1);
  canopy1.position.set(tx, 3.6, tz);
  canopy1.castShadow = true;

  const canopy2 = new THREE.Mesh(new THREE.DodecahedronGeometry(1.6, 0), leafMat2);
  canopy2.position.set(tx + 0.6, 4.9, tz - 0.4);
  canopy2.castShadow = true;

  scene.add(trunk, canopy1, canopy2);
});

const player = new THREE.Group();
let mixer = null;
let walkAction = null;
let fallbackLimbs = null;

function buildFallbackAvatar() {
  const grp = new THREE.Group();
  const shirtMat = new THREE.MeshStandardMaterial({ color: 0x1d4ed8, roughness: 0.45 });
  const pantsMat = new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.7 });
  const skinMat = new THREE.MeshStandardMaterial({ color: 0xfdba74, roughness: 0.5 });
  const bagMat = new THREE.MeshStandardMaterial({ color: 0x334155, roughness: 0.6 });

  const torso = new THREE.Mesh(new THREE.CylinderGeometry(0.45, 0.42, 1.35, 10), shirtMat);
  torso.position.y = 2.0;

  const backpack = new THREE.Mesh(new THREE.BoxGeometry(0.75, 0.95, 0.38), bagMat);
  backpack.position.set(0, 2.05, -0.45);

  const head = new THREE.Mesh(new THREE.SphereGeometry(0.4, 12, 12), skinMat);
  head.position.y = 3.1;

  const lLeg = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.14, 1.3, 8), pantsMat);
  lLeg.position.set(-0.22, 0.65, 0);
  const rLeg = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.14, 1.3, 8), pantsMat);
  rLeg.position.set(0.22, 0.65, 0);
  const lArm = new THREE.Mesh(new THREE.CylinderGeometry(0.13, 0.11, 1.15, 8), skinMat);
  lArm.position.set(-0.62, 2.0, 0);
  const rArm = new THREE.Mesh(new THREE.CylinderGeometry(0.13, 0.11, 1.15, 8), skinMat);
  rArm.position.set(0.62, 2.0, 0);

  grp.add(torso, backpack, head, lLeg, rLeg, lArm, rArm);
  fallbackLimbs = { lLeg, rLeg, lArm, rArm };
  return grp;
}

const fallbackModel = buildFallbackAvatar();
player.add(fallbackModel);

let characterHeight = 3.6;

function attachRiggedCharacter(gltf, rotate180) {
  const model = gltf.scene;
  if (rotate180) model.rotation.y = Math.PI;
  model.updateMatrixWorld(true);

  const meshBox = new THREE.Box3();
  model.traverse((obj) => {
    if (obj.isMesh) {
      obj.updateWorldMatrix(true, false);
      meshBox.expandByObject(obj);
    }
  });

  const size = new THREE.Vector3();
  if (!meshBox.isEmpty()) {
    meshBox.getSize(size);
  } else {
    new THREE.Box3().setFromObject(model).getSize(size);
  }

  const targetHeight = 3.6;
  const scaleFactor = size.y > 0.001 ? targetHeight / size.y : 1.0;
  model.scale.multiplyScalar(scaleFactor);

  model.updateMatrixWorld(true);
  const scaledBox = new THREE.Box3();
  model.traverse((obj) => {
    if (obj.isMesh) scaledBox.expandByObject(obj);
  });
  const finalBox = scaledBox.isEmpty() ? new THREE.Box3().setFromObject(model) : scaledBox;
  const center = new THREE.Vector3();
  finalBox.getCenter(center);

  model.position.set(-center.x, -finalBox.min.y + 0.18, -center.z);
  characterHeight = targetHeight;

  model.traverse((obj) => {
    if (obj.isMesh) { obj.receiveShadow = true; }
  });
  player.remove(fallbackModel);
  fallbackLimbs = null;
  player.add(model);

  mixer = new THREE.AnimationMixer(model);
  const clips = gltf.animations || [];
  const walkClip = clips.find((c) => /walk/i.test(c.name)) || clips[0];
  if (walkClip) {
    walkAction = mixer.clipAction(walkClip);
    walkAction.play();
  }
}

const studentB64 = DATA.models_b64 ? DATA.models_b64["student.glb"] : null;
if (studentB64) {
  gltfLoader.load(
    "data:model/gltf-binary;base64," + studentB64,
    (gltf) => attachRiggedCharacter(gltf, false)
  );
} else {
  gltfLoader.load(
    "https://threejs.org/examples/models/gltf/Soldier.glb",
    (gltf) => attachRiggedCharacter(gltf, true),
    undefined,
    () => {}
  );
}

let destRing = null;
if (DATA.path.length > 0) {
  player.position.copy(toWorld(DATA.path[0]));
  scene.add(player);

  const endPos = toWorld(DATA.path[DATA.path.length - 1]);
  destRing = new THREE.Mesh(
    new THREE.RingGeometry(2.6, 3.5, 24),
    new THREE.MeshBasicMaterial({ color: 0xc4502f, side: THREE.DoubleSide })
  );
  destRing.rotation.x = -Math.PI / 2;
  destRing.position.set(endPos.x, 0.25, endPos.z);
  scene.add(destRing);

  document.getElementById("hud-dest").textContent = DATA.path[DATA.path.length - 1].replace(/_/g, " ");
} else {
  player.position.copy(toWorld("Main_Gate"));
  scene.add(player);
}

function setTimeOfDay(mode) {
  const grad = skyCtx.createLinearGradient(0, 0, 0, 256);
  if (mode === "day") {
    grad.addColorStop(0.0, "#1d4ed8");
    grad.addColorStop(0.40, "#60a5fa");
    grad.addColorStop(0.55, "#dbeafe");
    grad.addColorStop(1.0, "#eff6ff");
    scene.fog.color.setHex(0xdbeafe);
    dirLight.color.setHex(0xfffbeb);
    dirLight.intensity = 1.3;
    dirLight.position.set(80, 125, 65);
    hemiLight.color.setHex(0xe0f2fe);
    hemiLight.intensity = 0.9;
    if (hasCustomHDR) { scene.background = scene.environment; skyDome.visible = false; }
    glassMaterials.forEach((m) => { m.emissiveIntensity = 0.0; });
  } else if (mode === "golden") {
    grad.addColorStop(0.0, "#1e3a8a");
    grad.addColorStop(0.36, "#f97316");
    grad.addColorStop(0.54, "#fed7aa");
    grad.addColorStop(1.0, "#ffedd5");
    scene.fog.color.setHex(0xfed7aa);
    dirLight.color.setHex(0xfb923c);
    dirLight.intensity = 1.35;
    dirLight.position.set(-115, 45, -90);
    hemiLight.color.setHex(0xffedd5);
    hemiLight.intensity = 0.78;
    scene.background = new THREE.Color(0xfdba74);
    skyDome.visible = true;
    glassMaterials.forEach((m) => { m.emissiveIntensity = 0.12; });
  } else {
    grad.addColorStop(0.0, "#020617");
    grad.addColorStop(0.45, "#0f172a");
    grad.addColorStop(0.60, "#1e293b");
    grad.addColorStop(1.0, "#0f172a");
    scene.fog.color.setHex(0x0f172a);
    dirLight.color.setHex(0x93c5fd);
    dirLight.intensity = 0.45;
    dirLight.position.set(-60, 95, -50);
    hemiLight.color.setHex(0x64748b);
    hemiLight.intensity = 0.38;
    scene.background = new THREE.Color(0x090d16);
    skyDome.visible = true;
    glassMaterials.forEach((m) => { m.emissiveIntensity = 0.42; });
  }
  skyCtx.fillStyle = grad;
  skyCtx.fillRect(0, 0, 32, 256);
  skyTex.needsUpdate = true;
  renderer.shadowMap.needsUpdate = true;
}
setTimeOfDay("day");

document.querySelectorAll("#env-buttons .cam-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll("#env-buttons .cam-btn").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    setTimeOfDay(btn.dataset.time);
  });
});

const radarCanvas = document.getElementById("radar-canvas");
const rCtx = radarCanvas.getContext("2d");

function drawRadar() {
  const w = radarCanvas.width;
  const h = radarCanvas.height;
  const cx = w / 2;
  const cy = h / 2;
  const scale = 0.78;

  rCtx.clearRect(0, 0, w, h);
  rCtx.fillStyle = "#f5f3ee";
  rCtx.fillRect(0, 0, w, h);

  rCtx.strokeStyle = "rgba(60, 70, 60, 0.16)";
  rCtx.lineWidth = 1;
  [24, 46, 65].forEach((rad) => {
    rCtx.beginPath();
    rCtx.arc(cx, cy, rad, 0, Math.PI * 2);
    rCtx.stroke();
  });

  rCtx.strokeStyle = "rgba(90, 96, 84, 0.55)";
  rCtx.lineWidth = 2;
  DATA.connections.forEach(([a, b]) => {
    const pA = toWorld(a);
    const pB = toWorld(b);
    rCtx.beginPath();
    rCtx.moveTo(cx + pA.x * scale, cy + pA.z * scale);
    rCtx.lineTo(cx + pB.x * scale, cy + pB.z * scale);
    rCtx.stroke();
  });

  if (DATA.path.length >= 2) {
    rCtx.strokeStyle = "#c58a1f";
    rCtx.lineWidth = 3.2;
    rCtx.beginPath();
    DATA.path.forEach((node, i) => {
      const p = toWorld(node);
      const rx = cx + p.x * scale;
      const ry = cy + p.z * scale;
      if (i === 0) rCtx.moveTo(rx, ry);
      else rCtx.lineTo(rx, ry);
    });
    rCtx.stroke();
  }

  Object.keys(DATA.coordinates).forEach((name) => {
    const p = toWorld(name);
    const isDest = DATA.path.length > 0 && DATA.path[DATA.path.length - 1] === name;
    rCtx.fillStyle = isDest ? "#c4502f" : "#5b6359";
    rCtx.beginPath();
    rCtx.arc(cx + p.x * scale, cy + p.z * scale, isDest ? 4.2 : 2.3, 0, Math.PI * 2);
    rCtx.fill();
  });

  const px = cx + player.position.x * scale;
  const py = cy + player.position.z * scale;
  rCtx.save();
  rCtx.translate(px, py);
  rCtx.rotate(-player.rotation.y);
  rCtx.fillStyle = "#3454d1";
  rCtx.beginPath();
  rCtx.moveTo(0, 6);
  rCtx.lineTo(-4.5, -5);
  rCtx.lineTo(0, -2.5);
  rCtx.lineTo(4.5, -5);
  rCtx.closePath();
  rCtx.fill();
  rCtx.restore();
}
drawRadar();

let cameraMode = "chase";
let isPlaying = true;
let showCosts = true;
let walkSpeed = 1.0;
let segIndex = 0;
let segProgress = 0.0;
let walkCycle = 0.0;
let frameCount = 0;

camera.position.set(0, 62, 68);
controls.target.set(0, 0, 0);

document.querySelectorAll("#camera-buttons .cam-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll("#camera-buttons .cam-btn").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    cameraMode = btn.dataset.mode;
    if (cameraMode === "top") {
      camera.position.set(0, 108, 8);
      controls.target.set(0, 0, 0);
    }
  });
});

const btnCosts = document.getElementById("btn-costs");
btnCosts.addEventListener("click", () => {
  showCosts = !showCosts;
  costSprites.forEach((s) => { s.visible = showCosts; });
  btnCosts.textContent = showCosts ? "Road costs: on" : "Road costs: off";
  btnCosts.classList.toggle("active", showCosts);
});

document.getElementById("btn-play").addEventListener("click", () => { isPlaying = true; });
document.getElementById("btn-pause").addEventListener("click", () => { isPlaying = false; });
document.getElementById("btn-restart").addEventListener("click", () => {
  segIndex = 0; segProgress = 0.0; isPlaying = true;
});
document.getElementById("speed-slider").addEventListener("input", (e) => {
  walkSpeed = parseFloat(e.target.value);
  document.getElementById("speed-val").textContent = walkSpeed.toFixed(1) + "x";
});

const clock = new THREE.Clock();

function animate() {
  requestAnimationFrame(animate);
  if (document.hidden) return;

  const dt = Math.min(clock.getDelta(), 0.05);
  frameCount++;

  if (mixer) mixer.update(dt * walkSpeed);

  clouds.forEach((c, idx) => {
    c.position.x += dt * (1.1 + (idx % 3) * 0.35);
    if (c.position.x > 270) c.position.x = -270;
  });

  if (destRing) destRing.rotation.z += dt * 2.0;

  let isMoving = false;
  if (DATA.path.length >= 2) {
    const totalSegs = DATA.path.length - 1;
    if (isPlaying && segIndex < totalSegs) {
      isMoving = true;
      const pStart = toWorld(DATA.path[segIndex]);
      const pEnd = toWorld(DATA.path[segIndex + 1]);
      const segLen = Math.max(pStart.distanceTo(pEnd), 0.1);
      segProgress += (dt * 10.5 * walkSpeed) / segLen;

      if (segProgress >= 1.0) {
        segProgress = 0.0;
        segIndex++;
      }

      if (segIndex < totalSegs) {
        const a = toWorld(DATA.path[segIndex]);
        const b = toWorld(DATA.path[segIndex + 1]);
        player.position.lerpVectors(a, b, segProgress);
        const dir = b.clone().sub(a).normalize();
        player.rotation.y = Math.atan2(dir.x, dir.z);

        if (fallbackLimbs) {
          walkCycle += dt * 11.0 * walkSpeed;
          const swing = Math.sin(walkCycle) * 0.6;
          fallbackLimbs.lLeg.rotation.x = swing;
          fallbackLimbs.rLeg.rotation.x = -swing;
          fallbackLimbs.lArm.rotation.x = -swing * 0.75;
          fallbackLimbs.rArm.rotation.x = swing * 0.75;
        }

        document.getElementById("hud-leg").textContent =
          DATA.path[segIndex].replace(/_/g, " ") + " → " + DATA.path[segIndex + 1].replace(/_/g, " ");
        const pct = Math.round(((segIndex + segProgress) / totalSegs) * 100);
        document.getElementById("hud-bar").style.width = pct + "%";
      } else {
        isMoving = false;
        player.position.copy(toWorld(DATA.path[DATA.path.length - 1]));
        document.getElementById("hud-leg").textContent = "Arrived at Destination!";
        document.getElementById("hud-bar").style.width = "100%";
      }
    }
  }

  if (walkAction) walkAction.paused = !isMoving;

  const forward = new THREE.Vector3(Math.sin(player.rotation.y), 0, Math.cos(player.rotation.y));
  if (cameraMode === "first") {
    const eyeHeight = characterHeight * 0.88 + 0.18;
    const eyePos = player.position.clone().add(new THREE.Vector3(0, eyeHeight, 0)).addScaledVector(forward, 0.9);
    const lookTarget = eyePos.clone().addScaledVector(forward, 15).add(new THREE.Vector3(0, -0.4, 0));
    camera.position.copy(eyePos);
    camera.lookAt(lookTarget);
  } else if (cameraMode === "chase") {
    const chasePos = player.position.clone().addScaledVector(forward, -7.8).add(new THREE.Vector3(0, characterHeight * 1.15 + 0.18, 0));
    const lookTarget = player.position.clone().addScaledVector(forward, 2.0).add(new THREE.Vector3(0, characterHeight * 0.48 + 0.18, 0));
    camera.position.lerp(chasePos, 0.25);
    camera.lookAt(lookTarget);
  } else if (cameraMode === "top") {
    camera.position.lerp(new THREE.Vector3(0, 108, 8), 0.12);
    controls.target.lerp(new THREE.Vector3(0, 0, 0), 0.15);
    controls.update();
  } else {
    controls.update();
  }

  if (frameCount % 4 === 0) {
    drawRadar();
  }
  renderer.render(scene, camera);
}
animate();

window.addEventListener("resize", () => {
  camera.aspect = container.clientWidth / container.clientHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(container.clientWidth, container.clientHeight);
});
</script>
</body>
</html>"""

    return html_template.replace("__PAYLOAD_JSON__", payload)


def _get_loaded_static_assets():
    hdr_b64, models_b64 = _load_embedded_static_assets()
    detected = ["campus_sky.hdr"] if hdr_b64 else []
    detected.extend(sorted(models_b64.keys()))
    return detected


def render_campus_map(path=None, key="campus_map"):
    if not has_valid_coordinates():
        st.info("Campus map is unavailable because some locations have no coordinates.")
        return
    html_code = _build_threejs_campus_html(path)
    components.html(html_code, height=660, scrolling=False)
    loaded_assets = _get_loaded_static_assets()
    if loaded_assets:
        st.caption(f"Loaded custom 3D assets from static/: {', '.join(loaded_assets)}")
    else:
        st.caption(
            "3D Navigation Controls: Switch between Follow, First person, "
            "Aerial (with road costs), and Orbit using the top toolbar."
        )


def render_route_result(result):
    if result["error"]:
        st.error(result["error"])
        return
    if not result["path_found"]:
        st.warning("No route could be found between these locations.")
        return

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Search Algorithm", result["algorithm"])
    col2.metric("Road Segments", result["hops"])
    col3.metric("Total Walk Cost", result["total_cost"])
    col4.metric("Nodes Explored", result["nodes_explored"])

    st.markdown("**Optimal 3D Path:** `" + "  →  ".join(result["path"]) + "`")
    if result.get("policy_reason"):
        st.caption(result["policy_reason"])

    if result.get("directions"):
        with st.expander("Turn-by-Turn Campus Walking Directions", expanded=False):
            for idx, line in enumerate(result["directions"], start=1):
                st.markdown(f"**Step {idx}.** {line}")


def render_route_viewer(key_prefix="route"):
    st.markdown("### 3D campus navigation & route simulator")
    locations = get_all_locations()

    col1, col2, col3 = st.columns([2, 2, 2])
    source = col1.selectbox("Origin Building", locations, index=locations.index("Main_Gate"), key=f"{key_prefix}_source")
    destination = col2.selectbox("Target Building", locations, index=locations.index("AI_Lab"), key=f"{key_prefix}_destination")
    route_label = col3.selectbox("Optimization Policy", list(ROUTE_TYPES), key=f"{key_prefix}_type")

    if st.button("Launch 3D Route Simulation", type="primary", key=f"{key_prefix}_button"):
        st.session_state[f"{key_prefix}_result"] = find_route(source, destination, ROUTE_TYPES[route_label])

    result = st.session_state.get(f"{key_prefix}_result")
    if result:
        render_route_result(result)

    highlighted_path = result["path"] if result and result["path_found"] else None
    render_campus_map(highlighted_path, key=f"{key_prefix}_map")
    return result


def render_final_response_card(response, key_prefix="response"):
    with st.container(border=True):
        top_left, top_right = st.columns([3, 1])
        top_left.markdown(f"### Service desk decision · {response['request_type'].replace('_', ' ')}")
        with top_right:
            render_status_pill(response["status"])

        summary_items = [
            (label, response[key])
            for label, key in [("Priority Level", "priority"), ("Logic Gatekeeper", "eligibility"), ("CSP Allocation", "assignment")]
            if response.get(key)
        ]
        if summary_items:
            columns = st.columns(len(summary_items))
            for column, (label, value) in zip(columns, summary_items):
                column.metric(label, value)

        route = response.get("route")
        if route:
            st.markdown("**Assigned 3D Route:** `" + route["path"].replace(" -> ", "  →  ") + "`")
            st.caption(f"Walking cost: {route['walking_cost']} · {route['roads']} segments · Engine: {route['algorithm']}")
            if route.get("directions"):
                with st.expander("Turn-by-Turn Walking Directions"):
                    for line in route["directions"]:
                        st.markdown(f"- {line}")
            with st.expander("Interactive 3D Campus Simulation", expanded=True):
                render_campus_map(route["path"].split(" -> "), key=f"{key_prefix}_map")

        if response.get("explanation"):
            st.markdown("**Decision Audit & Explanation**")
            for line in response["explanation"]:
                st.markdown(f"- {line}")


def render_algorithm_comparison(source, destination, depth_limit=3):
    comparison_rows, error = compare_all_algorithms(source, destination, depth_limit)
    if error:
        st.error(error)
        return

    table = pd.DataFrame(
        [
            {
                "Algorithm": row["algorithm"],
                "Category": row["category"],
                "Roads": row["hops"] if row["path_found"] else None,
                "Walk Cost": row["total_cost"] if row["path_found"] else None,
                "Nodes Checked": row["nodes_explored"],
                "Optimal Cost": "Yes" if row["cheapest_path"] else "No",
                "Fewest Hops": "Yes" if row["fewest_roads"] else "No",
                "Computed Path": row["path"],
            }
            for row in comparison_rows
        ]
    )
    st.dataframe(table, hide_index=True, use_container_width=True)

    cheapest_rows = [row for row in comparison_rows if row["cheapest_path"]]
    if cheapest_rows:
        best = min(cheapest_rows, key=lambda row: row["nodes_explored"])
        st.info(
            f"Optimal Benchmark: **{best['algorithm']}** achieved the lowest walking cost (**{best['total_cost']}**) "
            f"while exploring only **{best['nodes_explored']}** nodes."
        )


def render_comparison_viewer(key_prefix="compare"):
    st.markdown("### Search algorithm benchmark (9 algorithms)")
    locations = get_all_locations()

    col1, col2, col3 = st.columns([2, 2, 1])
    source = col1.selectbox("Origin", locations, index=locations.index("Library"), key=f"{key_prefix}_source")
    destination = col2.selectbox("Destination", locations, index=locations.index("Main_Gate"), key=f"{key_prefix}_destination")
    depth_limit = col3.number_input("DLS Depth Limit", min_value=0, max_value=12, value=3, key=f"{key_prefix}_depth")

    render_algorithm_comparison(source, destination, int(depth_limit))


DEMO_SCENARIOS = {
    "Navigation only": "1",
    "Eligibility check": "2",
    "Booking / scheduling": "3",
    "Urgent service": "4",
    "Full service (with route)": "5",
    "Rejected request": "6",
}


def run_demo_page():
    st.set_page_config(page_title="Smart Campus AI - 3D Campus", layout="wide")
    apply_custom_theme()
    render_hero_header(
        "Smart Campus 3D Digital Twin & Navigation",
        "Interactive 3D university campus with realistic architecture, first-person walk simulation, and aerial path costs.",
    )

    navigation_tab, comparison_tab, response_tab = st.tabs(
        ["3D Campus Navigation", "Algorithm Benchmark", "Final Response Preview"]
    )

    with navigation_tab:
        render_route_viewer()

    with comparison_tab:
        render_comparison_viewer()

    with response_tab:
        scenario = st.selectbox("Select Test Scenario", list(DEMO_SCENARIOS), key="demo_scenario")
        render_final_response_card(build_demo_response(DEMO_SCENARIOS[scenario]))


if __name__ == "__main__":
    run_demo_page()