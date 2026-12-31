import { App } from "./script.js";

const none = { type: "object", properties: {}, additionalProperties: false };
const money = { type: "integer", minimum: 0, maximum: 100000000 };

export function registerActions(actions) {
  actions.register({
    name: "get_planner",
    description: "Read the parent's children, money, known schools, and the computed term plan with totals, shortfall and payment dates, all in Uganda shillings. Call it before stating any of these.",
    effect: "read", inputSchema: none, execute: () => App.page.ready(),
  });
  actions.register({
    name: "add_child",
    description: "Call it only when the visitor asks for a plan or gives a child's details. Adds a child, or replaces the one with the same name. Returns the updated plan, or ok false with a reason.",
    effect: "write",
    inputSchema: {
      type: "object", additionalProperties: false, required: ["name", "school", "cls", "section"],
      properties: {
        name: { type: "string", minLength: 1, maxLength: 30, description: "First name or nickname. If none was given, use 'Child 1'." },
        school: { type: "string", enum: ["mango-hill", "lakeview"] },
        cls: { type: "string", enum: ["P1", "P2", "P3", "P4", "P5", "P6", "P7"] },
        section: { type: "string", enum: ["day", "boarding"] },
      },
    },
    execute: (args) => App.page.addChild(args),
  });
  actions.register({
    name: "set_money",
    description: "Call it only when the visitor asks or states their amounts. Sets savings now and the amount added each month, in Uganda shillings.",
    effect: "write",
    inputSchema: { type: "object", additionalProperties: false, required: ["saved", "monthly"], properties: { saved: money, monthly: money } },
    execute: (args) => App.page.setMoney(args),
  });
  actions.register({
    name: "clear_plan",
    description: "Delete every child and amount saved in this browser. Only when the visitor asks.",
    effect: "irreversible", inputSchema: none, execute: () => App.page.clearPlan(),
  });
}
