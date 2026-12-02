import csv, io, os, sys, urllib.request, datetime, unicodedata

# ===================== ZAKRES (tu rozszerzasz liste gier) =====================
# Wszystko pisz malymi literami i bez polskich znakow (skrypt tak porownuje).
# Produkt trafia do pliku, gdy spelniony jest KTORYKOLWIEK z warunkow:
CATEGORY_PREFIXES = ("pokemon", "cyberpunk tcg")      # nazwa kategorii produktu zaczyna sie od...
NAME_KEYS = ("pokemon", "cyberpunk tcg", "edgerunners", "night city")  # nazwa produktu zawiera...
CATEGORY_IDS = {"7012", "7013", "7014", "7016", "7073", "7144"}        # ID kategorii (kolumna IDCategory)
#   7012 Gotowe Talie, 7013 Puszki, 7014 Zestawy Vbox/Vmax/EX box, 7016 Zestawy Kolekcjonerskie (Pokemon),
#   7073 Welcome to Night City, 7144 Edgerunners: Burn Bright (Cyberpunk TCG)
EXCLUDE_NAME_KEYS = ("cyberpunk 2077",)                # ...chyba ze nazwa produktu zawiera to
# ==============================================================================

UA = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
    "Accept": "text/csv,application/octet-stream,text/plain,*/*;q=0.8",
    "Accept-Language": "pl,en;q=0.8",
    "Referer": "https://hurt.rebel.pl/",
}
STATUS = {"1": "W_MAGAZYNIE", "200": "PRZEDSPRZEDAZ", "255": "NIEDOSTEPNE"}


def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    return "".join(c for c in s if not unicodedata.combining(c)).lower().strip()


url = os.environ.get("REBEL_URL", "").strip()
if not url:
    sys.exit("Brak sekretu REBEL_URL")
raw = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()
text = raw.decode("utf-8-sig", errors="replace")
if not text.startswith("IDProduct"):
    sys.exit("To nie jest plik CSV Rebel (brak naglowka IDProduct) - sprawdz REBEL_URL")
head = text.splitlines()[0]
delim = max([";", ",", "\t"], key=head.count)
products = list(csv.DictReader(io.StringIO(text), delimiter=delim))

out = []
for p in products:
    name = p.get("ProductName", "")
    n, cn = norm(name), norm(p.get("Category", ""))
    if any(k in n for k in EXCLUDE_NAME_KEYS):
        continue
    if (p.get("IDCategory", "").strip() in CATEGORY_IDS
            or any(cn.startswith(k) for k in CATEGORY_PREFIXES)
            or any(k in n for k in NAME_KEYS)):
        out.append([
            p.get("IDProduct", ""), name, STATUS.get(p.get("IDAvailable", "").strip(), "NIEZNANY"),
            p.get("InStock", ""), p.get("Price", ""), p.get("ReleaseDate", ""),
            p.get("Category", ""), p.get("IDCategory", ""),
        ])

os.makedirs("public", exist_ok=True)
with open("public/rebel.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["IDProduct", "ProductName", "Status", "InStock", "SCD_brutto", "ReleaseDate", "Category", "IDCategory"])
    w.writerows(out)
with open("public/status.txt", "w", encoding="utf-8") as f:
    f.write("Wygenerowano UTC: %s\nProdukty w pliku: %d z %d\n" % (
        datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M"), len(out), len(products)))
print("OK", len(out), "z", len(products))
