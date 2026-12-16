import { useEffect, useState } from "react";
import { ArrowRight, BookOpen, BrainCircuit, Code2, Palette, Sparkles } from "lucide-react";
import LandingCompanionStage from "./LandingCompanionStage";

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

export default function LandingExperience() {
  const [characterId, setCharacterId] = useState<number>();
  const [palette, setPalette] = useState<PaletteId>(() => {
    if (typeof window === "undefined") return "sakura";
    const saved = window.localStorage.getItem("cos-landing-palette");
    return palettes.some((item) => item.id === saved) ? (saved as PaletteId) : "sakura";
  });
  useEffect(() => { window.localStorage.setItem("cos-landing-palette", palette); }, [palette]);
  useEffect(() => {
    if (!localStorage.getItem("companion_api_token")) return;
    let active = true;
    fetch("/api/v1/character-studio/characters", { credentials: "include" })
      .then(response => response.ok ? response.json() : [])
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
            <LandingCompanionStage characterId={characterId} />
            <p className="cos-landing__visual-caption">Your intelligent guide to the Companion OS experience.</p>
          </div>
        </section>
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
