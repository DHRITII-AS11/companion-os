import App from "./App";
import AuthGate from "./AuthGate";
import LandingExperience from "./landing/LandingExperience";

function isWorkspaceLocation() {
  const path = window.location.pathname.replace(/\/+$/, "") || "/";
  // Preserve existing hash-based workspace deep links during the route migration.
  return path === "/app" || path.startsWith("/app/") || Boolean(window.location.hash);
}

export default function AppRouter() {
  if (!isWorkspaceLocation()) return <LandingExperience />;
  return <AuthGate><App /></AuthGate>;
}
