// El avatar 3D real de USports (buildCharacter) en las poses de un tiro en suspensión. Devuelve un PNG.
import * as THREE from "three";
import { buildCharacter } from "@/components/avatar/buildCharacter";
import { hipHeight, poseTarget, type Joints } from "@/components/avatar/poses";
import spec from "@/components/avatar/fixtures/default.json";
const r = new THREE.WebGLRenderer({ antialias: false, alpha: true, preserveDrawingBuffer: true });
type Shot = { dribble?: number; joints?: Partial<Joints>; ball?: { x: number; y: number; z: number } | null };
(window as any).shot = (pose: Shot, yaw: number, h: number) => {
  const w = Math.round(h * 0.8);
  r.setSize(w, h, false);
  const scene = new THREE.Scene();
  scene.add(new THREE.HemisphereLight("#dfe6f5", "#6b5a50", 1.5));
  const key = new THREE.DirectionalLight("#fff1dd", 2.2); key.position.set(-2.2, 4.2, 4.5); scene.add(key);
  const ch = buildCharacter(spec as any);
  ch.setRim("#FFD7A8", 0); ch.setReveal(null); ch.setBallColor("#FF5A1F");
  if (pose.dribble !== undefined) ch.snap("dribble", pose.dribble);
  else {
    const j: Joints = { ...poseTarget("idle", 0).joints, breath: 0, ...pose.joints };
    j.rootY = (hipHeight(j.hipLFwd, j.kneeL) + hipHeight(j.hipRFwd, j.kneeR)) / 2;
    ch.setJoints(j, pose.ball ?? null);
    for (let i = 0; i < 80; i++) ch.update(0.1);
  }
  ch.root.rotation.y = yaw; scene.add(ch.root);
  // Encuadre fijo: 2.6 m de alto, pies en y=0.
  const cam = new THREE.PerspectiveCamera(20, w / h, 0.1, 50); cam.position.set(0, 1.6, 7.4); cam.lookAt(0, 1.2, 0);
  r.render(scene, cam);
  return r.domElement.toDataURL("image/png");
};
(window as any).ready = true;
