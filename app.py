import datetime
import json
import math
import os
import sqlite3
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DB = Path(os.getenv("DATA_DIR", "data")) / "portfolio.db"
DB.parent.mkdir(parents=True, exist_ok=True)
with sqlite3.connect(DB) as db:
    db.execute("CREATE TABLE IF NOT EXISTS events(day TEXT, kind TEXT, symbol TEXT, category TEXT, qty REAL, price REAL)")

def portfolio(rows):
    cash = paid = 0
    assets, history = {}, {}
    for day, kind, symbol, category, qty, price in rows:
        if kind in ("Versamento", "Prelievo"):
            change = price if kind == "Versamento" else -price
            cash += change
            paid += change
        elif kind == "Dividendo":
            cash += price
        else:
            asset = assets.setdefault(symbol, dict(qty=0, price=price, category=category))
            if category != asset["category"]:
                raise ValueError("Categoria incoerente con lo strumento")
            delta = qty if kind == "Acquisto" else -qty if kind == "Vendita" else 0
            asset["qty"] += delta
            cash -= delta * price
            asset["price"] = price
            if asset["qty"] < -1e-9:
                raise ValueError("Quantità insufficiente")
        if cash < -1e-7:
            raise ValueError("Liquidità insufficiente alla data del movimento")
        history[day] = cash + sum(a["qty"] * a["price"] for a in assets.values())
    return dict(cash=cash, paid=paid, assets=assets, history=history, events=rows)

def snapshot(db):
    return portfolio(db.execute("SELECT * FROM events ORDER BY day,rowid").fetchall())

def positive(value):
    value = float(value)
    if not math.isfinite(value) or not 1e-8 <= value <= 1e12:
        raise ValueError("Importo o quantità non validi")
    return value

class Handler(BaseHTTPRequestHandler):
    def reply(self, body, mime="application/json", status=200):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            return self.reply(Path(__file__).with_name("index.html").read_bytes(), "text/html")
        if self.path != "/api":
            return self.send_error(404)
        with sqlite3.connect(DB) as db:
            self.reply(json.dumps(snapshot(db)).encode())

    def do_POST(self):
        if self.path != "/api" or self.headers.get("Content-Type") != "application/json":
            return self.send_error(400)
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= 4096:
                raise ValueError("Dimensione non valida")
            item = json.loads(self.rfile.read(length))
            day = datetime.date.fromisoformat(item["day"])
            kind = item["kind"]
            if day > datetime.date.today() or kind not in ("Versamento","Prelievo","Acquisto","Vendita","Quotazione","Dividendo"):
                raise ValueError("Data o movimento non valido")
            qty = positive(item["qty"]) if kind in ("Acquisto","Vendita") else 0
            price = positive(item["price"])
            symbol, category = "", ""
            if kind in ("Acquisto","Vendita","Quotazione"):
                symbol = item["symbol"].strip().upper()
                category = item["category"]
                if not symbol or len(symbol)>80 or category not in ("ETF","Azioni","Obbligazioni"):
                    raise ValueError("Strumento non valido")
            with sqlite3.connect(DB) as db:
                db.execute("INSERT INTO events VALUES(?,?,?,?,?,?)",(day.isoformat(),kind,symbol,category,qty,price))
                snapshot(db)
            self.reply(b"{}",status=201)
        except (ValueError, KeyError, TypeError, AttributeError, OverflowError) as exc:
            self.reply(json.dumps({"error":str(exc)}).encode(),status=400)

if __name__ == "__main__":
    ThreadingHTTPServer((os.getenv("HOST", "127.0.0.1"), int(os.getenv("PORT", "8080"))),Handler).serve_forever()
