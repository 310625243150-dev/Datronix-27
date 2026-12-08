import Link from "next/link";
import type { ButtonHTMLAttributes, ReactNode } from "react";
import { cn } from "@/lib/utils";

type ImperialButtonVariant = "primary" | "secondary" | "ghost";
type ImperialButtonSize = "sm" | "md" | "lg";

interface BaseProps {
  id?: string;
  variant?: ImperialButtonVariant;
  size?: ImperialButtonSize;
  className?: string;
  children: ReactNode;
}

type ButtonAsButton = BaseProps &
  ButtonHTMLAttributes<HTMLButtonElement> & {
    href?: undefined;
  };

type ButtonAsLink = BaseProps & {
  href: string;
  ariaLabel?: string;
};

export type ImperialButtonProps = ButtonAsButton | ButtonAsLink;

const VARIANT_STYLES: Record<ImperialButtonVariant, string> = {
  primary:
    "bg-gradient-to-r from-[#9B1B30] via-[#7A1324] to-[#9B1B30] text-[#FFF5ED] border border-[#D4AF37]/60 shadow-[0_0_24px_rgba(155,27,48,0.4)] hover:border-[#F5E6B8] hover:shadow-[0_0_32px_rgba(212,175,55,0.35)]",
  secondary:
    "bg-[#241015]/80 text-[#F5E6B8] border border-[#D4AF37]/40 hover:bg-[#241015] hover:border-[#F5E6B8]/80 hover:text-[#FFF5ED]",
  ghost:
    "bg-transparent text-[#FFF5ED]/85 border border-transparent hover:border-[#D4AF37]/30 hover:bg-[#241015]/50 hover:text-[#F5E6B8]",
};

const SIZE_STYLES: Record<ImperialButtonSize, string> = {
  sm: "px-3.5 py-2 text-xs tracking-wider",
  md: "px-5 py-2.5 text-sm tracking-wider",
  lg: "px-7 py-3.5 text-sm tracking-[0.14em]",
};

export function ImperialButton(props: ImperialButtonProps) {
  const {
    variant = "primary",
    size = "md",
    className,
    children,
    ...rest
  } = props;

  const classes = cn(
    "inline-flex items-center justify-center gap-2 rounded-sm font-[family-name:var(--font-space)] font-medium uppercase transition-all duration-300 disabled:pointer-events-none disabled:opacity-45",
    VARIANT_STYLES[variant],
    SIZE_STYLES[size],
    className,
  );

  if ("href" in props && typeof props.href === "string") {
    return (
      <Link
        id={props.id}
        href={props.href}
        aria-label={props.ariaLabel}
        className={classes}
      >
        {children}
      </Link>
    );
  }

  const buttonProps = rest as ButtonHTMLAttributes<HTMLButtonElement>;
  return (
    <button type={buttonProps.type ?? "button"} className={classes} {...buttonProps}>
      {children}
    </button>
  );
}
