/**
 * App.tsx — root component with routing.
 *
 * Routes:
 *   /                    → WelcomeScreen (consent)
 *   /setup               → SetupScreen (speaker relation + deceased name)
 *   /case/:id            → CaseScreen (narrate → review → questions / escalation)
 *   /case/:id/documents  → DocumentsScreen (heir table, checklist, affidavit)
 *
 * Note: /case/:id/documents is a client-side React Router route;
 * backend API endpoints live under /api/cases/:id/*.
 */

import { BrowserRouter, Route, Routes, useNavigate } from "react-router-dom";
import { CaseScreen } from "./screens/CaseScreen";
import { DocumentsScreen } from "./screens/DocumentsScreen";
import { SetupScreen } from "./screens/SetupScreen";
import { WelcomeScreen } from "./screens/WelcomeScreen";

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
        <Route path="/case/:id/documents" element={<DocumentsScreen />} />
        <Route path="*" element={<WelcomeWithNav />} />
      </Routes>
    </BrowserRouter>
  );
}
