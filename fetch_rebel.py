import csv, io, os, sys, urllib.request, datetime

url = os.environ.get("REBEL_URL", "").strip()
if not url:
    sys.exit("Brak sekretu REBEL_URL")

req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/120 Safari/537.36"})
raw = urllib.request.urlopen(req, timeout=120).read()
print("Pobrano bajtów:", len(raw))
text = raw.decode("utf-8-sig", errors="replace")
if not text.startswith("IDProduct"):
    sys.exit("To nie jest plik CSV Rebel (pierwsze znaki: %r). Rebel prawdopodobnie blokuje ten serwer." % text[:40])

csv.field_size_limit(10**8)
rows = list(csv.DictReader(io.StringIO(text)))
STATUS = {"1": "W_MAGAZYNIE", "200": "PRZEDSPRZEDAZ", "255": "NIEDOSTEPNE"}

def keep(r):
    s = (r["ProductName"] + " " + r["Category"]).lower()
    if "cyberpunk 2077" in s:
        return False
    return "pokémon" in s or "pokemon" in s or "cyberpunk tcg" in s or "edgerunners" in s or "night city" in s

os.makedirs("public", exist_ok=True)
out = [r for r in rows if keep(r)]
with open("public/rebel.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["IDProduct", "ProductName", "Status", "InStock", "SCD_brutto", "ReleaseDate", "Category"])
    for r in out:
        w.writerow([r["IDProduct"], r["ProductName"], STATUS.get(r["IDAvailable"], r["IDAvailable"]),
                    r["InStock"], r["Price"], r["ReleaseDate"], r["Category"]])
# celowo NIE zapisujemy kolumny Trade (cena hurtowa z rabatem)
with open("public/status.txt", "w") as f:
    f.write("Wygenerowano UTC: %s\nProdukty w pliku: %d z %d\n" % (datetime.datetime.utcnow().isoformat(timespec="seconds"), len(out), len(rows)))
print("Zapisano", len(out), "produktów")
