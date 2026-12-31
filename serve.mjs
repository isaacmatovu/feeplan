// Serves the three sites locally, each on its own origin. Run: node serve.mjs
import http from "node:http";
import { readFile } from "node:fs/promises";
import path from "node:path";

const root = import.meta.dirname;
const types = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".json": "application/json", ".css": "text/css" };
for (const [folder, host, port] of [["planner", "127.0.0.1", 8080], ["mango-hill", "localhost", 8081], ["lakeview", "::1", 8083]]) {
  http.createServer(async (req, res) => {
    const base = path.join(root, folder);
    let file = path.join(base, decodeURIComponent(new URL(req.url, "http://x").pathname));
    if (file.endsWith(path.sep)) file += "index.html";
    try {
      if (!file.startsWith(base + path.sep)) throw new Error("outside");
      const body = await readFile(file);
      const headers = { "Content-Type": `${types[path.extname(file)] || "application/octet-stream"}; charset=utf-8` };
      if (file.endsWith(".json")) headers["Access-Control-Allow-Origin"] = "*";
      if (file.endsWith("sandbox-worker.js")) headers["Content-Security-Policy"] = "default-src 'none'; script-src blob:; connect-src 'none'; worker-src 'none'";
      res.writeHead(200, headers).end(body);
    } catch {
      res.writeHead(404).end("Not found");
    }
  }).on("error", (error) => console.error(`${folder} could not start: ${error.message}`)).listen(port, host, () => console.log(`${folder}: http://${host.includes(":") ? `[${host}]` : host}:${port}/`));
}
