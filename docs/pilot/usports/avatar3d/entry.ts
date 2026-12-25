// Monta el avatar 3D real de USports (buildCharacter) y devuelve un PNG de cualquier pose.
import * as THREE from "three";
import { buildCharacter } from "@/components/avatar/buildCharacter";
import d from "@/components/avatar/fixtures/default.json";
import a from "@/components/avatar/fixtures/bald_tshirt.json";
import b from "@/components/avatar/fixtures/braids_hoodie.json";
import c from "@/components/avatar/fixtures/curly_tank.json";
import e from "@/components/avatar/fixtures/ponytail_longsleeve.json";
const specs: any = { default: d, bald: a, braids: b, curly: c, ponytail: e };
const r = new THREE.WebGLRenderer({ antialias: false, alpha: true, preserveDrawingBuffer: true });
const cache: any = {};
(window as any).shot = (name: string, t: number, yaw: number, h: number, pose = "dribble", rim = 0) => {
  const w = Math.round(h * 0.75);
  r.setSize(w, h, false);
  const scene = new THREE.Scene();
  scene.add(new THREE.HemisphereLight("#dfe6f5", "#6b5a50", 1.5));
  const key = new THREE.DirectionalLight("#fff1dd", 2.2); key.position.set(-2.2, 4.2, 4.5); scene.add(key);
  const ch = cache[name] ??= buildCharacter(specs[name]);
  ch.setRim("#FFD7A8", rim); ch.setReveal(null); ch.setBallColor("#FF5A1F"); ch.snap(pose as any, t);
  ch.root.rotation.y = yaw; scene.add(ch.root);
  // Encuadre fijo: 2.0 m de alto, pies en y=0.
  const cam = new THREE.PerspectiveCamera(22, w / h, 0.1, 50); cam.position.set(0, 1.25, 5.4); cam.lookAt(0, 0.93, 0);
  r.render(scene, cam);
  return r.domElement.toDataURL("image/png");
};
(window as any).ready = true;
