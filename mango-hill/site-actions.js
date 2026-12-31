import { SCHOOL } from "./js/fees.js";
export function registerActions(actions) {
  actions.register({
    name: "get_school_fees",
    description: "Read this school's tuition per class and section, requirements list with estimated costs, term start date and payment rules. Call it before answering about any of these.",
    effect: "read",
    inputSchema: { type: "object", properties: {}, additionalProperties: false },
    execute: () => structuredClone(SCHOOL),
  });
}
