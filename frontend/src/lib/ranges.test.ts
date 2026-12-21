import { dateToMonth, monthToDate, presetStart } from "./ranges";

describe("presetStart", () => {
  it("covers exactly N years of monthly periods", () => {
    expect(presetStart("2026-11-01", "M", "5y")).toBe("2021-12-01");
    expect(presetStart("2026-01-01", "M", "10y")).toBe("2016-02-01");
  });

  it("steps by quarters for quarterly series", () => {
    expect(presetStart("2026-07-01", "Q", "20y")).toBe("2006-10-01");
    expect(presetStart("2026-10-01", "Q", "5y")).toBe("2022-01-01");
  });

  it("returns null for the full history or a series without data", () => {
    expect(presetStart("2026-11-01", "M", "max")).toBeNull();
    expect(presetStart(null, "M", "5y")).toBeNull();
  });
});

describe("month inputs", () => {
  it("converts between month values and first-of-month dates", () => {
    expect(monthToDate("2020-03")).toBe("2020-03-01");
    expect(monthToDate("")).toBeNull();
    expect(monthToDate("2020")).toBeNull();
    expect(dateToMonth("2020-03-01")).toBe("2020-03");
    expect(dateToMonth(null)).toBe("");
  });
});
