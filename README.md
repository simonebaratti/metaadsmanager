# Ads Manager — web app per Meta Ads

Web app protetta da password, raggiungibile da un link, utilizzabile da
qualsiasi dispositivo (computer, telefono, tablet). Nessun terminale da
usare: si carica su GitHub e si mette online con Render, tutto dal browser.

## Cosa fa

- **Dashboard**: campagne Meta con spesa, impressioni, click, CTR, CPC
  (ultimi 7/14/30 giorni), pausa/attiva con un clic.
- **Batch Contenuti**: gruppi di creatività (titolo, testo, descrizione, CTA,
  immagine o video) pronti da riusare.
- **Pubblica su Meta**: da un batch crea campagna + ad set + un ad per ogni
  creatività, sempre in stato **PAUSED**, da rivedere prima di attivare.
- **Login**: una sola password condivisa protegge l'accesso, perché l'app
  contiene il tuo Access Token Meta ed è raggiungibile da internet.

## Come metterla online (nessun terminale)

### Passo 1 — Crea un account GitHub (se non lo hai già)
Vai su [github.com](https://github.com) → Sign up. È gratis.

### Passo 2 — Carica il progetto su GitHub
1. Su github.com premi il **+** in alto a destra → **New repository**
2. Dai un nome, es. `ads-manager` → **Create repository**
3. Nella pagina del repository appena creato, clicca **uploading an existing file**
4. Trascina dentro TUTTI i file e le cartelle che trovi nello zip che ti ho
   dato (`app.py`, `database.py`, `meta_api.py`, `requirements.txt`,
   `Procfile`, `render.yaml`, le cartelle `templates/` e `static/`, la
   cartella vuota `media/`)
5. In fondo alla pagina premi **Commit changes**

### Passo 3 — Crea un account Render
Vai su [render.com](https://render.com) → Sign up (puoi accedere direttamente
con l'account GitHub appena creato, è più veloce).

### Passo 4 — Collega il progetto
1. Nella dashboard di Render premi **New +** → **Web Service**
2. Scegli **Build and deploy from a Git repository** → collega il tuo account
   GitHub e seleziona il repository `ads-manager`
3. Render riconosce automaticamente il file `render.yaml` incluso e propone
   già nome, comando di build e disco persistente corretti — premi **Apply**
   (o **Create Web Service** se non lo rileva automaticamente)

### Passo 5 — Imposta la password
Durante la creazione (o dopo, in **Environment**) imposta la variabile:
- `APP_PASSWORD` → la password che vuoi usare per accedere all'app

`SECRET_KEY` viene generata automaticamente da Render, non serve toccarla.

### Passo 6 — Aspetta il deploy
Render installa tutto e avvia l'app: ci vogliono 2-3 minuti. Quando è pronto,
in alto trovi un link tipo `https://ads-manager.onrender.com` — è il tuo
indirizzo permanente, aprilo da qualunque dispositivo.

### Passo 7 — Primo accesso
1. Apri il link, inserisci la password che hai scelto
2. Vai su **Impostazioni**: inserisci Access Token Meta, Ad Account ID, Page ID
3. Premi **Salva** poi **Testa connessione**

## Note sul piano Render

Il piano gratuito di Render "si addormenta" dopo un po' di inattività e
impiega qualche secondo a risvegliarsi al primo accesso — va benissimo per
uso personale. Se la usi tutti i giorni per lavoro, conviene il piano
**Starter** (a pagamento, pochi euro al mese) che resta sempre attivo e più
veloce. Il file `render.yaml` è già impostato su "starter": cambialo su
"free" se preferisci partire gratis.

## Come si ottiene l'Access Token Meta

1. Vai su [developers.facebook.com](https://developers.facebook.com) → My Apps
2. Crea (o apri) un'app di tipo Business
3. Aggiungi il prodotto "Marketing API"
4. Per un token che non scade ogni ora, vai su Business Settings →
   System Users, crea un system user e genera lì il token con i permessi
   `ads_management`, `ads_read`, `business_management`
5. L'Ad Account ID lo trovi in Meta Ads Manager, in alto a sinistra
   (formato `act_1234567890`)

## Limiti di questa prima versione

- Il caricamento video su Meta (`/advideos`) non è ancora implementato: puoi
  allegare un video a un item del batch (resta salvato), ma la pubblicazione
  automatica su Meta gestisce per ora solo le immagini.
- Il targeting alla pubblicazione usa un default semplice (Spagna, 18–65),
  modificabile in `app.py` nella funzione `api_publish_batch`.
- Nessuno storico grafico nel tempo, solo la finestra di date selezionata.

## Uso in locale (facoltativo, solo se preferisci non metterla online)

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
APP_PASSWORD=scegli_una_password python app.py
```
Poi apri http://127.0.0.1:5057 nel browser.

## Struttura del progetto

```
meta-ads-manager/
  app.py             → server Flask (route, login, API)
  meta_api.py         → chiamate alle Meta Marketing API
  database.py          → salvataggio dati (SQLite)
  templates/index.html, login.html
  static/style.css, app.js
  media/               → immagini/video caricati nei batch
  Procfile              → comando di avvio per l'hosting
  render.yaml            → configurazione automatica per Render
```
