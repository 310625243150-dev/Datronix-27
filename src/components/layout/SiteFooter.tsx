import Link from "next/link";
import { BrandLogo } from "@/components/branding/BrandLogo";
import { GoldHairlineDivider } from "@/components/ui/GoldHairlineDivider";
import { PRIMARY_NAV_ITEMS, SITE_CONFIG } from "@/config/site";

export function SiteFooter() {
  return (
    <footer className="relative border-t border-[#D4AF37]/20 bg-[#0D0809] pt-14 pb-10">
      <div className="mx-auto max-w-6xl px-5 sm:px-8">
        <div className="grid gap-10 md:grid-cols-12">
          <div className="space-y-4 md:col-span-5">
            <BrandLogo variant="wordmark-transparent" size="md" />
            <p className="font-[family-name:var(--font-space)] text-sm font-medium tracking-wide text-[#F5E6B8]">
              {SITE_CONFIG.department}
            </p>
            <p className="font-[family-name:var(--font-inter)] text-xs leading-relaxed text-[#FFF5ED]/65">
              {SITE_CONFIG.institution} &bull; {SITE_CONFIG.symposiumDateDisplay}{" "}
              (IST)
            </p>
          </div>

          <div className="space-y-3 md:col-span-3">
            <h3 className="font-[family-name:var(--font-mono)] text-xs uppercase tracking-[0.22em] text-[#D4AF37]">
              Navigation
            </h3>
            <ul className="space-y-2">
              {PRIMARY_NAV_ITEMS.map((item) => (
                <li key={item.label}>
                  <Link
                    href={item.href}
                    className="font-[family-name:var(--font-inter)] text-sm text-[#FFF5ED]/75 transition-colors hover:text-[#F5E6B8]"
                  >
                    {item.label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>

          <div className="space-y-3 md:col-span-4">
            <h3 className="font-[family-name:var(--font-mono)] text-xs uppercase tracking-[0.22em] text-[#D4AF37]">
              System Portals
            </h3>
            <ul className="grid grid-cols-2 gap-2 text-sm">
              <li>
                <Link
                  href="/command-centre"
                  className="text-[#FFF5ED]/75 transition-colors hover:text-[#F5E6B8]"
                >
                  Command Centre
                </Link>
              </li>
              <li>
                <Link
                  href="/dashboard"
                  className="text-[#FFF5ED]/75 transition-colors hover:text-[#F5E6B8]"
                >
                  Participant Portal
                </Link>
              </li>
              <li>
                <Link
                  href="/coordinator"
                  className="text-[#FFF5ED]/75 transition-colors hover:text-[#F5E6B8]"
                >
                  Coordinator
                </Link>
              </li>
              <li>
                <Link
                  href="/registration"
                  className="text-[#FFF5ED]/75 transition-colors hover:text-[#F5E6B8]"
                >
                  Registration Team
                </Link>
              </li>
              <li>
                <Link
                  href="/admin"
                  className="text-[#FFF5ED]/75 transition-colors hover:text-[#F5E6B8]"
                >
                  Super Admin
                </Link>
              </li>
            </ul>
          </div>
        </div>

        <GoldHairlineDivider className="my-8" />

        <div className="flex flex-col items-start justify-between gap-3 text-xs text-[#FFF5ED]/55 sm:flex-row sm:items-center">
          <p>
            &copy; 2027 {SITE_CONFIG.name} &mdash; {SITE_CONFIG.institution}. All
            content placeholders remain subject to official department confirmation.
          </p>
          <p className="font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-widest text-[#D4AF37]/80">
            Phase 1 &bull; Foundation Shell
          </p>
        </div>
      </div>
    </footer>
  );
}
