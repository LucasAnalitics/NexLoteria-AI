import { useEffect, useState } from "react"

type Metric = { observed_brier_delta: number; bonferroni_adjusted_p: number }
type Snapshot = { status: string; report: null | { quality: { count: number; last_contest: number }; calibration: { replicates: number; models: Record<string, Metric>; note: string } } }

export function ScientificReport({ modality }: { modality: string }) {
  const [data, setData] = useState<Snapshot | null>(null)
  const [error, setError] = useState(false)
  useEffect(() => {
    const controller = new AbortController()
    setData(null)
    setError(false)
    const token = localStorage.getItem("access_token")
    fetch(`${import.meta.env.VITE_API_URL ?? ""}/api/v1/analytics/research/${modality}`, {
      signal: controller.signal, cache: "no-store",
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    }).then(res => {
      if (!res.ok) throw new Error("Consulta indisponível")
      return res.json() as Promise<Snapshot>
    }).then(result => { if (!controller.signal.aborted) setData(result) })
      .catch(() => { if (!controller.signal.aborted) setError(true) })
    return () => controller.abort()
  }, [modality])
  const report = data?.report
  return <article className="rounded-2xl border bg-card p-5 space-y-3" aria-live="polite">
    <h2 className="text-lg font-semibold">Relatório científico</h2>
    {error ? <p role="alert">Consulta indisponível.</p> : !data ? <p>Consultando relatório...</p> : !report ? <p>{data.status === "pending" ? "Aguardando processamento do histórico atual." : "Histórico indisponível para pesquisa."}</p> : <>
      <p>{report.quality.count} concursos · até o concurso {report.quality.last_contest} · {report.calibration.replicates} simulações</p>
      <div className="overflow-x-auto"><table className="w-full text-sm text-left">
        <thead><tr><th>Modelo</th><th>Diferença Brier</th><th>p ajustado</th></tr></thead>
        <tbody>{Object.entries(report.calibration.models).map(([name, metric]) => <tr key={name} className="border-t"><td className="py-2">{name}</td><td>{metric.observed_brier_delta.toFixed(6)}</td><td>{metric.bonferroni_adjusted_p.toFixed(4)}</td></tr>)}</tbody>
      </table></div>
      <p className="text-sm text-muted-foreground">{report.calibration.note}</p>
    </>}
  </article>
}
