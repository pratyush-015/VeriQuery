import React, { useState, useEffect } from "react";
import {
  BookOpen,
  Check,
  ChevronDown,
  CircleCheck,
  Copy,
  FileText,
  Info,
  LoaderCircle,
  Quote,
  Search,
  SearchX,
} from "lucide-react";
import ClauseHighlighter from "./ClauseHighlighter";

function CopyAnswer({ answer }) {
  const [label, setLabel] = useState("Copy answer");
  useEffect(() => {
    if (label === "Copy answer") return;
    const timer = setTimeout(() => setLabel("Copy answer"), 2200);
    return () => clearTimeout(timer);
  }, [label]);
  return (
    <button
      className="icon copy"
      aria-label={label}
      title={label}
      onClick={async () => {
        try {
          await navigator.clipboard.writeText(answer);
          setLabel("Copied");
        } catch {
          setLabel("Select the text to copy");
        }
      }}
    >
      {label === "Copied" ? <Check /> : <Copy />}
      {label !== "Copy answer" && <span role="status">{label}</span>}
    </button>
  );
}

function Passage({ passage: p, rank, preview }) {
  const [open, setOpen] = useState(!!p.highlight || rank === 1);
  const title = p.title || "Passage " + p.passage;
  return (
    <article className={"passage" + (p.highlight ? " match" : "")}>
      <button
        aria-expanded={open}
        className="summary"
        onClick={() => setOpen(!open)}
      >
        <span className="rank">{rank}</span>
        <span className="identity">
          <strong>{title}</strong>
          {p.page && <small>Page {p.page}</small>}
        </span>
        <span className="similarity">
          <span className="track">
            <span style={{ width: Math.max(p.cosine, 0) * 100 + "%" }} />
          </span>
          {p.cosine.toFixed(2)}
        </span>
        <ChevronDown size={17} className={open ? "up" : ""} />
      </button>
      {open && (
        <div className="excerpt">
          <p>
            <ClauseHighlighter {...p} />
          </p>
          <button className="link" onClick={() => preview(p.passage)}>
            <FileText size={14} />
            View in document
          </button>
        </div>
      )}
    </article>
  );
}

export default function ResultsDisplay({ result, preview, busy, dirty, help }) {
  if (busy || !result)
    return (
      <section className="card empty" role="status">
        {busy ? <LoaderCircle className="spin" /> : <Search />}
        <h2>
          {busy === "query"
            ? "Finding supporting passages…"
            : busy === "file"
              ? "Indexing your document…"
              : "Ready for your question"}
        </h2>
        {!busy && (
          <p>
            Ask for a specific fact, date or amount. Your answer and the closest
            passages will appear here.
          </p>
        )}
      </section>
    );
  const { answer, confidence, passages } = result;
  const source = passages.find((p) => p.highlight);
  return (
    <>
      <section className="card answer" aria-live="polite">
        <div className="row">
          <h2>{answer ? <Quote /> : <SearchX />}Answer</h2>
          {answer && (
            <div className="actions">
              <button className="confidence" onClick={help}>
                <CircleCheck size={15} />
                {Math.round(confidence * 100)}% confidence
              </button>
              <CopyAnswer answer={answer} />
            </div>
          )}
        </div>
        {dirty && <p className="previous">For “{result.question}”</p>}
        {answer ? (
          <div className="fact">
            <strong>{answer}</strong>
            <button onClick={() => preview(source.passage)}>
              <FileText size={14} />
              {source.page
                ? "Page " + source.page
                : "Passage " + source.passage}
            </button>
          </div>
        ) : (
          <p className="none">
            No confident answer found. Check the passages below or try a more
            specific question.
          </p>
        )}
      </section>
      <section className="card evidence">
        <div className="row">
          <h2>
            <BookOpen />
            Supporting passages
          </h2>
          <button className="hint" onClick={help}>
            Cosine similarity <Info size={14} />
          </button>
        </div>
        {passages.map((p, i) => (
          <Passage key={p.passage} passage={p} rank={i + 1} preview={preview} />
        ))}
      </section>
    </>
  );
}
