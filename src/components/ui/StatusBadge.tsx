import type { FunctionalStatus } from "@/types/domain";
import { cn } from "@/lib/utils";

interface StatusBadgeProps {
  status: FunctionalStatus;
  label: string;
  className?: string;
  pulse?: boolean;
}

const STATUS_STYLES: Record<FunctionalStatus, string> = {
  success: "border-[#22C55E]/40 bg-[#22C55E]/10 text-[#22C55E]",
  error: "border-[#EF4444]/40 bg-[#EF4444]/10 text-[#EF4444]",
  pending: "border-[#F59E0B]/40 bg-[#F59E0B]/10 text-[#F59E0B]",
  ongoing: "border-[#3B82F6]/40 bg-[#3B82F6]/10 text-[#3B82F6]",
  upcoming: "border-[#94A3B8]/40 bg-[#94A3B8]/10 text-[#94A3B8]",
};

const DOT_STYLES: Record<FunctionalStatus, string> = {
  success: "bg-[#22C55E]",
  error: "bg-[#EF4444]",
  pending: "bg-[#F59E0B]",
  ongoing: "bg-[#3B82F6]",
  upcoming: "bg-[#94A3B8]",
};

export function StatusBadge({
  status,
  label,
  className,
  pulse = false,
}: StatusBadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-2 rounded-full border px-3 py-1 font-[family-name:var(--font-mono)] text-[11px] font-medium uppercase tracking-wider",
        STATUS_STYLES[status],
        className,
      )}
    >
      <span
        aria-hidden="true"
        className={cn(
          "h-1.5 w-1.5 rounded-full",
          DOT_STYLES[status],
          pulse && "animate-pulse",
        )}
      />
      {label}
    </span>
  );
}
