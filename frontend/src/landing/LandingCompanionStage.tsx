import { useEffect, useRef, useState } from "react";
import Companion3D from "../components/Companion3D";

/**
 * Landing-only presentation adapter for the existing Companion3D renderer.
 * The renderer itself remains owned by WS-01 and is deliberately not forked.
 */
export default function LandingCompanionStage({ characterId, speechEventTarget }: { characterId?: number; speechEventTarget?: EventTarget }) {
  const host = useRef<HTMLDivElement>(null);
  const [isNearViewport, setIsNearViewport] = useState(false);

  useEffect(() => {
    const element = host.current;
    if (!element) return;
    if (!("IntersectionObserver" in window)) {
      setIsNearViewport(true);
      return;
    }

    const observer = new IntersectionObserver(
      (entries) => {
        if (entries.some((entry) => entry.isIntersecting)) {
          setIsNearViewport(true);
          observer.disconnect();
        }
      },
      { rootMargin: "140px" }
    );
    observer.observe(element);
    return () => observer.disconnect();
  }, []);

  // Add landing-context semantics without changing the shared renderer.
  // Its workspace fallback mentions chat, which is not exposed on this public page.
  useEffect(() => {
    if (!isNearViewport) return;
    const element = host.current;
    if (!element) return;

    const adaptRenderer = () => {
      const viewport = element.querySelector<HTMLElement>(".avatar-stage");
      if (!viewport) return;
      viewport.setAttribute("role", "img");
      if (viewport.classList.contains("avatar-stage-fallback")) {
        viewport.setAttribute("aria-label", "3D Companion preview is unavailable in this browser.");
        const fallbackMessage = "3D preview unavailable in this browser.";
        if (viewport.textContent !== fallbackMessage) viewport.textContent = fallbackMessage;
      } else {
        viewport.setAttribute("aria-label", "Animated 3D Companion visual preview.");
      }
    };

    adaptRenderer();
    const observer = new MutationObserver(adaptRenderer);
    observer.observe(element, { childList: true, subtree: true, attributes: true, attributeFilter: ["class"] });
    return () => observer.disconnect();
  }, [isNearViewport]);

  return (
    <div
      ref={host}
      className="cos-landing__companion-stage"
      data-testid="landing-companion-preview"
      role="region"
      aria-label="Companion visual preview"
    >
      {isNearViewport ? (
        <Companion3D characterId={characterId} speechEventTarget={speechEventTarget} />
      ) : (
        <div className="cos-landing__companion-loading" aria-hidden="true" />
      )}
    </div>
  );
}
