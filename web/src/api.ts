export interface Evidence {
  id: string;
  title: string;
  text: string;
  position: number;
  ranks: { words?: number; meaning?: number; rerank?: number };
}

export interface Reply {
  question: string;
  status: "answered" | "refused";
  answer: string | null;
  quote: [number, number] | null;
  confidence: number;
  searched_wider: boolean;
  evidence: Evidence[];
  candidates: number[];
  timings_ms: Record<string, number>;
}

export interface Document {
  document: string;
  name: string;
  passages: number;
}

export interface Places {
  xyz: Int16Array;
  titles: string[];
  titleOf: number[];
}

// The website is static and the models live elsewhere, so the page opens even while they wake up.
const SERVER = import.meta.env.VITE_SERVER ?? (location.hostname.endsWith("github.io") ? "https://xzist09-praman.hf.space" : "");
const WAIT = 120_000;

async function call<T>(path: string, options: RequestInit): Promise<T> {
  let response;
  try {
    response = await fetch(SERVER + path, { ...options, signal: AbortSignal.timeout(WAIT) });
  } catch {
    throw new Error("The free server is asleep or busy. Try again in a minute, or open an example.");
  }
  if (response.ok) return response.json();
  const problem = await response.json().catch(() => null);
  throw new Error(typeof problem?.detail === "string" ? problem.detail : "The server couldn't answer. Try again in a minute.");
}

export const ask = async (question: string, document?: string): Promise<Reply> => ({
  ...(await call<Reply>("/ask", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ question, document }) })),
  question,
});

export const upload = (file: File) =>
  call<Document>(`/documents?name=${encodeURIComponent(file.name)}`, { method: "POST", body: file });

/** Asks for nothing, but wakes the server while the visitor is still reading. */
export const wake = () => fetch(`${SERVER}/health`).catch(() => undefined);

export const examples = (): Promise<Reply[]> => fetch("examples.json").then((r) => r.json());

export async function places(): Promise<Places> {
  const [xyz, names] = await Promise.all([
    fetch("map.bin").then((r) => (r.ok ? r.arrayBuffer() : Promise.reject(new Error("no map")))),
    fetch("map.json").then((r) => r.json()),
  ]);
  return { xyz: new Int16Array(xyz), titles: names.titles, titleOf: names.title_of };
}
