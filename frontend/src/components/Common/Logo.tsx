import { Link } from "@tanstack/react-router"
import { Orbit } from "lucide-react"
import { cn } from "@/lib/utils"

interface LogoProps {
  variant?: "full" | "icon" | "responsive"
  className?: string
  asLink?: boolean
}

export function Logo({ variant = "full", className, asLink = true }: LogoProps) {
  const content = (
    <span className={cn("inline-flex items-center gap-2", className)}>
      <Orbit aria-hidden="true" className="size-7 shrink-0 text-emerald-500" />
      {variant !== "icon" && (
        <span className={cn("flex flex-col", variant === "responsive" && "group-data-[collapsible=icon]:hidden")}>
          <span className="text-sm font-bold tracking-tight">NEXLOTERIA AI</span>
          <span className="text-[10px] text-muted-foreground">Nexora Technologies</span>
        </span>
      )}
      {variant === "icon" && <span className="sr-only">NexLoteria AI</span>}
    </span>
  )
  return asLink ? <Link to="/" aria-label="NexLoteria AI">{content}</Link> : content
}
