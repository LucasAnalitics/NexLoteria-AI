import { useEffect, useRef, useState } from "react"
import { FlaskConical } from "lucide-react"

type Scores = {
  brier: number
  marginal_log_loss: number
  brier_delta_vs_uniform: number
  log_loss_delta_vs_uniform: number
}
type ModelKey = "uniform" | "historical_frequency" | "recent_frequency" | "equal_weight_ensemble"
type Period = { count: number; first: number; last: number }
type PortfolioMetrics = {
  portfolio_draw_observations: number
  portfolios_with_any_numerical_prize: number
  portfolios_without_numerical_prize: number
  tickets_with_numerical_prize: number
  ticket_draw_observations: number
  tiers: { matches: number; portfolios_with_tier: number; tickets_with_tier: number }[]
}
type PortfolioReport = {
  protocol: string
  scope: string
  holdout_draws: number
  first_contest: number
  last_contest: number
  portfolios_per_strategy: number
  games_per_portfolio: number
  strategies: Record<"uniform" | "diversity", PortfolioMetrics>
  note: string
}
type LabResponse = {
  count: number
  minimum: number
  maximum: number
  last_contest: number | null
  latest_stored_date: string | null
  missing_before_last: number | null
  status: "empty" | "insufficient" | "incomplete" | "invalid" | "unverified_source" | "limit" | "ready"
  report: {
    protocol: string
    train: Period
    holdout: Period
    models: Record<ModelKey, Scores>
    portfolio_comparison?: PortfolioReport
    note: string
  } | null
}

const labels: Record<ModelKey, string> = {
  uniform: "Referência uniforme",
  historical_frequency: "Frequência histórica",
  recent_frequency: "Frequência recente",
  equal_weight_ensemble: "Ensemble",
}
const messages: Record<LabResponse["status"], string> = {
  empty: "Aguardando importação de concursos.",
  insufficient: "A amostra ainda não atingiu o mínimo para análise.",
  incomplete: "Existem concursos ausentes desde o concurso 1.",
  invalid: "O histórico contém inconsistências. Revise a importação.",
  unverified_source: "Os registros não possuem metadados de origem Caixa aceitos.",
  limit: "O histórico excede o limite de processamento desta versão.",
  ready: "Histórico contínuo até o último concurso armazenado; atualidade e origem precisam de confirmação independente.",
}
const fmt = (value: number) => value.toLocaleString("pt-BR", {
  minimumFractionDigits: 6, maximumFractionDigits: 6,
})

function PortfolioComparison({ report }: { report: PortfolioReport }) {
  const { uniform, diversity } = report.strategies
  const fmtCount = (value: number | undefined) => value === undefined ? "—" : value.toLocaleString("pt-BR")
  return <section className="space-y-3 border-t pt-4">
    <h3 className="font-semibold">Comparação de conjuntos por faixa de acertos</h3>
    <p className="text-xs text-muted-foreground">
      {report.portfolios_per_strategy} grupos fixos de {report.games_per_portfolio} combinações por método · {fmtCount(report.holdout_draws)} concursos reservados ({report.first_contest} a {report.last_contest}) · {report.scope}
    </p>
    <p className="text-xs text-muted-foreground">
      Protocolo: {report.protocol}. Cada método teve {fmtCount(uniform.portfolio_draw_observations)} comparações grupo–concurso.
    </p>
    <div className="overflow-x-auto">
      <table className="w-full text-left text-sm">
        <caption className="pb-2 text-left text-xs text-muted-foreground">Grupos com pelo menos uma combinação na faixa indicada. Resultados retrospectivos, não previsões.</caption>
        <thead><tr className="border-b">
          <th scope="col" className="p-2">Faixa</th>
          <th scope="col" className="p-2">Uniforme</th>
          <th scope="col" className="p-2">Diversidade</th>
        </tr></thead>
        <tbody>
          {uniform.tiers.map(tier => <tr className="border-b" key={tier.matches}>
            <th scope="row" className="p-2 font-medium">{tier.matches} acertos</th>
            <td className="p-2 tabular-nums">{fmtCount(tier.portfolios_with_tier)}</td>
            <td className="p-2 tabular-nums">{fmtCount(diversity.tiers.find(t => t.matches === tier.matches)?.portfolios_with_tier)}</td>
          </tr>)}
          <tr className="border-b">
            <th scope="row" className="p-2 font-medium">Alguma faixa numérica</th>
            <td className="p-2 tabular-nums">{fmtCount(uniform.portfolios_with_any_numerical_prize)}</td>
            <td className="p-2 tabular-nums">{fmtCount(diversity.portfolios_with_any_numerical_prize)}</td>
          </tr>
          <tr className="border-b">
            <th scope="row" className="p-2 font-medium">Nenhuma faixa numérica</th>
            <td className="p-2 tabular-nums">{fmtCount(uniform.portfolios_without_numerical_prize)}</td>
            <td className="p-2 tabular-nums">{fmtCount(diversity.portfolios_without_numerical_prize)}</td>
          </tr>
        </tbody>
      </table>
    </div>
    <p className="text-xs text-muted-foreground">{report.note}</p>
  </section>
}

export function Laboratory({ modality }: { modality: string }) {
  const [result, setResult] = useState<LabResponse | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const request = useRef<AbortController | null>(null)

  useEffect(() => () => request.current?.abort(), [])

  async function run() {
    request.current?.abort()
    const controller = new AbortController()
    request.current = controller
    setLoading(true)
    setError(null)
    setResult(null)
    try {
      const token = localStorage.getItem("access_token")
      if (!token) throw new Error("Entre novamente na sua conta.")
      const response = await fetch(
        `${import.meta.env.VITE_API_URL ?? ""}/api/v1/analytics/laboratory/${modality}`,
        { headers: { Authorization: `Bearer ${token}` }, signal: controller.signal },
      )
      if (!response.ok) throw new Error(response.status === 401 || response.status === 403
        ? "Sessão expirada. Entre novamente na sua conta."
        : "Não foi possível consultar o laboratório. Verifique a API e o banco.")
      const payload = await response.json() as LabResponse
      if (!controller.signal.aborted) setResult(payload)
    } catch (reason) {
      if (!controller.signal.aborted) setError(reason instanceof Error ? reason.message : "Falha de conexão.")
    } finally {
      if (!controller.signal.aborted) setLoading(false)
    }
  }

  return (
    <article className="rounded-2xl border bg-card p-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="flex items-center gap-2 text-lg font-semibold">
            <FlaskConical className="size-5 text-emerald-500" /> Laboratório comparativo
          </h2>
          <p className="text-sm text-muted-foreground">Avaliação histórica fora da amostra · protocolo fixo</p>
        </div>
        <button type="button" onClick={run} disabled={loading}
          className="rounded-lg border border-emerald-500 px-4 py-2 text-sm font-medium text-emerald-500 hover:bg-emerald-500/10 disabled:opacity-50">
          {loading ? "Analisando..." : "Analisar histórico"}
        </button>
      </div>
      <div aria-live="polite" className="mt-4 space-y-4">
        {error && <p role="alert" className="text-sm text-muted-foreground">{error}</p>}
        {!result && !error && !loading && <p className="text-sm text-muted-foreground">Consulte os dados importados. Nenhum valor simulado será apresentado como resultado real.</p>}
        {result && <>
          <div className="grid gap-3 sm:grid-cols-3">
            {[
              ["Concursos lidos", result.count.toLocaleString("pt-BR")],
              ["Concursos ausentes", result.missing_before_last?.toLocaleString("pt-BR") ?? "—"],
              ["Último armazenado", result.last_contest?.toLocaleString("pt-BR") ?? "—"],
            ].map(([label, value]) => (
              <div key={label} className="rounded-xl border p-3">
                <p className="text-xs text-muted-foreground">{label}</p>
                <p className="text-xl font-semibold tabular-nums">{value}</p>
              </div>
            ))}
          </div>
          <p className="text-sm text-muted-foreground">{messages[result.status]} {result.latest_stored_date && `Data local mais recente: ${result.latest_stored_date.split("-").reverse().join("/")}.`}</p>
          <p className="text-xs text-muted-foreground">Mínimo: {result.minimum} concursos · Limite: {result.maximum.toLocaleString("pt-BR")} · Origem declarada pelo importador, não autenticada automaticamente.</p>
          {result.report && <div className="space-y-3">
            <p className="text-sm">Treino: {result.report.train.count} concursos · Teste reservado: {result.report.holdout.count} concursos</p>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <caption className="pb-2 text-left text-xs text-muted-foreground">Métricas marginais: menor erro é melhor na amostra avaliada.</caption>
                <thead><tr className="border-b">
                  <th scope="col" className="p-2">Modelo</th>
                  <th scope="col" className="p-2">Brier</th>
                  <th scope="col" className="p-2">Log-loss</th>
                  <th scope="col" className="p-2">Diferença Brier</th>
                </tr></thead>
                <tbody>{(Object.keys(labels) as ModelKey[]).map(key => {
                  const scores = result.report?.models[key]
                  if (!scores) return null
                  return <tr key={key} className="border-b">
                    <th scope="row" className="p-2 font-medium">{labels[key]}</th>
                    <td className="p-2 tabular-nums">{fmt(scores.brier)}</td>
                    <td className="p-2 tabular-nums">{fmt(scores.marginal_log_loss)}</td>
                    <td className="p-2 tabular-nums">{fmt(scores.brier_delta_vs_uniform)}</td>
                  </tr>
                })}</tbody>
              </table>
            </div>
            <p className="text-xs text-muted-foreground">{result.report.note}</p>
            {result.report.portfolio_comparison && <PortfolioComparison report={result.report.portfolio_comparison} />}
          </div>}
        </>}
      </div>
    </article>
  )
}
