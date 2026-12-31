import test from "node:test";
import assert from "node:assert";
import { readFileSync } from "node:fs";
import { buildPlan, monthsUntil } from "../src/plan.js";

const fees = Object.fromEntries(["mango-hill", "lakeview"].map((k) => [k, JSON.parse(readFileSync(new URL(`../${k}/fees.json`, import.meta.url)))]));

test("months that give a payment before the due date", () => {
  assert.equal(monthsUntil("2026-12-31", "2027-02-01"), 1);
  assert.equal(monthsUntil("2027-01-01", "2027-02-01"), 1);
  assert.equal(monthsUntil("2027-02-02", "2027-02-01"), 0);
});

test("one day pupil: instalments, requirements and shortfall", () => {
  const plan = buildPlan([{ name: "A", school: "mango-hill", cls: "P5", section: "day" }], { saved: 100000, monthly: 50000 }, fees, "2026-12-31");
  assert.equal(plan.total, 374000);
  assert.deepEqual(plan.payments.map((p) => [p.date, p.amount, p.shortfall]), [["2027-02-01", 214000, 64000], ["2027-03-15", 160000, 174000]]);
  assert.equal(plan.shortfall, 174000);
});
