import { Dice5 } from "lucide-react"
import reports from "@/data/monte-carlo.json"

type Modality = keyof typeof reports
const percent = (value: number) => (value * 100).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 4 }) + "%"
const pp = (value: number) => (value * 100).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 3, signDisplay: "exceptZero" }) + " p.p."

export function MonteCarlo({ modality }: { modality: Modality }) {
  const report = reports[modality]
  const { uniform, diversity } = report.strategies
  const interval = report.paired_difference.approximate_95_interval
  return (
    <article className="rounded-2xl border bg-card p-5 space-y-4">
      <div>
        <div className="flex flex-wrap items-center gap-2">
          <h2 className="flex items-center gap-2 text-lg font-semibold"><Dice5 className="size-5 text-emerald-500" /> Simulação Monte Carlo</h2>
          <span className="rounded-full border px-2 py-1 text-xs">Dados virtuais</span>
        </div>
        <p className="text-sm text-muted-foreground">Estudo offline de grupos fixos. Não são resultados oficiais nem previsões.</p>
      </div>
      <div className="grid gap-3 sm:grid-cols-3">
        {[
          ["Sorteios virtuais", report.virtual_draws.toLocaleString("pt-BR")],
          ["Grupos por método", String(report.portfolios_per_strategy)],
          ["Combinações por grupo", String(report.games_per_portfolio)],
        ].map(([label, value]) => <div className="rounded-xl border p-3" key={label}>
          <p className="text-xs text-muted-foreground">{label}</p>
          <p className="text-xl font-semibold tabular-nums">{value}</p>
        </div>)}
      </div>
      <p className="text-xs text-muted-foreground">
        {report.group_draw_observations_per_strategy.toLocaleString("pt-BR")} comparações grupo–sorteio por método · {report.scope}
      </p>
      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm">
          <caption className="pb-2 text-left text-xs text-muted-foreground">Proporção simulada de grupos com ao menos uma combinação na faixa, sob sorteios uniformes.</caption>
          <thead><tr className="border-b"><th className="p-2" scope="col">Faixa</th><th className="p-2" scope="col">Uniforme</th><th className="p-2" scope="col">Diversidade</th></tr></thead>
          <tbody>
            {uniform.tiers.map(tier => {
              const other = diversity.tiers.find(t => t.matches === tier.matches)
              return <tr key={tier.matches} className="border-b">
                <th scope="row" className="p-2 font-medium">{tier.matches} acertos</th>
                <td className="p-2 tabular-nums">{tier.groups_with_tier === 0 ? "Não observado" : percent(tier.rate)}</td>
                <td className="p-2 tabular-nums">{!other ? "—" : other.groups_with_tier === 0 ? "Não observado" : percent(other.rate)}</td>
              </tr>
            })}
            <tr className="border-b"><th scope="row" className="p-2 font-medium">Alguma faixa numérica</th>
              <td className="p-2 tabular-nums">{percent(uniform.any_award_rate)}</td>
              <td className="p-2 tabular-nums">{percent(diversity.any_award_rate)}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <div className="rounded-xl border p-3 space-y-1">
        <p className="text-sm font-medium">Diferença observada · diversidade − uniforme</p>
        <p className="text-lg tabular-nums">{pp(report.paired_difference.diversity_minus_uniform)}</p>
        <p className="text-xs text-muted-foreground">{interval ? `Intervalo aproximado de 95%: ${pp(interval[0])} a ${pp(interval[1])}.` : "Intervalo não estimado: dados insuficientes ou diferença degenerada."}</p>
      </div>
      <p className="text-xs text-muted-foreground">
        Média teórica de combinações premiadas por grupo: {report.expected_awarded_tickets_per_group.toLocaleString("pt-BR", { maximumFractionDigits: 4 })} em ambos os métodos. Distribuir os acertos entre grupos não implica aumentar essa média nem o retorno financeiro.
      </p>
      <p className="text-xs text-muted-foreground">Protocolo: {report.protocol}. Relatório pré-calculado e versionado; não usa o histórico real nem ajusta o gerador.</p>
      <p className="text-xs text-muted-foreground">{report.note}</p>
    </article>
  )
}
