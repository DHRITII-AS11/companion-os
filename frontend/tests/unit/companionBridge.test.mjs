import test from "node:test";
import assert from "node:assert/strict";
import {
  COMPANION_EVENTS,
  emitCompanionInterrupt,
  emitCompanionModel,
  emitCompanionSpeech,
  emitCompanionVoiceActivity,
} from "../../src/components/companionBridge.mjs";

function targetFor(name) {
  const target = new EventTarget();
  let received;
  target.addEventListener(name, event => { received = event; });
  return { target, received: () => received };
}

test("model bridge accepts supported bounded GLB/GLTF files and preserves the File", () => {
  const { target, received } = targetFor(COMPANION_EVENTS.loadModel);
  const file = { name: "mira.glb", size: 1024, type: "model/gltf-binary" };
  assert.equal(emitCompanionModel(target, file), true);
  assert.equal(received().detail, file);
});

test("model bridge rejects unsupported, empty and oversized files", () => {
  const { target } = targetFor(COMPANION_EVENTS.loadModel);
  assert.equal(emitCompanionModel(target, { name: "avatar.obj", size: 10 }), false);
  assert.equal(emitCompanionModel(target, { name: "avatar.glb", size: 0 }), false);
  assert.equal(emitCompanionModel(target, { name: "avatar.glb", size: 100 * 1024 * 1024 + 1 }), false);
});

test("speech bridge trims text, preserves timing/provenance and rejects malformed payloads", () => {
  const { target, received } = targetFor(COMPANION_EVENTS.speak);
  const detail = { text: "  Hello  ", lang: "en-IN", cueSource: "forced_alignment",
    visemes: [{ atMs: 10, durationMs: 80, viseme: "aa" }] };
  assert.equal(emitCompanionSpeech(target, detail), true);
  assert.equal(received().detail.text, "Hello");
  assert.equal(received().detail.visemes, detail.visemes);
  assert.equal(emitCompanionSpeech(target, { text: " " }), false);
  assert.equal(emitCompanionSpeech(target, { text: "Hello", lang: 42 }), false);
  assert.equal(emitCompanionSpeech(target, { text: "Hello", visemes: {} }), false);
});

test("interrupt and voice-activity helpers dispatch stable event contracts", () => {
  const interrupt = targetFor(COMPANION_EVENTS.interrupt);
  const activity = targetFor(COMPANION_EVENTS.voiceActivity);
  assert.equal(emitCompanionInterrupt(interrupt.target), true);
  assert.equal(interrupt.received().type, COMPANION_EVENTS.interrupt);
  assert.equal(emitCompanionVoiceActivity(activity.target, true), true);
  assert.deepEqual(activity.received().detail, { active: true });
  assert.equal(emitCompanionVoiceActivity(activity.target, "yes"), false);
});
