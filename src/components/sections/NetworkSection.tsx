"use client";

import { useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { Building2, ChevronDown, Globe, Mail, Phone } from "lucide-react";
import { GlassPanel } from "@/components/ui/GlassPanel";
import { SectionHeading } from "@/components/ui/SectionHeading";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { SITE_CONFIG } from "@/config/site";
import {
  NETWORK_FAQS,
  SPONSOR_PLACEHOLDERS,
} from "@/data/homepage-placeholders";

export function NetworkSection() {
  const [openFaqId, setOpenFaqId] = useState<string | null>(
    NETWORK_FAQS[0]?.id ?? null,
  );

  return (
    <section
      id="the-network"
      aria-labelledby="network-heading"
      className="mx-auto max-w-6xl px-5 py-24 sm:px-8"
    >
      <SectionHeading
        eyebrow="09 // The Network"
        title="Partners, Contacts & Enquiries"
        headingId="network-heading"
        description="Official sponsors, organizer contact directory, social handles, and symposium FAQs. All unconfirmed entries remain clearly marked as placeholders."
      />

      {/* Sponsors Grid */}
      <div className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {SPONSOR_PLACEHOLDERS.map((sponsor) => (
          <GlassPanel key={sponsor.id} className="flex flex-col justify-between p-5">
            <div className="flex items-center justify-between gap-2">
              <span className="font-[family-name:var(--font-mono)] text-[10px] uppercase tracking-[0.2em] text-[#D4AF37]">
                {sponsor.tier}
              </span>
              <StatusBadge status="upcoming" label="Placeholder" />
            </div>
            <p className="mt-6 font-[family-name:var(--font-space)] text-sm font-medium text-[#FFF5ED]/85">
              {sponsor.name}
            </p>
          </GlassPanel>
        ))}
      </div>

      {/* Contacts & FAQ Split */}
      <div className="mt-10 grid gap-8 lg:grid-cols-12">
        {/* Institution & Organizer Contacts */}
        <GlassPanel className="space-y-5 p-6 sm:p-7 lg:col-span-5" highlighted>
          <div className="space-y-1.5">
            <p className="font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.22em] text-[#D4AF37]">
              Organizer Desk
            </p>
            <h3 className="font-[family-name:var(--font-cinzel)] text-xl font-semibold text-[#FFF5ED]">
              {SITE_CONFIG.institution}
            </h3>
            <p className="text-xs text-[#F5E6B8]">{SITE_CONFIG.department}</p>
          </div>

          <ul className="space-y-3 border-t border-[#D4AF37]/20 pt-4 text-xs text-[#FFF5ED]/80 sm:text-sm">
            <li className="flex items-start gap-3">
              <Building2 className="mt-0.5 h-4 w-4 shrink-0 text-[#D4AF37]" aria-hidden="true" />
              <span>Campus Address &amp; Reporting Desk: To Be Confirmed</span>
            </li>
            <li className="flex items-start gap-3">
              <Mail className="mt-0.5 h-4 w-4 shrink-0 text-[#D4AF37]" aria-hidden="true" />
              <span>Official Symposium Email: Pending Configuration</span>
            </li>
            <li className="flex items-start gap-3">
              <Phone className="mt-0.5 h-4 w-4 shrink-0 text-[#D4AF37]" aria-hidden="true" />
              <span>Student &amp; Faculty Coordinators: Pending Assignment</span>
            </li>
            <li className="flex items-start gap-3">
              <Globe className="mt-0.5 h-4 w-4 shrink-0 text-[#D4AF37]" aria-hidden="true" />
              <span>Official Social Links: Pending Owner Handles</span>
            </li>
          </ul>
        </GlassPanel>

        {/* Frequently Asked Questions */}
        <div className="space-y-3 lg:col-span-7">
          {NETWORK_FAQS.map((faq) => {
            const isOpen = openFaqId === faq.id;
            return (
              <GlassPanel key={faq.id} className="overflow-hidden">
                <button
                  type="button"
                  aria-expanded={isOpen}
                  onClick={() => setOpenFaqId(isOpen ? null : faq.id)}
                  className="flex w-full items-center justify-between gap-4 px-5 py-4 text-left"
                >
                  <span className="font-[family-name:var(--font-space)] text-sm font-medium text-[#FFF5ED] sm:text-base">
                    {faq.question}
                  </span>
                  <ChevronDown
                    className={`h-4 w-4 shrink-0 text-[#D4AF37] transition-transform duration-200 ${
                      isOpen ? "rotate-180" : ""
                    }`}
                    aria-hidden="true"
                  />
                </button>

                <AnimatePresence initial={false}>
                  {isOpen ? (
                    <motion.div
                      initial={{ height: 0, opacity: 0 }}
                      animate={{ height: "auto", opacity: 1 }}
                      exit={{ height: 0, opacity: 0 }}
                      transition={{ duration: 0.22 }}
                      className="overflow-hidden"
                    >
                      <p className="border-t border-[#D4AF37]/15 px-5 py-4 font-[family-name:var(--font-inter)] text-xs leading-relaxed text-[#FFF5ED]/75 sm:text-sm">
                        {faq.answer}
                      </p>
                    </motion.div>
                  ) : null}
                </AnimatePresence>
              </GlassPanel>
            );
          })}
        </div>
      </div>
    </section>
  );
}
