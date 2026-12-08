import assert from "node:assert/strict";
import { describe, it } from "node:test";
import {
  ABOUT_DATRONIX_CONTENT,
  getVisibleAboutStatistics,
  type AboutStatisticConfig,
} from "../about-datronix";
import {
  getCircularRelativeOffset,
  normalizeOfficeBearers,
  OFFICE_BEARERS_CONFIG,
  OFFICE_BEARERS_PLACEHOLDERS,
} from "../office-bearers";

describe("Gate E1 About Datronix Content & Statistics Integrity", () => {
  it("keeps confirmed symposium facts intact and hides unconfirmed statistics by default", () => {
    assert.equal(ABOUT_DATRONIX_CONTENT.tagline, "Where Intelligence Converges");
    assert.match(ABOUT_DATRONIX_CONTENT.lead, /Easwari Engineering College/);
    assert.match(ABOUT_DATRONIX_CONTENT.lead, /February 12, 2027/);
    assert.deepEqual(getVisibleAboutStatistics(), []);
  });

  it("exposes only configured finite non-negative statistics", () => {
    const mixed: AboutStatisticConfig[] = [
      { id: "a", label: "Events", value: 10, suffix: "+", isConfigured: true },
      { id: "b", label: "Hidden", value: 99, isConfigured: false },
      { id: "c", label: "Null", value: null, isConfigured: true },
      { id: "d", label: "Negative", value: -1, isConfigured: true },
    ];
    const visible = getVisibleAboutStatistics(mixed);
    assert.equal(visible.length, 1);
    assert.equal(visible[0]?.id, "a");
  });
});

describe("Gate E1 Office Bearers Data & Circular Offset", () => {
  it("provides exactly 47 sequentially ordered placeholder records and preserves timing defaults", () => {
    assert.equal(OFFICE_BEARERS_PLACEHOLDERS.length, 47);
    assert.equal(OFFICE_BEARERS_CONFIG.title, "The Minds Behind Datronix");
    assert.equal(OFFICE_BEARERS_CONFIG.holdSeconds, 1.8);
    assert.equal(OFFICE_BEARERS_CONFIG.transitionSeconds, 1.3);
    assert.equal(OFFICE_BEARERS_CONFIG.centerScale, 1.28);

    const ids = new Set(OFFICE_BEARERS_PLACEHOLDERS.map((r) => r.id));
    assert.equal(ids.size, 47);
    assert.equal(OFFICE_BEARERS_PLACEHOLDERS[0]?.displayOrder, 1);
    assert.equal(OFFICE_BEARERS_PLACEHOLDERS[46]?.displayOrder, 47);
  });

  it("normalizes custom records sorted by displayOrder while excluding inactive entries", () => {
    const normalized = normalizeOfficeBearers([
      {
        id: "ob-2",
        name: "Dr. Sample Two",
        designation: "Faculty Advisor",
        portrait: "/assets/office-bearers/ob-02.webp",
        displayOrder: 2,
      },
      {
        id: "ob-inactive",
        name: "Inactive",
        designation: "None",
        portrait: null,
        displayOrder: 3,
        isActive: false,
      },
      {
        id: "ob-1",
        name: "Long Name Chairperson Example",
        designation: "President · Student Organizing Committee",
        portrait: null,
        displayOrder: 1,
      },
    ]);

    assert.equal(normalized.length, 2);
    assert.equal(normalized[0]?.id, "ob-1");
    assert.equal(normalized[1]?.portrait, "/assets/office-bearers/ob-02.webp");
    assert.equal(normalized[1]?.photoUrl, "/assets/office-bearers/ob-02.webp");
    assert.equal(normalized[1]?.isPlaceholder, false);
    assert.equal(normalized[0]?.isPlaceholder, true);
  });

  it("computes seamless circular modular wrap offsets across 47 cards", () => {
    assert.ok(Math.abs(getCircularRelativeOffset(0, 47, 47)) < 1e-9);
    assert.ok(Math.abs(getCircularRelativeOffset(0, 46.8, 47) - 0.2) < 1e-6);
    assert.ok(Math.abs(getCircularRelativeOffset(46, 0.2, 47) + 1.2) < 1e-6);
  });
});
