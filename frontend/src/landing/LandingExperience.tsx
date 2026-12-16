import { useEffect, useMemo, useRef, useState, type FormEvent } from "react";
import { ArrowRight, BookOpen, BrainCircuit, Code2, MessageCircle, Mic, MicOff, Palette, Send, Sparkles, Volume2 } from "lucide-react";
import { api } from "../api";
import LandingCompanionStage from "./LandingCompanionStage";
import { VoiceConversationController, type VoiceConversationState } from "../chat04/voiceConversation";
import { createRendererBoundSpeechOutput } from "../chat04/companionSpeechBridge";
import { createLandingTaskAdmissionAdapter } from "../chat04/landingTaskAdmission";
import { resolveSpeechLocale } from "../chat04/speechLocale";

const appHref = "/app#/overview";
const palettes = [
  { id: "sakura", label: "Sakura", description: "Rose and lavender glass" },
  { id: "aurora", label: "Aurora", description: "Emerald and cyan glass" },
  { id: "ember", label: "Ember", description: "Warm amber and coral glass" },
  { id: "glacier", label: "Glacier", description: "Arctic blue and violet glass" },
] as const;
type PaletteId = (typeof palettes)[number]["id"];
type LandingMessage = { message_id?: string; role: "user" | "assistant"; content: string };
type Envelope<T> = { data: T };

const capabilityAreas = [
  { icon: BookOpen, title: "Learn", description: "Build knowledge through guided learning and focused practice." },
  { icon: Code2, title: "Build", description: "Turn technical ideas into projects, tools and working software." },
  { icon: Palette, title: "Create", description: "Shape concepts into creative work and useful outcomes." },
  { icon: BrainCircuit, title: "Explore", description: "Research, connect information and move ideas forward." },
];

const INTRO_SCRIPT = "Hello, and welcome to Companion OS. I'm your AI companion. I can help you learn new skills, build technical projects, create things, and explore ideas. You can ask me questions about the platform or tell me what you would like to accomplish. Let's take the next step together.";

function speakText(text: string, onEnd?: () => void) {
  if (!(typeof window !== "undefined" && "speechSynthesis" in window)) {
    onEnd?.();
    return;
  }
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = "en-IN";
  utterance.rate = .96;
  utterance.pitch = 1.02;
  utterance.onend = () => onEnd?.();
  window.speechSynthesis.speak(utterance);
}

function LandingAssistant({ characterId, speechEventTarget }: { characterId?: number; speechEventTarget: EventTarget }) {
  const [authenticated, setAuthenticated] = useState(false);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<LandingMessage[]>([]);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState("Ready to help");
  const [speaking, setSpeaking] = useState(false);
  const [error, setError] = useState("");
  const [voiceState, setVoiceState] = useState<VoiceConversationState>("idle");
  const [pendingTranscript, setPendingTranscript] = useState("");
  const voiceController = useRef<VoiceConversationController | null>(null);
  const speechOutput = useMemo(() => characterId ? createRendererBoundSpeechOutput(characterId, speechEventTarget) : null, [characterId, speechEventTarget]);
  const bottom = useRef<HTMLDivElement>(null);
  const activeRequest = useRef(false);

  useEffect(() => {
    const signedIn = Boolean(localStorage.getItem("companion_api_token"));
    setAuthenticated(signedIn);
    return () => { voiceController.current?.dispose(); voiceController.current = null; window.speechSynthesis?.cancel(); };
  }, []);

  useEffect(() => { bottom.current?.scrollIntoView({ behavior: "smooth", block: "end" }); }, [messages]);

  const speakWithCompanion = (text: string) => {
    if (!speechOutput) { speakText(text, () => { setSpeaking(false); setStatus("Ready to help"); }); return; }
    setSpeaking(true);
    speechOutput(text, "en-IN", {
      onStart: () => { setSpeaking(true); setStatus("Speaking"); },
      onEnd: () => { setSpeaking(false); setStatus("Ready to help"); },
      onError: () => { setSpeaking(false); setStatus("Speech unavailable"); },
      onFallback: () => setStatus("Using browser speech fallback"),
    });
  };
  const introduce = () => { setStatus("Introducing Companion OS"); speakWithCompanion(INTRO_SCRIPT); };
  const startVoice = () => {
    if (!characterId || !speechOutput || voiceController.current) return;
    const locale = resolveSpeechLocale(undefined, "en-IN");
    if (!locale) { setError("Voice language is not supported."); return; }
    try {
      const controller = new VoiceConversationController({
        locale, submitUserText: createLandingTaskAdmissionAdapter(characterId), speak: speechOutput,
        callbacks: {
          onStateChange: state => { setVoiceState(state); setStatus(state.replaceAll("_", " ")); },
          onTranscriptReady: setPendingTranscript,
          onAssistantText: text => setMessages(current => [...current, { role: "assistant", content: text }]),
          onError: error => setError(String(error)),
          onSpeechFallback: reason => setStatus(`Speech fallback: ${reason}`),
          onInterrupted: () => setStatus("Listening · response interrupted"),
        },
      });
      voiceController.current = controller;
      if (!controller.start()) {
        controller.dispose(); voiceController.current = null;
        setError("Microphone capture could not start. Check browser support and microphone permission.");
      }
    } catch (reason) { setError(reason instanceof Error ? reason.message : "Unable to start voice conversation."); }
  };
  const stopVoice = () => {
    voiceController.current?.stop(); voiceController.current = null;
    setVoiceState("completed"); setPendingTranscript(""); setSpeaking(false);
  };
  const confirmVoice = async () => {
    const controller = voiceController.current;
    if (!controller || !pendingTranscript.trim()) return;
    if (await controller.confirmTranscript(pendingTranscript)) setPendingTranscript("");
  };
  const discardVoice = () => { voiceController.current?.cancelPendingTranscript(); setPendingTranscript(""); };

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    const message = draft.trim();
    if (!message || busy || !authenticated || activeRequest.current) return;
    activeRequest.current = true;
    setBusy(true);
    setError("");
    setDraft("");
    setMessages(current => [...current, { role: "user", content: message }]);
    setStatus("Thinking");
    try {
      let id = conversationId;
      if (!id) {
        const created = await api.post<Envelope<{ conversation_id: string }>>("/api/v1/landing/conversations", { title: "Landing companion" });
        id = created.data.conversation_id;
        setConversationId(id);
      }
      const idempotencyKey = crypto.randomUUID();
      const taskResponse = await api.response(`/api/v1/landing/conversations/${id}/tasks`, {
        method: "POST",
        headers: { "Idempotency-Key": idempotencyKey },
        body: JSON.stringify({ message, execution_preference: "suggest_only" }),
      }, 30000);
      const admitted = await taskResponse.json() as Envelope<{ task: { task_id: string }; user_message_id: string }>;
      const taskId = admitted.data.task.task_id;
      const userMessageId = admitted.data.user_message_id;
      let answer: string | null = null;
      for (let attempt = 0; attempt < 55; attempt += 1) {
        await new Promise(resolve => window.setTimeout(resolve, 1000));
        const snapshot = await api.get<Envelope<{ messages: LandingMessage[] }>>(`/api/v1/landing/conversations/${id}`);
        const userIndex = snapshot.data.messages.findIndex(item => item.message_id === userMessageId);
        const assistant = userIndex >= 0
          ? snapshot.data.messages.slice(userIndex + 1).find(item => item.role === "assistant")
          : undefined;
        if (assistant?.content) { answer = assistant.content; break; }
        const task = await api.get<Envelope<{ task: { status: string } }>>(`/api/v1/landing/tasks/${taskId}`);
        if (["failed", "cancelled", "rejected"].includes(task.data.task.status)) break;
      }
      if (!answer) throw new Error("The assistant did not return a response in time. Please try again.");
      setMessages(current => [...current, { role: "assistant", content: answer! }]);
      setStatus("Responded");
      speakWithCompanion(answer);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Unable to reach the Companion OS assistant.");
      setStatus("Unavailable");
    } finally {
      setBusy(false);
      activeRequest.current = false;
    }
  };

  return (
    <section className="cos-landing__assistant" aria-label="Talk with your Companion">
      <div className="cos-landing__assistant-heading">
        <span className="cos-landing__assistant-icon"><MessageCircle size={18} /></span>
        <div><strong>Meet your Companion</strong><small>{status}</small></div>
        <span className="cos-landing__assistant-presence" aria-label="Assistant interface" />
      </div>
      <div className="cos-landing__assistant-intro">
        <p>{INTRO_SCRIPT}</p>
        <button type="button" className="cos-landing__speak-button" onClick={introduce} disabled={speaking}>
          <Volume2 size={16} /> {speaking ? "Speaking…" : "Hear the introduction"}
        </button>
      </div>
      <div className="cos-landing__assistant-messages" aria-live="polite" aria-relevant="additions text">
        {messages.map((item, index) => (
          <div className={`cos-landing__message cos-landing__message--${item.role}`} key={item.message_id ?? `${item.role}-${index}`}>
            <span>{item.role === "assistant" ? "Companion" : "You"}</span><p>{item.content}</p>
            {item.role === "assistant" && <button type="button" aria-label="Read response aloud" onClick={() => speakWithCompanion(item.content)}><Volume2 size={14} /></button>}
          </div>
        ))}
        {busy && <p className="cos-landing__assistant-status">Companion is thinking…</p>}
        <div ref={bottom} />
      </div>
      {authenticated ? (
        <>
        <form className="cos-landing__assistant-form" onSubmit={submit}>
          <label className="cos-visually-hidden" htmlFor="cos-companion-message">Ask Companion OS a question</label>
          <input id="cos-companion-message" value={draft} onChange={event => setDraft(event.target.value)} placeholder="Ask me anything about Companion OS…" maxLength={12000} disabled={busy} />
          <button type="submit" aria-label="Send message" disabled={busy || !draft.trim()}><Send size={17} /></button>
          {["listening","transcribing","awaiting_confirmation","understanding","speaking"].includes(voiceState)
            ? <button type="button" aria-label="Stop voice conversation" onClick={stopVoice}><MicOff size={17} /></button>
            : <button type="button" aria-label="Start voice conversation" onClick={startVoice} disabled={!characterId || busy}><Mic size={17} /></button>}
        </form>
        {pendingTranscript && <div className="cos-landing__voice-confirm">
          <label htmlFor="cos-voice-transcript">Review recognized speech before sending</label>
          <textarea id="cos-voice-transcript" value={pendingTranscript} onChange={event => setPendingTranscript(event.target.value)} />
          <div><button type="button" onClick={confirmVoice} disabled={!pendingTranscript.trim()}>Confirm and send</button><button type="button" onClick={discardVoice}>Discard</button></div>
        </div>}
        </>
      ) : (
        <div className="cos-landing__assistant-signin">
          <p>Sign in to start a private, intelligent conversation with your Companion.</p>
          <a href={appHref}>Sign in to chat <ArrowRight size={15} /></a>
        </div>
      )}
      {error && <p className="cos-landing__assistant-error" role="alert">{error}</p>}
      <p className="cos-landing__assistant-note"><Mic size={13} /> Microphone input uses browser speech recognition. Review and confirm every transcript before authenticated task admission. Spoken replies use the selected Character Studio voice and drive the same 3D renderer audio clock.</p>
    </section>
  );
}

export default function LandingExperience() {
  const [characterId, setCharacterId] = useState<number>();
  const speechEventTarget = useMemo(() => new EventTarget(), []);
  const [palette, setPalette] = useState<PaletteId>(() => {
    if (typeof window === "undefined") return "sakura";
    const saved = window.localStorage.getItem("cos-landing-palette");
    return palettes.some((item) => item.id === saved) ? (saved as PaletteId) : "sakura";
  });
  useEffect(() => { window.localStorage.setItem("cos-landing-palette", palette); }, [palette]);
  useEffect(() => {
    if (!localStorage.getItem("companion_api_token")) return;
    let active = true;
    api.get<Array<{ id: number }>>("/api/v1/character-studio/characters")
      .then(characters => { if (active && Array.isArray(characters) && characters[0]?.id) setCharacterId(characters[0].id); })
      .catch(() => { if (active) setCharacterId(undefined); });
    return () => { active = false; };
  }, []);

  return (
    <div className="cos-landing" data-palette={palette}>
      <a className="cos-landing__skip" href="#cos-main">Skip to content</a>
      <header className="cos-landing__header">
        <a className="cos-landing__brand" href="/" aria-label="Companion OS home">
          <span className="cos-landing__mark" aria-hidden="true"><Sparkles size={18} /></span>
          <span>Companion <b>OS</b></span>
        </a>
        <nav className="cos-landing__nav" aria-label="Main navigation">
          <a href="#cos-platform">Platform</a><a href="#cos-capabilities">Capabilities</a><a href="#cos-about">About</a>
        </nav>
        <div className="cos-landing__header-tools">
          <div className="cos-landing__palette-picker" role="group" aria-label="Landing page colour mode">
            {palettes.map(item => (
              <button className="cos-landing__palette-button" type="button" key={item.id}
                aria-label={`${item.label} colour mode`} aria-pressed={palette === item.id}
                title={item.description} data-palette-option={item.id} onClick={() => setPalette(item.id)}>
                <span aria-hidden="true" /><span className="cos-visually-hidden">{item.label}</span>
              </button>
            ))}
          </div>
          <a className="cos-landing__login" href={appHref}>Sign in <ArrowRight size={15} /></a>
        </div>
      </header>
      <main id="cos-main" className="cos-landing__main">
        <section className="cos-landing__hero" aria-labelledby="cos-title">
          <div className="cos-landing__intro cos-landing__intro--hero">
            <p className="cos-eyebrow">A PERSONAL GROWTH OPERATING SYSTEM</p>
            <h1 id="cos-title">One companion.<br /><span>Every possibility.</span></h1>
            <p className="cos-landing__lead">A connected space to learn, create, build and move your ideas forward. Your workspace stays yours; your next step starts here.</p>
            <div className="cos-landing__actions">
              <a className="cos-landing__primary" href={appHref}>Explore Companion OS <ArrowRight size={16} /></a>
              <a className="cos-landing__secondary" href="#cos-platform">Discover the platform</a>
            </div>
            <p className="cos-landing__note">Your connected workspace opens through the existing secure sign-in flow.</p>
          </div>
          <div className="cos-landing__hero-visual">
            <div className="cos-landing__visual-label"><span aria-hidden="true" /> COMPANION · AI ASSISTANT</div>
            <div className="cos-landing__visual-orbit" aria-hidden="true" />
            <LandingCompanionStage characterId={characterId} speechEventTarget={speechEventTarget} />
            <p className="cos-landing__visual-caption">Your intelligent guide to the Companion OS experience.</p>
          </div>
        </section>
        <LandingAssistant characterId={characterId} speechEventTarget={speechEventTarget} />
        <section id="cos-platform" className="cos-landing__section" aria-labelledby="cos-platform-title">
          <p className="cos-eyebrow">THE PLATFORM</p><h2 id="cos-platform-title">A connected environment for meaningful progress.</h2>
          <p>Learning, intelligence, creative work and personal workflows come together in one evolving workspace.</p>
        </section>
        <section id="cos-capabilities" className="cos-landing__capabilities" aria-labelledby="cos-capabilities-title">
          <div className="cos-landing__capabilities-heading"><div><p className="cos-eyebrow">POSSIBILITIES TO EXPLORE</p><h2 id="cos-capabilities-title">One space. Many ways forward.</h2><p>Explore the areas Companion OS brings together. Available tools and workflows depend on your workspace access.</p></div><a className="cos-landing__text-link" href={appHref}>Explore workspace <ArrowRight size={15} /></a></div>
          <div className="cos-landing__capability-grid">
            {capabilityAreas.map(({ icon: Icon, title, description }) => (
              <a className="cos-landing__capability-card" href={appHref} key={title}>
                <span className="cos-landing__capability-icon"><Icon size={20} aria-hidden="true" /></span>
                <span className="cos-landing__capability-title">{title}</span><span className="cos-landing__capability-description">{description}</span>
                <span className="cos-landing__capability-link">Explore <ArrowRight size={13} aria-hidden="true" /></span>
              </a>
            ))}
          </div>
          <p className="cos-landing__note">Capability details are available inside your signed-in workspace.</p>
          <a className="cos-landing__text-link" href="/app#/capabilities">Sign in to explore your capabilities <ArrowRight size={15} /></a>
        </section>
        <section id="cos-about" className="cos-landing__closing" aria-labelledby="cos-about-title">
          <Sparkles size={20} aria-hidden="true" /><h2 id="cos-about-title">Make room for what comes next.</h2>
          <a className="cos-landing__primary" href={appHref}>Enter Companion OS <ArrowRight size={16} /></a>
        </section>
      </main>
      <footer className="cos-landing__footer"><span>© {new Date().getFullYear()} Companion OS</span><a href={appHref}>Open workspace</a></footer>
    </div>
  );
}
