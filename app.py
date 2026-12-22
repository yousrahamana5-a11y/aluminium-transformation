import os, sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path
from urllib.parse import quote
from flask import Flask, Response, abort, redirect, render_template_string, request, send_from_directory

# ---- A MODIFIER ----
NAME = "Aluminium Transformation"
WHATSAPP = ""          # ex: "213550000000"
PASSWORD = "changez-moi"
# --------------------

ROOT = Path(__file__).parent
app = Flask(__name__)

# id: (photos (la 1re = couverture), nom FR, nom AR, description FR, description AR, dimensions)
# Remplacez "Sur demande" par les vraies dimensions.
def pics(n, k): return [f"{n}{i}.jpg" for i in range(1, k + 1)]
PRODUCTS = {
 "poteaux": (pics("poteaux",6), "Poteaux décoratifs", "أعمدة مزخرفة", "Fûts noirs avec bagues et ornements dorés.", "أعمدة سوداء بحلقات وزخارف ذهبية.", "Sur demande"),
 "tulipe": (pics("tulipe",2), "Candélabre 4 lanternes tulipe", "عمود بأربعة فوانيس توليب", "Quatre globes en forme de tulipe sur bras ornés.", "أربعة فوانيس على شكل توليب بأذرع مزخرفة.", "Sur demande"),
 "gouttes": (pics("gouttes",2), "Candélabre à bras multiples", "عمود متعدد الأذرع", "Bras à volutes pour plusieurs lanternes.", "أذرع مزخرفة لعدة فوانيس.", "Sur demande"),
 "applique": (pics("applique",2), "Applique murale", "فانوس حائطي", "Lanterne sur console murale ornée.", "فانوس على حامل حائطي مزخرف.", "Sur demande"),
 "bornes": (pics("bornes",3), "Bornes et chaînes", "أعمدة صغيرة وسلاسل", "Bornes noires à anneaux pour chaînes.", "أعمدة صغيرة سوداء بحلقات للسلاسل.", "Sur demande"),
 "socles": (pics("socles",2), "Socles et ornements", "قواعد وزخارف", "Pièces décoratives dorées et bases de poteaux.", "قطع زخرفية ذهبية وقواعد أعمدة.", "Sur demande"),
}
# Images de mise en situation (pas des photos d'installations réelles)
SCENES = {"poteaux1.jpg","tulipe1.jpg","tulipe2.jpg","gouttes1.jpg","applique1.jpg","bornes1.jpg"}

T = {
 "fr": dict(tag="Candélabres, lanternes et mobilier urbain", see="Voir nos modèles", size="Dimensions", order="Demander un devis", name="Nom complet", phone="Téléphone", wilaya="Wilaya", place="Lieu d'installation / travail", qty="Quantité", note="Précisions (hauteur, couleur...)", send="Envoyer la demande", thanks="Merci. Votre demande est enregistrée, nous vous appellerons.", other="العربية"),
 "ar": dict(tag="أعمدة إنارة وفوانيس وتجهيزات حضرية", see="شاهد منتجاتنا", size="المقاسات", order="اطلب عرض سعر", name="الاسم الكامل", phone="رقم الهاتف", wilaya="الولاية", place="مكان التركيب / العمل", qty="الكمية", note="تفاصيل (الارتفاع، اللون...)", send="أرسل الطلب", thanks="شكرًا. تم تسجيل طلبك وسنتصل بك.", other="Français"),
}

WILAYAS = "Adrar,Chlef,Laghouat,Oum El Bouaghi,Batna,Béjaïa,Biskra,Béchar,Blida,Bouira,Tamanrasset,Tébessa,Tlemcen,Tiaret,Tizi Ouzou,Alger,Djelfa,Jijel,Sétif,Saïda,Skikda,Sidi Bel Abbès,Annaba,Guelma,Constantine,Médéa,Mostaganem,M'Sila,Mascara,Ouargla,Oran,El Bayadh,Illizi,Bordj Bou Arréridj,Boumerdès,El Tarf,Tindouf,Tissemsilt,El Oued,Khenchela,Souk Ahras,Tipaza,Mila,Aïn Defla,Naâma,Aïn Témouchent,Ghardaïa,Relizane,Autre wilaya".split(",")

def query(sql, args=()):
    with closing(sqlite3.connect(ROOT / "commandes.db")) as db, db:
        return db.execute(sql, args).fetchall()

query("CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY, date, product, name, phone, wilaya, place, qty, note, status DEFAULT 'Nouveau')")

HEAD = """<!doctype html><html lang="{{lang}}" dir="{{'rtl' if lang=='ar' else 'ltr'}}"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{{brand}}</title>
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@600;700&family=Cairo:wght@400;700&display=swap" rel="stylesheet">
<style>
:root{--iron:#17191f;--gold:#c59b45;--dusk:#26364f;--paper:#f6f6f3}
*{box-sizing:border-box}body{margin:0;font-family:Cairo,sans-serif;background:var(--paper);color:var(--iron);line-height:1.6}
header{display:flex;justify-content:space-between;align-items:center;padding:14px 5%;background:var(--iron);border-bottom:3px solid var(--gold)}
a{color:inherit}header a{color:#fff;text-decoration:none}.brand{font:700 1.7rem 'Cormorant Garamond',serif}
h1,h2{font-family:'Cormorant Garamond',Cairo,serif;margin:.3em 0}h1{font-size:clamp(2.4rem,7vw,4.5rem);line-height:1.1}
.hero{background:var(--dusk);color:#fff;padding:70px 5%;text-align:center}
.btn{display:inline-block;background:var(--gold);color:var(--iron);border:0;padding:12px 26px;font:700 1rem Cairo,sans-serif;text-decoration:none;cursor:pointer}
main{max-width:1100px;margin:auto;padding:30px 5%}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:28px}
.item{text-decoration:none;text-align:center}.item img{width:100%;height:360px;object-fit:contain;background:#fff;border-bottom:3px solid var(--gold)}
.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:36px}.two img{width:100%;max-height:640px;object-fit:contain;background:#fff}
label{display:block;margin-bottom:10px;font-weight:700}input,select,textarea{display:block;width:100%;padding:10px;font:inherit;border:1px solid #bbb}
.two{align-items:start}.thumbs{display:flex;flex-wrap:wrap;gap:8px;margin-top:8px}.thumbs button{padding:0;border:2px solid var(--gold);background:#fff;cursor:pointer}.two .thumbs img{width:90px;height:90px;object-fit:cover;display:block}
.hero{background:linear-gradient(#0a142880,#0a1428b0),url(/photos/tulipe1.jpg) center 45%/cover;min-height:70vh;display:flex;flex-direction:column;justify-content:center;align-items:center}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;background:#fff}td,th{border:1px solid #ddd;padding:8px}
</style>
<header><a class="brand" href="/?lang={{lang}}">{{brand}}</a><a href="?lang={{'fr' if lang=='ar' else 'ar'}}">{{t.other}}</a></header>"""

def page(body, **kw):
    lang = "ar" if request.args.get("lang") == "ar" else "fr"
    return render_template_string(HEAD + body, lang=lang, t=T[lang], brand=NAME, i=3 if lang == "ar" else 1, **kw)

@app.get("/")
def home():
    return page("""<section class="hero"><h1>{{brand}}</h1><p>{{t.tag}}</p><a class="btn" href="#models">{{t.see}}</a></section>
<main id="models"><div class="grid">{% for key,p in products.items() %}
<a class="item" href="/produit/{{key}}?lang={{lang}}"><img src="/photos/{{p[0][0]}}" alt="{{p[i]}}" style="object-fit:cover"><h2>{{p[i]}}</h2></a>{% endfor %}</div></main>""", products=PRODUCTS)

@app.route("/produit/<key>", methods=["GET", "POST"])
def product(key):
    p = PRODUCTS.get(key) or abort(404)
    sent = False
    if request.method == "POST":
        v = [request.form.get(f, "").strip()[:500] for f in ("name", "phone", "wilaya", "place", "qty", "note")]
        if not (v[0] and v[1]):
            abort(400)
        query("INSERT INTO orders(date,product,name,phone,wilaya,place,qty,note) VALUES(?,?,?,?,?,?,?,?)",
              (datetime.now().strftime("%d/%m/%Y %H:%M"), p[1], *v))
        sent = True
    wa = f"https://wa.me/{WHATSAPP}?text={quote('Bonjour, je suis intéressé par : ' + p[1])}" if WHATSAPP else ""
    return page("""<main class="two"><div><img id="big" src="/photos/{{p[0][0]}}" alt="{{p[i]}}"><small id="cap">{{scene if p[0][0] in scenes else ''}}</small>
<div class="thumbs">{% for f in p[0] %}<button type="button" onclick="big.src='/photos/{{f}}';cap.textContent='{{scene if f in scenes else ''}}'"><img src="/photos/{{f}}" alt="{{p[i]}} {{loop.index}}"></button>{% endfor %}</div></div><div>
<h1>{{p[i]}}</h1><p>{{p[i+2 if lang=='fr' else 4]}}</p><p><b>{{t.size}} :</b> {{p[5] if lang=='fr' or p[5]!='Sur demande' else 'حسب الطلب'}}</p>
{% if wa %}<p><a class="btn" href="{{wa}}">WhatsApp</a></p>{% endif %}
<h2>{{t.order}}</h2>{% if sent %}<p><b>{{t.thanks}}</b></p>{% else %}<form method="post">
<label>{{t.name}}<input name="name" required></label><label>{{t.phone}}<input name="phone" type="tel" required></label>
<label>{{t.wilaya}}<select name="wilaya">{% for w in wilayas %}<option {{'selected' if w=='Boumerdès'}}>{{w}}</option>{% endfor %}</select></label>
<label>{{t.place}}<input name="place"></label><label>{{t.qty}}<input name="qty" type="number" min="1" value="1"></label>
<label>{{t.note}}<textarea name="note"></textarea></label><button class="btn">{{t.send}}</button></form>{% endif %}</div></main>""",
                p=p, sent=sent, scenes=SCENES, scene=('صورة توضيحية' if request.args.get('lang')=='ar' else 'Image de mise en situation'), wa=wa, wilayas=WILAYAS)

@app.route("/admin", methods=["GET", "POST"])
def admin():
    a = request.authorization
    if not a or a.password != PASSWORD:
        return Response("Mot de passe requis", 401, {"WWW-Authenticate": 'Basic realm="admin"'})
    if request.method == "POST":
        query("UPDATE orders SET status=? WHERE id=?", (request.form["status"], request.form["id"]))
        return redirect("/admin")
    return page("""<main><h1>Commandes</h1><div class="scroll"><table>
<tr><th>Date<th>Produit<th>Nom<th>Téléphone<th>Wilaya<th>Lieu<th>Qté<th>Précisions<th>État</tr>
{% for o in orders %}<tr>{% for c in o[1:9] %}<td>{{c}}</td>{% endfor %}<td><form method="post"><input type="hidden" name="id" value="{{o[0]}}">
<select name="status" onchange="this.form.submit()">{% for s in ['Nouveau','En fabrication','Livré','Annulé'] %}<option {{'selected' if s==o[9]}}>{{s}}</option>{% endfor %}</select></form></td></tr>{% endfor %}
</table></div></main>""", orders=query("SELECT * FROM orders ORDER BY id DESC"))

@app.get("/photos/<name>")
def photos(name):
    return send_from_directory(ROOT / "photos", name)

if __name__ == "__main__":
    app.run()
