import { useEffect, useRef } from "react";
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";

type VisemeName = "aa" | "ee" | "oh" | "fv" | "mbp" | "rest";
type VisemeCue = { atMs: number; durationMs?: number; viseme: VisemeName };
type SpeechCue = { at_ms?: number; char_index?: number; line_numbers?: number[]; step_index?: number | null; cue_source?: CueSourceV1; correlation_id?: string };
type SpeakDetail = { text: string; lang?: string; audioUrl?: string; visemes?: VisemeCue[]; speechCues?: SpeechCue[]; emotion?: string; gesture?: string; cueSource?: string; correlationId?: string };
type CompanionStateV1 = "idle" | "listening" | "planning" | "working" | "awaiting_approval" | "speaking" | "degraded" | "error";
type CompanionGestureV1 = "idle" | "wave" | "listen" | "think" | "explain" | "present" | "point" | "acknowledge" | "success";
type CueSourceV1 = "forced_alignment" | "estimated_phoneme" | "estimated_grapheme" | "browser_boundary";
type V1Envelope = { version: 1; event_id: string; occurred_at: string; correlation_id?: string };
type CompanionStateEventV1 = V1Envelope & { source: "intelligence" | "voice" | "ui" | "system"; state: CompanionStateV1; emotion?: string; gesture?: CompanionGestureV1 };
type CompanionSpeechEventV1 = V1Envelope & { text?: string; language?: string; audio_url?: string; cue_source: CueSourceV1; visemes: Array<{ at_ms: number; duration_ms: number; viseme: VisemeName }> };
type CompanionInterruptEventV1 = V1Envelope & { reason?: string };
const V1_STATES = new Set<CompanionStateV1>(["idle", "listening", "planning", "working", "awaiting_approval", "speaking", "degraded", "error"]);
const V1_SOURCES = new Set(["intelligence", "voice", "ui", "system"]);
const V1_CUE_SOURCES = new Set<CueSourceV1>(["forced_alignment", "estimated_phoneme", "estimated_grapheme", "browser_boundary"]);
const V1_GESTURES = new Set<CompanionGestureV1>(["idle", "wave", "listen", "think", "explain", "present", "point", "acknowledge", "success"]);
const V1_VISEMES = new Set<VisemeName>(["aa", "ee", "oh", "fv", "mbp", "rest"]);
function isV1Envelope(value: unknown): value is V1Envelope {
  if (!value || typeof value !== "object") return false;
  const item = value as Record<string, unknown>;
  return item.version === 1 && typeof item.event_id === "string" && item.event_id.length > 0 && item.event_id.length <= 128 &&
    typeof item.occurred_at === "string" && Number.isFinite(Date.parse(item.occurred_at)) &&
    (item.correlation_id === undefined || (typeof item.correlation_id === "string" && item.correlation_id.length <= 128));
}
const VISEMES: Record<string, string[]> = {
  aa: ["a", "ah", "are", "ar"], ee: ["e", "i", "ee", "y"], oh: ["o", "oh", "u", "w"],
  fv: ["f", "v"], mbp: ["m", "b", "p"], rest: ["s", "t", "k", "d", "g", "n", "l", "r"]
};
function visemeFor(text: string): string {
  const token = text.toLowerCase().replace(/[^a-z]/g, "");
  if (!token) return "rest";
  const char = token[0];
  for (const [viseme, letters] of Object.entries(VISEMES)) if (letters.includes(char)) return viseme;
  return "rest";
}

/** Three.js companion viewport with GLB morph-target support and browser speech viseme animation. */
export default function Companion3D() {
  const host = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const element = host.current; if (!element) return;
    const scene = new THREE.Scene(); scene.background = new THREE.Color("#101923");
    const camera = new THREE.PerspectiveCamera(34, 1, 0.1, 100); camera.position.set(0, 1.35, 5.2);
    let renderer: THREE.WebGLRenderer | null = null;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false });
      element.dataset.webglAvailable = "true";
    } catch {
      element.dataset.webglAvailable = "false";
      // Keep the GLTFLoader and asset-inspection path alive even without WebGL.
      // The accessible fallback replaces only rendering, not model validation/loading.
      element.classList.add("avatar-stage-fallback");
      element.setAttribute("role", "img");
      element.setAttribute("aria-label", "3D companion preview unavailable in this browser. Companion chat remains available.");
      element.textContent = "3D preview unavailable · Companion chat remains available";
    }
    if (renderer) {
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2)); renderer.outputColorSpace = THREE.SRGBColorSpace;
      element.appendChild(renderer.domElement);
    }
    scene.add(new THREE.HemisphereLight(0xddeeff, 0x536070, 2.1));
    const key = new THREE.DirectionalLight(0xffffff, 2.4); key.position.set(3, 5, 4); scene.add(key);
    const avatar = new THREE.Group();
    const skin = new THREE.MeshStandardMaterial({ color: 0xf0c7b5, roughness: .72 });
    const hair = new THREE.MeshStandardMaterial({ color: 0x263348, roughness: .58 });
    const cloth = new THREE.MeshStandardMaterial({ color: 0x83b9c8, roughness: .48 });
    const torso = new THREE.Mesh(new THREE.CapsuleGeometry(.43, .7, 6, 12), cloth); torso.position.y = -.45; avatar.add(torso);
    const neck = new THREE.Mesh(new THREE.CylinderGeometry(.13, .15, .24, 16), skin); neck.position.y = .15; avatar.add(neck);
    const head = new THREE.Group(); const face = new THREE.Mesh(new THREE.SphereGeometry(.57, 32, 24), skin); face.scale.set(.84, 1, .78); head.add(face);
    const cap = new THREE.Mesh(new THREE.SphereGeometry(.59, 32, 20, 0, Math.PI * 2, 0, Math.PI * .53), hair); cap.position.y = .12; head.add(cap);
    const proceduralEyes: THREE.Mesh[] = [];
    [-.19, .19].forEach(x => { const eye = new THREE.Mesh(new THREE.SphereGeometry(.045, 12, 10), new THREE.MeshStandardMaterial({ color: 0x1c2634 })); eye.position.set(x, -.04, .43); head.add(eye); proceduralEyes.push(eye); });
    // Procedural mouth provides a visible fallback when no authored face rig is loaded.
    const mouth = new THREE.Mesh(new THREE.SphereGeometry(.075, 20, 12), new THREE.MeshStandardMaterial({ color: 0x713d49, roughness: .9 }));
    mouth.scale.set(1.35, .18, .18); mouth.position.set(0, -.27, .438); head.add(mouth);
    head.position.y = .82; avatar.add(head); scene.add(avatar);
    const floor = new THREE.Mesh(new THREE.CircleGeometry(1.65, 48), new THREE.MeshStandardMaterial({ color: 0x253744, roughness: .9 })); floor.rotation.x = -Math.PI / 2; floor.position.y = -1.12; scene.add(floor);
    const resize = () => { if (!renderer) return; const w = element.clientWidth || 300, h = element.clientHeight || 260; camera.aspect = w / h; camera.updateProjectionMatrix(); renderer.setSize(w, h); }; resize();
    const observer = new ResizeObserver(resize); observer.observe(element);
    const motionPreference = window.matchMedia("(prefers-reduced-motion: reduce)");
    let reduceMotion = motionPreference.matches;
    element.dataset.reducedMotion = String(reduceMotion);
    const onMotionPreferenceChange = (event: MediaQueryListEvent) => {
      reduceMotion = event.matches; element.dataset.reducedMotion = String(reduceMotion);
      if (reduceMotion) { animationActions.forEach(action => action.stop()); lastGestureAction = animationActions.get("idle") ?? null; element.dataset.lastAnimation = "idle"; element.dataset.activeAnimation = "idle"; }
    };
    motionPreference.addEventListener("change", onMotionPreferenceChange);
    let frame = 0, model: THREE.Object3D | null = null, mixer: THREE.AnimationMixer | null = null, raf = 0, mouthTarget = 0, speakingUntil = 0;
    const animationClock = new THREE.Clock();
    let activeAudio: HTMLAudioElement | null = null, activeCues: VisemeCue[] = [], lastCueIndex = -2;
    let activeSpeechCues: SpeechCue[] = [], lastSpeechCueIndex = -1;
    let activeCueSource: CueSourceV1 | undefined, activeSpeechCorrelationId: string | undefined;
    const dispatchSpeechCue = (cue: SpeechCue) => window.dispatchEvent(new CustomEvent("companion-speech-cue", {
      detail: { ...cue, cue_source: activeCueSource, correlation_id: activeSpeechCorrelationId }
    }));
    const morphMeshes: THREE.Mesh[] = [];
    const animationActions = new Map<string, THREE.AnimationAction>();
    let lastGestureAction: THREE.AnimationAction | null = null;
    let blinkUntil = 0, nextBlinkAt = performance.now() + 1800;
    const setViseme = (viseme: string) => {
      const openness: Record<string, number> = { aa: .95, ee: .32, oh: .7, fv: .18, mbp: .04, rest: .08 };
      mouthTarget = openness[viseme] ?? .1;
      morphMeshes.forEach(mesh => {
        const dict = mesh.morphTargetDictionary, influences = mesh.morphTargetInfluences;
        if (!dict || !influences) return;
        Object.entries(dict).forEach(([name, index]) => {
          const key = name.toLowerCase();
          if (/viseme|mouth|jaw/.test(key)) {
            const amount = /aa|open|jawopen/.test(key) ? mouthTarget : /oh|round/.test(key) ? (viseme === "oh" ? .85 : .05) : /ee|wide/.test(key) ? (viseme === "ee" ? .75 : .05) : mouthTarget * .45;
            influences[index] = amount;
          }
        });
      });
    };
    const applyExpression = (emotion: string) => {
      const expressionNames: Record<string, string[]> = {
        neutral: [], happy: ["smile", "happy"], excited: ["smile", "excited"], confident: ["smile", "happy"],
        sad: ["sad"], concerned: ["sad"], angry: ["angry"], surprised: ["surprised"], curious: ["surprised"],
        thinking: ["thinking"], friendly: ["smile"]
      };
      morphMeshes.forEach(mesh => {
        const dict = mesh.morphTargetDictionary, influences = mesh.morphTargetInfluences;
        if (!dict || !influences) return;
        Object.entries(dict).forEach(([name, index]) => {
          const key = name.toLowerCase();
          if (/smile|happy|sad|angry|surprised|thinking/.test(key)) influences[index] = (expressionNames[emotion] || []).some(token => key.includes(token)) ? .75 : 0;
        });
      });
    };
    const applyGesture = (gesture: string) => {
      const requestedGesture = gesture.toLowerCase();
      const aliases: Record<string, string> = { listen: "idle", explain: "talk", present: "presenting", acknowledge: "wave", success: "wave" };
      const normalizedGesture = aliases[requestedGesture] || requestedGesture;
      const action = animationActions.get(normalizedGesture);
      if (!action) {
        element.dataset.animationFallback = requestedGesture;
        const idle = animationActions.get("idle");
        if (idle) { lastGestureAction = idle; element.dataset.activeAnimation = "idle"; idle.reset().fadeIn(.12).play(); }
        return;
      }
      delete element.dataset.animationFallback;
      if (reduceMotion && normalizedGesture !== "idle") { animationActions.forEach(item => item.stop()); lastGestureAction = animationActions.get("idle") ?? null; element.dataset.lastAnimation = "idle"; element.dataset.activeAnimation = "idle"; return; }
      lastGestureAction = action;
      // Preserve the last requested gesture for diagnostics after the one-shot clip
      // returns to idle; activeAnimation separately reports the currently playing clip.
      if (normalizedGesture !== "idle" || !element.dataset.lastAnimation) {
        element.dataset.lastAnimation = normalizedGesture;
      }
      element.dataset.lastAnimationTime = String(action.time);
      element.dataset.activeAnimation = normalizedGesture;
      animationActions.forEach(item => item.fadeOut(.12));
      if (normalizedGesture === "idle") { action.reset().fadeIn(.12).play(); return; }
      action.setLoop(THREE.LoopOnce, 1); action.clampWhenFinished = true; action.reset().fadeIn(.12).play();
      const onFinished = (event: any) => {
        if (event.action !== action) return;
        mixer?.removeEventListener("finished", onFinished);
        const idle = animationActions.get("idle");
        if (idle) { element.dataset.activeAnimation = "idle"; idle.reset().fadeIn(.18).play(); }
      };
      mixer?.addEventListener("finished", onFinished);
    };
    const voiceActivity = (event: Event) => {
      const active = Boolean((event as CustomEvent<{active?:boolean}>).detail?.active);
      if (active) { window.speechSynthesis?.cancel(); activeAudio?.pause(); activeAudio = null; activeCues = []; setViseme("rest"); applyExpression("listening"); }
      else if (Date.now() > speakingUntil) applyExpression("neutral");
    };
    const interruptSpeech = () => {
      window.speechSynthesis?.cancel();
      activeAudio?.pause(); activeAudio = null; activeCues = []; lastCueIndex = -2;
      activeSpeechCues = []; lastSpeechCueIndex = -1; speakingUntil = 0;
      activeCueSource = undefined; activeSpeechCorrelationId = undefined;
      setViseme("rest"); applyExpression("listening"); applyGesture("idle");
    };
    const speech = (event: Event) => {
      const detail = (event as CustomEvent<SpeakDetail>).detail;
      if (!detail?.text && !detail?.audioUrl) return;
      activeCueSource = V1_CUE_SOURCES.has(detail.cueSource as CueSourceV1) ? detail.cueSource as CueSourceV1 : undefined;
      activeSpeechCorrelationId = detail.correlationId;
      if (activeCueSource) element.dataset.lastSpeechCueSource = activeCueSource;
      if (activeSpeechCorrelationId) element.dataset.companionCorrelationId = activeSpeechCorrelationId;
      if (detail.emotion) applyExpression(detail.emotion);
      if (detail.gesture) applyGesture(detail.gesture);
      window.speechSynthesis?.cancel(); activeAudio?.pause(); activeAudio = null; activeCues = []; lastCueIndex = -2; activeSpeechCues=(detail.speechCues||[]).filter(c=>Number.isFinite(c.at_ms)||Number.isFinite(c.char_index)).sort((a,b)=>(a.at_ms??a.char_index??0)-(b.at_ms??b.char_index??0)).slice(0,30); lastSpeechCueIndex=-1;
      const cues = (detail.visemes || []).filter(cue => Number.isFinite(cue.atMs) && cue.atMs >= 0 &&
        ["aa", "ee", "oh", "fv", "mbp", "rest"].includes(cue.viseme) &&
        (cue.durationMs === undefined || (Number.isFinite(cue.durationMs) && cue.durationMs > 0)))
        .sort((a, b) => a.atMs - b.atMs).slice(0, 4000);
      if (detail.audioUrl && cues.length) {
        try {
          const audioUrl = new URL(detail.audioUrl, window.location.href);
          if (!["https:", "http:", "blob:"].includes(audioUrl.protocol)) throw new Error("Unsupported audio URL protocol");
          activeAudio = new Audio(audioUrl.toString()); activeCues = cues;
          activeAudio.onended = () => { activeAudio = null; activeCues = []; lastCueIndex = -2; activeSpeechCues=[]; lastSpeechCueIndex=-1; activeCueSource=undefined; activeSpeechCorrelationId=undefined; setViseme("rest"); applyExpression("neutral"); applyGesture("idle"); };
          activeAudio.onerror = () => { activeAudio = null; activeCues = []; lastCueIndex = -2; activeSpeechCues=[]; lastSpeechCueIndex=-1; activeCueSource=undefined; activeSpeechCorrelationId=undefined; setViseme("rest"); applyExpression("neutral"); applyGesture("idle"); };
          activeAudio.play().catch(() => { activeAudio = null; activeCues = []; activeSpeechCues=[]; lastSpeechCueIndex=-1; setViseme("rest"); });
          return;
        } catch { /* Fall through to browser speech when the supplied audio timeline is unusable. */ }
      }
      if (!detail.text || !("speechSynthesis" in window)) return;
      const utterance = new SpeechSynthesisUtterance(detail.text); utterance.lang = detail.lang || "en-IN";
      utterance.onboundary = e => {
        const spoken = detail.text.slice(e.charIndex, e.charIndex + Math.max(1, e.charLength || 1));
        setViseme(visemeFor(spoken)); speakingUntil = performance.now() + 180;
        while(lastSpeechCueIndex+1<activeSpeechCues.length && (activeSpeechCues[lastSpeechCueIndex+1].char_index??Number.MAX_SAFE_INTEGER)<=e.charIndex){lastSpeechCueIndex++;dispatchSpeechCue(activeSpeechCues[lastSpeechCueIndex]);}
      };
      utterance.onend = () => { activeSpeechCues=[];lastSpeechCueIndex=-1;activeCueSource=undefined;activeSpeechCorrelationId=undefined;setViseme("rest"); speakingUntil = 0; applyExpression("neutral"); applyGesture("idle"); };
      utterance.onerror = () => { activeSpeechCues=[];lastSpeechCueIndex=-1;activeCueSource=undefined;activeSpeechCorrelationId=undefined;setViseme("rest"); speakingUntil = 0; applyExpression("neutral"); applyGesture("idle"); };
      window.speechSynthesis.speak(utterance);
    };
    const seenV1EventIds = new Set<string>();
    const acceptV1Event = (detail: unknown): detail is V1Envelope => {
      if (!isV1Envelope(detail) || seenV1EventIds.has(detail.event_id)) return false;
      seenV1EventIds.add(detail.event_id);
      if (seenV1EventIds.size > 256) seenV1EventIds.delete(seenV1EventIds.values().next().value as string);
      element.dataset.lastV1EventId = detail.event_id;
      if (detail.correlation_id) element.dataset.companionCorrelationId = detail.correlation_id;
      return true;
    };
    const stateGesture: Record<CompanionStateV1, string> = {
      idle: "idle", listening: "listen", planning: "think", working: "think",
      awaiting_approval: "idle", speaking: "talk", degraded: "idle", error: "idle"
    };
    const onStateV1 = (event: Event) => {
      const detail = (event as CustomEvent<CompanionStateEventV1>).detail;
      if (!isV1Envelope(detail) || !V1_SOURCES.has(detail.source) || !V1_STATES.has(detail.state) ||
          (detail.emotion !== undefined && !["neutral", "friendly", "happy", "curious", "confident", "concerned", "surprised", "thinking"].includes(detail.emotion)) ||
          (detail.gesture !== undefined && !V1_GESTURES.has(detail.gesture)) || !acceptV1Event(detail)) return;
      element.dataset.companionState = detail.state;
      applyExpression(detail.emotion || (detail.state === "error" || detail.state === "degraded" ? "concerned" : "neutral"));
      applyGesture(detail.gesture || stateGesture[detail.state]);
    };
    const onSpeechV1 = (event: Event) => {
      const detail = (event as CustomEvent<CompanionSpeechEventV1>).detail;
      if (!isV1Envelope(detail) || !V1_CUE_SOURCES.has(detail.cue_source) || !Array.isArray(detail.visemes) ||
          detail.visemes.length > 4000 || detail.visemes.some(cue => !cue || !Number.isFinite(cue.at_ms) || cue.at_ms < 0 ||
            !Number.isFinite(cue.duration_ms) || cue.duration_ms <= 0 || !V1_VISEMES.has(cue.viseme)) ||
          (detail.text !== undefined && typeof detail.text !== "string") ||
          (detail.language !== undefined && typeof detail.language !== "string") ||
          (detail.audio_url !== undefined && typeof detail.audio_url !== "string") || !acceptV1Event(detail)) return;
      element.dataset.lastSpeechCueSource = detail.cue_source;
      speech(new CustomEvent<SpeakDetail>("companion-speak", { detail: {
        text: detail.text || "", lang: detail.language, audioUrl: detail.audio_url,
        visemes: detail.visemes.map(cue => ({ atMs: cue.at_ms, durationMs: cue.duration_ms, viseme: cue.viseme })),
        cueSource: detail.cue_source, correlationId: detail.correlation_id
      } }) as Event);
    };
    const onInterruptV1 = (event: Event) => {
      const detail = (event as CustomEvent<CompanionInterruptEventV1>).detail;
      if (!isV1Envelope(detail) || (detail.reason !== undefined && typeof detail.reason !== "string") || !acceptV1Event(detail)) return;
      element.dataset.lastInterruptEventId = detail.event_id;
      element.dataset.companionState = "idle";
      interruptSpeech();
    };
    const onModel = (event: Event) => {
      const file = (event as CustomEvent<File>).detail; if (!file) return;
      const url = URL.createObjectURL(file);
      element.dataset.modelLoaded = "false";
      element.dataset.modelAnimations = "";
      new GLTFLoader().load(url, gltf => {
        if (model) {
          scene.remove(model);
          model.traverse(object => {
            if (object instanceof THREE.Mesh) {
              object.geometry.dispose();
              const materials = Array.isArray(object.material) ? object.material : [object.material];
              materials.forEach(material => material.dispose());
            }
          });
        }
        mixer?.stopAllAction(); mixer = null;
        const loadedModel = gltf.scene as THREE.Object3D;
        model = loadedModel; loadedModel.scale.setScalar(1.2); loadedModel.position.y = -1.05; scene.add(loadedModel); avatar.visible = false;
        element.dataset.modelLoaded = "true";
        element.dataset.modelAnimations = gltf.animations.map(clip => clip.name).join(",");
        morphMeshes.length = 0;
        const exportedMorphTargets = new Set<string>();
        let skinnedMeshCount = 0;
        loadedModel.traverse(object => {
          const mesh = object as THREE.Mesh;
          if (object.type === "SkinnedMesh" || (mesh as THREE.Mesh & { isSkinnedMesh?: boolean }).isSkinnedMesh === true) skinnedMeshCount += 1;
          if (mesh.isMesh && mesh.morphTargetDictionary) {
            morphMeshes.push(mesh);
            Object.keys(mesh.morphTargetDictionary).forEach(name => exportedMorphTargets.add(name));
          }
        });
        element.dataset.modelMorphTargets = [...exportedMorphTargets].sort().join(",");
        element.dataset.modelSkinnedMeshes = String(skinnedMeshCount);
        const gltfNodes = (gltf as any).parser?.json?.nodes || [];
        element.dataset.modelSkinNodes = String(gltfNodes.filter((node: { skin?: number }) => Number.isInteger(node.skin)).length);
        const objectTypes = new Set<string>();
        loadedModel.traverse(object => objectTypes.add(object.type));
        element.dataset.modelObjectTypes = [...objectTypes].sort().join(",");
        mixer = new THREE.AnimationMixer(loadedModel); animationClock.start();
        animationActions.clear();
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
        URL.revokeObjectURL(url);
      }, undefined, error => { element.dataset.modelLoaded = "false"; element.dataset.modelError = error instanceof Error ? error.message : String(error); URL.revokeObjectURL(url); });
    };
    const animate = () => {
      frame += .012; const now = performance.now();
      const delta = animationClock.getDelta();
      if (!reduceMotion) mixer?.update(delta);
      const activeAction = element.dataset.activeAnimation ? animationActions.get(element.dataset.activeAnimation) : undefined;
      element.dataset.animationTime = String(activeAction?.time ?? 0);
      element.dataset.lastAnimationTime = String(lastGestureAction?.time ?? 0);
      if (!reduceMotion && now >= nextBlinkAt) { blinkUntil = now + 120; nextBlinkAt = now + 2200 + Math.random() * 2600; }
      const blinkAmount = !reduceMotion && now < blinkUntil ? 1 : 0;
      if (!reduceMotion) proceduralEyes.forEach(eye => { eye.scale.y = THREE.MathUtils.damp(eye.scale.y, blinkAmount ? .12 : 1, 35, 1 / 60); });
      morphMeshes.forEach(mesh => {
        const dict = mesh.morphTargetDictionary, influences = mesh.morphTargetInfluences;
        if (!dict || !influences) return;
        Object.entries(dict).forEach(([name, index]) => { if (name.toLowerCase().includes("blink")) influences[index] = blinkAmount; });
      });
      if (!reduceMotion) { avatar.position.y = Math.sin(frame) * .035; avatar.rotation.y = Math.sin(frame * .45) * .12; head.rotation.y = Math.sin(frame * .65) * .035; }
      if (activeAudio && activeCues.length) {
        const timeMs = activeAudio.currentTime * 1000;
        let cueIndex = -1;
        for (let i = 0; i < activeCues.length; i++) { if (activeCues[i].atMs <= timeMs) cueIndex = i; else break; }
        const cue = cueIndex >= 0 ? activeCues[cueIndex] : null;
        const active = cue && (cue.durationMs === undefined || timeMs <= cue.atMs + cue.durationMs);
        const nextIndex = active ? cueIndex : -1;
        if (nextIndex !== lastCueIndex) { setViseme(active ? cue!.viseme : "rest"); lastCueIndex = nextIndex; }
        while(lastSpeechCueIndex+1<activeSpeechCues.length && (activeSpeechCues[lastSpeechCueIndex+1].at_ms??Number.MAX_SAFE_INTEGER)<=timeMs){lastSpeechCueIndex++;dispatchSpeechCue(activeSpeechCues[lastSpeechCueIndex]);}
      } else if (now > speakingUntil && mouthTarget !== .08) setViseme("rest");
      mouth.scale.y = THREE.MathUtils.damp(mouth.scale.y, .18 + mouthTarget * .85, 15, 1 / 60);
      if (renderer) renderer.render(scene, camera); raf = requestAnimationFrame(animate);
    }; animate();
    window.addEventListener("companion-load-model", onModel); window.addEventListener("companion-speak", speech); window.addEventListener("companion-interrupt", interruptSpeech); window.addEventListener("companion-voice-activity", voiceActivity);
    window.addEventListener("companion:state.v1", onStateV1); window.addEventListener("companion:speech.v1", onSpeechV1); window.addEventListener("companion:interrupt.v1", onInterruptV1);
    return () => {
      cancelAnimationFrame(raf); window.speechSynthesis?.cancel(); activeAudio?.pause(); activeAudio = null; mixer?.stopAllAction(); mixer = null; observer.disconnect();
      window.removeEventListener("companion-load-model", onModel); window.removeEventListener("companion-speak", speech); window.removeEventListener("companion-interrupt", interruptSpeech); window.removeEventListener("companion-voice-activity", voiceActivity);
      window.removeEventListener("companion:state.v1", onStateV1); window.removeEventListener("companion:speech.v1", onSpeechV1); window.removeEventListener("companion:interrupt.v1", onInterruptV1);
      motionPreference.removeEventListener("change", onMotionPreferenceChange);
      renderer?.dispose(); renderer?.domElement.remove(); scene.traverse(o => { if (o instanceof THREE.Mesh) { o.geometry.dispose(); const mats = Array.isArray(o.material) ? o.material : [o.material]; mats.forEach(m => m.dispose()); } });
    };
  }, []);
  return <div className="avatar-stage" ref={host} aria-label="3D companion with speech-driven mouth animation" />;
}
