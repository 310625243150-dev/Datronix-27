import type { Metadata } from "next";
import { Cinzel, Inter, JetBrains_Mono, Space_Grotesk } from "next/font/google";
import type { ReactNode } from "react";
import { FloatingNav } from "@/components/layout/FloatingNav";
import { LenisProvider } from "@/components/layout/LenisProvider";
import { SiteFooter } from "@/components/layout/SiteFooter";
import { BRAND_ASSETS } from "@/config/branding";
import { SITE_CONFIG } from "@/config/site";
import "./globals.css";

const cinzel = Cinzel({
  subsets: ["latin"],
  variable: "--font-cinzel-next",
  display: "swap",
});

const spaceGrotesk = Space_Grotesk({
  subsets: ["latin"],
  variable: "--font-space-next",
  display: "swap",
});

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter-next",
  display: "swap",
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-mono-next",
  display: "swap",
});

export const metadata: Metadata = {
  title: {
    default: `${SITE_CONFIG.name} | ${SITE_CONFIG.institution}`,
    template: `%s | ${SITE_CONFIG.name}`,
  },
  description: `${SITE_CONFIG.name} — Technical symposium presented by the ${SITE_CONFIG.department}, ${SITE_CONFIG.institution} on ${SITE_CONFIG.symposiumDateDisplay}.`,
  icons: {
    icon: BRAND_ASSETS.standaloneEmblem.src,
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: ReactNode;
}>) {
  return (
    <html
      lang="en"
      className={`${cinzel.variable} ${spaceGrotesk.variable} ${inter.variable} ${jetbrainsMono.variable}`}
      suppressHydrationWarning
    >
      <head>
        <style
          dangerouslySetInnerHTML={{
            __html:
              'html[data-awakening-pending="true"] [data-awakening-reveal],html[data-awakening-pending="true"] .awakening-nav-shell,html[data-awakening-pending="true"] [data-testid="neural-brain-fallback"]{opacity:0!important;pointer-events:none!important}html[data-awakening-pending="true"] #awakening-startup-shield{display:flex!important;opacity:1!important}@keyframes c2ShieldHintFade{0%,35%{opacity:0}100%{opacity:.78}}',
          }}
        />
        <script
          dangerouslySetInnerHTML={{
            __html:
              "try{var p=location.pathname==='/',q=location.search||'',h=location.hash||'',r=matchMedia('(prefers-reduced-motion:reduce)').matches,l=innerWidth<1024&&innerHeight<540&&innerWidth>innerHeight,s=sessionStorage.getItem('datronix:awakening:gate-b2:completed')==='true';if(p&&!r&&!l&&!h&&q.indexOf('fallback=')===-1&&(!s||q.indexOf('intro=replay')!==-1||q.indexOf('intro=force')!==-1)){document.documentElement.setAttribute('data-awakening-pending','true');setTimeout(function(){if(!window.__DATRONIX_AWAKENING_HYDRATED__){document.documentElement.removeAttribute('data-awakening-pending');}},4200);}}catch(e){}",
          }}
        />
      </head>
      <body className="min-h-screen bg-[#0D0809] text-[#FFF5ED] antialiased">
        <a
          href="#main-content"
          className="sr-only focus:not-sr-only focus:fixed focus:top-4 focus:left-4 focus:z-[100] focus:rounded-sm focus:bg-[#241015] focus:px-4 focus:py-2 focus:text-sm focus:text-[#F5E6B8]"
        >
          Skip to main content
        </a>
        <LenisProvider>
          <FloatingNav />
          <div id="main-content">{children}</div>
          <SiteFooter />
        </LenisProvider>
      </body>
    </html>
  );
}
