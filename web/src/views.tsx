import { useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";
import { ArrowRight, Check, CircleSlash, FileUp, Play, Sparkles, Trash2, X } from "lucide-react";
import { api, SAMPLE_KEY, SERVER, type Outcome, type Project, type Reply, type Sample } from "./api";
import { pieces } from "./quote";
import { snippets } from "./snippets";

export interface View {
  project: Project;
  apiKey: string;
  ready: Sample | null;
  busy: boolean;
  run: (label: string, work: () => Promise<unknown>) => Promise<void>;
  refresh: () => Promise<void>;
}

const percent = (x: number) => `${Math.round(x * 100)}%`;
const OUTCOMES: Record<Outcome, { label: string; icon: ReactNode }> = {
  right: { label: "Right", icon: <Check size={16} /> },
  missed: { label: "Didn't answer", icon: <CircleSlash size={16} /> },
  wrong: { label: "Wrong", icon: <X size={16} /> },
};

export function Accuracy({ project, apiKey, busy, run, refresh }: View) {
  const { report, tests, read_only } = project;
  const enough = tests.filter((t) => t.answer).length >= 6;
  const score = () => run("Running every test with five methods", async () => { await api(apiKey).score(); await refresh(); });
  const action = !read_only && <button className="main" disabled={busy || !enough} onClick={score}><Play size={17} />Run the test</button>;
  if (!report) return <Empty text={project.documents.length === 0 ? "Add a document first." : enough ? "Your test is ready to run." : "Praman needs at least 6 test questions."} link={project.documents.length === 0 ? "documents" : enough ? undefined : "tests"}>{enough && action}</Empty>;
  const total = report.score.right + report.score.missed + report.score.wrong;
  return (
    <>
      <section className="score">
        <h2>Right on <mark>{report.score.right} of {total}</mark></h2>
        <div className="split" role="img" aria-label={`${report.score.right} right, ${report.score.missed} not answered, ${report.score.wrong} wrong`}>
          {(Object.keys(OUTCOMES) as Outcome[]).map((o) => report.score[o] > 0 && <i key={o} className={o} style={{ flex: report.score[o] }} />)}
        </div>
        <ul className="key">{(Object.keys(OUTCOMES) as Outcome[]).map((o) => <li key={o} className={o}>{OUTCOMES[o].icon}{OUTCOMES[o].label} <b>{report.score[o]}</b></li>)}</ul>
        {action}
      </section>
      <section>
        <h3>Five ways to search, one winner</h3>
        {report.methods.map((m) => (
          <div key={m.method} className={m.method === report.method ? "bar chosen" : "bar"}>
            <span>{m.label}</span><i><u style={{ width: percent(m.right) }} /></i><b>{percent(m.right)}</b>
          </div>
        ))}
        <p className="soft">The method was chosen with half of the questions. These scores come from the other half.</p>
      </section>
      <section>
        <h3>Every question</h3>
        <table><tbody>{report.items.map((item) => (
          <tr key={item.question}><td className={item.outcome} title={OUTCOMES[item.outcome].label}>{OUTCOMES[item.outcome].icon}</td><td>{item.question}</td><td>{item.answer ?? <span className="soft">No answer</span>}</td></tr>
        ))}</tbody></table>
      </section>
    </>
  );
}

export function Ask({ project, apiKey, ready, busy, run }: View) {
  const [text, setText] = useState("");
  const [style, setStyle] = useState<Reply["style"]>("quote");
  const [reply, setReply] = useState<Reply | null>(null);
  const shown = apiKey === SAMPLE_KEY ? ready?.replies ?? {} : {};
  if (project.documents.length === 0) return <Empty text="Add a document first." link="documents" />;
  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (text.trim().length > 2) run("Looking for proof", async () => setReply(await api(apiKey).ask(text.trim(), style)));
  };
  const source = reply && reply.sources[(reply.quoted_from ?? 1) - 1];
  return (
    <>
      <form className="box" onSubmit={submit}><input value={text} maxLength={500} onChange={(e) => setText(e.target.value)} placeholder="Ask your documents" aria-label="Question" /><button aria-label="Ask" disabled={busy}><ArrowRight size={20} /></button></form>
      {project.can_write && <div className="styles">{(["quote", "written"] as const).map((s) => <button key={s} aria-pressed={s === style} onClick={() => setStyle(s)}>{s === "quote" ? "Exact quote" : "Written answer"}</button>)}</div>}
      {!reply && <ul className="examples">{Object.keys(shown).map((q) => <li key={q}><button onClick={() => { setText(q); setReply(shown[q]); }}>{q}</button></li>)}</ul>}
      {reply && source && (
        <article>
          <h2>{reply.answer ?? <span className="soft">Not in these documents</span>}</h2>
          <figure>
            <blockquote>{pieces(source.text, reply.quote).map((p, i) => p.mark ? <mark key={i} className={p.mark}>{p.text}</mark> : <span key={i}>{p.text}</span>)}</blockquote>
            <figcaption>{reply.answer ? source.document : `Closest passage: ${source.document}`}</figcaption>
          </figure>
          <p className="soft">{(reply.ms / 1000).toFixed(1)} s{reply.searched_wider && ", after a second, wider search"}</p>
        </article>
      )}
    </>
  );
}

export function Documents({ project, apiKey, busy, run, refresh }: View) {
  const picker = useRef<HTMLInputElement>(null);
  const add = (files: FileList | null) => files?.length && run("Reading your documents", async () => {
    for (const file of files) await api(apiKey).upload(file);
    await refresh();
  });
  return (
    <>
      {!project.read_only && (
        <button className="drop" disabled={busy} onClick={() => picker.current?.click()} onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.preventDefault(); add(e.dataTransfer.files); }}>
          <FileUp size={26} /><b>Add documents</b><span className="soft">PDF, text or Markdown, up to 5 MB each</span>
        </button>
      )}
      <input ref={picker} type="file" hidden multiple accept=".pdf,.txt,.md" onChange={(e) => { add(e.target.files); e.target.value = ""; }} />
      <table><tbody>{project.documents.map((d) => (
        <tr key={d.id}><td>{d.name}</td><td className="soft">{d.passages} passages</td><td>{!project.read_only && <button aria-label={`Delete ${d.name}`} disabled={busy} onClick={() => run("Deleting", async () => { await api(apiKey).removeDocument(d.id); await refresh(); })}><Trash2 size={17} /></button>}</td></tr>
      ))}</tbody></table>
    </>
  );
}

export function Tests({ project, apiKey, busy, run, refresh }: View) {
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");
  if (project.documents.length === 0) return <Empty text="Add a document first." link="documents" />;
  const add = (event: FormEvent) => {
    event.preventDefault();
    run("Adding", async () => { await api(apiKey).addTest(question, answer); setQuestion(""); setAnswer(""); await refresh(); });
  };
  return (
    <>
      {!project.read_only && (
        <>
          {project.can_write && <button className="main" disabled={busy} onClick={() => run("Writing questions from your documents", async () => { await api(apiKey).writeTests(); await refresh(); })}><Sparkles size={17} />Write a test for me</button>}
          <form className="add" onSubmit={add}>
            <input required minLength={3} value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="Question" aria-label="Question" />
            <input value={answer} onChange={(e) => setAnswer(e.target.value)} placeholder="Answer, or empty if it should refuse" aria-label="Expected answer" />
            <button className="second" disabled={busy}>Add</button>
          </form>
        </>
      )}
      <table><tbody>{project.tests.map((t) => (
        <tr key={t.id}><td>{t.question}</td><td>{t.answer ?? <span className="soft">Should refuse</span>}</td><td>{!project.read_only && <button aria-label="Delete this test" disabled={busy} onClick={() => run("Deleting", async () => { await api(apiKey).removeTest(t.id); await refresh(); })}><Trash2 size={17} /></button>}</td></tr>
      ))}</tbody></table>
    </>
  );
}

export function Api({ apiKey }: View) {
  const code = snippets(SERVER, apiKey);
  const [language, setLanguage] = useState<keyof typeof code>("Python");
  const [copied, setCopied] = useState(false);
  useEffect(() => { if (copied) { const t = setTimeout(() => setCopied(false), 1500); return () => clearTimeout(t); } }, [copied]);
  return (
    <>
      <div className="styles">{(Object.keys(code) as (keyof typeof code)[]).map((l) => <button key={l} aria-pressed={l === language} onClick={() => setLanguage(l)}>{l}</button>)}</div>
      <pre>{code[language]}</pre>
      <button className="second" onClick={() => navigator.clipboard.writeText(code[language]).then(() => setCopied(true), () => undefined)}>{copied ? "Copied" : "Copy"}</button>
      {apiKey !== SAMPLE_KEY && <p className="soft">Your key is stored only in this browser. Anyone who has it can read and change this project.</p>}
    </>
  );
}

function Empty({ text, link, children }: { text: string; link?: string; children?: ReactNode }) {
  return <div className="empty"><p>{text}</p>{link && <a className="main" href={`#${link}`}>Go to {link}<ArrowRight size={17} /></a>}{children}</div>;
}
