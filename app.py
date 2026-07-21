"""
Ads Manager — web app per gestire campagne Meta Ads e batch di contenuti.
Avvio in locale: python app.py
In hosting (Render/Railway/ecc.): gunicorn app:app

Protetta da una password condivisa (variabile d'ambiente APP_PASSWORD).
I dati (token, batch, media) restano nel disco persistente configurato
tramite DATA_DIR — non passano da nessun servizio terzo oltre a Meta.
"""
import os

from flask import Flask, request, jsonify, render_template, send_from_directory, session, redirect, url_for
from werkzeug.utils import secure_filename

import database as db
from meta_api import MetaAdsClient, MetaAPIError

DATA_DIR = os.environ.get("DATA_DIR", os.path.dirname(os.path.abspath(__file__)))
MEDIA_DIR = os.path.join(DATA_DIR, "media")
os.makedirs(MEDIA_DIR, exist_ok=True)

APP_PASSWORD = os.environ.get("APP_PASSWORD", "changeme")

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-cambia-in-produzione")
db.init_db()


PUBLIC_PATHS = {"/login"}


@app.before_request
def require_login():
    if request.path in PUBLIC_PATHS or request.path.startswith("/static/"):
        return None
    if not session.get("authenticated"):
        if request.path.startswith("/api/"):
            return jsonify({"ok": False, "error": "Sessione scaduta, effettua di nuovo il login"}), 401
        return redirect(url_for("login"))
    return None


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        if request.form.get("password") == APP_PASSWORD:
            session["authenticated"] = True
            return redirect(url_for("index"))
        error = "Password errata"
    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


def get_client():
    token = db.get_setting("access_token")
    account_id = db.get_setting("ad_account_id")
    if not token or not account_id:
        return None
    return MetaAdsClient(token, account_id)


# ---------------------------------------------------------------- pagina
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/media/<path:filename>")
def media_file(filename):
    return send_from_directory(MEDIA_DIR, filename)


# ---------------------------------------------------------------- settings
@app.route("/api/settings", methods=["GET"])
def api_get_settings():
    return jsonify({
        "access_token": db.get_setting("access_token", ""),
        "ad_account_id": db.get_setting("ad_account_id", ""),
        "page_id": db.get_setting("page_id", ""),
    })


@app.route("/api/settings", methods=["POST"])
def api_save_settings():
    payload = request.json
    for key in ("access_token", "ad_account_id", "page_id"):
        if key in payload:
            db.set_setting(key, payload[key])
    return jsonify({"ok": True})


@app.route("/api/test-connection", methods=["POST"])
def api_test_connection():
    client = get_client()
    if not client:
        return jsonify({"ok": False, "error": "Access Token o Ad Account ID mancanti"}), 400
    try:
        info = client.test_connection()
        return jsonify({"ok": True, "account": info})
    except MetaAPIError as e:
        return jsonify({"ok": False, "error": str(e)}), 400


# ---------------------------------------------------------------- campagne
@app.route("/api/campaigns", methods=["GET"])
def api_get_campaigns():
    client = get_client()
    if not client:
        return jsonify({"ok": False, "error": "Configura prima Access Token e Ad Account ID"}), 400
    date_preset = request.args.get("date_preset", "last_7d")
    try:
        campaigns = client.get_campaigns()
        insights = client.get_campaign_insights(date_preset)
        for c in campaigns:
            c["insights"] = insights.get(c["id"])
        return jsonify({"ok": True, "campaigns": campaigns})
    except MetaAPIError as e:
        return jsonify({"ok": False, "error": str(e)}), 400


@app.route("/api/campaigns/<campaign_id>/status", methods=["POST"])
def api_set_campaign_status(campaign_id):
    client = get_client()
    if not client:
        return jsonify({"ok": False, "error": "Client non configurato"}), 400
    status = request.json.get("status")
    try:
        client.set_campaign_status(campaign_id, status)
        return jsonify({"ok": True})
    except MetaAPIError as e:
        return jsonify({"ok": False, "error": str(e)}), 400


@app.route("/api/campaigns/<campaign_id>/notes", methods=["GET"])
def api_get_campaign_notes(campaign_id):
    return jsonify({"ok": True, "notes": db.get_campaign_notes(campaign_id)})


@app.route("/api/campaigns/<campaign_id>/notes", methods=["POST"])
def api_add_campaign_note(campaign_id):
    note = request.json.get("note", "").strip()
    if note:
        db.add_campaign_note(campaign_id, note)
    return jsonify({"ok": True, "notes": db.get_campaign_notes(campaign_id)})


# ---------------------------------------------------------------- batch di contenuti
@app.route("/api/batches", methods=["GET"])
def api_get_batches():
    batches = db.get_batches()
    for b in batches:
        b["items"] = db.get_batch_items(b["id"])
    return jsonify({"ok": True, "batches": batches})


@app.route("/api/batches", methods=["POST"])
def api_create_batch():
    payload = request.json
    batch_id = db.create_batch(payload.get("name", "Nuovo batch"), payload.get("notes", ""))
    return jsonify({"ok": True, "batch_id": batch_id})


@app.route("/api/batches/<int:batch_id>", methods=["DELETE"])
def api_delete_batch(batch_id):
    db.delete_batch(batch_id)
    return jsonify({"ok": True})


@app.route("/api/batches/<int:batch_id>/items", methods=["POST"])
def api_add_batch_item(batch_id):
    """multipart/form-data: headline, primary_text, description, cta, media(file opzionale)"""
    form = request.form
    media_filename = None
    media_type = None
    if "media" in request.files:
        f = request.files["media"]
        if f and f.filename:
            filename = secure_filename(f.filename)
            unique = f"{batch_id}_{db.get_batch(batch_id)['created_at']}_{filename}"
            f.save(os.path.join(MEDIA_DIR, unique))
            media_filename = unique
            media_type = "video" if filename.lower().endswith((".mp4", ".mov")) else "image"

    item_id = db.add_batch_item(
        batch_id,
        form.get("headline", ""),
        form.get("primary_text", ""),
        form.get("description", ""),
        form.get("cta", "LEARN_MORE"),
        media_filename,
        media_type,
    )
    return jsonify({"ok": True, "item_id": item_id})


@app.route("/api/batch-items/<int:item_id>", methods=["DELETE"])
def api_delete_batch_item(item_id):
    db.delete_batch_item(item_id)
    return jsonify({"ok": True})


# ---------------------------------------------------------------- pubblicazione batch -> campagna Meta
@app.route("/api/batches/<int:batch_id>/publish", methods=["POST"])
def api_publish_batch(batch_id):
    """
    Crea su Meta: 1 campagna, 1 ad set, e 1 ad per ogni item del batch (con la sua creatività).
    Tutto creato in stato PAUSED: va attivato manualmente dopo revisione.
    """
    client = get_client()
    if not client:
        return jsonify({"ok": False, "error": "Configura prima Access Token e Ad Account ID"}), 400

    page_id = db.get_setting("page_id")
    if not page_id:
        return jsonify({"ok": False, "error": "Imposta la Page ID Facebook in Impostazioni"}), 400

    payload = request.json
    campaign_name = payload.get("campaign_name")
    objective = payload.get("objective", "OUTCOME_ENGAGEMENT")
    daily_budget_cents = int(payload.get("daily_budget_cents", 1000))
    link = payload.get("link")
    targeting = payload.get("targeting", {
        "geo_locations": {"countries": ["ES"]},
        "age_min": 18,
        "age_max": 65,
    })

    batch = db.get_batch(batch_id)
    items = db.get_batch_items(batch_id)
    if not items:
        return jsonify({"ok": False, "error": "Questo batch non ha ancora creatività"}), 400

    try:
        campaign_id = client.create_campaign(campaign_name or batch["name"], objective, status="PAUSED")
        adset_id = client.create_adset(
            campaign_id,
            f"{campaign_name or batch['name']} - AdSet",
            daily_budget_cents,
            targeting,
            status="PAUSED",
        )

        created_ads = []
        for item in items:
            image_hash = None
            if item["media_filename"] and item["media_type"] == "image":
                image_hash = client.upload_image(os.path.join(MEDIA_DIR, item["media_filename"]))

            creative_id = client.create_ad_creative(
                name=f"Creative - {item['headline'] or item['id']}",
                page_id=page_id,
                link=link,
                message=item["primary_text"] or "",
                image_hash=image_hash,
                headline=item["headline"],
                description=item["description"],
                cta_type=item["cta"] or "LEARN_MORE",
            )
            ad_id = client.create_ad(
                name=item["headline"] or f"Ad {item['id']}",
                adset_id=adset_id,
                creative_id=creative_id,
                status="PAUSED",
            )
            db.mark_item_published(item["id"], ad_id)
            created_ads.append(ad_id)

        return jsonify({
            "ok": True,
            "campaign_id": campaign_id,
            "adset_id": adset_id,
            "ad_ids": created_ads,
            "note": "Creati in stato PAUSED. Rivedi e attiva da Meta Ads Manager o dalla dashboard.",
        })
    except MetaAPIError as e:
        return jsonify({"ok": False, "error": str(e)}), 400


# ---------------------------------------------------------------- avvio
# In locale: python app.py (usa il server di sviluppo Flask)
# In hosting: il servizio userà gunicorn (vedi Procfile), che importa
# direttamente la variabile "app" qui sopra — questo blocco non viene eseguito.
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5057))
    app.run(host="0.0.0.0", port=port, use_reloader=False)
