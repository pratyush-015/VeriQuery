import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { CircleHelp, ExternalLink, LoaderCircle, X } from "lucide-react";
import UploadForm, { Suggestions } from "./components/uploadform";
import QueryForm from "./components/queryform";
import ResultsDisplay from "./components/resultsdisplay";
import ClauseHighlighter from "./components/ClauseHighlighter";
import "@fontsource-variable/inter";
import "./App.css";

async function api(path, body) {
  const options =
    body instanceof FormData
      ? { body }
      : body
        ? {
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(body),
          }
        : {};
  const res = await fetch("/" + path, {
    method: body ? "POST" : "GET",
    ...options,
  });
  if (res.status === 204) return;
  const data = await res.json().catch(() => null);
  if (!res.ok || !data)
    throw new Error(
      typeof data?.detail === "string"
        ? data.detail
        : "Unable to complete the request. Please try again.",
    );
  return data;
}

function Modal({ close, title, children, target }) {
  const dialog = useRef(null);
  useEffect(() => {
    dialog.current.showModal();
    if (target)
      dialog.current
        .querySelector("[data-selected]")
        ?.scrollIntoView({ block: "center" });
  }, [target]);
  return (
    <dialog
      ref={dialog}
      aria-label={title}
      onCancel={close}
      onClick={(e) => {
        if (e.target === dialog.current) close();
      }}
    >
      <div className="modal">
        <div className="row">
          <h2>{title}</h2>
          <button className="icon" onClick={close} aria-label="Close">
            <X />
          </button>
        </div>
        <div className="body">{children}</div>
      </div>
    </dialog>
  );
}

function Guide() {
  return (
    <>
      <p>
        Try the sample or upload a text-based PDF or Word (.docx) file. Ask a
        focused question in English, such as “When is payment due?”
      </p>
      <h3>Finding passages</h3>
      <p>
        VeriQuery splits text along clause and page boundaries. MiniLM
        represents the question and passages as 384-dimensional vectors. The
        three closest passages appear in order of cosine similarity, from −1 to
        1. Higher scores indicate closer meaning.
      </p>
      <h3>Checking an answer</h3>
      <p>
        RoBERTa extracts words directly from each passage. Confidence is the
        product of the model’s start and end probabilities. It isn’t a guarantee
        of accuracy. A span must beat the no-answer score, reach 20% confidence
        and come from a passage scoring at least 0.20 in similarity. The highest
        product of confidence and similarity wins.
      </p>
      <p>
        Use the highlighted text to verify the answer. This tool can miss
        relevant passages and can’t reliably summarize, calculate or reason
        across sections.
      </p>
      <h3>Your document</h3>
      <p>
        Files are processed on this server. Indexed text is kept in memory for
        up to 30 minutes of inactivity and may expire sooner if the server is
        busy. Use the trash button to remove it immediately. Scans need OCR
        before upload.
      </p>
    </>
  );
}

function App() {
  const [doc, setDoc] = useState(null);
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState("");
  const [modal, setModal] = useState(null);
  const input = useRef();
  const example = useRef();
  const sample = doc?.document_id === "sample";
  const help = () => setModal({ help: true });
  function load(data) {
    setDoc(data);
    setQuestion(data.result?.question || "");
    setResult(data.result || null);
    setError("");
  }
  async function start() {
    setError("");
    try {
      example.current = await api("sample");
      load(example.current);
    } catch (e) {
      setError(e.message);
    }
  }
  useEffect(() => {
    start();
  }, []);
  async function ask(q) {
    if (!q.trim() || busy) return;
    setQuestion(q.trim());
    setBusy("query");
    setResult(null);
    setError("");
    if (window.innerWidth < 760)
      input.current
        .closest("form")
        .scrollIntoView({ block: "start", behavior: "smooth" });
    try {
      setResult(
        await api("query", {
          question: q.trim(),
          document_id: doc.document_id,
        }),
      );
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy("");
    }
  }
  async function change(file, remove = false) {
    if ((!file && !remove) || busy) return;
    if (file && !/\.(pdf|docx)$/i.test(file.name))
      return setError("Choose a PDF or DOCX file.");
    if (file?.size > 10485760) return setError("Choose a file up to 10 MB.");
    setError("");
    setBusy("file");
    try {
      let next = example.current;
      if (file) {
        const data = new FormData();
        data.append("file", file);
        next = await api("upload", data);
      }
      if (!sample) await api("remove", { document_id: doc.document_id });
      load(next);
      if (file) requestAnimationFrame(() => input.current?.focus());
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy("");
    }
  }
  async function preview(target) {
    const current = { target, loading: true };
    setModal(current);
    try {
      const passages = await api("document", { document_id: doc.document_id });
      setModal((m) => (m === current ? { target, passages } : m));
    } catch (e) {
      setModal((m) => (m === current ? { error: e.message } : m));
    }
  }
  return (
    <>
      <header>
        <div className="wrap row">
          <h1 className="brand">
            <img src="/logo.svg" alt="" />
            VeriQuery
          </h1>
          <nav>
            {doc && (
              <span className="online">
                <i />
                System ready
              </span>
            )}
            <button onClick={help}>
              <CircleHelp size={17} />
              How it works
            </button>
          </nav>
        </div>
      </header>
      {!doc ? (
        <main className="wrap loading">
          {error ? (
            <>
              <p>{error}</p>
              <button className="ask" onClick={start}>
                Retry
              </button>
            </>
          ) : (
            <>
              <LoaderCircle className="spin" />
              Loading VeriQuery…
            </>
          )}
        </main>
      ) : (
        <main className="wrap workspace">
          {error && (
            <div role="alert">
              {error}
              <button
                className="icon"
                aria-label="Dismiss"
                onClick={() => setError("")}
              >
                <X />
              </button>
            </div>
          )}
          <aside>
            <UploadForm
              {...{ doc, busy, preview }}
              onFile={(file) => change(file)}
              onRemove={() => change(null, true)}
            />
            {sample && <Suggestions {...{ ask, busy }} />}
          </aside>
          <div className="results">
            <QueryForm {...{ input, question, setQuestion, busy, ask }} />
            <ResultsDisplay
              {...{ result, busy, preview, help }}
              dirty={question.trim() !== result?.question}
            />
          </div>
        </main>
      )}
      {modal && (
        <Modal
          close={() => setModal(null)}
          title={modal.help ? "How VeriQuery works" : doc.filename}
          target={modal.loading ? null : modal.target}
        >
          {modal.help ? (
            <Guide />
          ) : modal.loading ? (
            <LoaderCircle className="spin" />
          ) : modal.error ? (
            <p>{modal.error}</p>
          ) : (
            <>
              <div className="readerInfo">
                Indexed passages{" "}
                {sample && (
                  <a href="/sample.pdf" target="_blank" rel="noreferrer">
                    Original PDF <ExternalLink size={14} />
                  </a>
                )}
              </div>
              {modal.passages.map((p, i) => (
                <section
                  className="reader"
                  key={i}
                  data-selected={i + 1 === modal.target || undefined}
                >
                  <small>
                    {p.page ? "Page " + p.page + " · " : ""}Passage {i + 1}
                  </small>
                  {p.title && <h3>{p.title}</h3>}
                  <p>
                    <ClauseHighlighter
                      text={p.text}
                      highlight={
                        result?.passages.find((item) => item.passage === i + 1)
                          ?.highlight
                      }
                    />
                  </p>
                </section>
              ))}
            </>
          )}
        </Modal>
      )}
    </>
  );
}

createRoot(document.getElementById("root")).render(<App />);
