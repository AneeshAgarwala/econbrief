import { formatDate, formatValue, frequencyLabel, groupThousands } from "./format";

describe("groupThousands", () => {
  it.each([
    ["0.5", "0.5"],
    ["999", "999"],
    ["1234", "1,234"],
    ["14700.25", "14,700.25"],
    ["-1234567.0", "-1,234,567.0"],
  ])("formats %s as %s", (input, expected) => {
    expect(groupThousands(input)).toBe(expected);
  });
});

describe("formatValue", () => {
  it.each([
    ["3.60", "%", "3.60%"],
    ["4.35", "% p.a.", "4.35% p.a."],
    ["612345", "$ million", "$612,345 million"],
    ["-12", "$ million", "-$12 million"],
    ["25000", "$", "$25,000"],
    ["-5", "$", "-$5"],
    ["12", "widgets", "12 widgets"],
    ["101.3", "index", "101.3 index points"],
    ["14700.2", "persons ('000)", "14,700.2 thousand persons"],
  ])("formats %s %s", (value, unit, expected) => {
    expect(formatValue(value, unit)).toBe(expected);
  });
});

describe("formatDate", () => {
  it("formats dates and UTC timestamps in Australian style", () => {
    expect(formatDate("2026-12-17")).toBe("17 Dec 2026");
    expect(formatDate("2026-12-17T23:30:00Z")).toBe("17 Dec 2026");
  });
});

describe("frequencyLabel", () => {
  it("names known codes and passes others through", () => {
    expect(frequencyLabel("M")).toBe("monthly");
    expect(frequencyLabel("Q")).toBe("quarterly");
    expect(frequencyLabel("A")).toBe("A");
  });
});
