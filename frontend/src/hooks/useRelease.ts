import { useQuery } from "@tanstack/react-query"

export type Release = {
  product: string
  version: string
  channel: string
  generator_enabled: boolean
  research_enabled: boolean
  public_signup_enabled: boolean
  allowed_strategies: string[]
  places_bets: boolean
  predictive_advantage_validated: boolean
}

export function useRelease() {
  return useQuery({
    queryKey: ["nexloteria-release"],
    queryFn: async ({ signal }): Promise<Release> => {
      const response = await fetch(`${import.meta.env.VITE_API_URL ?? ""}/api/v1/analytics/release`, {
        signal, cache: "no-store",
      })
      if (!response.ok) throw new Error("Versão indisponível")
      return response.json()
    },
    retry: false,
    staleTime: 30_000,
    refetchInterval: 60_000,
  })
}
