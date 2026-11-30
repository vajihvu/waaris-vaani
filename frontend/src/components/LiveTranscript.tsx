/**
 * LiveTranscript — shows final + interim speech text (FRONTEND.md §6, §9).
 */

interface Props {
  interim: string;
  finalText: string;
}

export function LiveTranscript({ interim, finalText }: Props) {
  if (!interim && !finalText) return null;

  return (
    <div
      role="region"
      aria-live="polite"
      aria-label="सुना गया पाठ"
      style={{
        background: "#f9fafb",
        border: "1px solid #e5e7eb",
        borderRadius: "8px",
        padding: "14px",
        marginTop: "14px",
        minHeight: "64px",
        fontSize: "1.05rem",
        lineHeight: 1.6,
      }}
    >
      {finalText && <span style={{ color: "#111827" }}>{finalText} </span>}
      {interim && <span style={{ color: "#6b7280" }}>{interim}</span>}
    </div>
  );
}
