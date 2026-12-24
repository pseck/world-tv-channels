"""Rebuild the site's data files from a copy of iptv-org/database.

Usage: python3 -I scripts/build.py PATH_TO_DATABASE_CHECKOUT

Stops without writing anything if the source looks broken.
"""
import collections as C, csv, datetime, json, os, re, sys, unicodedata

SRC = os.path.join(sys.argv[1], "data")
OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Company groups checked by hand: name shown on the site -> owner names it covers.
# Edit this list when a company is bought, sold or renamed.
GROUPS = {
'Skydance':r'(paramount (?!uk).*|paramount uk partnership|skydance .*|pluto (inc|tv).*|viacom international.*|viacom media.*|vimn .*|cbs(?!.*litv)( .*)?|comedy partners|showtime networks.*|black entertainment television.*|nickelodeon uk.*|warner ?bros\. discovery.*|warnermedia|tvn (warner|discovery).*|discovery (communications|networks sweden)|turner india|network ten all access.*|ten network holdings.*)',
'The Walt Disney Company':r'(the walt disney .*|walt disney.*|disney (entertainment|india|international operations|kids|media network).*|disney-abc.*|abc owned television stations|espn (inc|australia).*|fox networks group.*|national geographic (partners|global networks).*)',
'Comcast':r'(comcast.*|xfinity|nbc ?universal.*|nbc (entertainment|sports group)|sky (group|limited|plc|uk|italia).*)',
'Reliance Industries':r'(reliance industries.*|jiostar.*|viacom18.*|star india.*|network18.*)',
'Viaplay Group':r'viaplay group.*','Canal+':r'(canal\+( (group|international|luxembourg|overseas|thématiques))?|groupe canal ?(\+|plus)|multichoice( group)?)',
'AMC Global Media':r'amc (global media|networks).*','Sony':r'(sony.*|culver max.*)',
'BBC':r'bbc( studios| earth)?','Fox Corporation':r'(fox corporation|fox entertainment|fox sports media group|fox television stations.*)',
'Foxtel':r'(foxtel.*|fox sports pty.*)','beIN Media Group':r'bein( media group)?',
'A+E Global Media':r'a[&+]e .*','Hearst':r'(the hearst corporation|hearst (communications|television|enter).*)',
'MFE (MediaForEurope)':r'(mfe - .*|mediaset.*)','ProSiebenSat.1':r'(prosiebensat.*|seven\.one entertainment.*)',
'RTL Group':r'(rtl group.*|magyar rtl.*|clt-ufa.*)','CME':r'(cme|central european media enterprises.*)',
'TelevisaUnivision':r'televisaunivision.*','E.W. Scripps':r'(the e\.w\. scripps.*|e\. w\. scripps.*|scripps (broadcasting|media).*)',
'Gray Media':r'gray (media|television).*','Nexstar':r'nexstar.*','Tegna':r'tegna.*','Sinclair':r'sinclair broadcast.*',
'Lionsgate':r'lionsgate.*','Versant':r'versant.*','Grupo Globo':r'(grupo globo|tv globo|canais globo)',
'Zee Entertainment':r'zee entertainment.*','The Times Group':r'(the times group|times group|bennett coleman.*)','Adani Group':r'(the )?adani group',
'China Media Group':r'(china media group|china central television.*)','VGTRK':r'(vgtrk|вгтрк)','KBS':r'korean? broadcasting system',
'IRIB':r'(irib|islamic republic of iran broadcasting)','Telefónica':r'telef[oó]nica( s a.*| s\.a.*)?','Polsat':r'(cyfrowy polsat.*|telewizja polsat.*)',
'Rogers':r'rogers (sports|communications).*','ITV':r'itv (plc|studios)','XITE Networks':r'xite networks.*','América Móvil':r'am[eé]rica m[oó]vil.*',
}

SUFFIX = r'\b(inc|ltd|limited|llc|corp|corporation|plc|s ?a|ab|publ|gmbh|pvt|private|co|company|the|s ?r ?l|d ?o ?o|fz|bv|b v|a ?s|s ?a ?s|sp z o ?o|n ?v|kft|zrt|s ?p ?a|ag|se|jsc|group|holdings?|ltda|s ?a ?r ?l|lda|oy|ooo)\b'


def key(s):
    s=unicodedata.normalize('NFD',s.lower());s=''.join(a for a in s if not unicodedata.combining(a))
    s=re.sub(r"[.'’]",'',s);s=re.sub(r'[^\w+&]+',' ',s);return re.sub(r'\s+','',re.sub(SUFFIX,' ',s))


def read(name):
    with open(os.path.join(SRC, name + ".csv"), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def split(s):
    return [x.strip() for x in s.split(";") if x.strip()]


channels, feeds = read("channels"), read("feeds")
adult = {r["channel"] for r in read("blocklist") if r["reason"] == "nsfw"}
languages = {r["code"]: r["name"] for r in read("languages")}
categories = {r["id"]: r["name"] for r in read("categories")}
countries = {r["code"]: r["name"] for r in read("countries")}
cities = {r["code"]: r for r in read("cities")}
subs = {r["code"]: r for r in read("subdivisions")}
by_channel = C.defaultdict(list)
for f in feeds:
    by_channel[f["channel"]].append(f)

# Channels
rows, langs, places, lands, cats = [], set(), set(), set(), set()
count, where = C.Counter(), C.defaultdict(set)
for r in channels:
    cs = split(r["categories"])
    if r["closed"] or r["is_nsfw"] == "TRUE" or r["id"] in adult or "xxx" in cs:
        continue
    fs = sorted(by_channel[r["id"]], key=lambda f: f["is_main"] != "TRUE")
    ls = list(dict.fromkeys(l for f in fs for l in split(f["languages"])))
    ps = []
    for a in (a for f in fs for a in split(f["broadcast_area"])):
        kind, _, code = a.partition("/")
        if (kind == "ct" and code in cities) or (kind == "s" and code in subs):
            ps.append(code)
    ps = list(dict.fromkeys(ps))
    res = [int(m.group()) for f in fs if (m := re.match(r"\d+", f["format"]))]
    site = r["website"] if re.match(r"https?://", r["website"]) else ""
    rows.append([r["name"], r["alt_names"], r["country"], ";".join(cs), ";".join(ls), r["network"],
                 r["owners"], site, r["launched"][:4], max(res) if res else "", ";".join(ps)])
    langs.update(ls); places.update(ps); lands.add(r["country"]); cats.update(cs)
    for o in set(split(r["owners"])):
        count[o] += 1
        where[o].add(r["country"])

# Owners: checked groups first, then different spellings of the same name in the same country
merged = {}
for group, pattern in GROUPS.items():
    for o in sorted(count):
        if re.fullmatch(pattern, o, re.I):
            merged.setdefault(o, group)
spellings = C.defaultdict(list)
for o in count:
    spellings[key(o)].append(o)
for same in spellings.values():
    lead, *rest = sorted(same, key=lambda o: (-count[o], o))
    for o in rest:
        if o not in merged and lead not in merged and where[o] & where[lead]:
            merged[o] = lead
owners = [(o, "", g) for o, g in merged.items() if o != g]
# Names shared by unrelated owners in different countries
for o in count:
    if re.fullmatch(r"(ministry of [\w ]+|nova|stream|government|parliament|private|public)", o, re.I) and len(where[o]) > 1:
        owners += [(o, c, f"{o} ({countries.get(c, c)})") for c in where[o]]

place_rows = []
for c in sorted(places):
    if c in cities:
        x = cities[c]
        place_rows.append((c, x["name"], subs.get(x["subdivision"], {}).get("name", ""), x["country"]))
    else:
        place_rows.append((c, subs[c]["name"], "", subs[c]["country"]))

# Safety check: a sudden drop means the source changed or arrived incomplete
old = 0
if os.path.exists(os.path.join(OUT, "channels.csv")):
    with open(os.path.join(OUT, "channels.csv"), encoding="utf-8", newline="") as f:
        old = sum(1 for _ in csv.reader(f)) - 1
if len(rows) < max(1000, old * 0.8) or not owners or not place_rows:
    sys.exit(f"Stopped: {len(rows)} channels found, {old} on the site now. Nothing was changed.")


def write(name, head, data):
    with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(head)
        w.writerows(data)


write("channels.csv", "name,alt,country,cats,langs,network,owners,site,year,res,places".split(","), rows)
write("languages.csv", ["code", "name"], [(c, languages.get(c, c)) for c in sorted(langs)])
write("categories.csv", ["code", "name"], [(c, categories.get(c, c)) for c in sorted(cats)])
write("countries.csv", ["code", "name"], sorted(((c, countries.get(c, c)) for c in lands), key=lambda x: x[1]))
write("places.csv", ["code", "name", "region", "country"], place_rows)
write("owners.csv", ["name", "country", "group"], sorted(owners, key=lambda r: (r[2], r[0], r[1])))
with open(os.path.join(OUT, "updated.json"), "w") as f:
    json.dump({"date": datetime.datetime.now(datetime.timezone.utc).date().isoformat(), "channels": len(rows)}, f)
    f.write("\n")
print(f"{len(rows)} channels, {len(lands)} countries, {len(owners)} owner names grouped (was {old} channels)")
