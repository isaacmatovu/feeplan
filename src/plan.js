// All money arithmetic lives here, so the model never does it.
export const SECTIONS = ["day", "boarding"];

export function band(cls) {
  const n = Number(cls.slice(1));
  return n <= 3 ? "P1-P3" : n <= 6 ? "P4-P6" : "P7";
}

// Calendar months that each give one payment before the due date.
export function monthsUntil(today, due) {
  const [y1, m1, d1] = today.split("-").map(Number);
  const [y2, m2, d2] = due.split("-").map(Number);
  return Math.max(0, (y2 - y1) * 12 + (m2 - m1) - (d2 < d1 ? 1 : 0));
}

export function buildPlan(children, money, fees, today) {
  const dues = new Map();
  const lines = children.map((child) => {
    const school = fees[child.school];
    const tuition = school.tuition[child.section][band(child.cls)];
    const requirements = school.requirements.reduce((sum, [, cost]) => sum + cost, 0);
    const first = Math.round((tuition * school.firstShare) / 100);
    dues.set(school.termStart, (dues.get(school.termStart) || 0) + first + requirements);
    dues.set(school.secondDue, (dues.get(school.secondDue) || 0) + tuition - first);
    return { name: child.name, school: school.name, class: child.cls, section: child.section, tuition, requirements, total: tuition + requirements };
  });
  let owed = 0;
  const payments = [...dues.keys()].sort().map((date) => {
    owed += dues.get(date);
    const available = money.saved + money.monthly * monthsUntil(today, date);
    return { date, amount: dues.get(date), totalDueByThen: owed, availableByThen: available, shortfall: Math.max(0, owed - available) };
  });
  return { children: lines, total: owed, saved: money.saved, monthly: money.monthly, payments, shortfall: Math.max(0, ...payments.map((p) => p.shortfall)) };
}
