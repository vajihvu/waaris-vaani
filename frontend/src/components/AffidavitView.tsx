/**
 * AffidavitView — print-ready Hindi draft affidavit with verification banner (FR-062).
 */

import { hi } from "../i18n/hi";

interface Props {
  text: string;
}

export function AffidavitView({ text }: Props) {
  return (
    <section aria-label={hi.affidavit_title}>
      <h2 style={{ fontSize: "1.2rem", marginBottom: "10px" }}>{hi.affidavit_title}</h2>
      <pre
        style={{
          whiteSpace: "pre-wrap",
          fontFamily: "inherit",
          background: "#f9fafb",
          border: "1px solid #d1d5db",
          borderRadius: "8px",
          padding: "16px",
          fontSize: "0.98rem",
          lineHeight: 1.7,
        }}
      >
        {text}
      </pre>
    </section>
  );
}
