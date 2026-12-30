// Serves the replay. No API key, no model calls, no writes.
// Set SITE_PASSWORD to make visitors enter it (any user name works).
const http = require("http"), fs = require("fs"), path = require("path"), crypto = require("crypto");
const TYPES = { ".html": "text/html; charset=utf-8", ".json": "application/json", ".png": "image/png" };
const files = { "/": "index.html", "/data.json": "data.json" };
for (const f of fs.readdirSync(path.join(__dirname, "shots"))) files[`/shots/${f}`] = `shots/${f}`;

// A second lock: test data never runs on Railway, whatever was uploaded.
if (process.env.RAILWAY_ENVIRONMENT_NAME && JSON.parse(fs.readFileSync(path.join(__dirname, "data.json"))).test_data) {
  console.error("This is test data. Not serving it."); process.exit(1);
}

const hash = (s) => crypto.createHash("sha256").update(s).digest();
const password = process.env.SITE_PASSWORD;
const allowed = (req) => {
  if (!password) return true;
  const [kind, value] = (req.headers.authorization || "").split(" ");
  if (kind !== "Basic" || !value) return false;
  const given = Buffer.from(value, "base64").toString().split(":").slice(1).join(":");
  return crypto.timingSafeEqual(hash(given), hash(password));
};

http.createServer((req, res) => {
  const url = req.url.split("?")[0];
  if (url === "/health") return res.end("ok");
  if (!allowed(req)) return res.writeHead(401, { "WWW-Authenticate": 'Basic realm="Heist"' }).end("Password needed");
  // Only files on this list can be served.
  const file = Object.hasOwn(files, url) ? files[url] : null;
  if (!file || !["GET", "HEAD"].includes(req.method)) return res.writeHead(404).end("Not found");
  res.writeHead(200, { "Content-Type": TYPES[path.extname(file)], "X-Content-Type-Options": "nosniff",
    "Cache-Control": file.endsWith(".png") ? "public, max-age=86400" : "no-cache" });
  if (req.method === "HEAD") return res.end();
  fs.createReadStream(path.join(__dirname, file)).pipe(res);
}).listen(process.env.PORT || 4100, () => console.log(`Heist replay on port ${process.env.PORT || 4100}`));
