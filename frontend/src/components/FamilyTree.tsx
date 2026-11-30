/**
 * FamilyTree — deterministic SVG family tree + narrow-screen vertical list (FRONTEND.md §6).
 *
 * Colour is NEVER the only signal:
 * - Alive = green + ✓
 * - Deceased = grey + ✕
 * - Flagged = yellow + ⚠
 */

import type { Person, TreeEdge, TreeNode } from "../api/client";

interface Props {
  nodes: TreeNode[];
  edges: TreeEdge[];
  persons: Person[];
}

const CARD_W = 140;
const CARD_H = 64;
const GAP_X = 165;
const GAP_Y = 96;

export function FamilyTree({ nodes, edges, persons }: Props) {
  const personById = new Map(persons.map((p) => [p.local_id, p]));

  if (nodes.length === 0) return null;

  const xs = nodes.map((n) => n.x * GAP_X);
  const ys = nodes.map((n) => n.y * GAP_Y);
  const minX = Math.min(...xs) - CARD_W / 2 - 20;
  const maxX = Math.max(...xs) + CARD_W / 2 + 20;
  const minY = Math.min(...ys) - 20;
  const maxY = Math.max(...ys) + CARD_H + 20;
  const width = Math.max(320, maxX - minX);
  const height = Math.max(200, maxY - minY);

  const posMap = new Map(
    nodes.map((n) => [n.id, { cx: n.x * GAP_X, cy: n.y * GAP_Y + CARD_H / 2 }])
  );

  return (
    <section aria-label="परिवार का वृक्ष">
      {/* SVG view (hidden below 400px width; vertical list below serves narrow screens) */}
      <div
        className="tree-svg-wrap"
        style={{
          overflowX: "auto",
          background: "#f9fafb",
          border: "1px solid #e5e7eb",
          borderRadius: "10px",
          padding: "8px",
        }}
      >
        <svg
          viewBox={`${minX} ${minY} ${width} ${height}`}
          style={{ width: "100%", minWidth: `${Math.min(width, 460)}px`, height: "auto" }}
          role="img"
          aria-label="परिवार के सदस्यों का वृक्ष"
        >
          {/* Edges */}
          {edges.map((e, idx) => {
            const from = posMap.get(e.from);
            const to = posMap.get(e.to);
            if (!from || !to) return null;
            return (
              <line
                key={idx}
                x1={from.cx}
                y1={from.cy}
                x2={to.cx}
                y2={to.cy}
                stroke="#9ca3af"
                strokeWidth={2}
                strokeDasharray={e.type === "spouse" ? "5,4" : undefined}
              />
            );
          })}

          {/* Nodes */}
          {nodes.map((n) => {
            const p = personById.get(n.id);
            const isDeceasedNode = n.kind === "deceased" || n.alive === false;
            const isFlagged = Boolean(p?.flagged);
            const fill = isDeceasedNode
              ? "#f3f4f6"
              : isFlagged
                ? "#fef3c7"
                : "#dcfce7";
            const stroke = isDeceasedNode
              ? "#6b7280"
              : isFlagged
                ? "#d97706"
                : "#16a34a";
            const icon = isDeceasedNode ? "✕" : isFlagged ? "⚠" : "✓";

            const rx = n.x * GAP_X - CARD_W / 2;
            const ry = n.y * GAP_Y;
            const subLabel =
              n.kind === "deceased"
                ? "मृतक"
                : p?.relation_label_hi ?? n.kind;
            const orderTag =
              p?.age_order === "younger"
                ? " (छोटा)"
                : p?.age_order === "elder"
                  ? " (बड़ा)"
                  : "";

            return (
              <g key={n.id} transform={`translate(${rx}, ${ry})`}>
                <rect
                  width={CARD_W}
                  height={CARD_H}
                  rx={10}
                  fill={fill}
                  stroke={stroke}
                  strokeWidth={2}
                />
                <text
                  x={12}
                  y={26}
                  fontSize="14"
                  fontWeight="700"
                  fill="#111827"
                >
                  {icon} {n.label}
                </text>
                <text x={12} y={48} fontSize="12" fill="#374151">
                  {subLabel}
                  {orderTag}
                </text>
              </g>
            );
          })}
        </svg>
      </div>

      {/* Accessible vertical summary list for narrow screens / screen readers */}
      <ul
        style={{
          listStyle: "none",
          display: "flex",
          flexDirection: "column",
          gap: "8px",
          marginTop: "12px",
        }}
      >
        {persons.map((p) => {
          const statusIcon =
            p.alive === false ? "✕ नहीं रहे" : p.flagged ? "⚠ जाँचें" : "✓ जीवित";
          const orderText =
            p.age_order === "younger"
              ? " • छोटा"
              : p.age_order === "elder"
                ? " • बड़ा"
                : "";
          return (
            <li
              key={p.local_id}
              style={{
                padding: "10px 12px",
                borderRadius: "8px",
                background: p.alive === false ? "#f3f4f6" : p.flagged ? "#fef3c7" : "#f0fdf4",
                border: "1px solid #d1d5db",
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                fontSize: "0.95rem",
              }}
            >
              <span>
                <strong>{p.name ?? "नाम अज्ञात"}</strong> — {p.relation_label_hi}
                {orderText}
                {p.residence ? ` (${p.residence})` : ""}
              </span>
              <span style={{ fontWeight: 600 }}>{statusIcon}</span>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
