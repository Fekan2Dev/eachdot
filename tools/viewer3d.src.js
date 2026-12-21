// Each Dot 3D lab: shows the models from our films. Bundled with esbuild into assets/3d/viewer.js.
// three.js (MIT licence, (c) three.js authors) is bundled in.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';

const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;

function concrete(m, tex) {                            // Sangsad Bhaban: the film's board-marked concrete with white marble bands, mapped at real scale
  const uK = { value: 1 }; m.userData.uK = uK;
  m.onBeforeCompile = (s) => {
    s.uniforms.uK = uK; s.uniforms.uTex = { value: tex };
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWP;varying vec3 vWN;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvWP=(modelMatrix*vec4(transformed,1.0)).xyz;vWN=normalize(mat3(modelMatrix)*objectNormal);');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vWP;varying vec3 vWN;uniform float uK;uniform sampler2D uTex;\nfloat h2(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}\nfloat vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.0-2.0*f);return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y);}')
      .replace('#include <color_fragment>', `#include <color_fragment>
      vec3 W=vWP/uK; vec3 N=normalize(vWN);
      float wall=1.0-smoothstep(0.55,0.75,abs(N.y));
      vec2 t=normalize(vec2(-N.z,N.x)+vec2(1e-5));
      vec2 uv=vec2(dot(W.xz,t)/18.6, W.y/9.95+0.06);
      vec3 wallC=texture2D(uTex,uv).rgb*0.66;
      float n=vn(W.xz*0.35)*0.6+vn(W.xz*1.7)*0.4;
      vec3 topC=vec3(0.40,0.39,0.37)*(0.85+0.25*n);
      diffuseColor.rgb=mix(topC,wallC,wall);`);
  };
  m.customProgramCacheKey = () => 'ed-concrete-v2';
  m.needsUpdate = true;
}

export function mount(stage) {
  const canvas = stage.querySelector('canvas'), lab = stage.closest('[data-lab]');
  const base = stage.getAttribute('data-base');
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.toneMapping = THREE.NeutralToneMapping; renderer.toneMappingExposure = 1.05;
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  const scene = new THREE.Scene();
  scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.6;
  scene.add(new THREE.HemisphereLight(0xe7f0f9, 0x1b232d, 1.1));
  const sun = new THREE.DirectionalLight(0xfff4e2, 2.4); sun.position.set(3, 5, 2.5); sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048); Object.assign(sun.shadow.camera, { left: -1.6, right: 1.6, top: 1.6, bottom: -1.6, near: 0.5, far: 20 });
  sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.02; sun.shadow.radius = 4; scene.add(sun);
  const floor = new THREE.Mesh(new THREE.CircleGeometry(1.6, 64), new THREE.ShadowMaterial({ opacity: 0.35 }));
  floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; scene.add(floor);
  const ring = new THREE.Mesh(new THREE.RingGeometry(1.18, 1.19, 128), new THREE.MeshBasicMaterial({ color: 0x3a4654 }));
  ring.rotation.x = -Math.PI / 2; ring.position.y = 0.001; scene.add(ring);
  const cam = new THREE.PerspectiveCamera(30, 1, 0.05, 100);
  const controls = new OrbitControls(cam, canvas);
  Object.assign(controls, { enableZoom: false, enablePan: false, enableDamping: true, dampingFactor: 0.08, autoRotate: !reduce, autoRotateSpeed: 1.1,
    minPolarAngle: 0.35, maxPolarAngle: 1.45 });
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), cache = {};
  let current = null, token = 0, visible = true, dirty = true;

  function fit(obj, view) {                            // normalise: longest side 2, sitting on the floor, centred
    const box = new THREE.Box3().setFromObject(obj), size = box.getSize(new THREE.Vector3()), c = box.getCenter(new THREE.Vector3());
    const k = 2 / Math.max(size.x, size.y, size.z);
    obj.scale.setScalar(k); obj.position.set(-c.x * k, -box.min.y * k, -c.z * k);
    const h = size.y * k, r = size.length() * k / 2;                 // bounding sphere: the whole object always fits
    const d = (r / Math.sin((cam.fov / 2) * Math.PI / 180)) * Math.max(1, 1 / Math.max(cam.aspect, 0.01)) * (view.m || 0.8) * (cam.aspect < 1.1 ? 1.12 : 1);
    const v = new THREE.Vector3(...view.dir).normalize();
    controls.target.set(0, h / 2, 0); cam.position.copy(controls.target).addScaledVector(v, d); controls.update();
    return k;
  }
  let _ct = null;
  const concTex = () => _ct || (_ct = (() => { const t = new THREE.TextureLoader().load(base + 'sangsad_concrete.webp', () => { dirty = true; }); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; return t; })());
  const files = {};
  function loadFile(f) {
    return (files[f] ||= loader.loadAsync(base + f).then((g) => {
      g.scene.traverse((o) => { if (o.isMesh) { o.castShadow = o.receiveShadow = true;
        if (o.material && o.material.name === 'concrete') { o.material = o.material.clone(); o.material.color.set(0xffffff); o.material.roughness = 0.92; concrete(o.material, concTex()); o.material.userData.isConcrete = true; } } });
      return g.scene;
    }));
  }
  async function show(view) {
    const my = ++token; lab.classList.add('loading'); lab.classList.remove('failed');
    let parts;
    try { parts = await Promise.all(view.files.map(loadFile)); } catch (e) { if (my === token) { lab.classList.remove('loading'); lab.classList.add('failed'); } return; }
    if (my !== token) return;
    if (current) { scene.remove(current); current.children.slice().forEach((c) => current.remove(c)); }
    const g = new THREE.Group(); parts.forEach((p) => { p.position.set(0, 0, 0); p.scale.setScalar(1); g.add(p); });
    current = g; scene.add(g);
    const keepFit = view.group && fitFor[view.group];
    const k = keepFit ? applyFit(g, keepFit) : fit(g, view);
    if (view.group && !keepFit) fitFor[view.group] = { k: g.scale.x, p: g.position.clone() };
    g.traverse((o) => { if (o.isMesh && o.material && o.material.userData.isConcrete) { o.material.userData.uK.value = g.scale.x; } });
    lab.classList.remove('loading', 'failed'); dirty = true;
  }
  const fitFor = {};
  function applyFit(g, f) { g.scale.setScalar(f.k); g.position.copy(f.p); return f.k; }
  function size() {
    const w = canvas.clientWidth, h = canvas.clientHeight; if (!w || !h) return;
    renderer.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix(); dirty = true;
  }
  new ResizeObserver(size).observe(canvas); size();
  new IntersectionObserver((es) => { const v = es[es.length - 1].isIntersecting; if (v && !visible) dirty = true; visible = v; }).observe(canvas);
  controls.addEventListener('change', () => { dirty = true; });
  renderer.setAnimationLoop(() => {
    if (!visible || document.hidden) return;
    controls.update();
    if (dirty || controls.autoRotate) { renderer.render(scene, cam); dirty = false; }
  });
  return { show };
}
