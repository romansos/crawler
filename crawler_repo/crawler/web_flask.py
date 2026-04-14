"""Simple Flask UI for running site-specific crawls."""

from flask import Flask, render_template_string, request

from crawler.core import UniversalScraper

app = Flask(__name__)

SITE_CONFIGS = {
    "gnewsonline": {
        "start_url": "https://www.gnewsonline.it/",
        "base_domains": {"www.gnewsonline.it", "gnewsonline.it"},
        "output_dir_text": "data_gnewsonline/txt",
        "output_dir_pdf": "data_gnewsonline/pdf",
        "max_depth": 3,
        "delay": 0.3,
        "download_pdfs": False,
    },
    "sole24": {
        "start_url": "https://www.ilsole24ore.com/sez/economia/",
        "base_domains": {"www.ilsole24ore.com", "ilsole24ore.com"},
        "output_dir_text": "data_sole24/txt",
        "output_dir_pdf": "data_sole24/pdf",
        "max_depth": 3,
        "delay": 0.3,
        "download_pdfs": False,
    },
}

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="pl">
<head>
    <meta charset="UTF-8">
    <title>Mini crawler</title>
    <style>
        body { font-family: sans-serif; margin: 20px; }
        form { margin-bottom: 20px; }
        label { display: block; margin: 8px 0 4px; }
        select, input[type=number] { padding: 4px; }
        button { padding: 6px 12px; cursor: pointer; }
        textarea { width: 100%; height: 400px; white-space: pre; font-family: monospace; }
        .log-container { margin-top: 20px; }
        code { background: #f2f2f2; padding: 2px 4px; border-radius: 3px; }
    </style>
</head>
<body>
    <h1>Mini crawler</h1>
    <p>Po każdej pobranej stronie zapisuję oczyszczony tekst, a opcjonalnie także PDF.</p>
    <form method="post">
        <label for="site">Wybierz stronę:</label>
        <select name="site" id="site">
            {% for key, cfg in sites.items() %}
                <option value="{{ key }}" {% if key == selected_site %}selected{% endif %}>{{ key }} ({{ cfg.start_url }})</option>
            {% endfor %}
        </select>
        <label for="max_pages">Maksymalna liczba stron do pobrania:</label>
        <input type="number" id="max_pages" name="max_pages" min="1" max="1000" value="{{ max_pages or 50 }}">
        <div style="margin-top: 12px;"><button type="submit">Start</button></div>
    </form>
    {% if log_lines %}
    <div class="log-container">
        <h2>Log z przebiegu</h2>
        <textarea readonly>{{ log_lines|join('\n') }}</textarea>
    </div>
    {% endif %}
</body>
</html>
"""


@app.route("/", methods=["GET", "POST"])
def index():
    log_lines = []
    selected_site = None
    max_pages = 150

    if request.method == "POST":
        selected_site = request.form.get("site")
        try:
            max_pages = int(request.form.get("max_pages", "50"))
        except ValueError:
            max_pages = 50

        if selected_site not in SITE_CONFIGS:
            log_lines.append(f"[BŁĄD] Nieznany serwis: {selected_site}")
        else:
            config = dict(SITE_CONFIGS[selected_site])
            config["max_pages"] = max_pages
            scraper = UniversalScraper(config, progress_callback=log_lines.append)
            scraper.crawl()

    if selected_site is None and SITE_CONFIGS:
        selected_site = list(SITE_CONFIGS.keys())[0]

    return render_template_string(
        HTML_TEMPLATE,
        sites=SITE_CONFIGS,
        selected_site=selected_site,
        max_pages=max_pages,
        log_lines=log_lines,
    )


if __name__ == "__main__":
    app.run(debug=True)
