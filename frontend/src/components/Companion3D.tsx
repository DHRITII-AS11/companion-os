import { normalizeVisemeCues, visemeAtTime } from "./visemeTimeline.mjs";
import { createCompanionStateProjector } from "./stateProjection.mjs";
import { capabilityCardReaction, normalizeCapabilityCardInteraction } from "./cardInteraction.mjs";
import { useEffect, useRef } from "react";
import { COMPANION_SPEECH_EVENT_V1, isCompanionSpeechEventV1, type CompanionSpeechEventV1 as CompanionSpeechOutputEventV1 } from "./companionSpeechContract";
import { cappedPixelRatio, shouldRenderFrame } from "./rendererPerformance.mjs";
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";

type VisemeName = "aa" | "ee" | "oh" | "fv" | "mbp" | "rest";
type HolographicUniforms = { time: { value: number }; intensity: { value: number } };
type VisemeCue = { atMs: number; durationMs?: number; viseme: VisemeName };
type SpeechCue = { at_ms?: number; char_index?: number; line_numbers?: number[]; step_index?: number | null; cue_source?: CueSourceV1; correlation_id?: string };
type SpeakDetail = { text: string; lang?: string; audioUrl?: string; visemes?: VisemeCue[]; speechCues?: SpeechCue[]; emotion?: string; gesture?: string; cueSource?: string; correlationId?: string };
type CompanionStateV1 = "idle" | "listening" | "planning" | "working" | "awaiting_approval" | "speaking" | "degraded" | "error";
type CompanionGestureV1 = "idle" | "wave" | "listen" | "think" | "explain" | "present" | "point" | "acknowledge" | "success";
type CueSourceV1 = "forced_alignment" | "estimated_phoneme" | "estimated_grapheme" | "browser_boundary";
type V1Envelope = { version: 1; event_id: string; occurred_at: string; correlation_id?: string; task_id?: string; sequence?: number };
type CompanionStateEventV1 = V1Envelope & { source: "intelligence" | "voice" | "ui" | "system"; state: CompanionStateV1; emotion?: string; gesture?: CompanionGestureV1; status_version?: number };
type CompanionStateSnapshotV1 = CompanionStateEventV1 & { task_id: string; sequence: number; status_version: number; request_id: string };
type CompanionSpeechEventV1 = V1Envelope & { text?: string; language?: string; audio_url?: string; cue_source: CueSourceV1; visemes: Array<{ at_ms: number; duration_ms: number; viseme: VisemeName }> };
type CompanionInterruptEventV1 = V1Envelope & { reason?: string };
const V1_CUE_SOURCES = new Set<CueSourceV1>(["forced_alignment", "estimated_phoneme", "estimated_grapheme", "browser_boundary"]);
const V1_VISEMES = new Set<VisemeName>(["aa", "ee", "oh", "fv", "mbp", "rest"]);
const RFC3339_UTC = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.(\d{3}))?Z$/;
function isRfc3339Utc(value: string): boolean {
  const match = RFC3339_UTC.exec(value);
  if (!match) return false;
  const [, year, month, day, hour, minute, second, millisecond = "000"] = match;
  const date = new Date(value);
  return Number.isFinite(date.getTime()) &&
    date.getUTCFullYear() === Number(year) &&
    date.getUTCMonth() + 1 === Number(month) &&
    date.getUTCDate() === Number(day) &&
    date.getUTCHours() === Number(hour) &&
    date.getUTCMinutes() === Number(minute) &&
    date.getUTCSeconds() === Number(second) &&
    date.getUTCMilliseconds() === Number(millisecond);
}

function isV1Envelope(value: unknown): value is V1Envelope {
  if (!value || typeof value !== "object") return false;
  const item = value as Record<string, unknown>;
  return item.version === 1 &&
    typeof item.event_id === "string" && item.event_id.length > 0 && item.event_id.length <= 128 &&
    typeof item.occurred_at === "string" && isRfc3339Utc(item.occurred_at) &&
    (item.correlation_id === undefined || (typeof item.correlation_id === "string" && item.correlation_id.length <= 128)) &&
    (item.task_id === undefined || (typeof item.task_id === "string" && item.task_id.length <= 128)) &&
    (item.sequence === undefined || (Number.isSafeInteger(item.sequence) && Number(item.sequence) > 0));
}

function legacyCueSource(value?: string): CueSourceV1 | undefined {
  if (!value) return undefined;
  const map: Record<string, CueSourceV1> = {
    "montreal-forced-aligner": "forced_alignment", "forced-alignment": "forced_alignment", "forced_alignment": "forced_alignment",
    "phonemizer-estimated": "estimated_phoneme", "estimated-phoneme": "estimated_phoneme", "estimated_phoneme": "estimated_phoneme",
    "grapheme-estimated": "estimated_grapheme", "estimated-grapheme": "estimated_grapheme", "estimated_grapheme": "estimated_grapheme",
    "browser-boundary": "browser_boundary", "browser_boundary": "browser_boundary"
  };
  return map[value.toLowerCase()];
}

/** Best-effort mouth pose from a browser speech boundary; not forced alignment. */
function visemeFor(spoken: string): VisemeName {
  const token = spoken.trim().toLowerCase();
  if (!token) return "rest";
  if (/^[bmp]/.test(token)) return "mbp";
  if (/^[fv]/.test(token)) return "fv";
  if (/[oou]/.test(token)) return "oh";
  if (/[eiy]/.test(token)) return "ee";
  return "aa";
}

function disposeObjectResources(root: THREE.Object3D): void {
  const geometries = new Set<THREE.BufferGeometry>();
  const materials = new Set<THREE.Material>();
  const textures = new Set<THREE.Texture>();
  const bitmaps = new Set<ImageBitmap>();
  const inspected = new WeakSet<object>();
  const collectTextures = (value: unknown, depth = 0): void => {
    if (!value || typeof value !== "object" || depth > 5) return;
    const candidate = value as THREE.Texture;
    if (candidate.isTexture) {
      textures.add(candidate);
      if (typeof ImageBitmap !== "undefined" && candidate.image instanceof ImageBitmap) bitmaps.add(candidate.image);
      return;
    }
    if (inspected.has(value)) return;
    inspected.add(value);
    if (Array.isArray(value)) {
      value.forEach(item => collectTextures(item, depth + 1));
      return;
    }
    // Shader/uniform-backed materials can nest texture references more deeply
    // than the standard MeshStandardMaterial map properties.
    Object.values(value).forEach(item => collectTextures(item, depth + 1));
  };
  root.traverse(object => {
    const mesh = object as THREE.Mesh;
    if (!mesh.isMesh) return;
    if (mesh.geometry) geometries.add(mesh.geometry);
    (Array.isArray(mesh.material) ? mesh.material : [mesh.material]).filter(Boolean).forEach(material => {
      materials.add(material);
      collectTextures(material);
    });
    const skinned = object as THREE.SkinnedMesh;
    if (skinned.isSkinnedMesh && skinned.skeleton?.boneTexture) textures.add(skinned.skeleton.boneTexture);
  });
  textures.forEach(texture => texture.dispose());
  bitmaps.forEach(bitmap => bitmap.close());
  materials.forEach(material => material.dispose());
  geometries.forEach(geometry => geometry.dispose());
}

export default function Companion3D({ characterId, speechEventTarget }: { characterId?: number; speechEventTarget?: EventTarget } = {}) {
  const host = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const element = host.current;
    if (!element) return;
    const scene = new THREE.Scene();
    scene.background = new THREE.Color("#101923");
    const camera = new THREE.PerspectiveCamera(34, 1, 0.1, 100);
    camera.position.set(0, 1.35, 5.2);
    let renderer: THREE.WebGLRenderer | null = null;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false });
      element.dataset.webglAvailable = "true";
    } catch {
      element.dataset.webglAvailable = "false";
      element.classList.add("avatar-stage-fallback");
      element.setAttribute("role", "img");
      element.setAttribute("aria-label", "3D companion preview unavailable in this browser. Companion chat remains available.");
      element.textContent = "3D preview unavailable · Companion chat remains available";
    }
    if (renderer) {
      renderer.setPixelRatio(cappedPixelRatio(window.devicePixelRatio));
      renderer.outputColorSpace = THREE.SRGBColorSpace;
      element.appendChild(renderer.domElement);
    }

    // Lightweight shader treatment on the existing materials; no second renderer.
    const holographicUniforms = new Set<HolographicUniforms>();
    const holographicByMaterial = new WeakMap<THREE.Material, HolographicUniforms>();
    const releaseHolographicMaterials = (root: THREE.Object3D) => {
      root.traverse(object => {
        const mesh = object as THREE.Mesh;
        if (!mesh.isMesh) return;
        (Array.isArray(mesh.material) ? mesh.material : [mesh.material]).filter(Boolean).forEach(material => {
          const uniforms = holographicByMaterial.get(material);
          if (uniforms) {
            holographicUniforms.delete(uniforms);
            holographicByMaterial.delete(material);
          }
        });
      });
      element.dataset.holographicMaterials = String(holographicUniforms.size);
    };
    const applyHolographicMaterial = (material: THREE.Material) => {
      const standard = material as THREE.MeshStandardMaterial & { userData: Record<string, unknown> };
      if (!standard.isMeshStandardMaterial || standard.userData.companionHolographic === true) return;
      standard.userData.companionHolographic = true;
      const uniforms: HolographicUniforms = { time: { value: 0 }, intensity: { value: .18 } };
      holographicUniforms.add(uniforms);
      holographicByMaterial.set(standard, uniforms);
      const previousCompile = standard.onBeforeCompile;
      standard.onBeforeCompile = (shader, activeRenderer) => {
        previousCompile.call(standard, shader, activeRenderer);
        shader.uniforms.uCompanionHoloTime = uniforms.time;
        shader.uniforms.uCompanionHoloIntensity = uniforms.intensity;
        shader.fragmentShader = shader.fragmentShader.replace("#include <common>", `#include <common>
uniform float uCompanionHoloTime;
uniform float uCompanionHoloIntensity;`);
        shader.fragmentShader = shader.fragmentShader.replace("#include <dithering_fragment>", `#include <dithering_fragment>
float companionScan = 0.5 + 0.5 * sin(gl_FragCoord.y * 0.22 + uCompanionHoloTime * 2.4);
float companionRim = pow(1.0 - max(dot(normalize(normal), normalize(vViewPosition)), 0.0), 2.0);
vec3 companionHoloColor = vec3(0.16, 0.82, 1.0);
float companionHoloMix = clamp(uCompanionHoloIntensity * (0.07 + companionScan * 0.09 + companionRim * 0.38), 0.0, 0.48);
gl_FragColor.rgb = mix(gl_FragColor.rgb, companionHoloColor, companionHoloMix);
gl_FragColor.rgb += companionHoloColor * uCompanionHoloIntensity * companionRim * 0.12;`);
      };
      const previousProgramKey = standard.customProgramCacheKey.bind(standard);
      standard.customProgramCacheKey = () => `${previousProgramKey()}|companion-holographic-v1`;
      standard.needsUpdate = true;
    };
    const setHolographicIntensity = (intensity: number) => {
      const bounded = THREE.MathUtils.clamp(intensity, 0, 1);
      holographicUniforms.forEach(uniform => { uniform.intensity.value = bounded; });
      element.dataset.holographicIntensity = bounded.toFixed(2);
    };
    element.dataset.holographic = String(Boolean(renderer));
    element.dataset.holographicMaterials = "0";
    setHolographicIntensity(.18);

    scene.add(new THREE.HemisphereLight(0xddeeff, 0x536070, 2.1));
    const key = new THREE.DirectionalLight(0xffffff, 2.4);
    key.position.set(3, 5, 4);
    scene.add(key);

    // Procedurally generated Luxo character, matched to the approved blue-violet
    // reference: friendly female-presenting guide, navy bob, tailored uniform,
    // expressive face and a raised welcoming hand. Geometry is native Three.js,
    // so the character is available immediately without a separately hosted GLB.
    const avatar = new THREE.Group();
    const skin = new THREE.MeshStandardMaterial({ color: 0x8bbce8, roughness: .48, metalness: .04 });
    const skinLight = new THREE.MeshStandardMaterial({ color: 0xa7d1f2, roughness: .42 });
    const hair = new THREE.MeshStandardMaterial({ color: 0x101d43, roughness: .34, metalness: .12 });
    const hairHighlight = new THREE.MeshStandardMaterial({ color: 0x20396b, roughness: .38, metalness: .08 });
    const cloth = new THREE.MeshStandardMaterial({ color: 0x14294f, roughness: .42, metalness: .18 });
    const clothLight = new THREE.MeshStandardMaterial({ color: 0x294b7d, roughness: .38, metalness: .2 });
    const trim = new THREE.MeshStandardMaterial({ color: 0x8fc9f3, roughness: .32, metalness: .32 });
    const eyeWhite = new THREE.MeshStandardMaterial({ color: 0xeaf5ff, roughness: .24 });
    const iris = new THREE.MeshStandardMaterial({ color: 0x253e69, roughness: .22, metalness: .08 });
    const pupil = new THREE.MeshStandardMaterial({ color: 0x07152d, roughness: .18 });
    const brow = new THREE.MeshStandardMaterial({ color: 0x1a2d50, roughness: .52 });
    const lip = new THREE.MeshStandardMaterial({ color: 0x31547d, roughness: .52 });
    const makeMesh = (geometry: THREE.BufferGeometry, material: THREE.Material, parent: THREE.Object3D, position: [number, number, number], scale?: [number, number, number]) => {
      const mesh = new THREE.Mesh(geometry, material);
      mesh.position.set(...position);
      if (scale) mesh.scale.set(...scale);
      parent.add(mesh);
      return mesh;
    };
    const limb = (parent: THREE.Object3D, from: THREE.Vector3, to: THREE.Vector3, radius: number, material: THREE.Material) => {
      const direction = new THREE.Vector3().subVectors(to, from);
      const mesh = new THREE.Mesh(new THREE.CapsuleGeometry(radius, Math.max(.02, direction.length() - radius * 2), 6, 12), material);
      mesh.position.copy(from).add(to).multiplyScalar(.5);
      mesh.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), direction.normalize());
      parent.add(mesh);
      return mesh;
    };

    // Tailored upper-body uniform and shoulders.
    makeMesh(new THREE.CapsuleGeometry(.47, .78, 8, 20), cloth, avatar, [0, -.52, 0], [1.28, 1, .76]);
    makeMesh(new THREE.CylinderGeometry(.15, .17, .28, 24), skin, avatar, [0, .13, 0]);
    makeMesh(new THREE.BoxGeometry(.42, .26, .12), clothLight, avatar, [0, -.02, .43], [.9, 1, 1]);
    makeMesh(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(-.21, -.05, .5), new THREE.Vector3(0, -.34, .53), new THREE.Vector3(.21, -.05, .5)]), trim, avatar, [0, 0, 0]);
    const torsoSeam = new THREE.Mesh(new THREE.BoxGeometry(.012, .92, .012), clothLight);
    torsoSeam.position.set(0, -.56, .355);
    avatar.add(torsoSeam);
    makeMesh(new THREE.SphereGeometry(.49, 24, 16), cloth, avatar, [-.42, -.08, 0], [1.08, .62, .82]);
    makeMesh(new THREE.SphereGeometry(.49, 24, 16), cloth, avatar, [.42, -.08, 0], [1.08, .62, .82]);

    // Head, ears, bob silhouette and swept fringe.
    const head = new THREE.Group();
    makeMesh(new THREE.SphereGeometry(.57, 40, 32), skin, head, [0, 0, 0], [.82, 1.02, .78]);
    makeMesh(new THREE.SphereGeometry(.16, 20, 16), skin, head, [-.46, -.02, .02], [.62, 1, .55]);
    makeMesh(new THREE.SphereGeometry(.16, 20, 16), skin, head, [.46, -.02, .02], [.62, 1, .55]);
    // Rounded bob rear mass and side locks.
    makeMesh(new THREE.SphereGeometry(.61, 32, 24), hair, head, [0, .12, -.16], [.98, 1.08, .84]);
    makeMesh(new THREE.CapsuleGeometry(.13, .62, 8, 14), hair, head, [-.48, -.28, -.01], [1, 1, 1]);
    makeMesh(new THREE.CapsuleGeometry(.13, .62, 8, 14), hair, head, [.48, -.28, -.01], [1, 1, 1]);
    const crown = makeMesh(new THREE.SphereGeometry(.6, 40, 24, 0, Math.PI * 2, 0, Math.PI * .58), hair, head, [0, .2, -.02], [.99, .98, .94]);
    crown.rotation.z = -.08;
    const fringe = makeMesh(new THREE.SphereGeometry(.49, 32, 20, 0, Math.PI * 1.12, 0, Math.PI * .55), hairHighlight, head, [-.12, .26, .31], [1.06, .42, .5]);
    fringe.rotation.z = -.26;
    makeMesh(new THREE.SphereGeometry(.27, 24, 16), hair, head, [.22, .39, .27], [1, .66, .55]);

    // Large expressive eyes with iris, catchlights and sculpted brows.
    const proceduralEyes: THREE.Mesh[] = [];
    [-1, 1].forEach(side => {
      const eyeGroup = new THREE.Group();
      eyeGroup.position.set(side * .215, -.035, .425);
      eyeGroup.rotation.z = side * -.06;
      const white = makeMesh(new THREE.SphereGeometry(.105, 24, 18), eyeWhite, eyeGroup, [0, 0, 0], [1.12, .72, .48]);
      makeMesh(new THREE.SphereGeometry(.067, 20, 16), iris, eyeGroup, [0, -.004, .041], [1, 1, .48]);
      makeMesh(new THREE.SphereGeometry(.039, 16, 12), pupil, eyeGroup, [0, -.003, .067], [1, 1, .42]);
      makeMesh(new THREE.SphereGeometry(.018, 12, 10), eyeWhite, eyeGroup, [-.022, .025, .084]);
      head.add(eyeGroup);
      proceduralEyes.push(white);
      const browMesh = makeMesh(new THREE.CapsuleGeometry(.025, .19, 4, 8), brow, head, [side * .215, .13, .405], [1, 1, .7]);
      browMesh.rotation.z = side * -.13;
      const lash = makeMesh(new THREE.CapsuleGeometry(.012, .14, 4, 8), hair, head, [side * .215, .045, .44], [1, 1, .45]);
      lash.rotation.z = side * .1;
    });
    // Subtle nose bridge and a shaped smile.
    makeMesh(new THREE.SphereGeometry(.055, 16, 12), skinLight, head, [0, -.13, .455], [.72, 1.35, .65]);
    const mouth = makeMesh(new THREE.SphereGeometry(.078, 24, 16), lip, head, [0, -.285, .43], [1.32, .2, .32]);
    makeMesh(new THREE.SphereGeometry(.034, 16, 10), skinLight, head, [0, -.255, .44], [.9, .22, .2]);
    head.position.y = .86;
    avatar.add(head);

    // Left arm rests naturally; right arm is lifted in the approved greeting pose.
    limb(avatar, new THREE.Vector3(-.48, -.22, 0), new THREE.Vector3(-.72, -.92, .18), .14, cloth);
    limb(avatar, new THREE.Vector3(-.72, -.92, .18), new THREE.Vector3(-.63, -1.12, .28), .105, skin);
    limb(avatar, new THREE.Vector3(.48, -.22, 0), new THREE.Vector3(.75, -.78, .12), .15, cloth);
    limb(avatar, new THREE.Vector3(.75, -.78, .12), new THREE.Vector3(1.02, -.35, .2), .105, skin);
    const palm = makeMesh(new THREE.SphereGeometry(.17, 24, 18), skinLight, avatar, [1.08, -.25, .2], [1.05, .78, .42]);
    palm.rotation.z = -.22;
    // Five separated tapered fingers make the raised open-palm gesture legible.
    const fingerStarts = [
      [1.0, -.2, .2], [1.08, -.13, .2], [1.17, -.12, .2], [1.25, -.17, .2], [1.3, -.25, .2]
    ];
    const fingerEnds = [
      [.91, .02, .2], [1.08, .17, .2], [1.22, .2, .2], [1.36, .12, .2], [1.43, -.04, .2]
    ];
    fingerStarts.forEach((point, index) => {
      const start = new THREE.Vector3(...point as [number, number, number]);
      const end = new THREE.Vector3(...fingerEnds[index] as [number, number, number]);
      limb(avatar, start, end, index === 0 ? .045 : .038, skinLight);
      makeMesh(new THREE.SphereGeometry(index === 0 ? .045 : .038, 12, 10), skinLight, avatar, [end.x, end.y, end.z]);
    });
    // A small luminous uniform insignia.
    makeMesh(new THREE.TorusGeometry(.075, .012, 8, 32), trim, avatar, [.22, -.48, .37]).rotation.x = 0;
    makeMesh(new THREE.SphereGeometry(.018, 12, 10), trim, avatar, [.22, -.48, .38]);
    scene.add(avatar);
    const floor = new THREE.Mesh(new THREE.CircleGeometry(1.65, 48), new THREE.MeshStandardMaterial({ color: 0x253744, roughness: .9 }));
    floor.rotation.x = -Math.PI / 2;
    floor.position.y = -1.12;
    scene.add(floor);
    avatar.traverse(object => {
      const mesh = object as THREE.Mesh;
      if (!mesh.isMesh) return;
      (Array.isArray(mesh.material) ? mesh.material : [mesh.material]).filter(Boolean).forEach(applyHolographicMaterial);
    });

    const resize = () => {
      if (!renderer) return;
      const width = element.clientWidth || 300;
      const height = element.clientHeight || 260;
      camera.aspect = width / height;
      camera.updateProjectionMatrix();
      renderer.setPixelRatio(cappedPixelRatio(window.devicePixelRatio));
      renderer.setSize(width, height);
    };
    resize();
    const observer = new ResizeObserver(resize);
    observer.observe(element);
    const motionPreference = window.matchMedia("(prefers-reduced-motion: reduce)");
    let reduceMotion = motionPreference.matches;
    element.dataset.reducedMotion = String(reduceMotion);
    let animationActions = new Map<string, THREE.AnimationAction>();
    let lastGestureAction: THREE.AnimationAction | null = null;
    const onMotionPreferenceChange = (event: MediaQueryListEvent) => {
      reduceMotion = event.matches;
      element.dataset.reducedMotion = String(reduceMotion);
      if (reduceMotion) {
        cancelCardPresentation();
        setHolographicIntensity(.18);
        applyExpression("neutral");
        animationActions.forEach(action => action.stop());
        lastGestureAction = animationActions.get("idle") ?? null;
        element.dataset.lastAnimation = "idle";
        element.dataset.activeAnimation = "idle";
      }
    };
    motionPreference.addEventListener("change", onMotionPreferenceChange);

    let frame = 0;
    let model: THREE.Object3D | null = null;
    let mixer: THREE.AnimationMixer | null = null;
    let raf = 0;
    let mouthTarget = 0;
    let speakingUntil = 0;
    let latestModelRequest = 0;
    let disposed = false;
    const pendingModelUrls = new Map<number, string>();
    const animationClock = new THREE.Clock();
    let activeAudio: HTMLAudioElement | null = null;
    let voiceActivityActive = false;
    let cardEventCounter = 0;
    let pointerCapabilityId: string | null = null;
    let focusedCapabilityId: string | null = null;
    let activeCardPresentation: { action: "hover" | "focus" | "select"; capabilityId: string } | null = null;
    let cardSelectionTimer: number | null = null;
    let activeAudioRequest = 0;
    let activeCues: VisemeCue[] = [];
    let activeSpeechSegmentStartMs = 0;
    let lastCueIndex = -2;
    const seenSpeechOutputEventIds = new Set<string>();
    const speechOutputSequences = new Map<string, number>();
    let activeSpeechCues: SpeechCue[] = [];
    let lastSpeechCueIndex = -1;
    let activeCueSource: CueSourceV1 | undefined;
    let activeSpeechCorrelationId: string | undefined;
    const holographicStateIntensity: Record<CompanionStateV1, number> = {
      idle: .18, listening: .52, planning: .68, working: .82,
      awaiting_approval: .42, speaking: .64, degraded: .16, error: .12
    };
    const stateProjector = createCompanionStateProjector();
    const seenOtherEventIds = new Set<string>();
    const dispatchSpeechCue = (cue: SpeechCue) => window.dispatchEvent(new CustomEvent("companion-speech-cue", {
      detail: { ...cue, cue_source: activeCueSource, correlation_id: activeSpeechCorrelationId }
    }));
    const morphMeshes: THREE.Mesh[] = [];
    let blinkUntil = 0;
    let nextBlinkAt = performance.now() + 1800;

    const setViseme = (viseme: string) => {
      const openness: Record<string, number> = { aa: .95, ee: .32, oh: .7, fv: .18, mbp: .04, rest: .08 };
      mouthTarget = openness[viseme] ?? .1;
      element.dataset.activeViseme = V1_VISEMES.has(viseme as VisemeName) ? viseme : "rest";
      morphMeshes.forEach(mesh => {
        const dictionary = mesh.morphTargetDictionary;
        const influences = mesh.morphTargetInfluences;
        if (!dictionary || !influences) return;
        Object.entries(dictionary).forEach(([name, index]) => {
          const key = name.toLowerCase();
          if (!/viseme|mouth|jaw/.test(key)) return;
          const amount = /aa|open|jawopen/.test(key) ? mouthTarget
            : /oh|round/.test(key) ? (viseme === "oh" ? .85 : .05)
            : /ee|wide/.test(key) ? (viseme === "ee" ? .75 : .05)
            : mouthTarget * .45;
          influences[index] = amount;
        });
      });
    };

    setViseme("rest");
    element.dataset.visemeCueCount = "0";

    const applyExpression = (emotion: string) => {
      element.dataset.activeExpression = emotion;
      const names: Record<string, string[]> = {
        neutral: [], happy: ["smile", "happy"], excited: ["smile", "excited"], confident: ["smile", "happy"],
        sad: ["sad"], concerned: ["sad"], angry: ["angry"], surprised: ["surprised"], curious: ["surprised"],
        thinking: ["thinking"], friendly: ["smile"]
      };
      morphMeshes.forEach(mesh => {
        const dictionary = mesh.morphTargetDictionary;
        const influences = mesh.morphTargetInfluences;
        if (!dictionary || !influences) return;
        Object.entries(dictionary).forEach(([name, index]) => {
          const key = name.toLowerCase();
          if (/smile|happy|sad|angry|surprised|thinking/.test(key)) {
            influences[index] = (names[emotion] || []).some(token => key.includes(token)) ? .75 : 0;
          }
        });
      });
    };

    const applyGesture = (gesture: string) => {
      const aliases: Record<string, string> = { listen: "idle", explain: "talk", present: "presenting", acknowledge: "wave", success: "wave" };
      const requested = gesture.toLowerCase();
      const normalized = aliases[requested] || requested;
      const action = animationActions.get(normalized);
      if (!action) {
        element.dataset.animationFallback = requested;
        const idle = animationActions.get("idle");
        if (idle) {
          lastGestureAction = idle;
          element.dataset.activeAnimation = "idle";
          idle.reset().fadeIn(.12).play();
        }
        return;
      }
      delete element.dataset.animationFallback;
      if (reduceMotion && normalized !== "idle") {
        animationActions.forEach(item => item.stop());
        lastGestureAction = animationActions.get("idle") ?? null;
        element.dataset.lastAnimation = "idle";
        element.dataset.activeAnimation = "idle";
        return;
      }
      lastGestureAction = action;
      if (normalized !== "idle" || !element.dataset.lastAnimation) element.dataset.lastAnimation = normalized;
      element.dataset.lastAnimationTime = String(action.time);
      element.dataset.activeAnimation = normalized;
      animationActions.forEach(item => item.fadeOut(.12));
      if (normalized === "idle") {
        action.reset().fadeIn(.12).play();
        return;
      }
      action.setLoop(THREE.LoopOnce, 1);
      action.clampWhenFinished = true;
      action.reset().fadeIn(.12).play();
      const onFinished = (event: any) => {
        if (event.action !== action || lastGestureAction !== action) return;
        mixer?.removeEventListener("finished", onFinished);
        const idle = animationActions.get("idle");
        if (idle) {
          element.dataset.activeAnimation = "idle";
          idle.reset().fadeIn(.18).play();
        }
      };
      mixer?.addEventListener("finished", onFinished);
    };

    const canApplyCardInteraction = () => {
      const state = element.dataset.companionState as CompanionStateV1 | undefined;
      return !reduceMotion && (!state || state === "idle") && !voiceActivityActive &&
        !activeAudio && !window.speechSynthesis?.speaking && performance.now() >= speakingUntil;
    };

    const cancelCardPresentation = () => {
      if (cardSelectionTimer !== null) window.clearTimeout(cardSelectionTimer);
      cardSelectionTimer = null;
      activeCardPresentation = null;
      delete element.dataset.cardInteraction;
      delete element.dataset.cardCapabilityId;
    };

    const showCardPresentation = (action: "hover" | "focus" | "select", capabilityId: string, force = false) => {
      const detail = normalizeCapabilityCardInteraction({
        version: 1,
        event_id: `companion-card-${++cardEventCounter}`,
        occurred_at: new Date().toISOString(),
        action,
        capability_id: capabilityId
      });
      if (!detail || !canApplyCardInteraction()) return;
      if (!force && activeCardPresentation?.action === action && activeCardPresentation.capabilityId === capabilityId) return;
      activeCardPresentation = { action, capabilityId };
      const reaction = capabilityCardReaction(detail.action);
      element.dataset.cardInteraction = reaction.interaction;
      element.dataset.cardCapabilityId = detail.capability_id;
      setHolographicIntensity(reaction.holographicIntensity);
      applyExpression(reaction.emotion);
      applyGesture(reaction.gesture);
    };

    const restoreCardPresentation = () => {
      if (!canApplyCardInteraction()) {
        cancelCardPresentation();
        return;
      }
      if (focusedCapabilityId) {
        showCardPresentation("focus", focusedCapabilityId);
      } else if (pointerCapabilityId) {
        showCardPresentation("hover", pointerCapabilityId);
      } else {
        cancelCardPresentation();
        setHolographicIntensity(.18);
        applyExpression("neutral");
        applyGesture("idle");
      }
    };

    const cardForTarget = (target: EventTarget | null) => {
      const targetElement = target instanceof Element ? target : target instanceof Node ? target.parentElement : null;
      const card = targetElement?.closest<HTMLElement>(".cos-capability-explorer .cos-capability-card[data-capability-id]");
      if (!card || card.dataset.availability === "unavailable" ||
        !card.querySelector("button.cos-capability-card__action")) return null;
      const capabilityId = card.dataset.capabilityId || "";
      const validated = normalizeCapabilityCardInteraction({
        version: 1, event_id: "card-dom-validation", occurred_at: new Date().toISOString(),
        action: "hover", capability_id: capabilityId
      });
      return validated ? { card, capabilityId: validated.capability_id } : null;
    };

    const onCardPointerOver = (event: PointerEvent) => {
      const match = cardForTarget(event.target);
      if (!match || (event.relatedTarget instanceof Node && match.card.contains(event.relatedTarget))) return;
      pointerCapabilityId = match.capabilityId;
      restoreCardPresentation();
    };
    const onCardPointerOut = (event: PointerEvent) => {
      const match = cardForTarget(event.target);
      if (!match || (event.relatedTarget instanceof Node && match.card.contains(event.relatedTarget))) return;
      if (pointerCapabilityId === match.capabilityId) pointerCapabilityId = null;
      restoreCardPresentation();
    };
    const onCardFocusIn = (event: FocusEvent) => {
      const target = event.target instanceof Element ? event.target : null;
      if (!target?.closest("button.cos-capability-card__action")) return;
      const match = cardForTarget(target);
      if (!match) return;
      focusedCapabilityId = match.capabilityId;
      restoreCardPresentation();
    };
    const onCardFocusOut = (event: FocusEvent) => {
      const match = cardForTarget(event.target);
      if (!match || (event.relatedTarget instanceof Node && match.card.contains(event.relatedTarget))) return;
      if (focusedCapabilityId === match.capabilityId) focusedCapabilityId = null;
      restoreCardPresentation();
    };
    const onCardSelect = (event: MouseEvent) => {
      const target = event.target instanceof Element ? event.target : null;
      if (!target?.closest("button.cos-capability-card__action")) return;
      const match = cardForTarget(target);
      if (!match || !canApplyCardInteraction()) return;
      showCardPresentation("select", match.capabilityId, true);
      if (cardSelectionTimer !== null) window.clearTimeout(cardSelectionTimer);
      cardSelectionTimer = window.setTimeout(() => {
        cardSelectionTimer = null;
        restoreCardPresentation();
      }, 1400);
    };

    const voiceActivity = (event: Event) => {
      const active = Boolean((event as CustomEvent<{ active?: boolean }>).detail?.active);
      voiceActivityActive = active;
      if (active) {
        cancelCardPresentation();
        window.speechSynthesis?.cancel();
        activeAudioRequest += 1;
        activeAudio?.pause();
        activeAudio = null;
        activeCues = [];
        activeSpeechSegmentStartMs = 0;
        setViseme("rest");
        applyExpression("listening");
      } else if (performance.now() > speakingUntil) {
        applyExpression("neutral");
        restoreCardPresentation();
      }
    };

    const interruptSpeech = () => {
      cancelCardPresentation();
      window.speechSynthesis?.cancel();
      activeAudioRequest += 1;
      activeAudio?.pause();
      activeAudio = null;
      activeCues = [];
      activeSpeechSegmentStartMs = 0;
      lastCueIndex = -2;
      activeSpeechCues = [];
      lastSpeechCueIndex = -1;
      speakingUntil = 0;
      activeCueSource = undefined;
      activeSpeechCorrelationId = undefined;
      setViseme("rest");
      applyExpression("listening");
      applyGesture("idle");
    };

    let speechFallbackCount = 0;
    const startBrowserSpeech = (detail: SpeakDetail) => {
      if (!detail.text || !("speechSynthesis" in window)) return;
      speechFallbackCount += 1;
      element.dataset.ttsFallbackCount = String(speechFallbackCount);
      const utterance = new SpeechSynthesisUtterance(detail.text);
      utterance.lang = detail.lang || "en-IN";
      utterance.onboundary = e => {
        const spoken = detail.text.slice(e.charIndex, e.charIndex + Math.max(1, e.charLength || 1));
        setViseme(visemeFor(spoken));
        speakingUntil = performance.now() + 180;
        while (lastSpeechCueIndex + 1 < activeSpeechCues.length &&
          (activeSpeechCues[lastSpeechCueIndex + 1].char_index ?? Number.MAX_SAFE_INTEGER) <= e.charIndex) {
          lastSpeechCueIndex++;
          dispatchSpeechCue(activeSpeechCues[lastSpeechCueIndex]);
        }
      };
      utterance.onend = () => {
        activeSpeechCues = []; lastSpeechCueIndex = -1; activeCueSource = undefined; activeSpeechCorrelationId = undefined;
        setViseme("rest"); speakingUntil = 0; applyExpression("neutral"); applyGesture("idle"); restoreCardPresentation();
      };
      utterance.onerror = () => {
        activeSpeechCues = []; lastSpeechCueIndex = -1; activeCueSource = undefined; activeSpeechCorrelationId = undefined;
        setViseme("rest"); speakingUntil = 0; applyExpression("neutral"); restoreCardPresentation();
      };
      window.speechSynthesis.speak(utterance);
    };

    const speech = (event: Event) => {
      cancelCardPresentation();
      const detail = (event as CustomEvent<SpeakDetail>).detail;
      if (!detail?.text && !detail?.audioUrl) return;
      activeSpeechSegmentStartMs = 0;
      activeCueSource = V1_CUE_SOURCES.has(detail.cueSource as CueSourceV1)
        ? detail.cueSource as CueSourceV1 : legacyCueSource(detail.cueSource);
      activeSpeechCorrelationId = detail.correlationId;
      if (activeCueSource) element.dataset.lastSpeechCueSource = activeCueSource;
      else if (detail.cueSource) element.dataset.lastSpeechCueSource = "unknown";
      if (activeSpeechCorrelationId) element.dataset.companionCorrelationId = activeSpeechCorrelationId;
      if (detail.emotion) applyExpression(detail.emotion);
      if (detail.gesture) applyGesture(detail.gesture);
      window.speechSynthesis?.cancel();
      activeAudioRequest += 1;
      activeAudio?.pause();
      activeAudio = null;
      activeCues = [];
      lastCueIndex = -2;
      activeSpeechCues = (detail.speechCues || [])
        .filter(cue => Number.isFinite(cue.at_ms) || Number.isFinite(cue.char_index))
        .sort((a, b) => (a.at_ms ?? a.char_index ?? 0) - (b.at_ms ?? b.char_index ?? 0)).slice(0, 30);
      lastSpeechCueIndex = -1;
      const cues = normalizeVisemeCues(detail.visemes || []);
      element.dataset.visemeCueCount = String(cues.length);

      if (detail.audioUrl) {
        try {
          const url = new URL(detail.audioUrl, window.location.href);
          const sameOriginBlob = url.protocol === "blob:" && url.origin === window.location.origin;
          if (!sameOriginBlob && (url.origin !== window.location.origin || !["http:", "https:"].includes(url.protocol))) {
            throw new Error("Audio URL must be same-origin or an application-created same-origin Blob URL");
          }
          if (url.username || url.password) throw new Error("Audio URL credentials are not permitted");
          const requestId = activeAudioRequest;
          const audio = new Audio(url.toString());
          activeAudio = audio;
          activeCues = cues;
          audio.onended = () => {
            if (activeAudio !== audio) return;
            activeAudio = null; activeCues = []; lastCueIndex = -2; activeSpeechCues = []; lastSpeechCueIndex = -1;
            activeCueSource = undefined; activeSpeechCorrelationId = undefined; setViseme("rest"); applyExpression("neutral"); applyGesture("idle"); restoreCardPresentation();
          };
          audio.onerror = () => {
            if (activeAudio !== audio) return;
            activeAudio = null; activeCues = []; activeSpeechCues = []; lastSpeechCueIndex = -1; setViseme("rest");
            element.dataset.audioPlayback = "degraded";
            if (requestId === activeAudioRequest) startBrowserSpeech(detail);
          };
          audio.play().then(() => {
            if (requestId !== activeAudioRequest) { audio.pause(); return; }
            element.dataset.audioPlayback = "playing";
          }).catch(() => {
            if (requestId !== activeAudioRequest || activeAudio !== audio) return;
            activeAudio = null; activeCues = []; activeSpeechCues = []; lastSpeechCueIndex = -1; setViseme("rest");
            element.dataset.audioPlayback = "degraded";
            startBrowserSpeech(detail);
          });
          return;
        } catch {
          element.dataset.audioPlayback = "degraded";
        }
      }
      startBrowserSpeech(detail);
    };

    const acceptNonStateEvent = (detail: unknown): detail is V1Envelope => {
      if (!isV1Envelope(detail) || seenOtherEventIds.has(detail.event_id)) return false;
      seenOtherEventIds.add(detail.event_id);
      if (seenOtherEventIds.size > 512) seenOtherEventIds.delete(seenOtherEventIds.values().next().value as string);
      element.dataset.lastV1EventId = detail.event_id;
      if (detail.correlation_id) element.dataset.companionCorrelationId = detail.correlation_id;
      return true;
    };

    const applyStateProjection = (detail: CompanionStateEventV1, projection: "authoritative" | "reconciled" | "stale-gap") => {
      cancelCardPresentation();
      element.dataset.lastV1EventId = detail.event_id;
      element.dataset.stateProjection = projection;
      element.dataset.companionStateSource = detail.source;
      if (detail.correlation_id) element.dataset.companionCorrelationId = detail.correlation_id;
      if (detail.task_id) {
        element.dataset.companionTaskId = detail.task_id;
        element.dataset.companionTaskSequence = String(detail.sequence);
        element.dataset.companionTaskStatusVersion = String(detail.status_version);
      } else {
        delete element.dataset.companionTaskId;
        delete element.dataset.companionTaskSequence;
        delete element.dataset.companionTaskStatusVersion;
      }
      element.dataset.companionState = detail.state;
      setHolographicIntensity(holographicStateIntensity[detail.state]);
      applyExpression(detail.emotion || (detail.state === "error" || detail.state === "degraded" ? "concerned" : "neutral"));
      const gestures: Record<CompanionStateV1, string> = {
        idle: "idle", listening: "listen", planning: "think", working: "think",
        awaiting_approval: "idle", speaking: "talk", degraded: "idle", error: "idle"
      };
      applyGesture(detail.gesture || gestures[detail.state]);
      if (detail.state === "idle") restoreCardPresentation();
    };

    const onStateV1 = (event: Event) => {
      const detail = (event as CustomEvent<CompanionStateEventV1>).detail;
      const result = stateProjector.acceptDelta(detail);
      if (result.status === "gap") {
        element.dataset.stateProjection = "stale-gap";
        window.dispatchEvent(new CustomEvent("companion:state.reconcile.v1", {
          detail: {
            version: 1,
            request_id: result.requestId,
            task_id: result.taskId,
            after_sequence: result.afterSequence,
            requested_sequence: result.requestedSequence,
            occurred_at: new Date().toISOString()
          }
        }));
        return;
      }
      if (result.status !== "accepted") return;
      applyStateProjection(detail, result.reconciling ? "stale-gap" : "authoritative");
    };

    const onStateSnapshotV1 = (event: Event) => {
      const detail = (event as CustomEvent<CompanionStateSnapshotV1>).detail;
      const result = stateProjector.acceptSnapshot(detail);
      if (result.status !== "accepted") return;
      applyStateProjection(detail, "reconciled");
    };

    const onSpeechV1 = (event: Event) => {
      const detail = (event as CustomEvent<CompanionSpeechEventV1>).detail;
      if (!isV1Envelope(detail) || !V1_CUE_SOURCES.has(detail.cue_source) || !Array.isArray(detail.visemes) ||
        detail.visemes.length > 4000 || normalizeVisemeCues(detail.visemes.map(cue => ({
          atMs: cue?.at_ms, durationMs: cue?.duration_ms, viseme: cue?.viseme
        }))).length !== detail.visemes.length ||
        (detail.text !== undefined && typeof detail.text !== "string") ||
        (detail.language !== undefined && typeof detail.language !== "string") ||
        (detail.audio_url !== undefined && typeof detail.audio_url !== "string") || !acceptNonStateEvent(detail)) return;
      element.dataset.lastSpeechCueSource = detail.cue_source;
      speech(new CustomEvent<SpeakDetail>("companion-speak", {
        detail: {
          text: detail.text || "", lang: detail.language, audioUrl: detail.audio_url,
          visemes: detail.visemes.map(cue => ({ atMs: cue.at_ms, durationMs: cue.duration_ms, viseme: cue.viseme })),
          cueSource: detail.cue_source, correlationId: detail.correlation_id
        }
      }) as Event);
    };

    const onInterruptV1 = (event: Event) => {
      const detail = (event as CustomEvent<CompanionInterruptEventV1>).detail;
      if (!isV1Envelope(detail) || (detail.reason !== undefined && typeof detail.reason !== "string") || !acceptNonStateEvent(detail)) return;
      element.dataset.lastInterruptEventId = detail.event_id;
      interruptSpeech();
    };

    /** Observe Chat 04 output; never construct, play, pause or replace its audio element. */
    const onSpeechOutputV1 = (event: Event) => {
      const detail = (event as CustomEvent<CompanionSpeechOutputEventV1>).detail;
      if (!isCompanionSpeechEventV1(detail) || !speechEventTarget ||
          (characterId !== undefined && detail.character_id !== characterId) ||
          seenSpeechOutputEventIds.has(detail.event_id)) return;
      const previousSequence = speechOutputSequences.get(detail.correlation_id) ?? -1;
      if (detail.sequence <= previousSequence) return;
      seenSpeechOutputEventIds.add(detail.event_id);
      if (seenSpeechOutputEventIds.size > 512) seenSpeechOutputEventIds.delete(seenSpeechOutputEventIds.values().next().value as string);
      speechOutputSequences.set(detail.correlation_id, detail.sequence);
      if (speechOutputSequences.size > 64) speechOutputSequences.delete(speechOutputSequences.keys().next().value as string);
      element.dataset.lastSpeechOutputEventId = detail.event_id;
      element.dataset.speechCorrelationId = detail.correlation_id;
      element.dataset.speechPlaybackOwner = "chat04-output";
      if (detail.kind === "segment") {
        cancelCardPresentation();
        window.speechSynthesis?.cancel();
        activeAudioRequest += 1;
        activeAudio = detail.audio_element;
        activeCues = normalizeVisemeCues(detail.visemes.map(cue => ({
          atMs: cue.at_ms, durationMs: cue.duration_ms, viseme: cue.viseme
        })));
        activeSpeechSegmentStartMs = detail.segment_start_ms;
        activeSpeechCues = [];
        lastSpeechCueIndex = -1;
        lastCueIndex = -2;
        activeCueSource = detail.cue_source;
        element.dataset.lastSpeechCueSource = detail.cue_source;
        element.dataset.speechSegmentIndex = String(detail.segment_index);
        element.dataset.speechSegmentStartMs = String(detail.segment_start_ms);
        element.dataset.visemeCueCount = String(activeCues.length);
        return;
      }
      if (detail.kind === "browser_boundary") {
        const spoken = detail.text.slice(detail.char_index, detail.char_index + Math.max(1, detail.char_length));
        setViseme(visemeFor(spoken));
        speakingUntil = performance.now() + 180;
        element.dataset.speechState = "speaking";
        return;
      }
      element.dataset.speechState = detail.state;
      if (detail.state === "started") return;
      if (detail.state === "fallback" || detail.state === "ended" || detail.state === "interrupted" || detail.state === "error") {
        activeAudio = null;
        activeCues = [];
        activeSpeechSegmentStartMs = 0;
        activeSpeechCues = [];
        lastSpeechCueIndex = -1;
        lastCueIndex = -2;
        speakingUntil = 0;
        setViseme("rest");
        if (detail.state === "interrupted") applyExpression("listening");
        else applyExpression("neutral");
        applyGesture("idle");
        if (detail.state === "error") element.dataset.speechError = detail.reason || "speech_output_failed";
      }
    };

    const onModel = (event: Event) => {
      const file = (event as CustomEvent<File>).detail;
      if (!file) return;
      const requestId = ++latestModelRequest;
      const url = URL.createObjectURL(file);
      pendingModelUrls.set(requestId, url);
      element.dataset.pendingModelCount = String(pendingModelUrls.size);
      element.dataset.modelRequestId = String(requestId);
      element.dataset.modelLoaded = "false";
      element.dataset.modelAnimations = "";
      new GLTFLoader().load(url, gltf => {
        URL.revokeObjectURL(url);
        pendingModelUrls.delete(requestId);
        element.dataset.pendingModelCount = String(pendingModelUrls.size);
        const loadedModel = gltf.scene as THREE.Object3D;
        if (disposed || requestId !== latestModelRequest) { disposeObjectResources(loadedModel); return; }
        // Validate and frame the incoming asset before replacing the current
        // model. A malformed upload must never blank a working companion preview.
        // Frame arbitrary GLB exports consistently instead of assuming every
        // authored model uses the same units, origin, or axis-aligned dimensions.
        loadedModel.updateMatrixWorld(true);
        const modelBounds = new THREE.Box3().setFromObject(loadedModel);
        const modelSize = modelBounds.getSize(new THREE.Vector3());
        const modelCenter = modelBounds.getCenter(new THREE.Vector3());
        const dimensionsAreValid = [modelSize.x, modelSize.y, modelSize.z, modelCenter.x, modelCenter.y, modelCenter.z]
          .every(Number.isFinite) && modelSize.y > 0.001 && modelSize.x > 0.001;
        if (!dimensionsAreValid) {
          disposeObjectResources(loadedModel);
          element.dataset.modelLoaded = model ? "true" : "false";
          if (!model) avatar.visible = true;
          element.dataset.modelError = "The selected GLB/glTF has no renderable model bounds.";
          return;
        }
        const fitScale = Math.min(
          2.2 / modelSize.y,
          1.85 / modelSize.x,
          modelSize.z > 0.001 ? 1.35 / modelSize.z : Number.POSITIVE_INFINITY
        );
        loadedModel.scale.multiplyScalar(fitScale);
        loadedModel.position.x -= modelCenter.x * fitScale;
        loadedModel.position.y += -1.08 - modelBounds.min.y * fitScale;
        loadedModel.position.z -= modelCenter.z * fitScale;
        loadedModel.updateMatrixWorld(true);
        if (model) {
          scene.remove(model);
          releaseHolographicMaterials(model);
          mixer?.stopAllAction();
          mixer?.uncacheRoot(model);
          mixer = null;
          disposeObjectResources(model);
        }

        model = loadedModel;
        element.dataset.modelInstalledRequestId = String(requestId);
        element.dataset.modelFitScale = fitScale.toFixed(4);
        element.dataset.modelBounds = [modelSize.x, modelSize.y, modelSize.z].map(value => value.toFixed(3)).join(",");
        scene.add(loadedModel);
        avatar.visible = false;
        element.dataset.modelLoaded = "true";
        delete element.dataset.modelError;
        element.dataset.modelAnimations = gltf.animations.map(clip => clip.name).join(",");
        morphMeshes.length = 0;
        const exportedMorphTargets = new Set<string>();
        let skinnedMeshCount = 0;
        loadedModel.traverse(object => {
          const mesh = object as THREE.Mesh;
          if (mesh.isMesh) {
            (Array.isArray(mesh.material) ? mesh.material : [mesh.material]).filter(Boolean).forEach(applyHolographicMaterial);
          }
          if (object.type === "SkinnedMesh" || (mesh as THREE.Mesh & { isSkinnedMesh?: boolean }).isSkinnedMesh === true) skinnedMeshCount += 1;
          if (mesh.isMesh && mesh.morphTargetDictionary) {
            morphMeshes.push(mesh);
            Object.keys(mesh.morphTargetDictionary).forEach(name => exportedMorphTargets.add(name));
          }
        });
        element.dataset.holographicMaterials = String(holographicUniforms.size);
        element.dataset.modelMorphTargets = [...exportedMorphTargets].sort().join(",");
        element.dataset.modelSkinnedMeshes = String(skinnedMeshCount);
        const gltfNodes = (gltf as any).parser?.json?.nodes || [];
        element.dataset.modelSkinNodes = String(gltfNodes.filter((node: { skin?: number }) => Number.isInteger(node.skin)).length);
        const objectTypes = new Set<string>();
        loadedModel.traverse(object => objectTypes.add(object.type));
        element.dataset.modelObjectTypes = [...objectTypes].sort().join(",");
        mixer = new THREE.AnimationMixer(loadedModel);
        animationClock.start();
        animationActions = new Map<string, THREE.AnimationAction>();
        gltf.animations.forEach(clip => {
          const action = mixer!.clipAction(clip);
          const name = clip.name.toLowerCase();
          if (/idle/.test(name)) animationActions.set("idle", action);
          if (/wave/.test(name)) animationActions.set("wave", action);
          if (/present/.test(name)) animationActions.set("presenting", action);
          if (/point/.test(name)) animationActions.set("point", action);
          if (/think/.test(name)) { animationActions.set("think", action); animationActions.set("thinking", action); }
          if (/talk/.test(name)) animationActions.set("talk", action);
        });
        const idleClip = gltf.animations.find(clip => /idle/i.test(clip.name)) || gltf.animations[0];
        if (idleClip) mixer.clipAction(idleClip).reset().play();
        if (activeCardPresentation && canApplyCardInteraction()) {
          showCardPresentation(activeCardPresentation.action, activeCardPresentation.capabilityId, true);
        }
      }, undefined, error => {
        URL.revokeObjectURL(url);
        pendingModelUrls.delete(requestId);
        element.dataset.pendingModelCount = String(pendingModelUrls.size);
        if (requestId === latestModelRequest) {
          element.dataset.modelLoaded = "false";
          element.dataset.modelError = error instanceof Error ? error.message : String(error);
        }
      });
    };

    const animate = () => {
      frame += .012;
      const now = performance.now();
      const delta = animationClock.getDelta();
      if (!reduceMotion) holographicUniforms.forEach(uniform => { uniform.time.value = now * .001; });
      if (!reduceMotion) mixer?.update(delta);
      const activeAction = element.dataset.activeAnimation ? animationActions.get(element.dataset.activeAnimation) : undefined;
      element.dataset.animationTime = String(activeAction?.time ?? 0);
      element.dataset.lastAnimationTime = String(lastGestureAction?.time ?? 0);
      if (!reduceMotion && now >= nextBlinkAt) {
        blinkUntil = now + 120;
        nextBlinkAt = now + 2200 + Math.random() * 2600;
      }
      const blinkAmount = !reduceMotion && now < blinkUntil ? 1 : 0;
      if (!reduceMotion) proceduralEyes.forEach(eye => { eye.scale.y = THREE.MathUtils.damp(eye.scale.y, blinkAmount ? .12 : 1, 35, 1 / 60); });
      morphMeshes.forEach(mesh => {
        const dictionary = mesh.morphTargetDictionary;
        const influences = mesh.morphTargetInfluences;
        if (!dictionary || !influences) return;
        Object.entries(dictionary).forEach(([name, index]) => { if (name.toLowerCase().includes("blink")) influences[index] = blinkAmount; });
      });
      if (!reduceMotion) {
        avatar.position.y = Math.sin(frame) * .035;
        avatar.rotation.y = Math.sin(frame * .45) * .12;
        head.rotation.y = Math.sin(frame * .65) * .035;
      }
      if (activeAudio && activeCues.length) {
        const timeMs = activeSpeechSegmentStartMs + activeAudio.currentTime * 1000;
        const cue = visemeAtTime(activeCues, timeMs);
        const nextViseme = cue?.viseme ?? "rest";
        if (nextViseme !== element.dataset.activeViseme) setViseme(nextViseme);
        lastCueIndex = cue ? activeCues.indexOf(cue) : -1;
        while (lastSpeechCueIndex + 1 < activeSpeechCues.length &&
          (activeSpeechCues[lastSpeechCueIndex + 1].at_ms ?? Number.MAX_SAFE_INTEGER) <= timeMs) {
          lastSpeechCueIndex++;
          dispatchSpeechCue(activeSpeechCues[lastSpeechCueIndex]);
        }
      } else if (now > speakingUntil && mouthTarget !== .08) setViseme("rest");
      mouth.scale.y = THREE.MathUtils.damp(mouth.scale.y, .18 + mouthTarget * .85, 15, 1 / 60);
      if (renderer) {
        renderer.render(scene, camera);
        element.dataset.rendererGeometries = String(renderer.info.memory.geometries);
        element.dataset.rendererTextures = String(renderer.info.memory.textures);
      }
      if (renderActive) raf = requestAnimationFrame(animate);
    };
    let renderActive = shouldRenderFrame({ documentVisible: !document.hidden, inViewport: true });
    let inViewport = true;
    const syncRenderActivity = () => {
      const shouldRender = shouldRenderFrame({ documentVisible: !document.hidden, inViewport });
      if (shouldRender === renderActive) return;
      renderActive = shouldRender;
      if (renderActive) {
        animationClock.start();
        raf = requestAnimationFrame(animate);
      } else {
        cancelAnimationFrame(raf);
      }
    };
    const onVisibilityChange = () => syncRenderActivity();
    document.addEventListener("visibilitychange", onVisibilityChange);
    const visibilityObserver = typeof IntersectionObserver !== "undefined"
      ? new IntersectionObserver(entries => {
          inViewport = entries.some(entry => entry.isIntersecting && entry.intersectionRatio > 0);
          syncRenderActivity();
        }, { threshold: 0.01 })
      : null;
    visibilityObserver?.observe(element);
    if (renderActive) animate();

    document.addEventListener("pointerover", onCardPointerOver);
    document.addEventListener("pointerout", onCardPointerOut);
    document.addEventListener("focusin", onCardFocusIn);
    document.addEventListener("focusout", onCardFocusOut);
    document.addEventListener("click", onCardSelect);
    window.addEventListener("companion-load-model", onModel);
    window.addEventListener("companion-speak", speech);
    window.addEventListener("companion-interrupt", interruptSpeech);
    window.addEventListener("companion-voice-activity", voiceActivity);
    window.addEventListener("companion:state.v1", onStateV1);
    window.addEventListener("companion:state.snapshot.v1", onStateSnapshotV1);
    window.addEventListener("companion:speech.v1", onSpeechV1);
    window.addEventListener("companion:interrupt.v1", onInterruptV1);
    speechEventTarget?.addEventListener(COMPANION_SPEECH_EVENT_V1, onSpeechOutputV1);

    return () => {
      disposed = true;
      cancelCardPresentation();
      pointerCapabilityId = null;
      focusedCapabilityId = null;
      latestModelRequest += 1;
      activeAudioRequest += 1;
      pendingModelUrls.forEach(url => URL.revokeObjectURL(url));
      pendingModelUrls.clear();
      cancelAnimationFrame(raf);
      window.speechSynthesis?.cancel();
      activeAudio?.pause();
      activeAudio = null;
      document.removeEventListener("visibilitychange", onVisibilityChange);
      visibilityObserver?.disconnect();
      if (model) {
        releaseHolographicMaterials(model);
        mixer?.stopAllAction();
        mixer?.uncacheRoot(model);
        scene.remove(model);
        disposeObjectResources(model);
        model = null;
      }
      mixer = null;
      observer.disconnect();
      document.removeEventListener("pointerover", onCardPointerOver);
      document.removeEventListener("pointerout", onCardPointerOut);
      document.removeEventListener("focusin", onCardFocusIn);
      document.removeEventListener("focusout", onCardFocusOut);
      document.removeEventListener("click", onCardSelect);
      window.removeEventListener("companion-load-model", onModel);
      window.removeEventListener("companion-speak", speech);
      window.removeEventListener("companion-interrupt", interruptSpeech);
      window.removeEventListener("companion-voice-activity", voiceActivity);
      window.removeEventListener("companion:state.v1", onStateV1);
      window.removeEventListener("companion:state.snapshot.v1", onStateSnapshotV1);
      window.removeEventListener("companion:speech.v1", onSpeechV1);
      window.removeEventListener("companion:interrupt.v1", onInterruptV1);
      speechEventTarget?.removeEventListener(COMPANION_SPEECH_EVENT_V1, onSpeechOutputV1);
      motionPreference.removeEventListener("change", onMotionPreferenceChange);
      releaseHolographicMaterials(scene);
      renderer?.dispose();
      renderer?.domElement.remove();
      disposeObjectResources(scene);
    };
  }, [characterId, speechEventTarget]);
  return <div className="avatar-stage" ref={host} aria-label="3D companion with speech-driven mouth animation" />;
}
