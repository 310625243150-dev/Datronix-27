import { cn } from "@/lib/utils";

interface GoldHairlineDividerProps {
  className?: string;
}

export function GoldHairlineDivider({ className }: GoldHairlineDividerProps) {
  return (
    <div
      role="separator"
      aria-hidden="true"
      className={cn("gold-hairline w-full", className)}
    />
  );
}
