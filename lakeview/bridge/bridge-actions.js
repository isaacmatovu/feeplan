import { SCHOOL } from "../js/fees.js";
// Public prices only, so every site may read them.
export function registerActions(actions) {
  actions.register({
    name: "get_school_fees",
    description: "Read this school's tuition per class and section, requirements list with estimated costs, term start date and payment rules. Call it before answering about any of these.",
    effect: "read",
    availability: "bridge",
    callerOrigins: ["*"],
    inputSchema: { type: "object", properties: {}, additionalProperties: false },
    execute: () => structuredClone(SCHOOL),
  });
}
