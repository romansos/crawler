# crawler

Uniwersalny crawler WWW w Pythonie z dwoma interfejsami:
- GUI desktopowym w Tkinterze
- prostym interfejsem webowym we Flasku

## Co robi projekt

- przechodzi po linkach wewnątrz wskazanej domeny,
- zapisuje oczyszczony tekst stron do plików `.txt`,
- opcjonalnie pobiera pliki PDF,
- pozwala ograniczyć liczbę stron, głębokość i opóźnienie między żądaniami.

## Struktura repozytorium

```text
crawler/
├── crawler/
│   ├── __init__.py
│   ├── core.py
│   ├── gui_tk.py
│   └── web_flask.py
├── main_flask.py
├── main_gui.py
├── requirements.txt
├── .gitignore
└── README.md
```

## Instalacja

```bash
python -m venv .venv
source .venv/bin/activate   # Linux / macOS
# .venv\Scripts\activate    # Windows
pip install -r requirements.txt
```

## Uruchamianie

### Tkinter

```bash
python main_gui.py
```

### Flask

```bash
python main_flask.py
```

Potem otwórz w przeglądarce lokalny adres Flaska, zwykle `http://127.0.0.1:5000`.

## Co warto dodać dalej

- `robots.txt` checker,
- eksport metadanych do CSV lub JSON,
- testy jednostkowe,
- CLI przez `argparse` albo `typer`,
- konfigurację z pliku YAML.

## Publikacja na GitHubie

```bash
git init
git add .
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/TWOJ_LOGIN/crawler.git
git push -u origin main
```
