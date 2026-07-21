"""
Wrapper leggero sulle Meta Marketing API (Graph API), senza SDK ufficiale
per tenere le dipendenze al minimo. Richiede solo 'requests'.

Concetti Meta Ads che questo file gestisce:
- Campaign  (obiettivo, budget di alto livello)
- Ad Set    (targeting, budget, ottimizzazione)
- Ad        (creatività applicata a un ad set)
- AdCreative (testo + immagine/video + link)
"""
import requests

GRAPH_VERSION = "v20.0"
BASE_URL = f"https://graph.facebook.com/{GRAPH_VERSION}"


class MetaAPIError(Exception):
    pass


class MetaAdsClient:
    def __init__(self, access_token, ad_account_id):
        self.access_token = access_token
        # accetta sia "123456" che "act_123456"
        self.ad_account_id = ad_account_id if str(ad_account_id).startswith("act_") else f"act_{ad_account_id}"

    def _get(self, path, params=None):
        params = params or {}
        params["access_token"] = self.access_token
        r = requests.get(f"{BASE_URL}/{path}", params=params, timeout=30)
        return self._handle(r)

    def _post(self, path, data=None, files=None):
        data = data or {}
        data["access_token"] = self.access_token
        r = requests.post(f"{BASE_URL}/{path}", data=data, files=files, timeout=60)
        return self._handle(r)

    def _handle(self, r):
        try:
            payload = r.json()
        except ValueError:
            raise MetaAPIError(f"Risposta non valida da Meta (status {r.status_code})")
        if "error" in payload:
            err = payload["error"]
            raise MetaAPIError(f"{err.get('message')} (codice {err.get('code')})")
        return payload

    # ---------- verifica connessione ----------

    def test_connection(self):
        """Ritorna nome e valuta dell'ad account per confermare che il token funziona."""
        return self._get(self.ad_account_id, {"fields": "name,account_status,currency,timezone_name"})

    # ---------- lettura campagne + performance ----------

    def get_campaigns(self):
        data = self._get(
            f"{self.ad_account_id}/campaigns",
            {"fields": "id,name,status,objective,daily_budget,lifetime_budget,created_time", "limit": 200},
        )
        return data.get("data", [])

    def get_campaign_insights(self, date_preset="last_7d"):
        """Spesa/CTR/CPC per campagna, livello campaign, ultimi N giorni."""
        data = self._get(
            f"{self.ad_account_id}/insights",
            {
                "level": "campaign",
                "fields": "campaign_id,spend,impressions,clicks,ctr,cpc,cpm,actions",
                "date_preset": date_preset,
                "limit": 200,
            },
        )
        insights = {}
        for row in data.get("data", []):
            insights[row["campaign_id"]] = row
        return insights

    def set_campaign_status(self, campaign_id, status):
        """status: 'ACTIVE' o 'PAUSED'"""
        return self._post(campaign_id, {"status": status})

    # ---------- creazione campagna / ad set / creative / ad ----------

    def create_campaign(self, name, objective="OUTCOME_ENGAGEMENT", status="PAUSED"):
        """
        objective tipici: OUTCOME_TRAFFIC, OUTCOME_ENGAGEMENT, OUTCOME_LEADS,
        OUTCOME_SALES, OUTCOME_AWARENESS
        """
        data = self._post(
            f"{self.ad_account_id}/campaigns",
            {
                "name": name,
                "objective": objective,
                "status": status,
                "special_ad_categories": "[]",
            },
        )
        return data["id"]

    def create_adset(self, campaign_id, name, daily_budget_cents, targeting,
                      optimization_goal="LINK_CLICKS", billing_event="IMPRESSIONS",
                      status="PAUSED"):
        """daily_budget_cents: budget giornaliero in centesimi (es. 1000 = 10.00)."""
        import json
        data = self._post(
            f"{self.ad_account_id}/adsets",
            {
                "name": name,
                "campaign_id": campaign_id,
                "daily_budget": daily_budget_cents,
                "billing_event": billing_event,
                "optimization_goal": optimization_goal,
                "targeting": json.dumps(targeting),
                "status": status,
            },
        )
        return data["id"]

    def upload_image(self, image_path):
        """Carica un'immagine nella libreria dell'ad account, ritorna l'image_hash."""
        with open(image_path, "rb") as f:
            files = {"filename": f}
            data = self._post(f"{self.ad_account_id}/adimages", files=files)
        images = data.get("images", {})
        for _, meta in images.items():
            return meta["hash"]
        raise MetaAPIError("Upload immagine riuscito ma nessun hash ricevuto")

    def create_ad_creative(self, name, page_id, link, message, image_hash=None,
                            headline=None, description=None, cta_type="LEARN_MORE"):
        import json
        link_data = {
            "link": link,
            "message": message,
        }
        if image_hash:
            link_data["image_hash"] = image_hash
        if headline:
            link_data["name"] = headline
        if description:
            link_data["description"] = description
        link_data["call_to_action"] = {"type": cta_type, "value": {"link": link}}

        object_story_spec = {
            "page_id": page_id,
            "link_data": link_data,
        }
        data = self._post(
            f"{self.ad_account_id}/adcreatives",
            {
                "name": name,
                "object_story_spec": json.dumps(object_story_spec),
            },
        )
        return data["id"]

    def create_ad(self, name, adset_id, creative_id, status="PAUSED"):
        data = self._post(
            f"{self.ad_account_id}/ads",
            {
                "name": name,
                "adset_id": adset_id,
                "creative": f'{{"creative_id":"{creative_id}"}}',
                "status": status,
            },
        )
        return data["id"]
