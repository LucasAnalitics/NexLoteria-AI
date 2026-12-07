import { FlaskConical } from "lucide-react"
import report from "@/data/hybrid-exact.json"

type Method = keyof typeof report.methods
const labels: Record<Method, string> = {
  annealing: "Annealing (referência)",
  hybrid11: "Híbrido — foco 11+",
  hybrid_balanced: "Híbrido — multiobjetivo",
}
const methods = Object.keys(labels) as Method[]
const format = (count: number, n: number) =>
  (count / n * 100).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 6 }) + "%"

export function HybridResearch() {
  return (
    <article className="rounded-2xl border bg-card p-5 space-y-4">
      <div>
        <div className="flex flex-wrap items-center gap-2">
          <h2 className="flex items-center gap-2 text-lg font-semibold">
            <FlaskConical className="size-5 text-emerald-500" /> Laboratório híbrido
          </h2>
          <span className="rounded-full border px-2 py-1 text-xs">Experimental · Lotofácil</span>
        </div>
        <p className="text-sm text-muted-foreground">Enumeração matemática completa, não histórico de sorteios.</p>
      </div>
      <div className="grid gap-3 sm:grid-cols-2">
        <div className="rounded-xl border p-3">
          <p className="text-xs text-muted-foreground">Resultados possíveis por grupo</p>
          <p className="text-xl font-semibold tabular-nums">{report.outcomes.toLocaleString("pt-BR")}</p>
        </div>
        <div className="rounded-xl border p-3">
          <p className="text-xs text-muted-foreground">Grupos fixos por método</p>
          <p className="text-xl font-semibold">{report.groups_per_method} × {report.games_per_group} jogos</p>
        </div>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm">
          <caption className="pb-2 text-left text-xs text-muted-foreground">Cobertura de resultados com pelo menos uma combinação no limiar (ou acima). As linhas são cumulativas.</caption>
          <thead><tr className="border-b">
            <th scope="col" className="p-2">Limiar</th>
            {methods.map(m => <th scope="col" className="p-2" key={m}>{labels[m]}</th>)}
          </tr></thead>
          <tbody>
            {report.methods.annealing.thresholds.map((t,i) => <tr key={t.matches} className="border-b">
              <th scope="row" className="p-2 font-medium">{t.matches}+ acertos</th>
              {methods.map(m => <td key={m} className="p-2 tabular-nums">{format(report.methods[m].thresholds[i].count, report.methods[m].observations)}</td>)}
            </tr>)}
          </tbody>
        </table>
      </div>
      <p className="text-sm text-muted-foreground">Mesmo total esperado de combinações premiadas e mesma cobertura do prêmio principal nos três métodos. Não aumentamos a quantidade de jogos.</p>
      <p className="text-xs text-muted-foreground">{report.note}</p>
      <p className="text-xs text-muted-foreground">Protocolo: {report.protocol}. Relatório pré-calculado; sem execução pesada no navegador.</p>
    </article>
  )
}
