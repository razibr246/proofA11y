import { describe, expect, it } from "vitest";
import { absApiUrl, calculateIrsSec44NetMonthly } from "../lib/api";

describe("ProofA11y web helpers", () => {
  it("calculates IRS Section 44 50% credit net monthly cost", () => {
    expect(calculateIrsSec44NetMonthly(29, true)).toBe(14.5);
    expect(calculateIrsSec44NetMonthly(99, true)).toBe(49.5);
    expect(calculateIrsSec44NetMonthly(299, false)).toBe(299);
  });

  it("prefixes relative API paths cleanly", () => {
    expect(absApiUrl("/api/v1/scans/123")).toContain("/api/v1/scans/123");
    expect(absApiUrl("https://example.com/a.png")).toBe("https://example.com/a.png");
    expect(absApiUrl(null)).toBe("");
  });
});
