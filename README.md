# Portafoglio per Ubuntu

Web app personale in italiano con Python 3 e SQLite. Usa solo la libreria standard.

```bash
git clone https://github.com/andreafar1/webap-investimenti.git
cd webap-investimenti
python3 app.py
```

Apri http://127.0.0.1:8080. Registra un versamento e poi gli acquisti. Usa Quotazione per aggiornare i prezzi in euro. Premi Ctrl+C per arrestare il server.

Il database si trova in `data/portfolio.db` nella directory di avvio. Per usare un database esistente, imposta `DATA_DIR` sulla cartella che contiene `portfolio.db`.

## Avvio nel tuo container

```bash
HOST=0.0.0.0 PORT=8080 DATA_DIR=/data python3 app.py
```

Monta una directory persistente scrivibile su `/data`. L'app è personale e senza autenticazione. Limita l'accesso alla porta ai dispositivi autorizzati.
