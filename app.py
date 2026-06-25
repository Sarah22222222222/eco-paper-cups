from flask import Flask, render_template, request, redirect, url_for, session, flash
from routes import furnizori, materii, produse, productie, clienti, comenzi, raport
from routes import autentificare
from functools import wraps

app = Flask(__name__)
app.secret_key = "eco_paper_cups_secret_2025"



def login_required(f):
    """Orice utilizator autentificat poate accesa"""
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    """Doar administratorul poate accesa"""
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        if session.get("rol") != "administrator":
            return render_template("acces_interzis.html")
        return f(*args, **kwargs)
    return decorated



@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("acasa"))

    eroare = None
    if request.method == "POST":
        username = request.form["username"]
        parola = request.form["parola"]
        cui = request.form["cui"]

        user = autentificare.verifica_login(username, parola, cui)
        if user:
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["rol"] = user["rol"]
            return redirect(url_for("acasa") + "#notificari")
        else:
            eroare = "Date incorecte. Verifică username, parola și CUI-ul firmei."

    return render_template("login.html", eroare=eroare)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))



@app.route("/")
def acasa():
    alerte_materii = []
    alerte_produse = []

    if "user_id" in session:
        alerte_materii = materii.get_materii_sub_stoc_critic()
        alerte_produse = produse.get_produse_sub_stoc_critic()

    return render_template("index.html",
                           alerte_materii=alerte_materii,
                           alerte_produse=alerte_produse)

@app.route("/dashboard")
@login_required
def dashboard():
    return redirect(url_for("pagina_furnizori"))



@app.route("/furnizori")
@login_required
def pagina_furnizori():
    toti_furnizorii = furnizori.get_all_furnizori()
    return render_template("furnizori.html", furnizori=toti_furnizorii)

@app.route("/furnizori/adauga", methods=["POST"])
@admin_required
def adauga_furnizor():
    data = {
        "nume": request.form["nume"],
        "timp_livrare": request.form["timp_livrare"],
        "contact": request.form.get("contact", "")
    }
    furnizori.add_furnizor(data)
    return redirect(url_for("pagina_furnizori"))

@app.route("/furnizori/modifica/<int:id>", methods=["POST"])
@admin_required
def modifica_furnizor(id):
    data = {
        "nume": request.form["nume"],
        "timp_livrare": request.form["timp_livrare"],
        "contact": request.form.get("contact", "")
    }
    furnizori.update_furnizor(id, data)
    return redirect(url_for("pagina_furnizori"))

@app.route("/furnizori/sterge/<int:id>")
@admin_required
def sterge_furnizor(id):
    furnizori.delete_furnizor(id)
    return redirect(url_for("pagina_furnizori"))



@app.route("/materii")
@login_required
def pagina_materii():
    toate_materiile = materii.get_all_materii()
    alerte = materii.get_materii_sub_stoc_critic()
    return render_template("materii.html", materii=toate_materiile, alerte=alerte)

@app.route("/materii/adauga", methods=["POST"])
@admin_required
def adauga_materie():
    data = {
        "denumire": request.form["denumire"],
        "unitate_masura": request.form["unitate_masura"],
        "stoc_actual": request.form.get("stoc_actual", 0),
        "stoc_critic": request.form["stoc_critic"]
    }
    materii.add_materie(data)
    return redirect(url_for("pagina_materii"))

@app.route("/materii/modifica/<int:id>", methods=["POST"])
@admin_required
def modifica_materie(id):
    data = {
        "denumire": request.form["denumire"],
        "unitate_masura": request.form["unitate_masura"],
        "stoc_actual": request.form["stoc_actual"],
        "stoc_critic": request.form["stoc_critic"]
    }
    materii.update_materie(id, data)
    return redirect(url_for("pagina_materii"))

@app.route("/materii/sterge/<int:id>")
@admin_required
def sterge_materie(id):
    materii.delete_materie(id)
    return redirect(url_for("pagina_materii"))

@app.route("/materii/analiza-stoc")
@login_required
def analiza_stoc():
    rezultate = materii.calculeaza_punct_recomanda()
    return render_template("analiza_stoc.html", rezultate=rezultate)



@app.route("/produse")
@login_required
def pagina_produse():
    toate_produsele = produse.get_all_produse()
    alerte = produse.get_produse_sub_stoc_critic()
    return render_template("produse.html", produse=toate_produsele, alerte=alerte)

@app.route("/produse/adauga", methods=["POST"])
@admin_required
def adauga_produs():
    data = {
        "denumire": request.form["denumire"],
        "capacitate_oz": request.form["capacitate_oz"],
        "pret_vanzare": request.form.get("pret_vanzare", 0),
        "stoc_actual": request.form.get("stoc_actual", 0),
        "stoc_critic": request.form["stoc_critic"]
    }
    produse.add_produs(data)
    return redirect(url_for("pagina_produse"))

@app.route("/produse/modifica/<int:id>", methods=["POST"])
@admin_required
def modifica_produs(id):
    data = {
        "denumire": request.form["denumire"],
        "capacitate_oz": request.form["capacitate_oz"],
        "pret_vanzare": request.form["pret_vanzare"],
        "stoc_actual": request.form["stoc_actual"],
        "stoc_critic": request.form["stoc_critic"]
    }
    produse.update_produs(id, data)
    return redirect(url_for("pagina_produse"))

@app.route("/produse/sterge/<int:id>")
@admin_required
def sterge_produs(id):
    produse.delete_produs(id)
    return redirect(url_for("pagina_produse"))

@app.route("/produse/reteta/<int:id>")
@login_required
def reteta_produs(id):
    produs = produse.get_produs_by_id(id)
    reteta = produse.get_reteta_produs(id)
    toate_materiile = materii.get_all_materii()
    return render_template("reteta.html", produs=produs,
                           reteta=reteta, materii=toate_materiile)

@app.route("/produse/reteta/<int:id>/adauga", methods=["POST"])
@admin_required
def adauga_reteta(id):
    produse.add_reteta(id, request.form["id_mp"], request.form["cantitate"])
    return redirect(url_for("reteta_produs", id=id))

@app.route("/produse/reteta/sterge/<int:reteta_id>/<int:produs_id>")
@admin_required
def sterge_reteta(reteta_id, produs_id):
    produse.delete_reteta(reteta_id)
    return redirect(url_for("reteta_produs", id=produs_id))



@app.route("/productie")
@login_required
def pagina_productie():
    data_start = request.args.get('data_start', '')
    data_end = request.args.get('data_end', '')
    id_produs = request.args.get('id_produs', '')

    toate_inregistrarile = productie.get_all_productie_filtrat(
        data_start, data_end, id_produs
    )
    statistici = productie.get_statistici()
    toate_produsele = produse.get_all_produse()

    return render_template("productie.html",
                           productie=toate_inregistrarile,
                           statistici=statistici,
                           toate_produsele=toate_produsele)

@app.route("/productie/adauga", methods=["POST"])
@admin_required
def adauga_productie():
    data = {
        "id_produs": request.form["id_produs"],
        "data": request.form["data"],
        "cantitate_realizata": request.form["cantitate_realizata"]
    }
    rezultat = productie.add_productie(data)

    if "eroare" in rezultat:
        flash(rezultat["eroare"], "eroare")
    else:
        flash("Producție înregistrată cu succes!", "succes")

    return redirect(url_for("pagina_productie"))

@app.route("/productie/sterge/<int:id>")
@admin_required
def sterge_productie(id):
    productie.delete_productie(id)
    return redirect(url_for("pagina_productie"))



@app.route("/clienti")
@login_required
def pagina_clienti():
    toti_clientii = clienti.get_all_clienti()
    return render_template("clienti.html", clienti=toti_clientii)

@app.route("/clienti/adauga", methods=["POST"])
@admin_required
def adauga_client():
    data = {
        "denumire_firma": request.form["denumire_firma"],
        "cui": request.form.get("cui", ""),
        "adresa_livrare": request.form.get("adresa_livrare", "")
    }
    clienti.add_client(data)
    return redirect(url_for("pagina_clienti"))

@app.route("/clienti/modifica/<int:id>", methods=["POST"])
@admin_required
def modifica_client(id):
    data = {
        "denumire_firma": request.form["denumire_firma"],
        "cui": request.form.get("cui", ""),
        "adresa_livrare": request.form.get("adresa_livrare", "")
    }
    clienti.update_client(id, data)
    return redirect(url_for("pagina_clienti"))

@app.route("/clienti/sterge/<int:id>")
@admin_required
def sterge_client(id):
    clienti.delete_client(id)
    return redirect(url_for("pagina_clienti"))



@app.route("/comenzi")
@login_required
def pagina_comenzi():
    firma = request.args.get('firma', '')
    status = request.args.get('status', '')
    data_start = request.args.get('data_start', '')
    data_end = request.args.get('data_end', '')

    toate_comenzile = comenzi.get_all_comenzi_filtrat(
        firma, status, data_start, data_end
    )
    statistici = comenzi.get_statistici_comenzi()
    toti_clientii = clienti.get_all_clienti()

    return render_template("comenzi.html",
                           comenzi=toate_comenzile,
                           statistici=statistici,
                           clienti=toti_clientii)

@app.route("/comenzi/adauga", methods=["POST"])
@admin_required
def adauga_comanda():
    data = {
        "id_client": request.form["id_client"],
        "data": request.form["data"],
        "status_comanda": request.form["status_comanda"]
    }
    rezultat = comenzi.add_comanda(data)
    return redirect(url_for("detalii_comanda", id=rezultat["id"]))

@app.route("/comenzi/<int:id>")
@login_required
def detalii_comanda(id):
    comanda = comenzi.get_comanda_by_id(id)
    detalii = comenzi.get_detalii_comanda(id)
    livrare = comenzi.get_livrare(id)
    toate_produsele = produse.get_all_produse()
    return render_template("detalii_comanda.html", comanda=comanda,
                           detalii=detalii, livrare=livrare,
                           produse=toate_produsele)

@app.route("/comenzi/<int:id>/status", methods=["POST"])
@admin_required
def actualizeaza_status(id):
    status = request.form["status_comanda"]
    rezultat = comenzi.update_status(id, status)

    if "eroare" in rezultat:
        flash(rezultat["eroare"], "eroare")
    else:
        flash("Status actualizat cu succes!", "succes")

    return redirect(url_for("detalii_comanda", id=id))

@app.route("/comenzi/sterge/<int:id>")
@admin_required
def sterge_comanda(id):
    comenzi.delete_comanda(id)
    return redirect(url_for("pagina_comenzi"))

@app.route("/comenzi/<int:id>/adauga-produs", methods=["POST"])
@admin_required
def adauga_produs_comanda(id):
    rezultat = comenzi.add_detaliu_comanda(
        id,
        request.form["id_produs"],
        request.form["cantitate"],
        request.form["pret_vanzare"],
        request.form.get("discount", 0)
    )

    if "eroare" in rezultat:
        flash(rezultat["eroare"], "eroare")
    else:
        flash("Produs adăugat în comandă!", "succes")

    return redirect(url_for("detalii_comanda", id=id))

@app.route("/comenzi/detaliu/sterge/<int:detaliu_id>/<int:comanda_id>")
@admin_required
def sterge_detaliu_comanda(detaliu_id, comanda_id):
    comenzi.delete_detaliu(detaliu_id)
    return redirect(url_for("detalii_comanda", id=comanda_id))

@app.route("/comenzi/<int:id>/livrare", methods=["POST"])
@admin_required
def adauga_livrare(id):
    data = {
        "data": request.form["data_livrare"],
        "awb": request.form.get("awb", "")
    }
    comenzi.add_livrare(id, data)
    return redirect(url_for("detalii_comanda", id=id))



@app.route("/raport")
@login_required
def pagina_raport():
    from datetime import datetime
    luna_curenta = datetime.now().month
    an_curent = datetime.now().year
    return render_template("raport.html",
                           luna_curenta=luna_curenta,
                           an_curent=an_curent)

@app.route("/raport/genereaza", methods=["POST"])
@login_required
def genereaza_raport():
    from flask import send_file
    luna = request.form["luna"]
    an = request.form["an"]
    buffer = raport.genereaza_pdf(luna, an)

    luni = {
        '1':'Ianuarie','2':'Februarie','3':'Martie',
        '4':'Aprilie','5':'Mai','6':'Iunie',
        '7':'Iulie','8':'August','9':'Septembrie',
        '10':'Octombrie','11':'Noiembrie','12':'Decembrie'
    }
    nume_fisier = f"Raport_{luni.get(luna, luna)}_{an}.pdf"

    return send_file(buffer, as_attachment=True,
                     download_name=nume_fisier,
                     mimetype='application/pdf')



if __name__ == "__main__":
    app.run(debug=True)