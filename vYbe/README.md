# vYbe

Libreria musicale personale, offline. Si tengono **titolo, artista e copertina**. Non si ascolta nulla: niente file audio, niente anteprime, niente link a servizi.

Una **scheda** è una canzone, un album o un artista. Uno **scaffale** le raggruppa come vuoi: genere, mood, momento della giornata, un viaggio. Lo **stile** (jazz, soul, elettronica, folk…) cambia solo i colori.

Le copertine di esempio sono disegnate dall'app. Puoi sostituirle con una foto tua: il vinile sul tavolo, un disegno, un biglietto. Non sono artwork ufficiali.

## Avvio rapido (sviluppo)

```bash
cd vYbe
python3 -m venv .venv

# macOS / Linux
source .venv/bin/activate

# Windows (PowerShell)
# .venv\Scripts\Activate.ps1

pip install -r requirements.txt
python main.py
```

Si apre una finestra stretta, da telefono.

### Dove stanno i dati

- **macOS**: `~/Library/Application Support/vYbe/`
- **Windows**: `%APPDATA%\vYbe\`
- **Linux**: `~/.local/share/vYbe/` (o `$XDG_DATA_HOME/vYbe`)

Da **Scaffali** puoi salvare una copia `.zip` con i testi e le copertine (utile per backup o per spostare la libreria su un altro computer).

## Creare un eseguibile scaricabile (desktop)

Con Flet puoi generare un’app standalone (senza dover installare Python):

```bash
# attiva il venv se non lo è già
pip install flet
flet pack main.py --name vYbe --icon assets/icon.png   # icona opzionale
```

- Su **Windows** produce un `.exe`
- Su **macOS** un `.app` (o dmg se configurato)
- Su **Linux** un binario eseguibile

Metti il risultato nella cartella `dist/` (o quella indicata da Flet).

### App Android (opzionale)

```bash
flet build apk
```

Serve Android Studio / SDK configurato. Vedi la documentazione ufficiale di Flet per i dettagli.

## Com’è fatto

| File | Ruolo |
|------|--------|
| `main.py` | Avvio dell’app |
| `vybe/styles.py` | Pelli di colore (jazz, soul, elettronica…) |
| `vybe/covers.py` | Disegno delle copertine generate |
| `vybe/storage.py` | Database locale SQLite + export zip |
| `vybe/ui.py` | Schermate e interazione |

## Funzionalità già presenti

- Scaffali con uno stile visivo ciascuno
- Schede in più scaffali insieme
- Genere, mood, anno, nota tua, etichette libere
- Copertina disegnata oppure una foto tua
- Copia di sicurezza in uno zip
- Catalogo con ricerca e filtri per tipo (canzone / album / artista)

## Idee per dopo

- Metterla davvero sul telefono con `flet build apk`
- Portare la stessa libreria su un altro dispositivo copiando lo zip
- Una vetrina a tutto schermo, tipo mensola, per lasciarla aperta sul tavolo
- Filtri combinati (es. soul + pioggia + anni ’70)

## Test

```bash
PYTHONPATH=. python -m unittest test_storage.py -v
```
