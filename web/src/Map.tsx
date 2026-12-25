import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { useEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import type { Places } from "./api";

const SIZE = 10;
const STILL = matchMedia("(prefers-reduced-motion: reduce)").matches;

const VERTEX = `
  attribute float glow;
  varying float vGlow;
  varying float vFade;
  uniform float ratio;
  uniform float focus;
  void main() {
    vGlow = glow;
    vec4 seen = modelViewMatrix * vec4(position, 1.0);
    vFade = clamp(1.25 - (-seen.z) / 26.0, 0.08, 1.0) * mix(1.0, 0.45, focus * step(glow, 0.01));
    gl_PointSize = ratio * (glow > 0.0 ? 15.0 + glow * 12.0 : 3.6) * (10.0 / -seen.z);
    gl_Position = projectionMatrix * seen;
  }`;
const FRAGMENT = `
  varying float vGlow;
  varying float vFade;
  void main() {
    float edge = length(gl_PointCoord - 0.5);
    if (edge > 0.5) discard;
    vec3 ink = vec3(0.18, 0.25, 0.33);
    vec3 marker = mix(vec3(1.0, 0.93, 0.55), vec3(1.0, 0.86, 0.12), vGlow);
    if (vGlow > 0.0) {
      gl_FragColor = vec4(vGlow > 0.95 && edge > 0.4 ? ink : marker, 1.0);
    } else {
      gl_FragColor = vec4(ink, vFade * 0.75);
    }
  }`;

function Points({ places, candidates, proof }: { places: Places; candidates: number[]; proof: number | null }) {
  const { camera, gl, size } = useThree();
  const group = useRef<THREE.Group>(null!);
  const material = useRef<THREE.ShaderMaterial>(null!);
  const look = useRef(new THREE.Vector3());
  const goal = useMemo(() => new THREE.Vector3(), []);
  const eye = useMemo(() => new THREE.Vector3(), []);
  const geometry = useMemo(() => {
    const made = new THREE.BufferGeometry();
    made.setAttribute("position", new THREE.BufferAttribute(Float32Array.from(places.xyz, (v) => (v / 32767) * SIZE), 3));
    made.setAttribute("glow", new THREE.BufferAttribute(new Float32Array(places.xyz.length / 3), 1));
    return made;
  }, [places]);
  const uniforms = useMemo(() => ({ ratio: { value: gl.getPixelRatio() }, focus: { value: 0 } }), [gl]);

  useEffect(() => {
    const glow = geometry.getAttribute("glow") as THREE.BufferAttribute;
    glow.array.fill(0);
    candidates.forEach((position, order) => glow.setX(position, 0.7 * (1 - order / candidates.length) + 0.05));
    if (proof !== null) glow.setX(proof, 1);
    glow.needsUpdate = true;
  }, [geometry, candidates, proof]);

  useFrame(({ clock }, delta) => {
    const ease = STILL ? 1 : 1 - Math.exp(-delta * 1.9);
    const focused = proof !== null || candidates.length > 0;
    if (!focused && !STILL) group.current.rotation.y = clock.elapsedTime * 0.05;
    const at = proof ?? candidates[0];
    const position = geometry.getAttribute("position") as THREE.BufferAttribute;
    if (focused) goal.fromBufferAttribute(position, at).applyMatrix4(group.current.matrixWorld);
    else goal.set(0, 0, 0);
    const far = size.width < 700 ? 25 : 21;
    eye.copy(goal).multiplyScalar(focused ? 1.05 : 1).add(new THREE.Vector3(0, focused ? 0.8 : 2, focused ? 7 : far));
    camera.position.lerp(eye, ease);
    look.current.lerp(goal, ease);
    camera.lookAt(look.current);
    material.current.uniforms.focus.value += ((focused ? 1 : 0) - material.current.uniforms.focus.value) * ease;
  });

  return (
    <group ref={group}>
      <points geometry={geometry} frustumCulled={false}>
        <shaderMaterial ref={material} vertexShader={VERTEX} fragmentShader={FRAGMENT} uniforms={uniforms} transparent depthWrite={false} />
      </points>
    </group>
  );
}

export default function Map(props: { places: Places; candidates: number[]; proof: number | null }) {
  return (
    <Canvas camera={{ position: [0, 2, 30], fov: 45, near: 0.1, far: 90 }} dpr={[1, 2]}>
      <Points {...props} />
    </Canvas>
  );
}
