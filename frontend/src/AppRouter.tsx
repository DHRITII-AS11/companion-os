import App from "./App";
import AuthGate from "./AuthGate";
import LandingExperience from "./landing/LandingExperience";

function isWorkspaceLocation() {
  const path = window.location.pathname.replace(/\/+$/, "") || "/";
  // Preserve existing hash-based workspace deep links during the route migration.
  return path === "/app" || path.startsWith("/app/") || window.location.hash.startsWith("#/");
}

export default function AppRouter() {
  if (!isWorkspaceLocation()) return <LandingExperience />;
  return <AuthGate><App /></AuthGate>;
}
