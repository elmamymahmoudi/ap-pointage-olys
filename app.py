"""
SAP Pointage OLYS - Application Flask
Lancer : python app.py
"""

from flask import Flask, render_template, request, redirect, url_for, session, send_file, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import calendar
import pandas as pd
import io
import os
from datetime import date, datetime

app = Flask(__name__)
app.secret_key = "sap_pointage_olys_secret_2026"  # Change en production

# ─────────────────────────────────────────────
# UTILISATEURS (ajoute tes collègues ici)
# ─────────────────────────────────────────────
USERS = {
    "mahmoudi": {
        "password": generate_password_hash("pointage2026"),
        "name": "Elmamy MAHMOUDI",
    },
    "dupont": {
        "password": generate_password_hash("pointage2026"),
        "name": "Jean DUPONT",
    },
    # Ajoute ici : "username": {"password": generate_password_hash("motdepasse"), "name": "Prénom NOM"}
}

# ─────────────────────────────────────────────
# DONNÉES MÉTIER
# ─────────────────────────────────────────────
MAX_HOURS = 7.4

JOURS_FERIES = {
    2026: ["2026-01-01","2026-01-02","2026-04-06","2026-05-01","2026-05-08",
           "2026-05-14","2026-05-15","2026-05-25","2026-07-13","2026-07-14",
           "2026-11-11","2026-12-24","2026-12-25"],
    2027: ["2027-01-01","2027-04-21","2027-05-01","2027-05-08","2027-05-29",
           "2027-06-09","2027-07-14","2027-08-15","2027-11-01","2027-11-11","2027-12-25"],
    2028: ["2028-01-01","2028-04-21","2028-05-01","2028-05-08","2028-05-29",
           "2028-06-09","2028-07-14","2028-08-15","2028-11-01","2028-11-11","2028-12-25"],
    2029: ["2029-01-01","2029-04-21","2029-05-01","2029-05-08","2029-05-29",
           "2029-06-09","2029-07-14","2029-08-15","2029-11-01","2029-11-11","2029-12-25"],
    2030: ["2030-01-01","2030-04-21","2030-05-01","2030-05-08","2030-05-29",
           "2030-06-09","2030-07-14","2030-08-15","2030-11-01","2030-11-11","2030-12-25"],
}

RKOSTL_MAP = {
    "Autre Activite generale":   "F332FRA10",
    "Formation":                 "F332FRA10",
    "Delegation personnelle":    "F332FRA10",
    "Absence conge paye":        "F332FRA10",
    "Absence maladie/maternite": "F332FRA10",
    "Attente d'affectation":     "F332FRA10",
    "Encadrement":               "F332FRA010",
}
LSART_CODE_MAP = {
    "Autre Activite generale":   "930890",
    "Formation":                 "922790",
    "Delegation personnelle":    "906490",
    "Absence conge paye":        "901190",
    "Absence maladie/maternite": "951990",
    "Encadrement":               "932490",
    "Attente d'affectation":     "906690",
}
AT_RPROJ_MAP = {
    "AT FRA - I&C 2026-RME":      "F.040694-C-AT-2026_IMPU",
    "ATFRA - IB 2026-RME":        "F.040721-C-AT-2026_IMPU",
    "AT FRA - PCM 2026-RME":      "F.040722-C-AT-2026_IMPU",
    "AT FRA - FUEL FDM 2026-VJA": "F.040677-C-AT-2026_IMPU",
    "AT pour EDF CNEPE":          "F.040710-C-AT-2026_IMPU",
    "AT Prestations EDF H":       "F.040716-C-AT-2026_IMPU",
    "AT ALTRAD ENDEL":            "F.040717-C-AT-2026_IMPU",
    "AT FRA - FUEL PBF 2026-GAL": "F.040719-C-AT-2026_IMPU",
    "AT IFREMER 2024":            "F.040728-C-AT-2026_IMPU",
    "AT EDF ENR":                 "F.041016-C-AT-2026_IMPU",
    "AT Projet Fives Nordon":     "F.041330-C-AT-2026_IMPU",
    "AT JEUMONT ELEC 2026-RME":   "F.041612-C-AT-2026_IMPU",
    "AT FRAMATOME MEYLAN":        "F.041902-C-AT-2026_IMPU",
    "AT EDF DTG":                 "F.042852-C-AT-2026_IMPU",
    "AT EDF DT SURVEILLANCE":     "F.042790-C-AT-2026_IMPU",
    "AT EDF DCE CONS":            "F.042808-C-AT-2026_IMPU",
    "AT EDF DCE INNOV":           "F.043690-C-AT-2026_IMPU",
    "AT ENEDIS BRIPS":            "F.043152-C-AT-2026_IMPU",
    "FRAMATOME IB PARIS-RME":     "F.043177-C-AT-2026_IMPU",
    "AT FRAM IBEC IP 2026":       "F.043414-C-AT-2026_IMPU",
    "AT EDF SEI BREST":           "F.043454-C-AT-2026_IMPU",
    "AT EDF Hydro Rep Gr":        "F.042325-C-AT-2026_IMPU",
    "AT EDVANCE 2024":            "F.040715-C-AT-2026_IMPU",
    "AT FRA-FUEL 2026-RME":       "F.040734-C-AT-2026_IMPU",
    "AT FRA - ARC 2026-RME":      "F.040885-C-AT-2026_IMPU",
}
WP_RPROJ_MAP = {
    "WP Robustesse SND Palier PQY":     "F.038463-C-WP-SNDP4",
    "WP Robustesse SND Palier PQY (21)":"F.038463-C-WP-21",
    "AT ENEDIS 2024":                   "F.041204-C-AT-2025_IMPU",
    "WP PRO620 FRA ROMANS":             "F.042239-C-WP-2025_IMPU",
    "WP Sys Retournement Marq Sab 3":   "F.042958-C-WP-2025_IMPU",
    "WP FRA PCM Retournement de cuve":  "F.042974-C-WP-INPUT",
    "WP ENEDIS ACE 2025":               "F.043150-C-WP-IMPU",
}
PROJET_INTERNE_MAP = {
    "Developpements internes par Referents": "T.004781-24-DEVT-REF",
    "Methodes alternatives Flex":            "T.004781-24-DEVT-REFCIR1",
    "Tuyauteries composites":                "T.004781-24-DEVT-REFCIR2",
    "Rigidite des platines":                 "T.004781-24-DEVT-REFCIR3",
    "Actions R&D":                           "T.004781-24-R&D",
    "Actions appel d'offres":                "T.004781-25-AO",
    "Developpement des competences":         "T.004781-OE-DEVT-COMP",
}
RPROJ_MAP = {**AT_RPROJ_MAP, **WP_RPROJ_MAP, **PROJET_INTERNE_MAP}

MOIS_FRANCAIS = ["Janvier","Fevrier","Mars","Avril","Mai","Juin",
                 "Juillet","Aout","Septembre","Octobre","Novembre","Decembre"]

CATEGORIES_SAP = ["100100","100200","100300","100400","100500","100600"]

MATRICULES = {
    "60000000":"HENRY DAVID","60000010":"TEMMAR MOURAD","60000017":"SALEMBERE NICOLAS",
    "60000021":"DJETANE SANDRA","60000025":"SIMON JONATHAN","60000033":"BAGWIRE AGNES",
    "60000039":"CHABEAUDY JULIEN","60000041":"MELINE RAPHAEL","60000042":"NKOUMBOU NOE BRICE",
    "60000048":"DE MARCO VANESSA","60000049":"EL MOUSSAOUI SOFIAN","60000051":"SIAGO ERIC",
    "60000053":"MICHALLET LAURE","60000066":"DOSSOU DOSSA JULES","60000069":"GHAZI HAFSA",
    "60000073":"JAMMOT VICTOR","60000074":"DOUNAS SALMA","60000083":"BILLY MICKAEL",
    "60000084":"BISSAI OLIVIA","60000085":"CALLA CHRISTIAN","60000086":"CATHELINE GHISLAIN",
    "60000087":"COMONT CECILE","60000088":"CORDEAU JULIEN","60000092":"HERBIET MARC",
    "60000096":"LEYE ELHADJI MAGATTE","60000097":"LUH NTOUPENDI GERVIL",
    "60000098":"MAGUER CHRISTOFER","60000099":"MESKINE MAROINE","60000103":"NDIAYE ABDOULAYE",
    "60000105":"PARRY STEPHANE","60000116":"BREMAND MAXIME","60000117":"DAVAZE-SANCHEZ DORIAN",
    "60000122":"SATCHIVI DYLAN","60000124":"AMOU SOUFIAN","60000125":"MALOZON GUILLAUME",
    "60000129":"BOUIZEM HAKIMA","60000130":"MJIDOU MAROUAN","60000131":"AUTIN FABRICE",
    "60000132":"OUERGHI ANIS","60000133":"MOUKADMI AYMEN","60000136":"CHERIFI ABDELKADER",
    "60000137":"AIT HDINE FAYCAL","60000138":"ZENATI YACINE","60000139":"LAM JEAN-FRANCOIS",
    "60000140":"NKALA MPELE NKOMBO FLEXNEL","60000141":"HADDOUCHE NOUR AICHA",
    "60000146":"KAKOU JEAN-JACQUES","60000147":"DIASSIGUI THIERNO","60000148":"GUYONNET SHIRLEY",
    "60000149":"BOLLOCH ROMAIN","60000151":"CHAUX LOIC","60000154":"ALLAIS GILDAS",
    "60000155":"PLANTEC TANGUI","60000161":"KLAG PIERRE","60000162":"FIDAN ATA",
    "60000164":"MAHMOUDI ELMAMY","60000166":"LEPEMANGOYE PAUL","60000168":"BERMOND LAURENT",
    "60000173":"FLAMBARD SAMUEL","60000174":"HACID MUSTAPHA","60000175":"EL KAMCHI AZIZ",
    "60000176":"NIELSEN KEVIN","60000177":"DA SILVA LIONEL","60000178":"MBEMBE NAIVA",
    "60000180":"AWOUNGANG LETSUIDEM STEPHANIE","60000182":"DAHER MALAK",
    "60000184":"TCHUGULIAN FRANCK","60000185":"AWORE CAPRICIA","60000186":"ABDALLAH KAMIS",
    "60000187":"RIZKY HAMZA","60000188":"GARAUD MATHIEU","60000189":"AUPIED HELOISE",
    "60000190":"REDUREAU ALICE","60000191":"BENE ETHAN","60000193":"DJOKO-EMAKO ANNELYSE",
    "60000194":"GUISERIX FLORIAN","60000195":"DE VREESE ERWAN","60000196":"LAMAS DIMITRI",
    "60000198":"MARVAUD FRANCOIS","60000199":"MATHIEU COLIN FRANCOISE",
    "60000200":"LAGNEAU BENOIT","60000204":"TOURTELIER LOUISON","60000205":"KAMATE ANDRE",
    "60000206":"HASSAN HOSSAM","60000207":"DAUFFY JOEL","60000208":"ESTEVE KARIM",
    "60000209":"FREDON MAXIME","60000211":"INOKOMIS NOE","60000212":"GUILLET LUDOVIC",
    "60000213":"MORALES FLORIS","60000214":"NZAMBOUNG STEPHANE","60000215":"EL ASLANI BRAHIM",
    "60000216":"COLOMBO FABRICE","60000217":"NEURDIN VALENTIN","60000218":"ZAGRANE LAHOUCINE",
    "60000219":"DEREGNAUCOURT ESTHER","60000221":"CHEBLY JAD","60000222":"GANTY NATHANAEL",
    "60000223":"EL HAMMOUMIA OUSSAMA","60000224":"BENADIM ABDELALIM",
    "60000225":"GEVAERT HELENE","60000226":"LEBLANC ALEXANDRE",
}

# ─────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated

def get_working_days(year, month):
    holidays = [date.fromisoformat(d) for d in JOURS_FERIES.get(year, [])]
    ndays = calendar.monthrange(year, month)[1]
    return [
        date(year, month, d)
        for d in range(1, ndays + 1)
        if date(year, month, d).weekday() < 5
        and date(year, month, d) not in holidays
    ]

def fmt_nom(nom_complet):
    parties = nom_complet.split()
    if len(parties) >= 2:
        return " ".join([p.capitalize() for p in parties[1:]]) + " " + parties[0].upper()
    return nom_complet

# ─────────────────────────────────────────────
# ROUTES
# ─────────────────────────────────────────────
@app.route("/", methods=["GET","POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form.get("username","").strip().lower()
        password = request.form.get("password","")
        user = USERS.get(username)
        if user and check_password_hash(user["password"], password):
            session["user"]     = username
            session["name"]     = user["name"]
            session["tableau"]  = []
            return redirect(url_for("pointage"))
        error = "Identifiant ou mot de passe incorrect."
    return render_template("login.html", error=error)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/pointage")
@login_required
def pointage():
    return render_template("pointage.html",
        name=session["name"],
        mois_list=MOIS_FRANCAIS,
        annees=list(range(2026,2036)),
        categories=CATEGORIES_SAP,
        at_projets=list(AT_RPROJ_MAP.keys()),
        wp_projets=list(WP_RPROJ_MAP.keys()),
        internes=list(PROJET_INTERNE_MAP.keys()),
        lsart_opts=list(LSART_CODE_MAP.keys()),
        tableau=session.get("tableau",[]),
    )

@app.route("/api/matricule/<matricule>")
@login_required
def api_matricule(matricule):
    if matricule in MATRICULES:
        return jsonify({"nom": fmt_nom(MATRICULES[matricule])})
    return jsonify({"nom": None})

@app.route("/api/generer", methods=["POST"])
@login_required
def api_generer():
    data = request.json
    mois     = data.get("mois")
    annee    = int(data.get("annee", 2026))
    matricule= data.get("matricule","")
    nom      = data.get("nom","")
    categorie= data.get("categorie","")

    if not all([mois, annee, matricule, nom, categorie]):
        return jsonify({"error": "Champs manquants"}), 400

    mois_idx = MOIS_FRANCAIS.index(mois) + 1
    days = get_working_days(annee, mois_idx)
    rows = []
    for d in days:
        rows.append({
            "datum":  d.isoformat(),
            "pernr":  matricule,
            "indc":   "PS",
            "lsart":  categorie,
            "rkostl": "",
            "pspnr":  "",
            "nb_hrs": 7.4,
            "text":   "",
            "del":    "",
        })
    session["tableau"] = rows
    return jsonify({"rows": rows, "count": len(rows)})

@app.route("/api/sauvegarder", methods=["POST"])
@login_required
def api_sauvegarder():
    data = request.json
    session["tableau"] = data.get("tableau", [])
    return jsonify({"ok": True})

@app.route("/api/excel", methods=["POST"])
@login_required
def api_excel():
    data     = request.json
    tableau  = data.get("tableau", [])
    matricule= data.get("matricule","")
    nom      = data.get("nom","")
    mois     = data.get("mois","")
    annee    = data.get("annee","")
    categorie= data.get("categorie","")

    rows = []
    for r in tableau:
        indc   = r.get("indc","PS")
        lsart  = r.get("lsart","")
        pspnr  = r.get("pspnr","")
        datum  = r.get("datum","")
        hrs    = r.get("nb_hrs", 7.4)
        text   = r.get("text","")
        del_   = r.get("del","")

        if indc == "CC":
            lsart_out  = LSART_CODE_MAP.get(lsart, lsart)
            rkostl_out = RKOSTL_MAP.get(lsart, "")
            rproj_out  = ""
        else:
            lsart_out  = lsart
            rkostl_out = ""
            rproj_out  = RPROJ_MAP.get(pspnr, pspnr) if pspnr else ""

        try:
            datum_fmt = datetime.strptime(datum, "%Y-%m-%d").strftime("%Y%m%d")
        except:
            datum_fmt = datum

        rows.append([matricule, datum_fmt, lsart_out, rkostl_out,
                     rproj_out, hrs, text, del_])

    # Fusion même date + même projet
    merged = []
    for row in rows:
        key = (row[1], row[4]) if row[4] else (row[1], row[2])
        found = False
        for mr in merged:
            mk = (mr[1], mr[4]) if mr[4] else (mr[1], mr[2])
            if key == mk:
                try: mr[5] = float(mr[5] or 0) + float(row[5] or 0)
                except: pass
                found = True; break
        if not found:
            try: row[5] = float(row[5] or 0)
            except: row[5] = 0
            merged.append(row)

    df = pd.DataFrame(merged,
        columns=["PERNR","DATUM","LSART","RKOSTL","RPROJ","HOURS","TEXT","DEL"])

    df["PERNR"] = pd.to_numeric(df["PERNR"], errors="coerce").fillna(0).astype(int)
    df["LSART"] = df["LSART"].apply(lambda v: int(float(v)) if v and str(v).strip() else None)
    df["HOURS"] = df["HOURS"].apply(lambda v: f"{float(v):.1f}".replace(".",",") if v else None)
    df["DEL"]   = df["DEL"].apply(lambda v: "X" if v and str(v).upper()=="X" else None)
    for col in ["RKOSTL","RPROJ","TEXT"]:
        df[col] = df[col].replace("", None)

    parties  = nom.strip().split()
    prenom   = parties[0] if parties else "X"
    initiale = parties[-1][0].upper() if len(parties)>=2 else "X"
    mois_num = str(MOIS_FRANCAIS.index(mois)+1).zfill(2) if mois in MOIS_FRANCAIS else "01"
    filename = f"F33_{matricule}_{prenom}_{initiale}_{annee}_{mois_num}.xlsx"

    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Sheet1")

    from openpyxl import load_workbook
    from openpyxl.styles import PatternFill, Font, Alignment, Border, Side

    buf.seek(0)
    wb = load_workbook(buf)
    ws = wb.active
    hfill = PatternFill(start_color="FFC4BD97", end_color="FFC4BD97", fill_type="solid")
    nb = Border(left=Side(style=None),right=Side(style=None),
                top=Side(style=None),bottom=Side(style=None))
    for cell in ws[1]:
        cell.fill=hfill; cell.font=Font(bold=False)
        cell.alignment=Alignment(horizontal="center",vertical="center")
        cell.border=nb
    for col,w in {"A":12,"B":12,"C":8,"D":12,"E":25,"F":8,"G":20,"H":6}.items():
        ws.column_dimensions[col].width=w
    for row in ws.iter_rows(min_row=2,max_row=ws.max_row,min_col=6,max_col=6):
        for cell in row:
            if cell.value:
                cell.alignment=Alignment(horizontal="right")
                cell.number_format="@"

    out = io.BytesIO()
    wb.save(out); out.seek(0)

    return send_file(out, as_attachment=True, download_name=filename,
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
