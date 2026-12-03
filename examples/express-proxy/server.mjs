import express from "express";

const app = express();
const cache = new Map();
const TTL = 60 * 60 * 1000;

app.get("/api/quotes", async (req, res) => {
  const symbols = String(req.query.symbols || "").toUpperCase().split(",").filter(Boolean).sort().join(",");
  const hit = cache.get(symbols);
  if (hit && Date.now() - hit.at < TTL) return res.json(hit.data);
  const from = new Date(Date.now() - 30 * 864e5).toISOString().slice(0, 10);
  const url = `https://api.apilayer.net/marketstack/v2/eod?access_key=${process.env.MARKETSTACK_KEY}&symbols=${symbols}&date_from=${from}`;
  const r = await fetch(url);
  if (!r.ok) return res.status(r.status).json({ error: "upstream error" });
  const data = await r.json();
  cache.set(symbols, { at: Date.now(), data });
  res.json(data);
});

app.listen(3000);
