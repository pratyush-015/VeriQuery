import React, { useRef, useState } from "react";
import {
  ArrowUpRight,
  CloudUpload,
  Expand,
  FileText,
  Files,
  LoaderCircle,
  Trash2,
} from "lucide-react";

export default function UploadForm({ doc, busy, onFile, onRemove, preview }) {
  const sample = doc.document_id === "sample";
  const input = useRef(null);
  const [drag, setDrag] = useState(false);
  return (
    <section className="card source">
      <div className="row">
        <h2>
          <Files />
          Source document
        </h2>
        {sample ? (
          <span className="tag">Sample</span>
        ) : (
          <button
            aria-label="Remove document"
            title="Remove document and return to sample"
            disabled={!!busy}
            className="icon"
            onClick={onRemove}
          >
            <Trash2 />
          </button>
        )}
      </div>
      <button
        className="cover"
        onClick={() => preview()}
        aria-label="View indexed text"
      >
        {doc.cover ? (
          <img src={"data:image/jpeg;base64," + doc.cover} alt="" />
        ) : (
          <span className="paper">
            <b>{doc.filename}</b>
            {doc.excerpt}
          </span>
        )}
        <span className="expand">
          <Expand size={15} />
        </span>
      </button>
      <button className="file" onClick={() => preview()} title={doc.filename}>
        <span className={"type " + (doc.pages ? "pdf" : "word")}>
          <FileText size={31} strokeWidth={1.4} />
          <b>{doc.pages ? "PDF" : "DOCX"}</b>
        </span>
        <span>
          <strong>{doc.filename}</strong>
          <small>
            {doc.pages
              ? doc.pages + (doc.pages === 1 ? " page" : " pages")
              : "Word document"}
            <i>•</i>
            {doc.num_chunks} passage{doc.num_chunks === 1 ? "" : "s"}
          </small>
        </span>
      </button>
      {doc.skipped_pages?.length > 0 && (
        <small className="warn">
          Skipped pages with no text: {doc.skipped_pages.join(", ")}
        </small>
      )}
      <input
        hidden
        ref={input}
        type="file"
        accept=".pdf,.docx"
        onChange={(e) => {
          onFile(e.target.files[0]);
          e.target.value = "";
        }}
      />
      <button
        disabled={!!busy}
        onClick={() => input.current.click()}
        onDragOver={(e) => {
          e.preventDefault();
          setDrag(true);
        }}
        onDragLeave={() => setDrag(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDrag(false);
          if (!busy) onFile(e.dataTransfer.files[0]);
        }}
        className={"upload" + (drag ? " drag" : "")}
      >
        {busy === "file" ? (
          <>
            <LoaderCircle className="spin" />
            Indexing document…
          </>
        ) : (
          <>
            <span>
              <CloudUpload size={20} />
              Upload document
            </span>
            <small>Drop a PDF or DOCX here · Max 10 MB</small>
          </>
        )}
      </button>
    </section>
  );
}

const prompts = [
  "What is the nightly hotel rate cap?",
  "When must I submit my expense report?",
  "Who approves international trips?",
];
export function Suggestions({ ask, busy }) {
  return (
    <section className="suggest">
      <h3>Try a question</h3>
      {prompts.map((q) => (
        <button disabled={!!busy} key={q} onClick={() => ask(q)}>
          {q}
          <ArrowUpRight size={17} />
        </button>
      ))}
    </section>
  );
}
