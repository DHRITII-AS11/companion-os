export const COMPANION_EVENTS = Object.freeze({
  loadModel: "companion-load-model",
  speak: "companion-speak",
  interrupt: "companion-interrupt",
  voiceActivity: "companion-voice-activity",
});

const MAX_MODEL_BYTES = 100 * 1024 * 1024;
const MODEL_EXTENSIONS = new Set([".glb", ".gltf"]);

function dispatch(target, name, detail) {
  if (!target || typeof target.dispatchEvent !== "function") return false;
  target.dispatchEvent(new CustomEvent(name, { detail }));
  return true;
}

export function emitCompanionModel(target, file) {
  if (!file || typeof file.name !== "string" || typeof file.size !== "number" ||
      file.size <= 0 || file.size > MAX_MODEL_BYTES) return false;
  const extension = file.name.slice(file.name.lastIndexOf(".")).toLowerCase();
  if (!MODEL_EXTENSIONS.has(extension)) return false;
  return dispatch(target, COMPANION_EVENTS.loadModel, file);
}

export function emitCompanionSpeech(target, detail) {
  if (!detail || typeof detail !== "object" || typeof detail.text !== "string" ||
      !detail.text.trim() || detail.text.length > 12_000) return false;
  if (detail.lang !== undefined && (typeof detail.lang !== "string" || detail.lang.length > 35)) return false;
  if (detail.audioUrl !== undefined && typeof detail.audioUrl !== "string") return false;
  if (detail.visemes !== undefined && !Array.isArray(detail.visemes)) return false;
  return dispatch(target, COMPANION_EVENTS.speak, { ...detail, text: detail.text.trim() });
}

export function emitCompanionInterrupt(target) {
  return dispatch(target, COMPANION_EVENTS.interrupt, undefined);
}

export function emitCompanionVoiceActivity(target, active) {
  if (typeof active !== "boolean") return false;
  return dispatch(target, COMPANION_EVENTS.voiceActivity, { active });
}
