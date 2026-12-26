import { useCallback, useEffect, useState } from "react";
import { BookOpen, CodeXml, FileText, Gauge, KeyRound, ListChecks, MessageSquareQuote, Plus } from "lucide-react";
import { api, create, Problem, sample, SAMPLE_KEY, wake, type Project, type Sample } from "./api";
import { load, save, type Saved } from "./saved";
import { Accuracy, Api, Ask, Documents, Tests, type View } from "./views";

const REPO = "https://github.com/Tushar-exists/Praman";
const PAGES = [
  { id: "accuracy", label: "Accuracy", icon: Gauge, view: Accuracy },
  { id: "ask", label: "Ask", icon: MessageSquareQuote, view: Ask },
  { id: "documents", label: "Documents", icon: FileText, view: Documents },
  { id: "tests", label: "Tests", icon: ListChecks, view: Tests },
  { id: "api", label: "API", icon: KeyRound, view: Api },
];
const SAMPLE: Saved = { name: "Kavach docs (sample)", key: SAMPLE_KEY };

export default function App() {
  const [saved, setSaved] = useState(load);
  const [current, setCurrent] = useState<Saved>(() => load().at(-1) ?? SAMPLE);
  const [page, setPage] = useState(() => location.hash.slice(1));
  const [project, setProject] = useState<Project | null>(null);
  const [ready, setReady] = useState<Sample | null>(null);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    const follow = () => { setPage(location.hash.slice(1)); setError(""); };
    addEventListener("hashchange", follow);
    wake();
    return () => removeEventListener("hashchange", follow);
  }, []);
  useEffect(() => save(saved), [saved]);

  const refresh = useCallback(async () => {
    if (current.key === SAMPLE_KEY) {
      const found = await sample();
      setReady(found);
      setProject(found.project);
    } else setProject(await api(current.key).project());
  }, [current]);

  const run: View["run"] = useCallback(async (label, work) => {
    setBusy(label);
    setError("");
    try {
      await work();
    } catch (problem) {
      setError((problem as Error).message);
      if (problem instanceof Problem && problem.code === 401) {
        setSaved((all) => all.filter((p) => p.key !== current.key));
        setCurrent(SAMPLE);
      }
    }
    setBusy("");
  }, [current]);

  useEffect(() => { setProject(null); run("Opening", refresh); }, [refresh, run]);

  const start = () => {
    const name = prompt("Name your project");
    if (name?.trim()) run("Creating", async () => {
      const { key } = await create(name.trim());
      setSaved((all) => [...all, { name: name.trim(), key }]);
      setCurrent({ name: name.trim(), key });
      location.hash = "documents";
    });
  };

  if (!PAGES.some((p) => p.id === page)) return <Landing start={start} />;
  const { view: Page, label } = PAGES.find((p) => p.id === page)!;
  return (
    <div className="console">
      <aside>
        <a className="brand" href="#"><mark>Praman</mark></a>
        <select aria-label="Project" value={current.key} onChange={(e) => setCurrent([SAMPLE, ...saved].find((p) => p.key === e.target.value)!)}>
          {[SAMPLE, ...saved].map((p) => <option key={p.key} value={p.key}>{p.name}</option>)}
        </select>
        <button className="new" onClick={start}><Plus size={16} />New project</button>
        <nav>{PAGES.map(({ id, label, icon: Icon }) => <a key={id} href={`#${id}`} aria-current={id === page ? "page" : undefined}><Icon size={18} />{label}</a>)}</nav>
        <a className="foot" href={REPO}><CodeXml size={16} />Source code</a>
      </aside>
      <main>
        <h1>{label}</h1>
        {(busy || error) && <p role="status" className={error ? "notice error" : "notice"}>{error || `${busy}…`}</p>}
        {project && <Page key={project.id} project={project} apiKey={current.key} ready={ready} busy={!!busy} run={run} refresh={refresh} />}
      </main>
    </div>
  );
}

function Landing({ start }: { start: () => void }) {
  return (
    <div className="landing">
      <header><a className="brand" href="#"><mark>Praman</mark></a><nav><a href={`${REPO}/blob/main/docs/DESIGN.md`}><BookOpen size={17} />Design notes</a><a href={REPO}><CodeXml size={17} />Source code</a></nav></header>
      <h1>Stop writing<br />RAG code.</h1>
      <p>Upload your documents and call one API. Praman tests itself on them and <mark>shows how often it is right</mark>.</p>
      <div className="actions"><button className="main" onClick={start}><Plus size={18} />Create a project</button><a className="second" href="#accuracy"><Gauge size={18} />Open the sample</a></div>
    </div>
  );
}
