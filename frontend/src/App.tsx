/**
 * App.tsx — root component with routing.
 *
 * Routes:
 *   /                        → WelcomeScreen (consent)
 *   /case/:id                → CaseScreen (narrate → review → questions)  [Phase 5]
 *   /case/:id/documents      → DocumentsScreen                            [Phase 6]
 *
 * Case ID is stored in localStorage so a refresh resumes from /case/:id.
 */

import { BrowserRouter, Routes, Route, useNavigate } from "react-router-dom";
import { WelcomeScreen } from "./screens/WelcomeScreen";
import { hi } from "./i18n/hi";

// ---- Placeholder screens (replaced in Phases 5 & 6) ------------------

function CasePlaceholder() {
  return (
    <main
      style={{
        maxWidth: "420px",
        margin: "40px auto",
        padding: "24px 16px",
        textAlign: "center",
      }}
    >
      <h2 style={{ fontSize: "1.5rem", marginBottom: "16px" }}>
        {hi.app_name}
      </h2>
      <p style={{ color: "#6b7280", fontSize: "1rem" }}>
        केस फ़्लो Phase 5 में तैयार होगा।
      </p>
    </main>
  );
}

// ---- Welcome with navigation ------------------------------------------

function WelcomeWithNav() {
  const navigate = useNavigate();

  function handleConsent() {
    // Phase 5: create case via API and navigate to /case/:id
    // For Phase 1, navigate to a placeholder
    navigate("/case/demo");
  }

  return <WelcomeScreen onConsent={handleConsent} />;
}

// ---- Root ----------------------------------------------------------------

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<WelcomeWithNav />} />
        <Route path="/case/:id" element={<CasePlaceholder />} />
        <Route path="/case/:id/documents" element={<CasePlaceholder />} />
        {/* Catch-all → back to welcome */}
        <Route path="*" element={<WelcomeWithNav />} />
      </Routes>
    </BrowserRouter>
  );
}
