/**
 * QuestionCard — displays and speaks one clarifying question at a time (FRONTEND.md §2, §6).
 */

import { useState } from "react";
import type { Question } from "../api/client";
import { hi } from "../i18n/hi";

interface Props {
  question: Question;
  disabled?: boolean;
  onAnswer: (answer: string) => void;
}

export function QuestionCard({ question, disabled = false, onAnswer }: Props) {
  const [text, setText] = useState("");

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!text.trim()) return;
    onAnswer(text.trim());
    setText("");
  }

  return (
    <section
      aria-label={hi.question_title}
      style={{
        background: "#fef3c7",
        border: "2px solid #f59e0b",
        borderRadius: "10px",
        padding: "16px",
        marginTop: "14px",
      }}
    >
      <p style={{ fontSize: "0.9rem", fontWeight: 700, color: "#92400e", marginBottom: "6px" }}>
        ❓ {hi.question_title}
      </p>
      <p style={{ fontSize: "1.15rem", fontWeight: 600, color: "#111827", marginBottom: "12px" }}>
        {question.text_hi}
      </p>

      {question.options.length > 0 && (
        <div style={{ display: "flex", flexWrap: "wrap", gap: "8px", marginBottom: "10px" }}>
          {question.options.map((opt) => (
            <button
              key={opt.value}
              type="button"
              disabled={disabled}
              onClick={() => onAnswer(opt.value)}
              style={{
                background: "#1d4ed8",
                color: "#ffffff",
                padding: "10px 16px",
                fontWeight: 600,
              }}
            >
              {opt.label_hi}
            </button>
          ))}
        </div>
      )}

      {question.options.length === 0 && (
        <form onSubmit={handleSubmit} style={{ display: "flex", gap: "8px" }}>
          <label htmlFor="question-answer-input" className="sr-only">
            {question.text_hi}
          </label>
          <input
            id="question-answer-input"
            type="text"
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="जवाब लिखें…"
            disabled={disabled}
            style={{
              flex: 1,
              padding: "10px 12px",
              fontSize: "1rem",
              borderRadius: "8px",
              border: "1px solid #d97706",
            }}
          />
          <button
            type="submit"
            disabled={disabled || !text.trim()}
            style={{
              background: "#1d4ed8",
              color: "#ffffff",
              padding: "10px 16px",
              fontWeight: 600,
            }}
          >
            {hi.type_submit}
          </button>
        </form>
      )}
    </section>
  );
}
