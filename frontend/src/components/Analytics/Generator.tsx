import { useEffect, useRef, useState } from "react"
import { Shuffle } from "lucide-react"

type Result = { games: number[][]; scope: string; distinct_pairs: number; possible_pairs: number; note: string; strategy: string }

export function Generator({ modality }: { modality: string }) {
  const [strategy, setStrategy] = useState("uniform")
  const [count, setCount] = useState(1)
  const [result, setResult] = useState<Result | null>(null)
  const [error, setError] = useState(false)
  const [busy, setBusy] = useState(false)
  const request = useRef<AbortController | null>(null)
  useEffect(() => () => request.current?.abort(), [])

  async function generate() {
    request.current?.abort()
    const controller = new AbortController()
    request.current = controller
    setBusy(true)
    setError(false)
    setResult(null)
    try {
      const token = localStorage.getItem("access_token")
      if (!token) throw new Error("Sessão inválida")
      const params = new URLSearchParams({ strategy, count: String(count) })
      const res = await fetch(`${import.meta.env.VITE_API_URL ?? ""}/api/v1/analytics/combinations/${modality}?${params}`, {
        headers: { Authorization: `Bearer ${token}` }, signal: controller.signal, cache: "no-store",
      })
      if (!res.ok) throw new Error("Falha na consulta")
      const data = await res.json() as Result
      if (!controller.signal.aborted) setResult(data)
    } catch {
      if (!controller.signal.aborted) setError(true)
    } finally {
      if (!controller.signal.aborted) setBusy(false)
    }
  }

  return <article className="rounded-2xl border bg-card p-5 space-y-4">
    <div>
      <h2 className="flex items-center gap-2 text-lg font-semibold"><Shuffle className="size-5 text-emerald-500" /> Gerador de combinações</h2>
      <p className="text-sm text-muted-foreground">Monte conjuntos de dezenas válidas. Sem previsão ou garantia de prêmio.</p>
    </div>
    <div className="grid gap-3 sm:grid-cols-2">
      <label className="space-y-1 text-sm">Estratégia
        <select className="block w-full rounded-lg border bg-background p-2" value={strategy} disabled={busy} onChange={e => {setStrategy(e.target.value); setResult(null)}}>
          <option value="uniform">Seleção aleatória uniforme</option>
          <option value="diversity">Diversidade de pares entre combinações</option>
        </select>
      </label>
      <label className="space-y-1 text-sm">Quantidade de combinações
        <select className="block w-full rounded-lg border bg-background p-2" value={count} disabled={busy} onChange={e => {setCount(Number(e.target.value)); setResult(null)}}>
          {Array.from({length: 10}, (_, i) => i + 1).map(n => <option key={n} value={n}>{n}</option>)}
        </select>
      </label>
    </div>
    <p className="text-xs text-muted-foreground">Aumentar a quantidade aumenta o gasto se forem registradas apostas. Não há vantagem preditiva comprovada. Apenas dezenas; componentes adicionais não incluídos.</p>
    <button type="button" disabled={busy} onClick={generate} className="rounded-lg border border-emerald-500 px-4 py-2 text-sm text-emerald-500 hover:bg-emerald-500/10 disabled:opacity-50">{busy ? "Gerando..." : "Gerar combinações"}</button>
    <div aria-live="polite" className="space-y-3">
      {error && <p role="alert">Não foi possível gerar combinações. Verifique a sessão e a API.</p>}
      {result && <>
        <p className="text-sm text-muted-foreground">{result.scope} · {result.distinct_pairs} pares distintos de {result.possible_pairs} possíveis (métrica de diversidade, não chance de prêmio).</p>
        {result.games.map((game, index) => <div className="rounded-lg border p-3" key={game.join(",")}>
          <p className="mb-2 text-sm font-medium">Combinação {index + 1}</p>
          <div className="flex flex-wrap gap-1.5">{game.map(n => <span key={n} className="flex size-8 items-center justify-center rounded-full bg-muted text-xs font-semibold tabular-nums">{String(n).padStart(2, "0")}</span>)}</div>
        </div>)}
        <p className="text-xs text-muted-foreground">{result.note}</p>
      </>}
    </div>
  </article>
}
