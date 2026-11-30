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

import { Suspense, lazy } from "react";
import { BrowserRouter, Route, Routes, useNavigate } from "react-router-dom";
import { hi } from "./i18n/hi";
import { SetupScreen } from "./screens/SetupScreen";
import { WelcomeScreen } from "./screens/WelcomeScreen";

const CaseScreen = lazy(() =>
  import("./screens/CaseScreen").then((m) => ({ default: m.CaseScreen }))
);
const DocumentsScreen = lazy(() =>
  import("./screens/DocumentsScreen").then((m) => ({
    default: m.DocumentsScreen,
  }))
);
const DemoScreen = lazy(() =>
  import("./screens/DemoScreen").then((m) => ({ default: m.DemoScreen }))
);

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
      <Suspense
        fallback={
          <main style={{ maxWidth: "420px", margin: "40px auto", padding: "16px", textAlign: "center" }}>
            <p>{hi.mic_processing}</p>
          </main>
        }
      >
        <Routes>
          <Route path="/" element={<WelcomeWithNav />} />
          <Route path="/setup" element={<SetupScreen />} />
          <Route path="/demo" element={<DemoScreen />} />
          <Route path="/case/:id" element={<CaseScreen />} />
          <Route path="/case/:id/documents" element={<DocumentsScreen />} />
          <Route path="*" element={<WelcomeWithNav />} />
        </Routes>
      </Suspense>
    </BrowserRouter>
  );
}
