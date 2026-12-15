import { createRoot } from "react-dom/client";
import { CapabilityCard } from "./CapabilityCard";
import { CapabilityExplorer } from "./CapabilityExplorer";
import type { CapabilityCardModel } from "./types";
import "./capabilityCards.css";

function fixtureCapability(availability: CapabilityCardModel["availability"] = "available"): CapabilityCardModel {
  return {
    id: "test.research",
    version: "1.0.0",
    title: "Research Assistant",
    summary: "Find and organize reliable sources for a research task.",
    category: "research",
    tags: ["papers", "sources"],
    visibility: "public",
    accessRequirement: "guest",
    availability,
    riskTier: "unknown",
    maturity: {
      implemented: "unknown",
      integrated: "unknown",
      tested: "unknown",
      publiclyDiscoverable: true,
      guestEligible: true,
    },
    destination: null,
    previewAvailable: false,
    confirmationRequired: false,
    intentHints: ["research"],
    status: null,
  };
}

function mountRoot(mountId: string) {
  const mount = document.getElementById(mountId);
  if (!mount) throw new Error("Capability test mount is missing");
  return createRoot(mount);
}

export function mountCapabilityCard(mountId: string, availability: CapabilityCardModel["availability"], withAction: boolean) {
  const root = mountRoot(mountId);
  root.render(
    <CapabilityCard
      capability={fixtureCapability(availability)}
      onSelect={withAction ? () => {
        const current = Number(document.body.dataset.capabilityActionCount ?? "0");
        document.body.dataset.capabilityActionCount = String(current + 1);
      } : undefined}
    />,
  );
  return () => root.unmount();
}

export function mountCapabilityExplorer(mountId: string) {
  const root = mountRoot(mountId);
  root.render(<CapabilityExplorer capabilities={[fixtureCapability()]} featuredIds={["test.research"]} />);
  return () => root.unmount();
}
