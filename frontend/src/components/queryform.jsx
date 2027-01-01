import React from "react";
import {
  ArrowRight,
  LoaderCircle,
  MessageCircleQuestion,
  X,
} from "lucide-react";

export default function QueryForm({ input, question, setQuestion, busy, ask }) {
  return (
    <form
      className="card query"
      onSubmit={(e) => {
        e.preventDefault();
        ask(question);
      }}
    >
      <h2>
        <MessageCircleQuestion />
        <label htmlFor="question">Ask a question</label>
      </h2>
      <div className="entry">
        <textarea
          rows={1}
          ref={input}
          onKeyDown={(e) => {
            if (
              e.key === "Enter" &&
              !e.shiftKey &&
              !e.nativeEvent.isComposing
            ) {
              e.preventDefault();
              ask(question);
            }
          }}
          id="question"
          placeholder="Ask about this document…"
          maxLength={500}
          disabled={!!busy}
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
        />
        {question && (
          <button
            type="button"
            disabled={!!busy}
            className="icon clear"
            aria-label="Clear question"
            onClick={() => {
              setQuestion("");
              input.current.focus();
            }}
          >
            <X />
          </button>
        )}
        <button className="ask" disabled={!!busy || !question.trim()}>
          {busy === "query" ? (
            <LoaderCircle className="spin" />
          ) : (
            <>
              Ask <ArrowRight size={18} />
            </>
          )}
        </button>
      </div>
    </form>
  );
}
