import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";

const loader = new GLTFLoader();
const cache = {};
const FILES = {
  udjat: "/assets/3d/amulet_01_udjat.glb",
  scarab: "/assets/3d/amulet_07_scarab.glb",
  ankh: "/assets/3d/amulet_02_ankh.glb",
};
function getModel(name) {
  if (!cache[name]) {
    cache[name] = loader.loadAsync(FILES[name]).then((g) => {
      const root = g.scene;
      root.traverse((o) => {
        if (o.isMesh) {
          const m = o.material;
          m.metalness = 0.25;
          m.roughness = 0.32;
          m.envMapIntensity = 1.15;
          if (m.map) m.map.colorSpace = THREE.SRGBColorSpace;
        }
      });
      const box = new THREE.Box3().setFromObject(root);
      const size = box.getSize(new THREE.Vector3());
      const center = box.getCenter(new THREE.Vector3());
      root.position.sub(center);
      const holder = new THREE.Group();
      holder.add(root);
      holder.scale.setScalar(2 / Math.max(size.x, size.y, size.z));
      return holder;
    });
  }
  return cache[name].then((h) => h.clone(true));
}

function makeRenderer(canvas) {
  const r = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: "low-power" });
  r.setPixelRatio(Math.min(devicePixelRatio, 2));
  r.outputColorSpace = THREE.SRGBColorSpace;
  r.toneMapping = THREE.ACESFilmicToneMapping;
  r.toneMappingExposure = 1.05;
  return r;
}

function lights(scene, renderer) {
  const pm = new THREE.PMREMGenerator(renderer);
  scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture;
  const key = new THREE.DirectionalLight(0xffd9a0, 2.6);
  key.position.set(-3, 4, 4);
  const rim = new THREE.DirectionalLight(0x9fb4ff, 1.8);
  rim.position.set(4, 1.5, -3);
  const fill = new THREE.AmbientLight(0x3a2a17, 0.6);
  scene.add(key, rim, fill);
}

// Only render in response to a resize, a model selection or a drag.
// The static previews use the same models and camera as the interactive canvas.
export function mount(canvas) {
  const renderer = makeRenderer(canvas);
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 100);
  camera.position.set(0, 0, 5.6);
  lights(scene, renderer);
  let model, request = 0, pointer = null, x, y;
  function draw() {
    if (model) renderer.render(scene, camera);
  }
  function size() {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    draw();
  }
  size();
  new ResizeObserver(size).observe(canvas);
  canvas.addEventListener("pointerdown", e => {
    pointer = e.pointerId;
    x = e.clientX; y = e.clientY;
    canvas.setPointerCapture(pointer);
  });
  canvas.addEventListener("pointermove", e => {
    if (!model || e.pointerId !== pointer) return;
    model.rotation.y += (e.clientX - x) * 0.012;
    model.rotation.x = Math.min(.75, Math.max(-.75, model.rotation.x + (e.clientY - y) * .007));
    x = e.clientX; y = e.clientY;
    draw();
  });
  canvas.addEventListener("lostpointercapture", () => { pointer = null; });
  return async function show(name) {
    const id = ++request;
    const next = await getModel(name);
    if (id !== request) return;
    if (model) scene.remove(model);
    model = next;
    model.rotation.set(.10, -.23, 0);
    scene.add(model);
    draw();
    canvas.classList.add("ready");
    document.querySelector(".hint").hidden = false;
  };
}
