/**
 * HeirTable — printable legal-heir table + indicative shares (FRONTEND.md §6, FR-060).
 */

import type { HeirResponse } from "../api/client";
import { hi } from "../i18n/hi";

interface Props {
  heirs: HeirResponse;
}

const CLASS_LABEL: Record<string, string> = {
  I: hi.heir_class_i,
  II: hi.heir_class_ii,
  OTHER: hi.heir_class_other,
  UNKNOWN: hi.heir_class_unknown,
  NOT_APPLICABLE: "लागू नहीं",
};

export function HeirTable({ heirs }: Props) {
  const allRows = [...heirs.class_i, ...heirs.other, ...heirs.unknown];

  return (
    <section aria-label={hi.docs_tab_heirs}>
      <div style={{ overflowX: "auto" }}>
        <table
          style={{
            width: "100%",
            borderCollapse: "collapse",
            fontSize: "0.95rem",
            background: "#ffffff",
          }}
        >
          <thead>
            <tr style={{ background: "#eff6ff", textAlign: "left" }}>
              <th style={{ padding: "10px", border: "1px solid #d1d5db" }}>{hi.heir_name}</th>
              <th style={{ padding: "10px", border: "1px solid #d1d5db" }}>{hi.heir_relation}</th>
              <th style={{ padding: "10px", border: "1px solid #d1d5db" }}>{hi.heir_alive}</th>
              <th style={{ padding: "10px", border: "1px solid #d1d5db" }}>{hi.heir_class}</th>
              <th style={{ padding: "10px", border: "1px solid #d1d5db" }}>टिप्पणी</th>
            </tr>
          </thead>
          <tbody>
            {allRows.map((p) => (
              <tr key={p.local_id}>
                <td style={{ padding: "10px", border: "1px solid #d1d5db", fontWeight: 600 }}>
                  {p.name ?? "नाम अज्ञात"}
                </td>
                <td style={{ padding: "10px", border: "1px solid #d1d5db" }}>
                  {(p as unknown as { relation_hi?: string }).relation_hi ?? p.relation_label_hi}
                </td>
                <td style={{ padding: "10px", border: "1px solid #d1d5db" }}>
                  {p.alive === true
                    ? `✓ ${hi.heir_alive_yes}`
                    : p.alive === false
                      ? `✕ ${hi.heir_alive_no}`
                      : `? ${hi.heir_alive_unknown}`}
                </td>
                <td style={{ padding: "10px", border: "1px solid #d1d5db" }}>
                  {CLASS_LABEL[p.heir_class] ?? p.heir_class}
                </td>
                <td style={{ padding: "10px", border: "1px solid #d1d5db" }}>
                  {p.flagged ? `⚠ ${hi.heir_flagged}` : p.heir_reason_hi}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {!heirs.class_ii.applicable && (
        <p style={{ marginTop: "10px", fontSize: "0.9rem", color: "#4b5563" }}>
          ℹ️ {heirs.class_ii.note_hi}
        </p>
      )}

      {heirs.indicative_shares.enabled && heirs.indicative_shares.shares && (
        <div
          style={{
            marginTop: "14px",
            padding: "12px",
            background: "#f9fafb",
            border: "1px solid #d1d5db",
            borderRadius: "8px",
          }}
        >
          <p style={{ fontWeight: 600, marginBottom: "6px" }}>{hi.shares_indicative}</p>
          <p style={{ fontSize: "0.85rem", color: "#6b7280", marginBottom: "8px" }}>
            {hi.shares_note}
          </p>
          <ul style={{ paddingLeft: "18px", fontSize: "0.95rem" }}>
            {Object.entries(heirs.indicative_shares.shares).map(([lid, share]) => {
              const person = allRows.find((r) => r.local_id === lid);
              return (
                <li key={lid}>
                  {person?.name ?? lid}: <strong>{share}</strong>
                </li>
              );
            })}
          </ul>
        </div>
      )}
    </section>
  );
}
