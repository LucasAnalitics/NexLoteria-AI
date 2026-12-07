import { expect, test } from "@playwright/test"

test("dashboard reads authenticated sync status and switches modality", async ({ page }) => {
  await page.goto("/")
  await expect(page.getByRole("heading", { name: "Sincronização dos resultados" })).toBeVisible()
  await expect(page.getByText("Último concurso no banco:", { exact: false })).toBeVisible()
  const response = page.waitForResponse(r => r.url().includes("/analytics/data-status/megasena") && r.status() === 200)
  await page.getByRole("button", { name: "Mega-Sena", exact: true }).click()
  expect((await (await response).json()).modality).toBe("megasena")
  await expect(page.getByText("Último concurso no banco:", { exact: false })).toBeVisible()
})

test("mobile dashboard refreshes from the local API", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.clock.install()
  await page.goto("/")
  await expect(page.getByText("Último concurso no banco:", { exact: false })).toBeVisible()
  await expect(page.getByText("Última leitura do banco:", { exact: false })).not.toContainText("Não registrada")
  const status = page.waitForResponse(r => r.url().includes("/analytics/data-status/lotofacil") && r.status() === 200)
  const history = page.waitForResponse(r => r.url().includes("/analytics/history/lotofacil") && r.status() === 200)
  await page.clock.fastForward(65000)
  expect((await (await status).json()).freshness_guaranteed).toBe(false)
  expect((await (await history).json()).data).toBeDefined()
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
})

test("beta exposes release version and safe capabilities", async ({ page }) => {
  const manifest = page.waitForResponse(r => r.url().includes("/analytics/release") && r.status() === 200)
  await page.goto("/")
  const release = await (await manifest).json()
  await expect(page.getByText(`ACESSO BETA · ${release.version}`)).toBeVisible()
  await expect(page.getByRole("heading", { name: "Laboratório experimental" })).toBeVisible()
  if (release.research_enabled) {
    await page.getByRole("button", { name: "Abrir pesquisa" }).click()
    await expect(page.getByRole("heading", { name: "Simulação Monte Carlo" })).toBeVisible()
    await page.getByRole("button", { name: "Fechar pesquisa" }).click()
    await expect(page.getByRole("heading", { name: "Simulação Monte Carlo" })).toHaveCount(0)
  } else {
    await expect(page.getByText("Pesquisa não liberada neste ambiente.")).toBeVisible()
  }
  if (release.generator_enabled) {
    const response = page.waitForResponse(r => r.url().includes("/analytics/combinations/lotofacil") && r.status() === 200)
    await page.getByRole("button", { name: "Gerar combinações" }).click()
    expect((await (await response).json()).games).toHaveLength(1)
    await expect(page.getByText("Combinação 1", { exact: true })).toBeVisible()
  } else {
    await expect(page.getByText("Módulo indisponível até confirmação da liberação.")).toBeVisible()
  }
})

test("public signup follows release policy", async ({ browser, baseURL }) => {
  const context = await browser.newContext({ storageState: { cookies: [], origins: [] } })
  try {
    const page = await context.newPage()
    const manifest = page.waitForResponse(r => r.url().includes("/analytics/release") && r.status() === 200)
    await page.goto(`${baseURL}/signup`)
    const release = await (await manifest).json()
    if (release.public_signup_enabled) {
      await expect(page.getByRole("button", { name: "Sign Up" })).toBeVisible()
    } else {
      await expect(page.getByRole("heading", { name: "Cadastro fechado" })).toBeVisible()
      await expect(page.getByRole("button", { name: "Sign Up" })).toHaveCount(0)
    }
  } finally {
    await context.close()
  }
})
