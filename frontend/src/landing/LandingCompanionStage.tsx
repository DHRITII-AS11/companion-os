import { useEffect, useRef, useState } from "react";
import Companion3D from "../components/Companion3D";

/**
 * Landing-only presentation adapter for the existing Companion3D renderer.
 * The renderer itself remains owned by WS-01 and is deliberately not forked.
 */
export default function LandingCompanionStage() {
  const host = useRef<HTMLDivElement>(null);
  const [reducedMotion, setReducedMotion] = useState(
    () => typeof window !== "undefined" && window.matchMedia("(prefers-reduced-motion: reduce)").matches
  );
  const [isNearViewport, setIsNearViewport] = useState(false);

  useEffect(() => {
    const media = window.matchMedia("(prefers-reduced-motion: reduce)");
    const updateMotionPreference = () => setReducedMotion(media.matches);
    updateMotionPreference();
    media.addEventListener?.("change", updateMotionPreference);
    return () => media.removeEventListener?.("change", updateMotionPreference);
  }, []);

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

  return (
    <div
      ref={host}
      className="cos-landing__companion-stage"
      data-testid="landing-companion-preview"
      role="region"
      aria-label="Companion visual preview"
    >
      {reducedMotion ? (
        <div
          className="cos-landing__companion-static"
          role="img"
          aria-label="Static Companion preview shown because reduced motion is enabled"
        >
          <span aria-hidden="true">✧</span>
          <strong>Companion OS</strong>
          <small>Static visual mode · motion preference respected</small>
        </div>
      ) : isNearViewport ? (
        <Companion3D />
      ) : (
        <div className="cos-landing__companion-loading" aria-hidden="true" />
      )}
    </div>
  );
}
