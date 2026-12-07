import { useSuspenseQuery } from "@tanstack/react-query"
import { createFileRoute, redirect } from "@tanstack/react-router"
import { Suspense, useState } from "react"

import { type UserPublic, UsersService } from "@/client"
import AddUser from "@/components/Admin/AddUser"
import { columns, type UserTableData } from "@/components/Admin/columns"
import { DataTable } from "@/components/Common/DataTable"
import PendingUsers from "@/components/Pending/PendingUsers"
import useAuth from "@/hooks/useAuth"

function getUsersQueryOptions() {
  return {
    queryFn: async () =>
      (await UsersService.readUsers({ query: { skip: 0, limit: 100 } })).data,
    queryKey: ["users"],
  }
}

export const Route = createFileRoute("/_layout/admin")({
  component: Admin,
  beforeLoad: async () => {
    const { data: user } = await UsersService.readUserMe()
    if (!user.is_superuser) {
      throw redirect({
        to: "/",
      })
    }
  },
  head: () => ({
    meta: [
      {
        title: "Admin - FastAPI Template",
      },
    ],
  }),
})

function UsersTableContent() {
  const { user: currentUser } = useAuth()
  const { data: users } = useSuspenseQuery(getUsersQueryOptions())

  const tableData: UserTableData[] = users.data.map((user: UserPublic) => ({
    ...user,
    isCurrentUser: currentUser?.id === user.id,
  }))

  return <DataTable columns={columns} data={tableData} />
}

function UsersTable() {
  return (
    <Suspense fallback={<PendingUsers />}>
      <UsersTableContent />
    </Suspense>
  )
}

function Admin() {
  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Users</h1>
          <p className="text-muted-foreground">
            Manage user accounts and permissions
          </p>
        </div>
        <AddUser />
      </div>
      <UsersTable />
      <HistoryImport />
      <OfficialCheck />
    </div>
  )
}


function historyBatches(csv: string): string[] {
  const [header, ...lines] = csv.replace(/^\uFEFF/, "").split(/\r\n|\n|\r/)
  if (header !== "modalidade,concurso,data,dezenas") throw new Error("Cabeçalho CSV inválido")
  const rows = lines.filter((line) => line.trim() !== "")
  if (!rows.length || rows.length > 10000) throw new Error("Informe de 1 a 10.000 concursos")
  const keys = new Set<string>()
  for (const [index, row] of rows.entries()) {
    const fields = row.split(",")
    if (fields.length !== 4 || !/^[a-z]+$/i.test(fields[0].trim()) || !/^\d+$/.test(fields[1].trim()) || !/^\d{4}-\d{2}-\d{2}$/.test(fields[2]) || !/^\d+( +\d+)*$/.test(fields[3])) {
      throw new Error(`Registro ${index + 1}: use CSV canônico, sem aspas e sem quebras internas`)
    }
    const key = `${fields[0].trim().toLowerCase()}/${Number(fields[1])}`
    if (keys.has(key)) throw new Error(`Concurso duplicado: ${key}`)
    keys.add(key)
  }
  const batches: string[] = []
  for (let i = 0; i < rows.length; i += 500) {
    const batch = [header, ...rows.slice(i, i + 500)].join("\n")
    if (new TextEncoder().encode(batch).length > 250000) throw new Error("Lote excede o limite de tamanho")
    batches.push(batch)
  }
  return batches
}

function HistoryImport() {
  const [csv, setCsv] = useState("")
  const [modality, setModality] = useState("lotofacil")
  const [source, setSource] = useState("")
  const [validated, setValidated] = useState(false)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState("")

  async function audit() {
    setBusy(true)
    setValidated(false)
    setMessage("")
    let matched = 0
    let total = 0
    let missing: { modality: string; contest: number }[] = []
    let divergent: { modality: string; contest: number; fields: string[] }[] = []
    try {
      const batches = historyBatches(csv)
      const token = localStorage.getItem("access_token")
      for (const batch of batches) {
        const response = await fetch(`${import.meta.env.VITE_API_URL ?? ""}/api/v1/analytics/history/audit`, {
          method: "POST",
          headers: { "Content-Type": "application/json", Authorization: `Bearer ${token ?? ""}` },
          body: JSON.stringify({ csv: batch, source_url: source }),
        })
        const result = await response.json()
        if (!response.ok) throw new Error("Conferência recusada")
        matched += result.matched
        total += result.reference_count
        missing = missing.concat(result.missing)
        divergent = divergent.concat(result.divergent)
        setMessage(`Conferidos ${total} registros...`)
      }
      const details = [
        ...missing.map(r => `${r.modality}/${r.contest}: ausente`),
        ...divergent.map(r => `${r.modality}/${r.contest}: ${r.fields.join(", ")} divergente`),
      ]
      setMessage(`${total} referências conferidas; ${matched} coincidentes, ${missing.length} ausentes, ${divergent.length} divergentes. Nenhuma gravação. A origem oficial não foi autenticada.\n${details.join("\n")}`)
    } catch (error) {
      setMessage(`Conferência incompleta: ${total} registros processados. Nenhuma gravação. ${error instanceof Error ? error.message : "Falha"}`)
    } finally {
      setBusy(false)
    }
  }

  async function run(apply: boolean) {
    setBusy(true)
    setMessage("")
    setValidated(false)
    let completed = 0
    let totalValidated = 0
    let totalInserted = 0
    let totalMatched = 0
    let totalMissing = 0
    try {
      const batches = historyBatches(csv)
      const token = localStorage.getItem("access_token")
      for (const batch of batches) {
        setMessage(`Lote ${completed + 1} de ${batches.length}...`)
        const response = await fetch(
          `${import.meta.env.VITE_API_URL ?? ""}/api/v1/analytics/history/import`,
          {
            method: "POST",
            headers: { "Content-Type": "application/json", Authorization: `Bearer ${token ?? ""}` },
            body: JSON.stringify({ csv: batch, source_url: source, apply }),
          },
        )
        const result = await response.json()
        if (!response.ok) throw new Error(typeof result.detail === "string" ? result.detail : "Importação recusada")
        totalValidated += result.validated
        totalInserted += result.inserted
        totalMatched += result.matched
        totalMissing += result.missing
        completed += 1
      }
      if (apply) {
        setMessage(`${totalValidated} concursos validados; ${totalMatched} já existentes; ${totalInserted} novos registros gravados em ${completed} lotes.`)
      } else {
        setMessage(`${totalValidated} concursos validados; ${totalMatched} já existentes; ${totalMissing} novos a importar. Nenhuma gravação. ${totalMissing === 0 ? "Histórico do arquivo já presente no banco." : "Confira a origem antes de gravar."}`)
      }
      setValidated(!apply && totalMissing > 0)
    } catch (error) {
      const detail = error instanceof Error ? error.message : "Falha na importação"
      setMessage(`${detail}. ${completed} lotes concluídos; ${totalInserted} novos registros confirmados. Valide novamente para retomar.`)
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="flex flex-col gap-3 rounded-lg border p-4">
      <h2 className="text-xl font-semibold">Importar histórico</h2>
      <p className="text-sm text-muted-foreground">CSV revisado, até 10.000 concursos por arquivo; divisão automática em lotes de 500. Cada lote é gravado separadamente. Cabeçalho: modalidade,concurso,data,dezenas. Datas AAAA-MM-DD; dezenas separadas por espaço. Valide antes de gravar.</p>
      <label className="flex flex-col gap-1 text-sm">
        URL HTTPS da fonte
        <input className="rounded border bg-background p-2" type="url" value={source} disabled={busy} onChange={(e) => { setSource(e.target.value); setValidated(false) }} />
      </label>
      <label className="flex flex-col gap-1 text-sm">
        Selecionar arquivo CSV (até 2 MB)
        <input type="file" accept=".csv,text/csv" disabled={busy} onChange={async (e) => {
          const input = e.currentTarget
          const file = input.files?.[0]
          if (!file) return
          setValidated(false)
          setBusy(true)
          try {
            if (file.size > 2000000) throw new Error("Arquivo excede 2 MB")
            const value = await file.text()
            historyBatches(value)
            setCsv(value)
            setMessage(`Arquivo carregado: ${file.name}. Valide antes de gravar.`)
          } catch (error) {
            setCsv("")
            setMessage(error instanceof Error ? error.message : "Falha ao ler arquivo")
          } finally {
            setBusy(false)
            input.value = ""
          }
        }} />
      </label>
      <label className="flex flex-col gap-1 text-sm">
        Modalidade da planilha Excel
        <select className="rounded border bg-background p-2" value={modality} disabled={busy} onChange={(e) => { setModality(e.target.value); setValidated(false) }}>
          <option value="lotofacil">Lotofácil</option>
          <option value="megasena">Mega-Sena</option>
          <option value="quina">Quina</option>
          <option value="lotomania">Lotomania</option>
          <option value="timemania">Timemania</option>
          <option value="diadesorte">Dia de Sorte</option>
        </select>
      </label>
      <label className="flex flex-col gap-1 text-sm">
        Selecionar planilha XLSX (até 5 MB; informe a URL da fonte acima)
        <input type="file" accept=".xlsx" disabled={busy || !source} onChange={async (e) => {
          const input = e.currentTarget
          const file = input.files?.[0]
          if (!file) return
          setBusy(true)
          setValidated(false)
          setCsv("")
          setMessage("Convertendo planilha sem gravar...")
          try {
            if (file.size > 5000000) throw new Error("Planilha excede 5 MB")
            const token = localStorage.getItem("access_token")
            const query = new URLSearchParams({ modality, source_url: source })
            const response = await fetch(`${import.meta.env.VITE_API_URL ?? ""}/api/v1/analytics/history/convert-xlsx?${query}`, {
              method: "POST",
              headers: { "Content-Type": "application/octet-stream", Authorization: `Bearer ${token ?? ""}` },
              body: file,
              signal: AbortSignal.timeout(60000),
            })
            const result = await response.json()
            if (!response.ok) throw new Error(typeof result.detail === "string" ? result.detail : "Planilha recusada")
            historyBatches(result.csv)
            setCsv(result.csv)
            setMessage("Planilha convertida. Nenhuma gravação. Confira a modalidade, origem e valide o CSV.")
          } catch (error) {
            setMessage(error instanceof Error ? error.message : "Falha na conversão")
          } finally {
            setBusy(false)
            input.value = ""
          }
        }} />
      </label>
      <p className="text-xs text-muted-foreground">Excel: primeira aba ativa, primeira linha com Concurso, Data do Sorteio e Bola1, Bola2… (ou Dezena1…). Origem informada pelo usuário; não autenticada.</p>
      <label className="flex flex-col gap-1 text-sm">
        Conteúdo do CSV
        <textarea className="min-h-32 rounded border bg-background p-2 font-mono" value={csv} maxLength={2000000} disabled={busy} onChange={(e) => { setCsv(e.target.value); setValidated(false) }} />
      </label>
      <div className="flex flex-wrap gap-2">
        <button type="button" className="rounded border px-4 py-2 disabled:opacity-50" disabled={busy || !csv || !source} onClick={() => void run(false)}>Validar CSV</button>
        <button type="button" className="rounded border px-4 py-2 disabled:opacity-50" disabled={busy || !csv || !source} onClick={() => void audit()}>Conferir com banco</button>
        <button type="button" className="rounded bg-primary px-4 py-2 text-primary-foreground disabled:opacity-50" disabled={busy || !validated} onClick={() => void run(true)}>Gravar histórico</button>
      </div>
      <p role="status" className="text-sm whitespace-pre-wrap break-words">{message || (busy ? "Processando..." : "")}</p>
    </section>
  )
}


function OfficialCheck() {
  const [contest, setContest] = useState("3840")
  const [provider, setProvider] = useState("caixa")
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState("")
  async function check() {
    setBusy(true)
    const source = provider === "caixa" ? "Caixa" : "API de terceiros"
    setMessage(`Consultando ${source}...`)
    try {
      const token = localStorage.getItem("access_token")
      const query = "?provider=" + encodeURIComponent(provider) + (contest ? "&contest=" + encodeURIComponent(contest) : "")
      const response = await fetch(`${import.meta.env.VITE_API_URL ?? ""}/api/v1/analytics/history/official-check/lotofacil${query}`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token ?? ""}` },
        signal: AbortSignal.timeout(60000),
      })
      const report = await response.json()
      if (!response.ok) throw new Error(typeof report.detail === "string" ? report.detail : "Consulta recusada")
      setMessage(`Concurso ${report.contest} (${report.drawn_on}): ${report.matched ? "coincide com o banco" : report.missing.length ? "ausente no banco" : "divergente do banco"}. Fonte: ${source}. ${report.behind_local ? "Fonte atrasada em relação ao banco. " : ""}${provider === "third_party" ? "Não é confirmação oficial; atualidade global não confirmada. " : ""}Nenhum registro alterado.`)
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Consulta indisponível")
    } finally { setBusy(false) }
  }
  return <section className="flex flex-col gap-3 rounded-lg border p-4">
    <h2 className="text-xl font-semibold">Conferência de resultados · Lotofácil</h2>
    <p className="text-sm text-muted-foreground">Consulta individual, sem gravação. A fonte alternativa pode estar atrasada e não certifica resultados oficiais. Deixe o campo vazio para consultar o último resultado disponível na fonte selecionada.</p>
    <label className="flex flex-col gap-1 text-sm">Fonte
      <select value={provider} disabled={busy} onChange={e => { setProvider(e.target.value); setMessage("") }} className="rounded border bg-background p-2">
        <option value="caixa">Portal Caixa</option>
        <option value="third_party">API de terceiros (Guto Alves)</option>
      </select>
    </label>
    <label className="flex flex-col gap-1 text-sm">Número do concurso
      <input type="number" min={1} max={2147483647} step={1} value={contest} disabled={busy}
        onChange={e => { setContest(e.target.value); setMessage("") }} className="rounded border bg-background p-2" />
    </label>
    <button type="button" disabled={busy || (contest !== "" && (!/^\d+$/.test(contest) || Number(contest) < 1 || Number(contest) > 2147483647))}
      onClick={() => void check()} className="rounded border px-4 py-2 disabled:opacity-50">Consultar fonte</button>
    <p role="status" className="text-sm">{message}</p>
  </section>
}
