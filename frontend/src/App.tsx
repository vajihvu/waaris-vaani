/**
 * App.tsx — root component with routing.
 *
 * Routes:
 *   /                    → WelcomeScreen (consent)
 *   /setup               → SetupScreen (speaker relation + deceased name)
 *   /case/:id            → CaseScreen (narrate → review → questions / escalation)
 *   /case/:id/documents  → Documents view (completed in Phase 6)
 *
 * Note: /case/:id/documents is a client-side React Router route;
 * backend API endpoints live under /api/cases/:id/*.
 */

import { BrowserRouter, Route, Routes, useNavigate } from "react-router-dom";
import { CaseScreen } from "./screens/CaseScreen";
import { SetupScreen } from "./screens/SetupScreen";
import { WelcomeScreen } from "./screens/WelcomeScreen";
import { hi } from "./i18n/hi";

function DocumentsPlaceholder() {
  const navigate = useNavigate();
  return (
    <main style={{ maxWidth: "460px", margin: "40px auto", padding: "16px", textAlign: "center" }}>
      <h1 style={{ fontSize: "1.6rem", marginBottom: "12px" }}>{hi.docs_title}</h1>
      <p style={{ color: "#374151", marginBottom: "16px" }}>{hi.verify_banner}</p>
      <button
        type="button"
        onClick={() => navigate("/")}
        style={{ background: "#1d4ed8", color: "#ffffff", padding: "12px 20px" }}
      >
        मुख्य पृष्ठ पर जाएँ
      </button>
    </main>
  );
}

function WelcomeWithNav() {
  const navigate = useNavigate();

  function handleConsent() {
    navigate("/setup");
  }

  return <WelcomeScreen onConsent={handleConsent} />;
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<WelcomeWithNav />} />
        <Route path="/setup" element={<SetupScreen />} />
        <Route path="/case/:id" element={<CaseScreen />} />
        <Route path="/case/:id/documents" element={<DocumentsPlaceholder />} />
        <Route path="*" element={<WelcomeWithNav />} />
      </Routes>
    </BrowserRouter>
  );
}
