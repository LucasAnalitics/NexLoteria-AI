import { createFileRoute } from "@tanstack/react-router"
import { Activity, BarChart3, BrainCircuit, ShieldCheck } from "lucide-react"
import { lazy, Suspense, useEffect, useState } from "react"
import { useRelease } from "@/hooks/useRelease"
import { Generator } from "@/components/Analytics/Generator"

const Laboratory = lazy(() => import("@/components/Analytics/Laboratory").then(m => ({ default: m.Laboratory })))
const MonteCarlo = lazy(() => import("@/components/Analytics/MonteCarlo").then(m => ({ default: m.MonteCarlo })))
const HybridResearch = lazy(() => import("@/components/Analytics/HybridResearch").then(m => ({ default: m.HybridResearch })))
const StabilityResearch = lazy(() => import("@/components/Analytics/StabilityResearch").then(m => ({ default: m.StabilityResearch })))

export const Route = createFileRoute("/_layout/")({
  component: Dashboard,
  head: () => ({ meta: [{ title: "NexLoteria AI — Central de análise" }] }),
})

type Modality = "lotofacil" | "megasena" | "quina" | "lotomania" | "timemania" | "diadesorte"
type History = { count: number; data: { contest: number; drawn_on: string; numbers: number[] }[] }
type DataStatus = {
  count: number
  latest_stored: number | null
  missing_before_latest_stored: number
  last_attempt_state: "not_observed" | "ok" | "error" | "source_error" | "provider_paused"
  last_attempt: string | null
  last_success: string | null
  latest_remote_observed: number | null
}
const statusLabels: Record<DataStatus["last_attempt_state"], string> = {
  not_observed: "Nenhuma sincronização registrada",
  ok: "Última tentativa bem-sucedida",
  error: "Última tentativa com falha",
  source_error: "Fonte indisponível na última tentativa",
  provider_paused: "Sincronização interrompida pela fonte",
}
const formatTime = (value: string | null) => value ? new Date(value).toLocaleString("pt-BR") : "Não registrada"

type Analytics = {
  modality: string
  total_combinations: number
  scope: string
  tiers: { matches: number; probability: number; one_in: number; main_prize: boolean }[]
}

const options = [
  { id: "lotofacil", label: "Lotofácil" },
  { id: "megasena", label: "Mega-Sena" },
  { id: "quina", label: "Quina" },
  { id: "lotomania", label: "Lotomania" },
  { id: "timemania", label: "Timemania" },
  { id: "diadesorte", label: "Dia de Sorte" },
] as const

type OverlapPeriod = { count: number; mean: number | null; null_margin_95: number | null }
type Descriptive = {
  retrospective?: { expected_mean: number; overall: OverlapPeriod; early: OverlapPeriod; late: OverlapPeriod; distribution: { matches: number; observed: number; expected: number }[] }
  sample_count: number
  expected_frequency: number
  numbers: { number: number; count: number; frequency: number | null; observed_gap: number | null }[]
  pairs: { numbers: number[]; count: number }[]
}

function DescriptivePanel({ modality }: { modality: Modality }) {
  const [report, setReport] = useState<Descriptive | null>(null)
  const [failed, setFailed] = useState(false)
  useEffect(() => {
    const controller = new AbortController()
    const token = localStorage.getItem("access_token")
    fetch(`${import.meta.env.VITE_API_URL ?? ""}/api/v1/analytics/descriptive/${modality}`, {
      signal: controller.signal, cache: "no-store",
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    }).then(res => {
      if (!res.ok) throw new Error("Consulta indisponível")
      return res.json() as Promise<Descriptive>
    }).then(result => { if (!controller.signal.aborted) setReport(result) })
      .catch(() => { if (!controller.signal.aborted) setFailed(true) })
    return () => controller.abort()
  }, [modality])
  return <article className="rounded-2xl border bg-card p-5 space-y-3">
    <h2 className="text-lg font-semibold">Estatísticas históricas</h2>
    <p className="text-sm text-muted-foreground">Frequências observadas, não previsões. Até 10.000 concursos registrados; a origem dos dados pode não estar verificada.</p>
    {failed ? <p role="alert">Consulta indisponível.</p> : !report ? <p>Calculando...</p> : !report.sample_count ? <p>Nenhum concurso importado. Importe o histórico na administração.</p> : <>
      <p>{report.sample_count.toLocaleString("pt-BR")} concursos analisados · frequência teórica por dezena: {(report.expected_frequency * 100).toFixed(2)}%</p>
      <div className="overflow-x-auto"><table className="w-full text-sm text-left">
        <thead><tr><th>Dezena</th><th>Ocorrências</th><th>Frequência</th><th>Ausência (registros)</th></tr></thead>
        <tbody>{report.numbers.map(n => <tr key={n.number} className="border-t"><td className="py-2">{String(n.number).padStart(2,"0")}</td><td>{n.count}</td><td>{n.frequency === null ? "—" : (n.frequency * 100).toFixed(2) + "%"}</td><td>{n.observed_gap ?? "Não observada"}</td></tr>)}</tbody>
      </table></div>
      {report.retrospective && <section className="space-y-3 rounded-xl border p-4">
        <h3 className="font-semibold">Auditoria retrospectiva · repetição de dezenas</h3>
        <p className="text-sm text-muted-foreground">Comparação entre registros sucessivos (podem existir lacunas) e o modelo uniforme independente. Não é uma previsão.</p>
        <p className="text-sm">Média teórica: {report.retrospective.expected_mean.toFixed(3)}</p>
        <div className="grid gap-2 sm:grid-cols-3">
          {([["Total", report.retrospective.overall], ["Primeira metade", report.retrospective.early], ["Segunda metade", report.retrospective.late]] as const).map(([label, period]) => <div key={label} className="rounded-lg border p-3">
            <p className="text-sm">{label} · {period.count} pares</p>
            <p className="text-xl font-semibold">{period.mean?.toFixed(3) ?? "—"}</p>
            <p className="text-xs text-muted-foreground">{period.null_margin_95 === null ? "Amostra insuficiente para faixa aproximada" : "Faixa nula aproximada de 95%: " + (report.retrospective!.expected_mean - period.null_margin_95).toFixed(3) + " – " + (report.retrospective!.expected_mean + period.null_margin_95).toFixed(3)}</p>
          </div>)}
        </div>
        <div className="overflow-x-auto"><table className="w-full text-sm text-left">
          <thead><tr><th>Repetidas</th><th>Observado</th><th>Esperado</th></tr></thead>
          <tbody>{report.retrospective.distribution.map(row => <tr key={row.matches} className="border-t"><td className="py-1">{row.matches}</td><td>{row.observed}</td><td>{row.expected.toFixed(2)}</td></tr>)}</tbody>
        </table></div>
        <p className="text-xs text-muted-foreground">Faixas aproximadas individuais, sem ajuste por múltiplas comparações. Diferenças não demonstram vantagem preditiva nem comprovam aleatoriedade.</p>
      </section>}
      <h3 className="font-semibold">Coocorrências históricas</h3>
      <p className="text-sm text-muted-foreground">Pares mais observados na amostra; isso não indica maior chance futura.</p>
      <div className="grid gap-2 sm:grid-cols-2">{report.pairs.map(p => <div key={p.numbers.join("-")} className="rounded-lg border p-2 text-sm">{p.numbers.join(" + ")} · {p.count} registros</div>)}</div>
    </>}
  </article>
}

function Dashboard() {
  const releaseQuery = useRelease()
  const release = releaseQuery.isError ? undefined : releaseQuery.data
  const [researchOpen, setResearchOpen] = useState(false)
  const [modality, setModality] = useState<Modality>("lotofacil")
  const [data, setData] = useState<Analytics | null>(null)
  const [error, setError] = useState(false)
  const [history, setHistory] = useState<History | null>(null)
  const [historyError, setHistoryError] = useState(false)
  const [status, setStatus] = useState<DataStatus | null>(null)
  const [statusError, setStatusError] = useState(false)
  const [lastRead, setLastRead] = useState<string | null>(null)

  useEffect(() => {
    const controller = new AbortController()
    setData(null)
    setError(false)
    fetch(`${import.meta.env.VITE_API_URL ?? ""}/api/v1/analytics/probabilities/${modality}`, { signal: controller.signal })
      .then((response) => {
        if (!response.ok) throw new Error("Falha na consulta")
        return response.json() as Promise<Analytics>
      })
      .then((result) => { if (!controller.signal.aborted) setData(result) })
      .catch(() => { if (!controller.signal.aborted) setError(true) })
    return () => controller.abort()
  }, [modality])

  useEffect(() => {
    const controller = new AbortController()
    let timer: ReturnType<typeof setTimeout>
    setHistory(null)
    setHistoryError(false)
    setStatus(null)
    setStatusError(false)
    setLastRead(null)
    const base = `${import.meta.env.VITE_API_URL ?? ""}/api/v1/analytics`
    async function refresh() {
      const signal = AbortSignal.any([controller.signal, AbortSignal.timeout(15000)])
      const token = localStorage.getItem("access_token")
      await Promise.allSettled([
        fetch(`${base}/history/${modality}?limit=5`, { signal, cache: "no-store" })
          .then(async (res) => {
            if (!res.ok) throw new Error("Histórico indisponível")
            const result = await res.json() as History
            if (!controller.signal.aborted) {
              setHistory(result)
              setHistoryError(false)
              setLastRead(new Date().toISOString())
            }
          }).catch(() => { if (!controller.signal.aborted) setHistoryError(true) }),
        fetch(`${base}/data-status/${modality}`, {
          signal, cache: "no-store",
          headers: token ? { Authorization: `Bearer ${token}` } : {},
        }).then(async (res) => {
          if (!res.ok) throw new Error("Status indisponível")
          const result = await res.json() as DataStatus
          if (!controller.signal.aborted) {
            setStatus(result)
            setStatusError(false)
          }
        }).catch(() => { if (!controller.signal.aborted) setStatusError(true) }),
      ])
      if (!controller.signal.aborted) timer = setTimeout(refresh, 60000)
    }
    void refresh()
    return () => { controller.abort(); clearTimeout(timer) }
  }, [modality])

  return (
    <section className="space-y-6">
      <header className="flex flex-wrap items-center gap-3">
        <div className="rounded-xl bg-emerald-500/15 p-3 text-emerald-500"><BarChart3 /></div>
        <div>
          <p className="text-xs font-semibold tracking-widest text-emerald-500">NEXLOTERIA AI · NEXORA TECHNOLOGIES</p>
          <h1 className="text-2xl font-bold md:text-3xl">Central de análise</h1>
          <p className="text-muted-foreground">Estatística e inteligência artificial</p>
        </div>
      </header>
      <aside className="rounded-2xl border border-emerald-500/30 bg-emerald-500/5 p-4 space-y-2">
        <p className="text-xs font-semibold tracking-wide text-emerald-500">ACESSO BETA {release ? "· " + release.version : ""}</p>
        <h2 className="font-semibold">Análise transparente</h2>
        <p className="text-sm text-muted-foreground">Resultados históricos, probabilidades teóricas e combinações válidas. Nenhuma estratégia possui vantagem preditiva comprovada; não há apostas dentro da plataforma.</p>
        {!release && <p className="text-sm text-muted-foreground">{releaseQuery.isError ? "Não foi possível confirmar os módulos liberados." : "Verificando módulos liberados..."}</p>}
      </aside>
      <nav aria-label="Modalidade" className="flex flex-wrap gap-2">
        {options.map((item) => (
          <button key={item.id} type="button" aria-pressed={modality === item.id}
            onClick={() => setModality(item.id)}
            className={`rounded-lg border px-4 py-2 font-medium transition-colors ${modality === item.id ? "border-emerald-500 bg-emerald-500/15 text-emerald-500" : "hover:bg-muted"}`}>
            {item.label}
          </button>
        ))}
      </nav>
      <p className="text-sm text-muted-foreground">Em desenvolvimento: Dupla Sena, Super Sete, +Milionária, Federal e Loteca.</p>
      <div className="grid gap-4 lg:grid-cols-2">
        <article className="rounded-2xl border bg-card p-5">
          <h2 className="flex items-center gap-2 text-lg font-semibold"><Activity className="text-emerald-500" /> Faixas de premiação</h2>
          <p className="text-sm text-muted-foreground">Probabilidade teórica de uma aposta simples</p>
          <div className="mt-4 space-y-3" aria-live="polite">
            {error ? <p>Não foi possível consultar o motor matemático.</p> : !data ? <p>Calculando...</p> : (
              <>
                <p className="text-sm text-muted-foreground">{data.total_combinations.toLocaleString("pt-BR")} resultados possíveis · {data.scope}</p>
                {data.tiers.map((tier) => (
                  <div key={tier.matches} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border p-3">
                    <span className="font-medium">{tier.matches} acertos{tier.main_prize ? " · principal" : ""}</span>
                    <span className="tabular-nums text-sm">1 em {Math.round(tier.one_in).toLocaleString("pt-BR")}</span>
                  </div>
                ))}
              </>
            )}
          </div>
        </article>
        <article className="rounded-2xl border bg-card p-5">
          <h2 className="flex items-center gap-2 text-lg font-semibold"><BrainCircuit className="text-emerald-500" /> Motor de análise</h2>
          <p className="text-sm text-muted-foreground">Estado dos módulos nesta versão experimental</p>
          <div className="mt-4 space-y-3">
            {[["Probabilidade exata", "Implementado"], ["Importação histórica", "Implementada"], ["Simulação experimental", "Testada isoladamente"], ["Comparação de modelos", "Laboratório experimental"]].map(([label, status]) => (
              <div key={label} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border p-3">
                <span>{label}</span><span className="text-sm text-muted-foreground">{status}</span>
              </div>
            ))}
          </div>
        </article>
      </div>
      <article className="rounded-2xl border bg-card p-5 space-y-3">
        <h2 className="text-lg font-semibold">Sincronização dos resultados</h2>
        <p className="text-sm text-muted-foreground">O painel consulta o banco a cada 60 segundos após cada leitura. Não é uma transmissão ao vivo da Caixa.</p>
        <div aria-live="polite" className="space-y-2 text-sm">
          {statusError ? <p role="alert">Estado da sincronização indisponível.</p> : !status ? <p>Consultando estado...</p> : <>
            <p className="font-medium">{statusLabels[status.last_attempt_state]}</p>
            <div className="grid gap-2 sm:grid-cols-2">
              <p>Último concurso no banco: {status.latest_stored ?? "Nenhum"}</p>
              <p>Lacunas no histórico até o último concurso: {status.missing_before_latest_stored}</p>
              <p>Último concurso observado na fonte: {status.latest_remote_observed ?? "Desconhecido"}</p>
              <p>Última tentativa: {formatTime(status.last_attempt)}</p>
              <p>Última consulta bem-sucedida: {formatTime(status.last_success)}</p>
            </div>
          </>}
          <p className="text-muted-foreground">Atualidade dos dados não garantida; uma tentativa antiga não confirma o estado atual do serviço.</p>
        </div>
      </article>
      <article className="rounded-2xl border bg-card p-5">
        <h2 className="text-lg font-semibold">Concursos anteriores · dezenas</h2>
        <p className="text-xs text-muted-foreground">Última leitura do banco: {formatTime(lastRead)}</p>
        <div className="mt-3 space-y-3" aria-live="polite">
          {historyError ? <p className="text-sm text-muted-foreground">Histórico indisponível. Verifique a conexão e a migração do banco.</p> : !history ? <p>Consultando histórico...</p> : history.count === 0 ? <p className="text-sm text-muted-foreground">Nenhum concurso importado. Aguardando dados verificados.</p> : (
            <>
              <p className="text-sm text-muted-foreground">{history.count.toLocaleString("pt-BR")} concursos registrados · 5 mais recentes</p>
              {history.data.map((draw) => (
                <div key={draw.contest} className="rounded-lg border p-3">
                  <p className="text-sm font-medium">Concurso {draw.contest} · {draw.drawn_on.split("-").reverse().join("/")}</p>
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {draw.numbers.map((n) => <span key={n} className="flex size-8 items-center justify-center rounded-full bg-muted text-xs font-semibold tabular-nums">{String(n).padStart(2, "0")}</span>)}
                  </div>
                </div>
              ))}
            </>
          )}
        </div>
      </article>
      <DescriptivePanel key={modality} modality={modality} />
      {release?.generator_enabled ? <Generator key={`generator-${modality}`} modality={modality} /> :
        <article className="rounded-2xl border bg-card p-5">
          <h2 className="font-semibold">Gerador de combinações</h2>
          <p className="text-sm text-muted-foreground">Módulo indisponível até confirmação da liberação.</p>
        </article>}
      <article className="rounded-2xl border bg-card p-5 space-y-3">
        <h2 className="font-semibold">Laboratório experimental</h2>
        <p className="text-sm text-muted-foreground">Pesquisa separada do produto beta. Simulações e comparações retrospectivas não são recomendações para apostar.</p>
        {release?.research_enabled ? <button type="button" aria-expanded={researchOpen}
          className="rounded-lg border px-4 py-2 text-sm font-medium" onClick={() => setResearchOpen(open => !open)}>
          {researchOpen ? "Fechar pesquisa" : "Abrir pesquisa"}
        </button> : <p className="text-sm text-muted-foreground">Pesquisa não liberada neste ambiente.</p>}
      </article>
      {release?.research_enabled && researchOpen && <Suspense fallback={<p className="text-sm text-muted-foreground">Carregando pesquisa...</p>}>
        {modality === "lotofacil" && release.generator_enabled && <LotofacilTrial />}
        <Laboratory key={modality} modality={modality} />
        <MonteCarlo modality={modality} />
        {modality === "lotofacil" && <HybridResearch />}
        {modality === "lotofacil" && <StabilityResearch />}
      </Suspense>}
      <aside className="flex items-start gap-3 rounded-xl border p-4 text-sm text-muted-foreground">
        <ShieldCheck className="shrink-0 text-emerald-500" />
        <p>Resultados teóricos, não previsões. Sorteios independentes e uniformes não oferecem garantia de premiação. Nenhuma aposta é realizada pelo sistema.</p>
      </aside>
    </section>
  )
}


type Trial = { owner: string; draws: Record<string, number[]>; last: number; games: number[][]; frequency: number[]; uniform: number[] }

function LotofacilTrial() {
  const [report, setReport] = useState<Trial | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState("")
  async function run() {
    setBusy(true)
    setReport(null)
    setError("")
    try {
      const token = localStorage.getItem("access_token")
      if (!token) throw new Error("Entre novamente para continuar.")
      const res = await fetch(`${import.meta.env.VITE_API_URL ?? ""}/api/v1/analytics/research/lotofacil/trial`, {
        headers: { Authorization: `Bearer ${token}` }, cache: "no-store",
      })
      if (!res.ok) {
        if (res.status === 422) throw new Error((await res.json()).detail)
        throw new Error("Confira a sessão e a disponibilidade do laboratório.")
      }
      setReport(await res.json())
    } catch (e) {
      setError(e instanceof Error ? e.message : "Falha na análise.")
    } finally {
      setBusy(false)
    }
  }
  return <article className="space-y-4 rounded-2xl border bg-card p-5 text-sm">
    <h3 className="text-lg font-semibold">Lotofácil · teste de frequência</h3>
    <p>O teste usa os últimos 100 concursos importados. Para cada sorteio, o peso de cada dezena é o número de aparições nos 50 anteriores mais 12. A mesma base gera os mesmos quatro jogos.</p>
    <button type="button" disabled={busy} onClick={run} className="rounded-lg bg-emerald-700 px-4 py-2 font-medium text-white disabled:opacity-50">
      {busy ? "Analisando…" : "Analisar e gerar jogos"}
    </button>
    {error && <p role="alert">{error}</p>}
    {report && <div aria-live="polite" className="space-y-3">
      <h4 className="font-semibold">Simulação para o concurso {report.last + 1}</h4>
      <p>Último resultado importado · {report.last}. Confira se a base está atualizada.</p>
      {report.games.map(game => <p key={game.join("-")} className="rounded-lg bg-muted p-3 font-mono leading-7">
        {game.map(n => String(n).padStart(2, "0")).join(" ")}
      </p>)}
      <table className="w-full text-center tabular-nums">
        <caption className="py-2 text-left">Jogos por faixa de acertos · concursos {report.last - 49} a {report.last} · 200 jogos por método</caption>
        <thead><tr><th>Método</th>{[11,12,13,14,15].map(n => <th key={n}>{n}</th>)}</tr></thead>
        <tbody>{(["frequency", "uniform"] as const).map(method => <tr className="border-t" key={method}>
          <th>{method === "frequency" ? "Frequência" : "Aleatório"}</th>
          {[11,12,13,14,15].map(n => <td key={n}>{report[method][n-11]}</td>)}
        </tr>)}</tbody>
      </table>
      <p>Comparação retrospectiva com uma amostra aleatória. Diferenças observadas não comprovam vantagem futura. Nenhuma aposta foi registrada.</p>
      {report.owner && report.draws && <TrialLedger key={report.owner} report={report} />}
    </div>}
  </article>
}

type Entry = { target: number; games: number[][]; cost: string; prize: string; hits?: number[] }

function cents(value: string) {
  if (!/^\d{1,8}([.,]\d{1,2})?$/.test(value)) return null
  return Math.round(Number(value.replace(",", ".")) * 100)
}

function reconcile(entries: Entry[], draws: Trial["draws"]) {
  return entries.map(entry => {
    const numbers = draws[entry.target]
    if (!numbers) return entry
    const hits = entry.games.map(game => game.filter(n => numbers.includes(n)).length)
    // A corrected result requires a fresh prize confirmation.
    const prize = entry.hits?.join() === hits.join() ? entry.prize : ""
    return { ...entry, hits, prize }
  })
}

function balance(entries: Entry[]) {
  let total = 0
  let paid = 0
  let received = 0
  for (const entry of entries) {
    const cost = cents(entry.cost)
    const prize = cents(entry.prize)
    if (!entry.hits || cost === null || prize === null) continue
    total++
    paid += cost
    received += prize
  }
  return { total, paid, received }
}

function TrialLedger({ report }: { report: Trial }) {
  const storageKey = "nex-lf-v1-" + report.owner
  const [entries, setEntries] = useState<Entry[]>([])
  const [status, setStatus] = useState("loading")
  useEffect(() => {
    try {
      const saved: Entry[] = JSON.parse(localStorage.getItem(storageKey) ?? "[]")
      const next = reconcile(saved, report.draws)
      if (JSON.stringify(next) !== JSON.stringify(saved)) localStorage.setItem(storageKey, JSON.stringify(next))
      setEntries(next)
      setStatus("ready")
    } catch {
      setStatus("failed")
    }
  }, [report, storageKey])
  function save(next: Entry[]) {
    try {
      localStorage.setItem(storageKey, JSON.stringify(next))
      setEntries(next)
    } catch {
      setStatus("failed")
    }
  }
  if (status === "failed") return <p role="alert">Falha no armazenamento local. Alterações podem não ter sido salvas.</p>
  if (status !== "ready") return <p>Carregando registros…</p>
  const target = report.last + 1
  const exists = entries.some(e => e.target === target)
  const { total, paid, received } = balance(entries)
  const brl = (amount: number) => (amount / 100).toLocaleString("pt-BR", {style:"currency", currency:"BRL"})
  return <section className="space-y-3 border-t pt-4">
    <h4 className="font-semibold">Acompanhamento local · {entries.length}/50 concursos</h4>
    <p>Salve os quatro jogos antes do sorteio. Após importar os resultados, execute a análise de novo para conferir os últimos 100 concursos. Os registros ficam somente neste navegador e podem ser perdidos ao limpar os dados.</p>
    <button type="button" className="rounded-lg border px-3 py-2 disabled:opacity-60" disabled={exists || entries.length >= 50}
      onClick={() => save([...entries, {target, games:report.games, cost:"", prize:""}])}>
      {exists ? "Concurso já salvo" : entries.length >= 50 ? "Série completa" : "Salvar simulação " + target}
    </button>
    <p>Informe os valores totais dos quatro jogos em reais. Use 0 para prêmio zero. O saldo inclui apenas concursos conferidos com ambos os valores preenchidos.</p>
    <p className="font-medium">{total} com valores · Custo {brl(paid)} · Prêmios {brl(received)} · Saldo {brl(received-paid)}</p>
    {entries.map(entry => <details key={entry.target} className="rounded-lg border p-3">
      <summary>Concurso {entry.target} · {entry.hits ? "Acertos por jogo — " + entry.hits.join(" / ") : "Sem resultado disponível"}</summary>
      {entry.games.map(game => <p className="font-mono" key={game.join()}>{game.join(" ")}</p>)}
      {(["cost","prize"] as const).map(field => <label key={field} className="mt-2 block">
        {field === "cost" ? "Custo total" : "Prêmio total"}
        <input className="ml-2 w-32 rounded border bg-background p-1" inputMode="decimal" maxLength={11}
          disabled={field === "prize" && !entry.hits} value={entry[field]}
          onChange={e => save(entries.map(row => row.target === entry.target ? {...row, [field]:e.target.value} : row))} />
        {entry[field] && cents(entry[field]) === null && " Valor inválido"}
      </label>)}
    </details>)}
  </section>
}
