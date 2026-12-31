"""Writes the three sites (planner and two demo schools) from one source. Run from the project root."""
import json, os, re, shutil, sys

KIT = os.environ.get("KIT", "/home/claude/cognizant-ai-labs/agentic-web/skills/agentify-website")
T = f"{KIT}/templates"

# Change these three after deploying, then run this file and the build again.
ORIGINS = {
    "planner": "http://127.0.0.1:8080",
    "mango-hill": "https://feeplan-mango-hill.vercel.app",
    "lakeview": "https://feeplan-lakeview.vercel.app",
}

SCHOOLS = {
    "mango-hill": {
        "name": "Mango Hill Primary School", "net": "mango_hill", "color": "#1f6f43",
        "termStart": "2027-02-01", "instalments": "Half of tuition by the first day; the rest by 15 March 2027.",
        "firstShare": 50, "secondDue": "2027-03-15",
        "tuition": {"day": {"P1-P3": 280000, "P4-P6": 320000, "P7": 380000},
                    "boarding": {"P4-P6": 620000, "P7": 700000}},
        "requirements": [["Ream of paper", 25000], ["Toilet paper (6 rolls)", 9000], ["Broom", 5000], ["Exercise books (12)", 15000]],
    },
    "lakeview": {
        "name": "Lakeview Junior School", "net": "lakeview", "color": "#1d4e89",
        "termStart": "2027-02-01", "instalments": "60% of tuition by the first day; the rest by 1 March 2027.",
        "firstShare": 60, "secondDue": "2027-03-01",
        "tuition": {"day": {"P1-P3": 350000, "P4-P6": 390000, "P7": 450000},
                    "boarding": {"P1-P3": 680000, "P4-P6": 750000, "P7": 820000}},
        "requirements": [["Ream of paper (2)", 50000], ["Liquid soap (1 litre)", 7000], ["Mathematical set", 8000], ["Exercise books (12)", 15000]],
    },
}

def write(path, text):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w") as f:
        f.write(text)

def shell(title, color, body, kicker="", tagline=""):
    css = open(f"{T}/assistant.css").read().replace("#2563eb", color)
    base = open("src/theme.css").read().replace("__BRAND__", color)
    return css + base, f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><link rel="stylesheet" href="styles.css">
<script type="module" src="script.js"></script><script type="module" src="site.js"></script></head>
<body><header class="hero"><div class="wrap"><p class="kicker">{kicker}</p><h1>{title}</h1><p class="tagline">{tagline}</p></div></header>
<div class="demo">Demo for a hackathon. The schools, fees and requirements are made up.</div>
<main class="wrap">{body}</main></body></html>
"""

def assistant(name, sentence):
    s = open(f"{T}/assistant-section.html").read()
    s = s[s.index("<section"):]
    return s.replace("<Site name>", name).replace("TODO: one sentence on what the assistant can do here.", sentence)

def site_js(greeting, dialogs, details, uses_app):
    s = open(f"{T}/site.js").read()
    s = re.sub(r'static GREETING = "TODO.*?";', lambda m: f"static GREETING = {json.dumps(greeting)};", s, flags=re.S, count=1)
    s = re.sub(r"static DIALOGS = \{.*?\n  \};", lambda m: f"static DIALOGS = {json.dumps(dialogs)};", s, flags=re.S, count=1)
    if details:
        s = s.replace("    // TODO: return details for each irreversible action, for example:", details + "\n    // Example:")
    if not uses_app:
        s = s.replace('import { App } from "./script.js";\n', "")
    return s

def manifest(net, front, brand, desc, color, queries, tools, peers):
    m = json.loads(open(f"{T}/agent-manifest.json").read().replace("<network_name>", net).replace("<front_agent_name>", front).replace("<protocol_name>", "nsflow"))
    m["brand"] = brand
    m["networks"][0].update(description=desc, sample_queries=queries)
    m["allowed_peers"] = peers
    m["peer_policy"]["note"] = "Calls only the sites in allowed_peers, after the visitor agrees." if peers else "Local agents and page-local actions only."
    m["theme"]["primary"] = color
    m["actions"]["agentTools"] = tools
    return json.dumps(m, indent=2)

def hocon(desc, queries, front, fdesc, instructions, tools, labels):
    d = {"metadata": {"description": desc, "sample_queries": queries},
         "llm_config": {"model_name": "alibaba/qwen3.8-flash"}, "max_steps": 12, "cruse": {"version": 1}}
    if labels:
        d["link_labels"] = labels
    t = open(f"{T}/network.hocon").read()
    def block(key):
        return re.search(key + r'": """(.*?)"""', t, re.S).group(1)
    ground = block("grounding_rules")
    ground = ground[:ground.index("TODO: list")] + "When the visitor asks for something this site cannot do, say so plainly.\n"
    rules = instructions + block("cruse_rules")
    if labels:
        rules += block("partner_rules").replace("website_<read_action>", "website_get_planner")
    d["tools"] = [{"name": front, "function": {"description": fdesc, "parameters": {"type": "object",
        "properties": {"request": {"type": "string", "description": "The request in plain language."}}, "required": ["request"]}},
        "instructions": ground + rules, "tools": tools}]
    return json.dumps(d, indent=2)

def common(out, key):
    if os.path.exists(f"{out}/runtime"):
        shutil.rmtree(f"{out}/runtime")
    shutil.copytree(f"{KIT}/runtime", f"{out}/runtime")
    write(f"{out}/vercel.json", json.dumps({"headers": [
        {"source": p, "headers": [{"key": "Access-Control-Allow-Origin", "value": "*"}]}
        for p in ["/(.*).json", "/.well-known/(.*)"]] + [{"source": "/runtime/sandbox-worker.js", "headers": [
        {"key": "Content-Security-Policy", "value": "default-src 'none'; script-src blob:; connect-src 'none'; worker-src 'none'"}]}]}, indent=2))

def school(key, s):
    out, net = key, s["net"]
    front = net + "_office"
    common(out, key)
    write(f"{out}/js/fees.js", "// The school's published fees: the one source for the page, the bridge and the planner.\nexport const SCHOOL = "
          + json.dumps({k: s[k] for k in ["name", "termStart", "instalments", "firstShare", "secondDue", "tuition", "requirements"]}, indent=2) + ";\n")
    write(f"{out}/fees.json", json.dumps({k: s[k] for k in ["name", "termStart", "firstShare", "secondDue", "tuition", "requirements"]}, indent=2))
    rows = "".join(f"<tr><td>{sec.title()}</td><td>{cls}</td><td class='num'>UGX {v:,}</td></tr>" for sec, c in s["tuition"].items() for cls, v in c.items())
    reqs = "".join(f"<tr><td>{n}</td><td class='num'>UGX {v:,}</td></tr>" for n, v in s["requirements"])
    body = f"""<div class="grid"><section class="card"><h2>Tuition per term</h2><table><tr><th>Section</th><th>Class</th><th class="num">Fee</th></tr>{rows}</table></section>
<section class="card"><h2>Requirements for every pupil</h2><table><tr><th>Item</th><th class="num">Estimate</th></tr>{reqs}</table>
<h2>Paying</h2><p>{s['instalments']}</p></section></div>
""" + assistant(s["name"], "Ask about fees, requirements and payment dates.")
    css, html = shell(s["name"], s["color"], body, "Term 1, 2027", f"Fees, requirements and payment dates. Term starts {s['termStart']}.")
    write(f"{out}/styles.css", css); write(f"{out}/index.html", html)
    write(f"{out}/script.js", "// The page is static; this module keeps the same layout as the other sites.\nexport const App = {};\n")
    action = """{
    name: "get_school_fees",
    description: "Read this school's tuition per class and section, requirements list with estimated costs, term start date and payment rules. Call it before answering about any of these.",
    effect: "read",%s
    inputSchema: { type: "object", properties: {}, additionalProperties: false },
    execute: () => structuredClone(SCHOOL),
  }"""
    write(f"{out}/site-actions.js", 'import { SCHOOL } from "./js/fees.js";\nexport function registerActions(actions) {\n  actions.register(' + action % "" + ");\n}\n")
    write(f"{out}/bridge/bridge-actions.js", 'import { SCHOOL } from "../js/fees.js";\n// Public prices only, so every site may read them.\nexport function registerActions(actions) {\n  actions.register('
          + action % '\n    availability: "bridge",\n    callerOrigins: ["*"],' + ");\n}\n")
    write(f"{out}/site.js", site_js(f"I can tell you {s['name']}'s fees, requirements and payment dates.", {}, "", False))
    q = ["What is P5 day tuition?", "What must a pupil bring?", "When is the second instalment due?", "Can you reserve a place for my child?"]
    desc = f"Ask about fees, requirements and payment dates at {s['name']} (demo)."
    write(f"{out}/{net}.hocon", hocon(desc, q, front, f"Answers questions about tuition, requirements and payment dates at {s['name']}.",
        f"\nYou are the school office assistant of {s['name']}, a made-up demo school. You help parents with tuition, requirements and payment dates.\n"
        "This site cannot reserve places, take payments or give discounts.\n", ["website_get_school_fees"], {}))
    write(f"{out}/agent-manifest.json", manifest(net, front, s["name"], desc, s["color"], q, ["get_school_fees"], []))
    write(f"{out}/links.json", open(f"{T}/links.json").read().replace("<network_name>", net))

def planner():
    out, net, front, color = "planner", "feeplan", "fee_planner", "#7a3e9d"
    common(out, "planner")
    urls = {k: f"{ORIGINS[k]}/{s['net']}" for k, s in SCHOOLS.items()}
    write(f"{out}/js/schools.js", "export const SCHOOL_SITES = " + json.dumps({k: {"name": s["name"], "origin": ORIGINS[k]} for k, s in SCHOOLS.items()}, indent=2) + ";\n")
    shutil.copy("src/plan.js", f"{out}/js/plan.js")
    shutil.copy("src/planner-script.js", f"{out}/script.js")
    shutil.copy("src/planner-actions.js", f"{out}/site-actions.js")
    opts = "".join(f'<option value="{k}">{s["name"]}</option>' for k, s in SCHOOLS.items())
    classes = "".join(f"<option>P{i}</option>" for i in range(1, 8))
    body = f"""<div class="grid planner">
<div class="stack">
<section class="card"><h2><span class="step">1</span>Your children</h2>
<form id="child-form">
<label class="full">First name or nickname<input name="name" required maxlength="30" placeholder="e.g. Amina"></label>
<label class="full">School<select name="school">{opts}</select></label>
<label>Class<select name="cls">{classes}</select></label>
<label>Section<select name="section"><option value="day">Day</option><option value="boarding">Boarding</option></select></label>
<button class="full">Add child</button></form>
<p id="error" role="alert"></p><ul id="children" class="chips"></ul></section>
<section class="card"><h2><span class="step">2</span>Your money</h2>
<form id="money-form">
<label class="full">Saved now (UGX)<input name="saved" type="number" min="0" step="1000" value="0" inputmode="numeric"></label>
<label class="full">You can add each month (UGX)<input name="monthly" type="number" min="0" step="1000" value="0" inputmode="numeric"></label>
<button class="full">Update my plan</button></form></section>
</div>
<section class="card summary"><h2><span class="step">3</span>Your term plan</h2><div id="plan" aria-live="polite"></div>
<button id="clear" type="button" class="quiet">Delete my plan</button></section>
</div>
<div class="prompts" aria-label="Example questions">
<button type="button" data-prompt="My daughter is in P5 day at Mango Hill. I have 200,000 and can add 150,000 a month. Can I cover next term?">Can I cover next term?</button>
<button type="button" data-prompt="What must a pupil bring to Lakeview?">What must my child bring?</button>
<button type="button" data-prompt="When are the payments due at Mango Hill?">When do I pay?</button></div>
""" + assistant("FeePlan", "Ask in your own words. Tap a question above to put it in the box.")
    css, html = shell("FeePlan", color, body, "School fees planner", "Know what next term costs, what you're short, and when to pay.")
    write(f"{out}/styles.css", css); write(f"{out}/index.html", html)
    write(f"{out}/site.js", site_js("Tell me your children's schools and classes, what you have saved and what you can add each month.",
        {"clear_plan": {"title": "Delete your plan?", "sentence": "This removes the children and amounts saved in this browser.", "confirm": "Delete the plan", "decline": "Keep it"}},
        '    if (action === "clear_plan") {\n      return { "Children in plan": App.page.getState().children.length };\n    }', True))
    q = ["My daughter is in P5 day at Mango Hill. I have 200,000 and can add 150,000 a month. Can I cover next term?",
         "What must a pupil bring to Lakeview?", "Delete my plan", "Can you pay the fees for me?"]
    desc = "Plan next term's school fees: what it costs, what you are short and when to pay (demo)."
    tools = ["get_planner", "add_child", "set_money", "clear_plan"]
    inst = f"""
You are FeePlan, a school fees planner for parents. The schools you know are made-up demo schools: {", ".join(s["name"] for s in SCHOOLS.values())}.
How to work:
- To plan, call website_add_child and website_set_money with what the parent told you, then report the totals, shortfall and payment dates exactly as website_get_planner returns them. Never do money arithmetic yourself.
- For a school's requirements or payment rules, ask that school's partner tool: {", ".join(f"{s['net']} for {s['name']}" for s in SCHOOLS.values())}.
- Never tell a school the parent's savings, income or a child's name.
This site cannot pay fees, lend money or enrol a child.
"""
    write(f"{out}/{net}.hocon", hocon(desc, q, front, "Plans school fees for a parent's children: term cost, shortfall and payment dates.", inst,
        ["website_" + t for t in tools] + list(urls.values()), {urls[k]: s["name"] for k, s in SCHOOLS.items()}))
    write(f"{out}/agent-manifest.json", manifest(net, front, "FeePlan", desc, color, q, tools, [ORIGINS[k] for k in SCHOOLS]))
    write(f"{out}/links.json", open(f"{T}/links.json").read().replace("<network_name>", net))

for k, s in SCHOOLS.items():
    school(k, s)
planner()
