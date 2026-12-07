import { Activity } from "lucide-react"
import report from "@/data/stability-exact.json"

type Method = keyof typeof report.methods
const labels: Record<Method,string> = {
  uniform: "Uniforme",
  diversity: "Diversidade",
  cyclic_wheel: "Fechamento cíclico",
  greedy: "Busca gulosa",
  genetic: "Genético",
  annealing: "Annealing",
  hybrid11: "Híbrido 11+",
  hybrid_balanced: "Híbrido multiobjetivo",
}
const format = (v: number) => (v*100).toLocaleString("pt-BR",{minimumFractionDigits:2,maximumFractionDigits:3})+"%"
export function StabilityResearch() {
  return <article className="rounded-2xl border bg-card p-5 space-y-4">
    <div>
      <h2 className="flex items-center gap-2 font-semibold text-lg"><Activity className="size-5 text-emerald-500" /> Estabilidade dos métodos</h2>
      <p className="text-sm text-muted-foreground">Lotofácil · {report.groups_per_method} grupos inéditos de {report.games_per_group} combinações por método. Enumeração matemática completa, não resultados históricos.</p>
    </div>
    <p className="text-sm">{report.group_outcome_observations.toLocaleString("pt-BR")} comparações grupo–resultado. Todos os grupos incluídos.</p>
    <div className="overflow-x-auto">
      <table className="w-full text-left text-sm">
        <caption className="pb-2 text-left text-xs text-muted-foreground">Cobertura teórica de 11 ou mais acertos em pelo menos uma combinação. Dispersão descritiva entre grupos.</caption>
        <thead><tr className="border-b"><th scope="col" className="p-2">Método</th><th scope="col" className="p-2">Média</th><th scope="col" className="p-2">Mínimo</th><th scope="col" className="p-2">Máximo</th></tr></thead>
        <tbody>{(Object.keys(labels) as Method[]).map(m=>{
          const s=report.methods[m].coverage_summary
          return <tr className="border-b" key={m}><th scope="row" className="p-2 font-medium">{labels[m]}</th><td className="p-2 tabular-nums">{format(s.mean)}</td><td className="p-2 tabular-nums">{format(s.min)}</td><td className="p-2 tabular-nums">{format(s.max)}</td></tr>
        })}</tbody>
      </table>
    </div>
    <p className="text-xs text-muted-foreground">{report.note}</p>
    <p className="text-xs text-muted-foreground">Nenhum método aumentou a cobertura do prêmio principal ou a quantidade esperada de combinações premiadas. Não é prova de retorno financeiro ou vantagem preditiva.</p>
  </article>
}
