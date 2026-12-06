import Image from "next/image";
import { BRAND_ASSETS } from "@/config/branding";
import { cn } from "@/lib/utils";

export type BrandLogoVariant =
  | "wordmark-transparent"
  | "wordmark-dark"
  | "emblem";

interface BrandLogoProps {
  variant?: BrandLogoVariant;
  className?: string;
  priority?: boolean;
  size?: "sm" | "md" | "lg" | "hero";
}

const SIZE_CLASSES: Record<BrandLogoVariant, Record<NonNullable<BrandLogoProps["size"]>, string>> = {
  "wordmark-transparent": {
    sm: "h-7 w-auto",
    md: "h-10 w-auto",
    lg: "h-14 w-auto",
    hero: "h-auto w-[min(86vw,430px)] lg:w-auto lg:h-[clamp(5.8rem,calc(13.2*var(--fluid-ui)),24.5rem)]",
  },
  "wordmark-dark": {
    sm: "h-9 w-auto",
    md: "h-14 w-auto",
    lg: "h-20 w-auto",
    hero: "h-28 sm:h-36 w-auto",
  },
  emblem: {
    sm: "h-7 w-7",
    md: "h-9 w-9",
    lg: "h-12 w-12",
    hero: "h-20 w-20",
  },
};

export function BrandLogo({
  variant = "wordmark-transparent",
  className,
  priority = false,
  size = "md",
}: BrandLogoProps) {
  const asset =
    variant === "wordmark-dark"
      ? BRAND_ASSETS.fullWordmarkDark
      : variant === "emblem"
        ? BRAND_ASSETS.standaloneEmblem
        : BRAND_ASSETS.fullWordmarkTransparent;

  return (
    <span className="relative inline-flex items-center select-none">
      <Image
        src={asset.src}
        alt={asset.alt}
        width={asset.width}
        height={asset.height}
        priority={priority}
        unoptimized={asset.isPlaceholder}
        className={cn(
          "object-contain",
          SIZE_CLASSES[variant][size],
          className,
        )}
      />
    </span>
  );
}
