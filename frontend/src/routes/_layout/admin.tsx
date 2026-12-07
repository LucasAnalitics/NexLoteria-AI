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
    </div>
  )
}


function HistoryImport() {
  const [csv, setCsv] = useState("")
  const [source, setSource] = useState("")
  const [validated, setValidated] = useState(false)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState("")

  async function run(apply: boolean) {
    setBusy(true)
    setMessage("")
    setValidated(false)
    try {
      const token = localStorage.getItem("access_token")
      const response = await fetch(
        `${import.meta.env.VITE_API_URL ?? ""}/api/v1/analytics/history/import`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json", Authorization: `Bearer ${token ?? ""}` },
          body: JSON.stringify({ csv, source_url: source, apply }),
        },
      )
      const result = await response.json()
      if (!response.ok) throw new Error(typeof result.detail === "string" ? result.detail : "Importação recusada")
      setMessage(`${result.validated} concursos validados; ${result.inserted} novos registros gravados.`)
      setValidated(!apply)
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Falha na importação")
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="flex flex-col gap-3 rounded-lg border p-4">
      <h2 className="text-xl font-semibold">Importar histórico</h2>
      <p className="text-sm text-muted-foreground">CSV revisado, até 500 concursos por lote. Cabeçalho: modalidade,concurso,data,dezenas. Datas AAAA-MM-DD; dezenas separadas por espaço. Valide antes de gravar.</p>
      <label className="flex flex-col gap-1 text-sm">
        URL HTTPS da fonte
        <input className="rounded border bg-background p-2" type="url" value={source} disabled={busy} onChange={(e) => { setSource(e.target.value); setValidated(false) }} />
      </label>
      <label className="flex flex-col gap-1 text-sm">
        Conteúdo do CSV
        <textarea className="min-h-32 rounded border bg-background p-2 font-mono" value={csv} maxLength={250000} disabled={busy} onChange={(e) => { setCsv(e.target.value); setValidated(false) }} />
      </label>
      <div className="flex flex-wrap gap-2">
        <button type="button" className="rounded border px-4 py-2 disabled:opacity-50" disabled={busy || !csv || !source} onClick={() => void run(false)}>Validar CSV</button>
        <button type="button" className="rounded bg-primary px-4 py-2 text-primary-foreground disabled:opacity-50" disabled={busy || !validated} onClick={() => void run(true)}>Gravar histórico</button>
      </div>
      <p role="status" className="text-sm">{busy ? "Processando..." : message}</p>
    </section>
  )
}
