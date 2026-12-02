import csv, io, os, sys, urllib.request, datetime, unicodedata

UA = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
    "Accept": "text/csv,application/octet-stream,text/plain,*/*;q=0.8",
    "Accept-Language": "pl,en;q=0.8",
    "Referer": "https://hurt.rebel.pl/",
}
CATEGORIES_URL = os.environ.get("REBEL_CATEGORIES_URL", "").strip() or "https://hurt.rebel.pl/export/categories"
ROOT_KEYS = ("pokemon tcg", "cyberpunk tcg")
NAME_KEYS = ("pokemon", "cyberpunk tcg", "edgerunners", "night city")


def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    return "".join(c for c in s if not unicodedata.combining(c)).lower().strip()


def download(url):
    raw = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()
    return raw.decode("utf-8-sig", errors="replace")


def read_rows(text):
    head = text.splitlines()[0] if text else ""
    delim = max([";", ",", "\t"], key=head.count)
    return list(csv.DictReader(io.StringIO(text), delimiter=delim))


url = os.environ.get("REBEL_URL", "").strip()
if not url:
    sys.exit("Brak sekretu REBEL_URL")
text = download(url)
if not text.startswith("IDProduct"):
    sys.exit("To nie jest plik CSV Rebel (brak naglowka IDProduct) - sprawdz REBEL_URL")
products = read_rows(text)

# --- kategorie (opcjonalnie; przy bledzie zostaje filtr po nazwie) ---
cat_ids, cat_rows, cat_note = set(), [], "brak (filtr po nazwie)"
try:
    ctext = download(CATEGORIES_URL)
    print("Kategorie: pobrano %d znakow, poczatek: %r" % (len(ctext), ctext[:120]))
    if "IDCategory" not in ctext[:200]:
        raise ValueError("to nie jest plik kategorii")
    ctext = ctext[ctext.index("IDCategory"):]
    cats = read_rows(ctext)
    children = {}
    for c in cats:
        children.setdefault(c["IDParent"].strip(), []).append(c)
    roots = [c for c in cats if any(k in norm(c["CategoryName"]) for k in ROOT_KEYS)]
    print("Kategorie: %d wierszy, korzenie: %s" % (len(cats), [c["CategoryName"] for c in roots]))
    stack = [c["IDCategory"].strip() for c in roots]
    by_id = {c["IDCategory"].strip(): c for c in cats}
    while stack:
        cid = stack.pop()
        if cid in cat_ids:
            continue
        cat_ids.add(cid)
        cat_rows.append(by_id[cid])
        stack.extend(k["IDCategory"].strip() for k in children.get(cid, []))
    if cat_ids:
        cat_note = "%d kategorii (galezie: %s)" % (len(cat_ids), ", ".join(c["CategoryName"] for c in roots))
except Exception as e:
    print("Kategorie niedostepne: %s: %s" % (type(e).__name__, e))

STATUS = {"1": "W_MAGAZYNIE", "200": "PRZEDSPRZEDAZ", "255": "NIEDOSTEPNE"}
out = []
for p in products:
    name = p.get("ProductName", "")
    n = norm(name)
    by_cat = p.get("IDCategory", "").strip() in cat_ids
    cn = norm(p.get("Category", ""))
    by_catname = cn.startswith("pokemon") or cn.startswith("cyberpunk tcg")
    by_name = any(k in n for k in NAME_KEYS) and "cyberpunk 2077" not in n
    if not (by_cat or by_catname or by_name):
        continue
    out.append([
        p.get("IDProduct", ""), name, STATUS.get(p.get("IDAvailable", "").strip(), "NIEZNANY"),
        p.get("InStock", ""), p.get("Price", ""), p.get("ReleaseDate", ""), p.get("Category", ""), p.get("IDCategory", ""),
    ])

os.makedirs("public", exist_ok=True)
with open("public/rebel.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["IDProduct", "ProductName", "Status", "InStock", "SCD_brutto", "ReleaseDate", "Category", "IDCategory"])
    w.writerows(out)
if cat_rows:
    with open("public/categories.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["IDCategory", "IDParent", "CategoryName"])
        for c in sorted(cat_rows, key=lambda c: int(c["IDCategory"]) if c["IDCategory"].strip().isdigit() else 0):
            w.writerow([c["IDCategory"], c["IDParent"], c["CategoryName"]])
with open("public/status.txt", "w", encoding="utf-8") as f:
    f.write("Wygenerowano UTC: %s\nProdukty w pliku: %d z %d\nKategorie: %s\n" % (
        datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M"), len(out), len(products), cat_note))
print("OK", len(out), "z", len(products), "|", cat_note)
