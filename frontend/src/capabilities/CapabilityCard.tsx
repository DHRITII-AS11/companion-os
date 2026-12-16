import type { CapabilityCardModel } from "./types";
import "./capabilityCards.css";

export type CapabilityCardProps = {
  capability: CapabilityCardModel;
  onSelect?: (capability: CapabilityCardModel) => void;
};

function accessLabel(requirement: CapabilityCardModel["accessRequirement"]): string {
  switch (requirement) {
    case "guest": return "Guest access";
    case "authenticated": return "Sign-in required";
    case "role": return "Role required";
    case "consent": return "Consent required";
    default: return "Access details unavailable";
  }
}

function availabilityLabel(availability: CapabilityCardModel["availability"]): string {
  switch (availability) {
    case "available": return "Available";
    case "limited": return "Limited availability";
    default: return "Unavailable";
  }
}

/** Read-only card renderer. It never grants access or executes a capability. */
export function CapabilityCard({ capability, onSelect }: CapabilityCardProps) {
  const selectable = Boolean(onSelect) && capability.availability !== "unavailable";
  const maturityLabels = [
    capability.maturity.implemented === true ? "Implemented" : null,
    capability.maturity.integrated === true ? "Integrated" : null,
    capability.maturity.tested === true ? "Tested" : null,
  ].filter((label): label is string => label !== null);

  return (
    <article
      className="cos-capability-card"
      data-capability-id={capability.id}
      data-availability={capability.availability}
    >
      <div className="cos-capability-card__topline">
        <span className="cos-capability-card__category">{capability.category}</span>
        <span className={`cos-capability-card__availability cos-capability-card__availability--${capability.availability}`}>
          {availabilityLabel(capability.availability)}
        </span>
      </div>

      <div className="cos-capability-card__body">
        <h3 className="cos-capability-card__title">{capability.title}</h3>
        <p className="cos-capability-card__summary">{capability.summary}</p>
      </div>

      {capability.tags.length > 0 && (
        <ul className="cos-capability-card__tags" aria-label="Capability tags">
          {capability.tags.map((tag) => <li key={tag}>{tag}</li>)}
        </ul>
      )}

      <div className="cos-capability-card__metadata">
        <span>{accessLabel(capability.accessRequirement)}</span>
        {capability.riskTier !== "unknown" && <span>Risk {capability.riskTier}</span>}
        {capability.confirmationRequired && <span>Confirmation required</span>}
        {maturityLabels.length > 0 && (
          <span aria-label={`Verified maturity: ${maturityLabels.join(", ")}`}>
            {maturityLabels.join(" · ")}
          </span>
        )}
      </div>

      {capability.status && (
        <p className="cos-capability-card__status" aria-label="Reported capability status">
          <span className="cos-capability-card__status-dot" aria-hidden="true" />
          <span>{capability.status.state}</span>
          <time dateTime={capability.status.updatedAt}>
            Updated {new Date(capability.status.updatedAt).toLocaleString()}
          </time>
        </p>
      )}

      {selectable && (
        <button
          className="cos-capability-card__action"
          type="button"
          onClick={() => onSelect?.(capability)}
          aria-label={`Open ${capability.title}`}
        >
          Explore capability <span aria-hidden="true">→</span>
        </button>
      )}
    </article>
  );
}

export function CapabilityCardGrid({ children }: { children: React.ReactNode }) {
  return <div className="cos-capability-grid">{children}</div>;
}

/** Static loading placeholder; no fake progress or animated completion state. */
export function CapabilityCardSkeleton() {
  return (
    <div className="cos-capability-card cos-capability-card--skeleton" aria-hidden="true">
      <span className="cos-capability-skeleton__line cos-capability-skeleton__line--short" />
      <span className="cos-capability-skeleton__line cos-capability-skeleton__line--title" />
      <span className="cos-capability-skeleton__line" />
      <span className="cos-capability-skeleton__line cos-capability-skeleton__line--medium" />
      <span className="cos-capability-skeleton__line cos-capability-skeleton__line--footer" />
    </div>
  );
}
