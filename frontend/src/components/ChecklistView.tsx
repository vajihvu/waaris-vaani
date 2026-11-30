/**
 * ChecklistView — interactive document checklist for the operator (FR-061).
 */

import { useState } from "react";
import type { ChecklistItem } from "../api/client";
import { hi } from "../i18n/hi";

interface Props {
  items: ChecklistItem[];
}

export function ChecklistView({ items }: Props) {
  const [checked, setChecked] = useState<Record<string, boolean>>({});

  function toggle(id: string) {
    setChecked((prev) => ({ ...prev, [id]: !prev[id] }));
  }

  return (
    <section aria-label={hi.checklist_title}>
      <h2 style={{ fontSize: "1.2rem", marginBottom: "10px" }}>{hi.checklist_title}</h2>
      <ul style={{ listStyle: "none", display: "flex", flexDirection: "column", gap: "8px" }}>
        {items.map((item) => {
          const isDone = Boolean(checked[item.id]);
          return (
            <li
              key={item.id}
              style={{
                background: isDone ? "#f0fdf4" : "#f9fafb",
                border: "1px solid #d1d5db",
                borderRadius: "8px",
                padding: "10px 12px",
              }}
            >
              <label
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: "12px",
                  cursor: "pointer",
                  minHeight: "36px",
                }}
              >
                <input
                  type="checkbox"
                  checked={isDone}
                  onChange={() => toggle(item.id)}
                  style={{ width: "22px", height: "22px", flexShrink: 0 }}
                />
                <span style={{ textDecoration: isDone ? "line-through" : "none" }}>
                  {item.text_hi}
                  {item.required ? " *" : ""}
                </span>
              </label>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
