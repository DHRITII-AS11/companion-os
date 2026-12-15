import type { CapabilityCardModel } from "./types";
import { buildCapabilityDetails } from "./capabilityDetails";

export function CapabilityDetailsPanel({
  capability,
  onClose,
}: {
  capability: CapabilityCardModel;
  onClose: () => void;
}) {
  const details = buildCapabilityDetails(capability);

  return (
    <section className="cos-capability-details" aria-labelledby="cos-capability-details-title" data-testid="capability-details">
      <div className="cos-capability-details__header">
        <div>
          <p className="cos-capability-details__eyebrow">Capability details</p>
          <h2 id="cos-capability-details-title">{details.title}</h2>
        </div>
        <button type="button" onClick={onClose} aria-label="Close capability details">Close</button>
      </div>
      <p>{details.summary}</p>
      <dl className="cos-capability-details__metadata">
        <div><dt>Availability</dt><dd>{details.availability}</dd></div>
        <div><dt>Access</dt><dd>{details.accessLabel}</dd></div>
        {details.riskLabel && <div><dt>Risk</dt><dd>{details.riskLabel}</dd></div>}
        <div><dt>Confirmation</dt><dd>{details.confirmationRequired ? "Required by owning module" : "Not indicated"}</dd></div>
      </dl>
      <div className="cos-capability-details__preview" aria-live="polite">
        <h3>Preview</h3>
        {details.preview === "metadata-only"
          ? <p>No verified preview is available. Showing capability metadata only.</p>
          : <p>A preview is indicated in the registry. Preview content must be rendered by the owning module.</p>}
      </div>
      {details.destination && <a className="cos-capability-details__destination" href={details.destination}>Open capability</a>}
    </section>
  );
}
