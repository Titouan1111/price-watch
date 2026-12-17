# Price watch server. Start it with:  python3 server.py
# Then open http://localhost:8000  (Ctrl+C in the terminal stops it).

import json
import random
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PORT = 8000
SECONDS_BETWEEN_CHANGES = 3
LINES_CHANGED_EACH_TIME = 4
PAGE = Path(__file__).parent / "index.html"

# The starting data: product, retailer, our price, competitor's price, stock.
# Change a number here, save, and restart the server. A stock of 0 shows in red.
START = [
    ('Aura TV 55"',   "Maxitech",      799, 789, 24),
    ('Aura TV 55"',   "Electro Plaza", 799, 679, 12),
    ('Aura TV 55"',   "HomeNova",      819, 829,  0),
    ('Aura TV 55"',   "ClicStore",     789, 795, 41),

    ("Nova Phone",    "Maxitech",      649, 659, 58),
    ("Nova Phone",    "Electro Plaza", 649, 639, 33),
    ("Nova Phone",    "HomeNova",      659, 669, 17),
    ("Nova Phone",    "ClicStore",     639, 559, 76),

    ("Pulse Earbuds", "Maxitech",      129, 105, 64),
    ("Pulse Earbuds", "Electro Plaza", 129, 127, 45),
    ("Pulse Earbuds", "HomeNova",      135, 139, 22),
    ("Pulse Earbuds", "ClicStore",     125, 129,  0),

    ("Breeze Vacuum", "Maxitech",      299, 305, 19),
    ("Breeze Vacuum", "Electro Plaza", 295, 299,  8),
    ("Breeze Vacuum", "HomeNova",      299, 265, 27),
    ("Breeze Vacuum", "ClicStore",     289, 285, 36),

    ("Orbit Watch",   "Maxitech",      219, 215, 31),
    ("Orbit Watch",   "Electro Plaza", 219, 225,  0),
    ("Orbit Watch",   "HomeNova",      225, 229, 14),
    ("Orbit Watch",   "ClicStore",     215, 179, 52),
]

# The live data, which changes while the server runs.
lines = [
    {"product": p, "retailer": r, "ourPrice": ours, "competitorPrice": theirs, "stock": stock}
    for p, r, ours, theirs, stock in START
]
lock = threading.Lock()  # stops two changes from happening at the same moment


def change_a_few_lines():
    """Every 3 seconds, move the prices and stock of a few lines."""
    while True:
        time.sleep(SECONDS_BETWEEN_CHANGES)
        with lock:
            for i in random.sample(range(len(lines)), LINES_CHANGED_EACH_TIME):
                # Prices stay within 2 % of their starting value.
                lines[i]["ourPrice"] = round(START[i][2] * random.uniform(0.98, 1.02))
                lines[i]["competitorPrice"] = round(START[i][3] * random.uniform(0.98, 1.02))
                # Only the button empties a stock, and an empty stock stays empty.
                if lines[i]["stock"] > 0:
                    lines[i]["stock"] = max(1, lines[i]["stock"] + random.randint(-5, 5))


def create_stock_out():
    """Empty the stock of one random line. Returns that line, or None if all are empty."""
    with lock:
        in_stock = [line for line in lines if line["stock"] > 0]
        if not in_stock:
            return None
        line = random.choice(in_stock)
        line["stock"] = 0
        return dict(line)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            self.reply(PAGE.read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/data":
            with lock:
                body = json.dumps(lines)
            self.reply(body.encode(), "application/json")
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path == "/stock-out":
            self.reply(json.dumps(create_stock_out()).encode(), "application/json")
        else:
            self.send_error(404)

    def reply(self, body, content_type):
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass  # keeps the terminal quiet


if __name__ == "__main__":
    # "localhost" means only this computer can open the page.
    try:
        server = ThreadingHTTPServer(("localhost", PORT), Handler)
    except OSError as error:
        raise SystemExit(f"Cannot use port {PORT}, another program probably has it. ({error})")
    threading.Thread(target=change_a_few_lines, daemon=True).start()
    print(f"Price watch is running: http://localhost:{PORT}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
