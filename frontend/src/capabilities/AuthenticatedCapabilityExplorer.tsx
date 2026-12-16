import { useCallback, useEffect, useState } from "react";
import { api } from "../api";
import { CapabilityExplorer } from "./CapabilityExplorer";
import { normalizeLandingCatalogueForActor } from "./capabilityAudience";
import type { CapabilityCardModel } from "./types";

type CatalogueEnvelope = {
  data: { items: unknown };
  meta: { api_version: string; request_id: string; served_at: string };
};

/**
 * Authenticated workspace adapter. This component is mounted only inside
 * App -> AuthGate. The backend resolves the principal from the bearer token;
 * no actor/audience value is accepted from URL, query, storage or card data.
 */
export default function AuthenticatedCapabilityExplorer() {
  const [items, setItems] = useState<CapabilityCardModel[] | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [signInRequired, setSignInRequired] = useState(false);

  const load = useCallback(async (signal?: AbortSignal) => {
    setLoading(true);
    setError(null);
    setSignInRequired(false);
    try {
      const response = await api.get<unknown>("/api/v1/landing/capabilities", { signal });
      if (!response || typeof response !== "object" || Array.isArray(response)) {
        throw new Error("The capability service returned an invalid response.");
      }
      const envelope = response as Partial<CatalogueEnvelope>;
      if (
        !envelope.data || typeof envelope.data !== "object" || Array.isArray(envelope.data) ||
        !envelope.meta || typeof envelope.meta !== "object" ||
        envelope.meta.api_version !== "1.0" ||
        typeof envelope.meta.request_id !== "string" ||
        typeof envelope.meta.served_at !== "string"
      ) {
        throw new Error("The capability service returned an invalid response.");
      }
      const normalized = normalizeLandingCatalogueForActor(envelope.data.items, "principal");
      if (!normalized) throw new Error("The capability catalogue contains malformed data.");
      setItems(normalized);
    } catch (cause: any) {
      if (cause?.name === "AbortError" || cause?.message === "Request cancelled.") return;
      setItems(null);
      setSignInRequired(cause?.status === 401 || cause?.status === 403);
      setError(cause?.message || "Capabilities could not be loaded. Try again.");
    } finally {
      if (!signal?.aborted) setLoading(false);
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void load(controller.signal);
    return () => controller.abort();
  }, [load]);

  return (
    <section className="capability-workspace" aria-labelledby="capability-workspace-title" data-testid="authenticated-capability-explorer">
      <header className="surface-card" style={{ marginBottom: 16 }}>
        <div className="eyebrow">YOUR WORKSPACE · DISCOVERY</div>
        <h2 id="capability-workspace-title">Capability explorer</h2>
        <p>Browse the capabilities made available to your signed-in workspace. Discovery is informational; authorization is always enforced by the backend.</p>
      </header>

      {loading && (
        <div className="surface-card" role="status" aria-live="polite" data-testid="capability-loading">
          Loading your workspace capabilities…
        </div>
      )}

      {!loading && error && (
        <div className="surface-card" role="alert" data-testid="capability-error">
          <h3>{signInRequired ? "Sign-in required" : "Capabilities unavailable"}</h3>
          <p>{signInRequired ? "Your session could not be verified. Sign in again to view workspace capabilities." : error}</p>
          {signInRequired
            ? <a className="primary-button" href="/app#/overview">Return to sign in</a>
            : <button className="secondary-button" type="button" onClick={() => void load()}>Try again</button>}
        </div>
      )}

      {!loading && !error && items && items.length === 0 && (
        <div className="surface-card" role="status" data-testid="capability-empty">
          <h3>No capabilities are currently available</h3>
          <p>Your workspace catalogue is empty or capability discovery has not been enabled for this environment. No guest or public capability access is implied.</p>
        </div>
      )}

      {!loading && !error && items && items.length > 0 && (
        <CapabilityExplorer capabilities={items} initialView="all" />
      )}
    </section>
  );
}
