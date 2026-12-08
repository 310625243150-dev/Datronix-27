"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { AnimatePresence, motion } from "framer-motion";
import { Menu, ShieldAlert, Terminal, UserCheck, X } from "lucide-react";
import { BrandLogo } from "@/components/branding/BrandLogo";
import { ImperialButton } from "@/components/ui/ImperialButton";
import { PRIMARY_NAV_ITEMS, SITE_CONFIG } from "@/config/site";
import { cn } from "@/lib/utils";

export function FloatingNav() {
  const pathname = usePathname();
  const [isScrolled, setIsScrolled] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [activeSection, setActiveSection] = useState<string>("the-core");

  useEffect(() => {
    const onScroll = () => {
      setIsScrolled(window.scrollY > 36);
    };

    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    if (pathname !== "/") {
      return;
    }

    const sectionIds = PRIMARY_NAV_ITEMS.map((item) => item.sectionId).filter(
      (id): id is string => Boolean(id),
    );

    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) {
            setActiveSection(entry.target.id);
          }
        }
      },
      { rootMargin: "-35% 0px -50% 0px", threshold: 0.05 },
    );

    for (const id of sectionIds) {
      const element = document.getElementById(id);
      if (element) {
        observer.observe(element);
      }
    }

    return () => observer.disconnect();
  }, [pathname]);

  useEffect(() => {
    setMobileOpen(false);
  }, [pathname]);

  const isNavItemActive = (href: string, sectionId?: string) => {
    if (pathname === "/" && sectionId) {
      return activeSection === sectionId;
    }
    if (href.startsWith("/#")) {
      return false;
    }
    return pathname === href || pathname.startsWith(`${href}/`);
  };

  return (
    <header
      id="floating-site-nav"
      style={{ opacity: "var(--aw-nav, 1)" }}
      className="pointer-events-none fixed inset-x-0 top-0 z-[100] flex justify-center px-0 pt-[max(0.75rem,env(safe-area-inset-top))] transition-opacity duration-200 lg:pt-5"
    >
      <nav
        aria-label="Primary Navigation"
        className={cn(
          "awakening-nav-shell pointer-events-auto burgundy-glass grid min-h-[52px] w-[92%] grid-cols-[auto_1fr_auto] items-center rounded-full border border-[#D4AF37]/40 shadow-[0_10px_32px_rgba(0,0,0,0.62),inset_0_1px_0_rgba(245,230,184,0.14)] transition-all duration-300 lg:flex lg:min-h-0 lg:w-[90%] lg:justify-between",
          isScrolled
            ? "px-3.5 py-1.5 shadow-[0_14px_44px_rgba(0,0,0,0.72),inset_0_1px_0_rgba(245,230,184,0.16)] lg:px-[clamp(1rem,calc(1.65*var(--fluid-ui)),2.85rem)] lg:py-[clamp(0.45rem,calc(0.55*var(--fluid-ui)),1.05rem)]"
            : "px-3.5 py-1.5 lg:px-[clamp(1rem,calc(1.95*var(--fluid-ui)),3.2rem)] lg:py-[clamp(0.6rem,calc(0.88*var(--fluid-ui)),1.55rem)]",
        )}
      >
        {/* Left: Standalone D-Reactor Emblem (+ Brand Label on Desktop, Emblem-only on Mobile Left) */}
        <Link
          href="/"
          className="group flex shrink-0 items-center gap-[clamp(0.55rem,calc(0.85*var(--fluid-ui)),1.5rem)] rounded-full focus-visible:ring-2 focus-visible:ring-[#F5E6B8] lg:pr-2"
          aria-label={`${SITE_CONFIG.name} Home`}
        >
          <BrandLogo
            variant="emblem"
            size={isScrolled ? "sm" : "md"}
            priority
            className="lg:!h-[clamp(2.15rem,calc(2.5*var(--fluid-ui)),4.25rem)] lg:!w-[clamp(2.15rem,calc(2.5*var(--fluid-ui)),4.25rem)]"
          />
          <div className="hidden lg:flex lg:flex-col">
            <span className="whitespace-nowrap font-[family-name:var(--font-cinzel)] text-[clamp(0.78rem,calc(1.12*var(--fluid-ui)),1.95rem)] font-semibold tracking-[0.2em] text-[#F5E6B8] transition-colors group-hover:text-[#FFF5ED]">
              {SITE_CONFIG.name}
            </span>
            <span className="whitespace-nowrap font-[family-name:var(--font-mono)] text-[clamp(0.54rem,calc(0.62*var(--fluid-ui)),1.12rem)] uppercase tracking-[0.18em] text-[#FFF5ED]/55">
              EEC • AI &amp; DS
            </span>
          </div>
        </Link>

        {/* Mobile/Tablet Center: Compact Brand Label inside Capsule */}
        <Link
          href="/"
          className="flex flex-col items-center justify-center px-2 text-center focus-visible:outline-none lg:hidden"
          aria-hidden="true"
          tabIndex={-1}
        >
          <span className="whitespace-nowrap font-[family-name:var(--font-cinzel)] text-[clamp(0.82rem,2.4vw+0.3rem,1.02rem)] font-semibold tracking-[0.22em] text-[#F5E6B8]">
            {SITE_CONFIG.name}
          </span>
        </Link>

        {/* Center: Primary Navigation Links (Desktop) */}
        <ul className="hidden items-center gap-[clamp(0.1rem,calc(0.65*var(--fluid-ui)),1.45rem)] lg:flex">
          {PRIMARY_NAV_ITEMS.map((item) => {
            const active = isNavItemActive(item.href, item.sectionId);
            return (
              <li key={item.label}>
                <Link
                  href={item.href}
                  className={cn(
                    "relative whitespace-nowrap rounded-full px-[clamp(0.45rem,calc(0.88*var(--fluid-ui)),1.75rem)] py-[clamp(0.35rem,calc(0.55*var(--fluid-ui)),1rem)] font-[family-name:var(--font-space)] text-[clamp(0.65rem,calc(0.84*var(--fluid-ui)),1.45rem)] font-medium uppercase tracking-[0.13em] transition-colors",
                    active
                      ? "text-[#F5E6B8]"
                      : "text-[#FFF5ED]/75 hover:text-[#FFF5ED]",
                  )}
                >
                  {active ? (
                    <motion.span
                      layoutId="nav-active-pill"
                      className="absolute inset-0 -z-10 rounded-full border border-[#D4AF37]/45 bg-[#9B1B30]/35"
                      transition={{ type: "spring", stiffness: 360, damping: 30 }}
                    />
                  ) : null}
                  {item.label}
                </Link>
              </li>
            );
          })}
        </ul>

        {/* Right: Command Centre + Account Access (Desktop) + Hamburger (Mobile/Tablet) */}
        <div className="flex shrink-0 items-center justify-end gap-[clamp(0.4rem,calc(0.65*var(--fluid-ui)),1.35rem)]">
          <ImperialButton
            href="/command-centre"
            variant="primary"
            size="sm"
            className="hidden whitespace-nowrap rounded-full lg:inline-flex lg:px-[clamp(0.75rem,calc(1.15*var(--fluid-ui)),2.25rem)] lg:py-[clamp(0.42rem,calc(0.62*var(--fluid-ui)),1.15rem)] lg:text-[length:clamp(0.65rem,calc(0.82*var(--fluid-ui)),1.4rem)]"
          >
            <Terminal className="h-3.5 w-3.5 lg:h-[clamp(0.85rem,calc(0.95*var(--fluid-ui)),1.5rem)] lg:w-[clamp(0.85rem,calc(0.95*var(--fluid-ui)),1.5rem)] text-[#F5E6B8]" aria-hidden="true" />
            <span>Command Centre</span>
          </ImperialButton>

          <Link
            href="/dashboard"
            className="hidden whitespace-nowrap items-center gap-1.5 rounded-full border border-[#D4AF37]/30 bg-[#0D0809]/60 px-[clamp(0.78rem,calc(1.08*var(--fluid-ui)),2rem)] py-[clamp(0.42rem,calc(0.62*var(--fluid-ui)),1.15rem)] font-[family-name:var(--font-space)] text-[clamp(0.68rem,calc(0.8*var(--fluid-ui)),1.35rem)] font-medium uppercase tracking-wider text-[#FFF5ED]/85 transition-colors hover:border-[#F5E6B8]/70 hover:text-[#F5E6B8] lg:inline-flex"
          >
            <UserCheck className="h-3.5 w-3.5 lg:h-[clamp(0.85rem,calc(0.95*var(--fluid-ui)),1.5rem)] lg:w-[clamp(0.85rem,calc(0.95*var(--fluid-ui)),1.5rem)] text-[#D4AF37]" aria-hidden="true" />
            <span>Portal</span>
          </Link>

          <button
            type="button"
            onClick={() => setMobileOpen((prev) => !prev)}
            aria-expanded={mobileOpen}
            aria-controls="mobile-nav-drawer"
            aria-label={mobileOpen ? "Close navigation menu" : "Open navigation menu"}
            className="inline-flex h-9 w-9 items-center justify-center rounded-full border border-[#D4AF37]/35 bg-[#0D0809]/70 text-[#F5E6B8] transition-colors hover:border-[#F5E6B8] lg:hidden"
          >
            {mobileOpen ? (
              <X className="h-4 w-4" aria-hidden="true" />
            ) : (
              <Menu className="h-4 w-4" aria-hidden="true" />
            )}
          </button>
        </div>
      </nav>

      {/* Mobile Navigation Drawer */}
      <AnimatePresence>
        {mobileOpen ? (
          <motion.div
            id="mobile-nav-drawer"
            initial={{ opacity: 0, y: -12 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -12 }}
            transition={{ duration: 0.2 }}
            className="pointer-events-auto burgundy-glass absolute inset-x-4 top-20 z-[110] rounded-sm border border-[#D4AF37]/35 p-5 lg:hidden"
          >
            <div className="space-y-2">
              {PRIMARY_NAV_ITEMS.map((item) => (
                <Link
                  key={item.label}
                  href={item.href}
                  onClick={() => setMobileOpen(false)}
                  className="flex items-center justify-between rounded-sm border border-transparent px-3 py-2.5 font-[family-name:var(--font-space)] text-sm uppercase tracking-wider text-[#FFF5ED]/85 hover:border-[#D4AF37]/30 hover:bg-[#9B1B30]/20 hover:text-[#F5E6B8]"
                >
                  <span>{item.label}</span>
                  <span className="font-[family-name:var(--font-mono)] text-[10px] text-[#D4AF37]/70">
                    GO
                  </span>
                </Link>
              ))}
            </div>

            <div className="mt-4 grid grid-cols-1 gap-2 border-t border-[#D4AF37]/20 pt-4 sm:grid-cols-2">
              <ImperialButton
                href="/command-centre"
                variant="primary"
                size="sm"
                className="w-full"
              >
                <Terminal className="h-3.5 w-3.5" aria-hidden="true" />
                <span>Command Centre</span>
              </ImperialButton>
              <ImperialButton
                href="/dashboard"
                variant="secondary"
                size="sm"
                className="w-full"
              >
                <UserCheck className="h-3.5 w-3.5" aria-hidden="true" />
                <span>Account &amp; Dashboard</span>
              </ImperialButton>
            </div>

            {!SITE_CONFIG.featureGates.registrationEnabled ? (
              <p className="mt-3 flex items-center gap-2 font-[family-name:var(--font-mono)] text-[11px] text-[#F59E0B]">
                <ShieldAlert className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                <span>Registration &amp; live payments remain gated until production config.</span>
              </p>
            ) : null}
          </motion.div>
        ) : null}
      </AnimatePresence>
    </header>
  );
}
