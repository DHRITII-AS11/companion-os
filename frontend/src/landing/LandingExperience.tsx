import { ArrowRight, BookOpen, BrainCircuit, Code2, Palette, Sparkles } from "lucide-react";
import LandingCompanionStage from "./LandingCompanionStage";

const appHref = "/app#/overview";

const capabilityAreas = [
  { icon: BookOpen, title: "Learn", description: "Build knowledge through guided learning and focused practice." },
  { icon: Code2, title: "Build", description: "Turn technical ideas into projects, tools and working software." },
  { icon: Palette, title: "Create", description: "Shape concepts into creative work and useful outcomes." },
  { icon: BrainCircuit, title: "Explore", description: "Research, connect information and move ideas forward." },
];

export default function LandingExperience() {
  return (
    <div className="cos-landing">
      <a className="cos-landing__skip" href="#cos-main">Skip to content</a>
      <header className="cos-landing__header">
        <a className="cos-landing__brand" href="/" aria-label="Companion OS home">
          <span className="cos-landing__mark" aria-hidden="true"><Sparkles size={18} /></span>
          <span>Companion <b>OS</b></span>
        </a>
        <nav className="cos-landing__nav" aria-label="Main navigation">
          <a href="#cos-platform">Platform</a>
          <a href="#cos-capabilities">Capabilities</a>
          <a href="#cos-about">About</a>
        </nav>
        <a className="cos-landing__login" href={appHref}>Sign in <ArrowRight size={15} /></a>
      </header>

      <main id="cos-main" className="cos-landing__main">
        <section className="cos-landing__hero" aria-labelledby="cos-title">
          <div className="cos-landing__intro cos-landing__intro--hero">
            <p className="cos-eyebrow">A PERSONAL GROWTH OPERATING SYSTEM</p>
            <h1 id="cos-title">One companion.<br /><span>Every possibility.</span></h1>
            <p className="cos-landing__lead">
              A connected space to learn, create, build and move your ideas forward.
              Your workspace stays yours; your next step starts here.
            </p>
            <div className="cos-landing__actions">
              <a className="cos-landing__primary" href={appHref}>Explore Companion OS <ArrowRight size={16} /></a>
              <a className="cos-landing__secondary" href="#cos-platform">Discover the platform</a>
            </div>
            <p className="cos-landing__note">Your connected workspace opens through the existing secure sign-in flow.</p>
          </div>

          <div className="cos-landing__hero-visual">
            <div className="cos-landing__visual-label"><span aria-hidden="true" /> COMPANION · VISUAL PREVIEW</div>
            <div className="cos-landing__visual-orbit" aria-hidden="true" />
            <LandingCompanionStage />
            <p className="cos-landing__visual-caption">An evolving visual identity for your connected workspace.</p>
          </div>
        </section>

        <section id="cos-platform" className="cos-landing__section" aria-labelledby="cos-platform-title">
          <p className="cos-eyebrow">THE PLATFORM</p>
          <h2 id="cos-platform-title">A connected environment for meaningful progress.</h2>
          <p>Learning, intelligence, creative work and personal workflows come together in one evolving workspace.</p>
        </section>

        <section id="cos-capabilities" className="cos-landing__capabilities" aria-labelledby="cos-capabilities-title">
          <div className="cos-landing__capabilities-heading">
            <div>
              <p className="cos-eyebrow">POSSIBILITIES TO EXPLORE</p>
              <h2 id="cos-capabilities-title">One space. Many ways forward.</h2>
              <p>Explore the areas Companion OS brings together. Available tools and workflows depend on your workspace access.</p>
            </div>
            <a className="cos-landing__text-link" href={appHref}>Explore workspace <ArrowRight size={15} /></a>
          </div>
          <div className="cos-landing__capability-grid">
            {capabilityAreas.map(({ icon: Icon, title, description }) => (
              <a className="cos-landing__capability-card" href={appHref} key={title}>
                <span className="cos-landing__capability-icon"><Icon size={20} aria-hidden="true" /></span>
                <span className="cos-landing__capability-title">{title}</span>
                <span className="cos-landing__capability-description">{description}</span>
                <span className="cos-landing__capability-link">Explore <ArrowRight size={13} aria-hidden="true" /></span>
              </a>
            ))}
          </div>
          <p className="cos-landing__note">Capability details are available inside your signed-in workspace.</p>
          <a className="cos-landing__text-link" href="/app#/capabilities">Sign in to explore your capabilities <ArrowRight size={15} /></a>
        </section>

        <section id="cos-about" className="cos-landing__closing" aria-labelledby="cos-about-title">
          <Sparkles size={20} aria-hidden="true" />
          <h2 id="cos-about-title">Make room for what comes next.</h2>
          <a className="cos-landing__primary" href={appHref}>Enter Companion OS <ArrowRight size={16} /></a>
        </section>
      </main>

      <footer className="cos-landing__footer">
        <span>© {new Date().getFullYear()} Companion OS</span>
        <a href={appHref}>Open workspace</a>
      </footer>
    </div>
  );
}
