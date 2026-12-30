"""Segna le mail di una casella IMAP come lette / con bandierina, cercandole per Message-ID.
Fa solo questo: non legge il contenuto, non sposta e non cancella nulla.
Variabili: IMAP_HOST, IMAP_PORT (993), IMAP_USER, IMAP_PASS, IMAP_BOX (INBOX), PORT (8765)."""
import imaplib, json, os, re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST = os.environ.get("IMAP_HOST", "imaps.aruba.it")
IPORT = int(os.environ.get("IMAP_PORT", "993"))
USER = os.environ.get("IMAP_USER", "")
PASS = os.environ.get("IMAP_PASS", "")
BOX = os.environ.get("IMAP_BOX", "INBOX")
PORT = int(os.environ.get("PORT", "8765"))
OK_ID = re.compile(r"^<[^<>\s\"\\]{3,290}>$")
MODES = {"lavorata": ("+FLAGS", r"(\Seen \Flagged)"), "scartata": ("+FLAGS", r"(\Seen)"), "riaperta": ("-FLAGS", r"(\Seen \Flagged)")}


def segna(msg_id, esito):
    op, flags = MODES[esito]
    m = imaplib.IMAP4_SSL(HOST, IPORT, timeout=25)
    try:
        m.login(USER, PASS)
        m.select(BOX)
        typ, data = m.uid("SEARCH", None, "HEADER", "Message-ID", '"%s"' % msg_id)
        uids = data[0].split() if typ == "OK" and data and data[0] else []
        for u in uids:
            m.uid("STORE", u, op, flags)
        return len(uids)
    finally:
        try:
            m.logout()
        except Exception:
            pass


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def out(self, code, obj):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        self.out(200, {"ok": True, "servizio": "segna-posta", "casella": USER, "password": bool(PASS)})

    def do_POST(self):
        try:
            n = min(int(self.headers.get("Content-Length") or 0), 4000)
            j = json.loads(self.rfile.read(n) or b"{}")
            msg_id, esito = str(j.get("msg_id", "")), str(j.get("esito", ""))
            if self.path.rstrip("/") != "/segna" or esito not in MODES or not OK_ID.match(msg_id):
                return self.out(400, {"ok": False, "error": "richiesta non valida"})
            return self.out(200, {"ok": True, "trovate": segna(msg_id, esito)})
        except imaplib.IMAP4.error as e:
            return self.out(502, {"ok": False, "error": "casella: " + str(e)[:120]})
        except Exception as e:
            return self.out(500, {"ok": False, "error": type(e).__name__})


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()
