import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

interface GlassPanelProps {
  children: ReactNode;
  className?: string;
  highlighted?: boolean;
}

export function GlassPanel({
  children,
  className,
  highlighted = false,
}: GlassPanelProps) {
  return (
    <div
      className={cn(
        "burgundy-glass rounded-sm transition-colors duration-300",
        highlighted && "border-[#D4AF37]/60 shadow-[0_0_36px_rgba(212,175,55,0.14)]",
        className,
      )}
    >
      {children}
    </div>
  );
}
