import { cn } from "@/lib/utils";

interface SectionHeadingProps {
  eyebrow: string;
  title: string;
  headingId?: string;
  description?: string;
  align?: "left" | "center";
  className?: string;
}

export function SectionHeading({
  eyebrow,
  title,
  headingId,
  description,
  align = "left",
  className,
}: SectionHeadingProps) {
  return (
    <div
      className={cn(
        "space-y-3",
        align === "center" && "mx-auto max-w-3xl text-center",
        className,
      )}
    >
      <p className="font-[family-name:var(--font-mono)] text-xs uppercase tracking-[0.26em] text-[#D4AF37]">
        {eyebrow}
      </p>
      <h2
        id={headingId}
        className="font-[family-name:var(--font-cinzel)] text-3xl font-semibold tracking-wide text-[#FFF5ED] sm:text-4xl lg:text-5xl"
      >
        {title}
      </h2>
      {description ? (
        <p className="max-w-2xl font-[family-name:var(--font-inter)] text-sm leading-relaxed text-[#FFF5ED]/75 sm:text-base">
          {description}
        </p>
      ) : null}
    </div>
  );
}
