import { ArrowRight, BookOpen, Check, CodeXml, FileText, FileUp, ListOrdered, LoaderCircle, Quote, Search, Sparkles, X } from "lucide-react";
import { Component, lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState, type FormEvent, type ReactNode } from "react";
import { ask, examples, places, upload, wake, type Document, type Places, type Reply } from "./api";
import { pieces } from "./quote";
import measured from "./results.json";

interface Version {
  name: string;
  en: number;
  hi: number;
  none: number;
}
const results = measured as { versions: Version[]; note: string };

const Map = lazy(() => import("./Map"));
const REPO = "https://github.com/Tushar-exists/Praman";
const percent = (x: number) => `${Math.round(x * 100)}%`;

/** Without WebGL the map throws. The answers don't need it. */
class Optional extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError = () => ({ failed: true });
  render = () => (this.state.failed ? null : this.props.children);
}

export default function App() {
  const [map, setMap] = useState<Places | null>(null);
  const [ready, setReady] = useState<Reply[]>([]);
  const [text, setText] = useState("");
  const [reply, setReply] = useState<Reply | null>(null);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const [document, setDocument] = useState<Document | null>(null);
  const picker = useRef<HTMLInputElement>(null);

  useEffect(() => {
    places().then(setMap, () => undefined);
    examples().then(setReady, () => undefined);
    wake();
  }, []);

  const run = useCallback(async (work: () => Promise<void>, label: string) => {
    setBusy(label);
    setError("");
    try {
      await work();
    } catch (problem) {
      setError((problem as Error).message);
    }
    setBusy("");
  }, []);

  function submit(event: FormEvent) {
    event.preventDefault();
    const question = text.trim();
    if (question.length < 3 || busy) return;
    const known = !document && ready.find((r) => r.question === question);
    if (known) return setReply(known);
    run(async () => setReply(await ask(question, document?.document)), "Looking for proof");
  }

  function clear() {
    setReply(null);
    setText("");
    setError("");
  }

  const proof = reply?.status === "answered" ? reply.evidence[0].position : null;
  const candidates = useMemo(() => (reply && !document ? reply.candidates : []), [reply, document]);

  return (
    <div className={`app ${reply ? "answered" : ""}`}>
      <div className="map" aria-hidden="true">
        {map && !document && <Optional><Suspense fallback={null}><Map places={map} candidates={candidates} proof={proof} /></Suspense></Optional>}
      </div>
      <header>
        <button className="brand" onClick={clear}><mark>Praman</mark></button>
        <nav>{results.versions.length > 0 && <a href="#results"><ListOrdered size={17} />Results</a>}<a href={`${REPO}/blob/main/docs/DESIGN.md`}><BookOpen size={17} />Design notes</a><a href={REPO}><CodeXml size={17} />Source code</a></nav>
      </header>
      <main>
        {!reply && <h1>Ask anything.<br />See the <mark>proof</mark>.</h1>}
        <form onSubmit={submit}>
          <div className="box">
            <input value={text} onChange={(e) => setText(e.target.value)} maxLength={500} placeholder={document ? `Ask about ${document.name}` : "Ask in English or Hindi"} aria-label="Question" />
            <button className="go" aria-label="Ask" disabled={!!busy}>{busy ? <LoaderCircle className="spin" size={20} /> : <ArrowRight size={20} />}</button>
          </div>
          <div className="source">
            {document
              ? <span><FileText size={16} />{document.name}<button type="button" aria-label="Go back to Wikipedia" onClick={() => { setDocument(null); clear(); }}><X size={15} /></button></span>
              : <span><BookOpen size={16} />20,300 Wikipedia passages</span>}
            <button type="button" disabled={!!busy} onClick={() => picker.current?.click()}><FileUp size={16} />Use my document</button>
            <input ref={picker} type="file" hidden accept=".pdf,.txt,.md" onChange={(e) => {
              const file = e.target.files?.[0];
              e.target.value = "";
              if (file) run(async () => { setDocument(await upload(file)); setReply(null); setText(""); }, "Reading your document");
            }} />
          </div>
          {(busy || error) && <p role="status" className={error ? "error" : "soft"}>{error || busy}</p>}
        </form>
        {!reply && !document && ready.length > 0 && (
          <ul className="examples">{ready.map((r) => <li key={r.question}><button onClick={() => { setText(r.question); setReply(r); setError(""); }}>{r.question}</button></li>)}</ul>
        )}
        {reply && <Answer key={reply.question} reply={reply} />}
      </main>
      {results.versions.length > 0 && <Results />}
    </div>
  );
}

function Answer({ reply }: { reply: Reply }) {
  const [open, setOpen] = useState(0);
  const { evidence, status, answer, quote } = reply;
  const shown = evidence[open];
  const seconds = Object.values(reply.timings_ms).reduce((a, b) => a + b, 0) / 1000;
  if (!shown) return <article><h2 className="refusal">I can't prove an answer.</h2></article>;
  return (
    <article>
      {status === "answered" ? <h2>{answer}</h2> : <h2 className="refusal">I can't prove an answer.</h2>}
      <figure>
        <blockquote>{pieces(shown.text, open === 0 && status === "answered" ? quote : null).map(({ text, mark }, i) =>
          mark ? <mark key={i} className={mark}>{text}</mark> : <span key={i}>{text}</span>)}</blockquote>
        <figcaption>{status === "answered" ? shown.title : `Closest passage: ${shown.title}`}</figcaption>
      </figure>
      <ol className="found" aria-label="Passages considered">
        {evidence.map((e, i) => (
          <li key={e.id}>
            <button aria-pressed={i === open} onClick={() => setOpen(i)}>
              {i === 0 && status === "answered" ? <Check size={16} /> : <Quote size={16} />}
              <b>{e.title}</b>
              <span title="Place in word search"><Search size={13} />{e.ranks.words ?? "–"}</span>
              <span title="Place in meaning search"><Sparkles size={13} />{e.ranks.meaning ?? "–"}</span>
              <span title="Place after reranking"><ListOrdered size={13} />{e.ranks.rerank}</span>
            </button>
          </li>
        ))}
      </ol>
      <p className="soft">{reply.candidates.length} passages compared in {seconds.toFixed(1)} s{reply.searched_wider && ", after a second, wider search"}</p>
    </article>
  );
}

function Results() {
  return (
    <section id="results">
      <h2>How often is it right?</h2>
      <div className="scores">
        {results.versions.map((version, i) => (
          <div key={version.name} className={i === results.versions.length - 1 ? "ours" : ""}>
            <h3>{version.name}</h3>
            {(["en", "hi", "none"] as const).map((group) => (
              <div key={group} className="bar"><span>{{ en: "English", hi: "Hindi", none: "No answer exists" }[group]}</span><i><u style={{ width: percent(version[group]) }} /></i><b>{percent(version[group])}</b></div>
            ))}
          </div>
        ))}
      </div>
      <p>{results.note}</p>
    </section>
  );
}
