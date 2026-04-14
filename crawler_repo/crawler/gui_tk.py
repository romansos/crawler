"""Tkinter GUI for the universal scraper."""

import threading
import tkinter as tk
from tkinter import BooleanVar, IntVar, StringVar, filedialog, messagebox, scrolledtext, ttk

from crawler.core import UniversalScraper


class ScraperGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Universal Web Scraper")
        self.root.geometry("900x700")
        self.scraper = None
        self.is_scraping = False

        self.start_url_var = StringVar(value="https://www.consiglionazionaleforense.it/")
        self.domain_var = StringVar(value="consiglionazionaleforense.it")
        self.max_pages_var = IntVar(value=300)
        self.max_depth_var = IntVar(value=3)
        self.delay_var = tk.DoubleVar(value=0.7)
        self.download_pdf_var = BooleanVar(value=True)
        self.output_dir_var = StringVar(value="scraped_data")

        self.create_widgets()

    def create_widgets(self):
        config_frame = ttk.LabelFrame(self.root, text="Konfiguracja", padding=10)
        config_frame.pack(fill="x", padx=10, pady=10)

        ttk.Label(config_frame, text="URL startowy:").grid(row=0, column=0, sticky="w")
        ttk.Entry(config_frame, textvariable=self.start_url_var, width=60).grid(row=0, column=1, sticky="ew")

        ttk.Label(config_frame, text="Domena (np. example.com):").grid(row=1, column=0, sticky="w")
        ttk.Entry(config_frame, textvariable=self.domain_var, width=60).grid(row=1, column=1, sticky="ew")

        ttk.Label(config_frame, text="Max stron:").grid(row=2, column=0, sticky="w")
        ttk.Spinbox(config_frame, from_=1, to=10000, textvariable=self.max_pages_var, width=10).grid(row=2, column=1, sticky="w")

        ttk.Label(config_frame, text="Max głębokość:").grid(row=3, column=0, sticky="w")
        ttk.Spinbox(config_frame, from_=1, to=10, textvariable=self.max_depth_var, width=10).grid(row=3, column=1, sticky="w")

        ttk.Label(config_frame, text="Opóźnienie (s):").grid(row=4, column=0, sticky="w")
        ttk.Spinbox(config_frame, from_=0.1, to=10.0, textvariable=self.delay_var, width=10).grid(row=4, column=1, sticky="w")

        ttk.Label(config_frame, text="Katalog wyjściowy:").grid(row=5, column=0, sticky="w")
        output_frame = ttk.Frame(config_frame)
        output_frame.grid(row=5, column=1, sticky="ew")
        ttk.Entry(output_frame, textvariable=self.output_dir_var, width=40).pack(side="left", fill="x", expand=True)
        ttk.Button(output_frame, text="Przeglądaj", command=self.browse_folder).pack(side="left", padx=5)

        ttk.Checkbutton(config_frame, text="Pobierz również PDFy", variable=self.download_pdf_var).grid(row=6, column=0, columnspan=2, sticky="w")
        config_frame.columnconfigure(1, weight=1)

        preset_frame = ttk.LabelFrame(self.root, text="Szablony", padding=10)
        preset_frame.pack(fill="x", padx=10, pady=5)
        ttk.Button(
            preset_frame,
            text="CNF (Italia)",
            command=lambda: self.load_preset(
                "https://www.consiglionazionaleforense.it/",
                "consiglionazionaleforense.it",
                300,
                3,
            ),
        ).pack(side="left", padx=5)
        ttk.Button(
            preset_frame,
            text="Abogacia (España)",
            command=lambda: self.load_preset(
                "https://www.abogacia.es/",
                "abogacia.es",
                250,
                2,
            ),
        ).pack(side="left", padx=5)

        button_frame = ttk.Frame(self.root)
        button_frame.pack(fill="x", padx=10, pady=10)

        self.start_btn = ttk.Button(button_frame, text="▶ START", command=self.start_scraping)
        self.start_btn.pack(side="left", padx=5)
        self.stop_btn = ttk.Button(button_frame, text="⏹ STOP", command=self.stop_scraping, state="disabled")
        self.stop_btn.pack(side="left", padx=5)
        ttk.Button(button_frame, text="Wyczyść log", command=self.clear_log).pack(side="left", padx=5)

        log_frame = ttk.LabelFrame(self.root, text="Log postępu", padding=10)
        log_frame.pack(fill="both", expand=True, padx=10, pady=10)
        self.log_text = scrolledtext.ScrolledText(log_frame, height=15, width=100, state="normal")
        self.log_text.pack(fill="both", expand=True)

    def log(self, msg):
        self.log_text.insert("end", msg + "\n")
        self.log_text.see("end")
        self.root.update()

    def clear_log(self):
        self.log_text.delete("1.0", "end")

    def load_preset(self, url, domain, max_pages, max_depth):
        self.start_url_var.set(url)
        self.domain_var.set(domain)
        self.max_pages_var.set(max_pages)
        self.max_depth_var.set(max_depth)
        self.log(f"✓ Wczytano szablon: {domain}")

    def browse_folder(self):
        folder = filedialog.askdirectory(title="Wybierz katalog wyjściowy")
        if folder:
            self.output_dir_var.set(folder)

    def validate_config(self):
        if not self.start_url_var.get().startswith(("http://", "https://")):
            messagebox.showerror("Błąd", "URL musi zaczynać się od http:// lub https://")
            return False
        if not self.domain_var.get():
            messagebox.showerror("Błąd", "Wprowadź domenę")
            return False
        if self.max_pages_var.get() < 1:
            messagebox.showerror("Błąd", "Max stron musi być >= 1")
            return False
        if self.max_depth_var.get() < 1:
            messagebox.showerror("Błąd", "Max głębokość musi być >= 1")
            return False
        return True

    def start_scraping(self):
        if not self.validate_config():
            return

        self.is_scraping = True
        self.start_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.clear_log()

        config = {
            "start_url": self.start_url_var.get(),
            "base_domains": {self.domain_var.get(), f"www.{self.domain_var.get()}"},
            "output_dir_text": f"{self.output_dir_var.get()}/txt",
            "output_dir_pdf": f"{self.output_dir_var.get()}/pdf",
            "max_pages": self.max_pages_var.get(),
            "max_depth": self.max_depth_var.get(),
            "delay": self.delay_var.get(),
            "download_pdfs": self.download_pdf_var.get(),
        }

        self.scraper = UniversalScraper(config, progress_callback=self.log)

        def run():
            try:
                self.scraper.crawl()
                if self.is_scraping:
                    self.log("\n✓ Scrapowanie ukończone pomyślnie!")
            except Exception as exc:
                self.log(f"\n✗ BŁĄD: {exc}")
            finally:
                self.is_scraping = False
                self.start_btn.config(state="normal")
                self.stop_btn.config(state="disabled")

        thread = threading.Thread(target=run, daemon=True)
        thread.start()

    def stop_scraping(self):
        self.is_scraping = False
        if self.scraper is not None:
            self.scraper.stop()
        self.log("\n⚠ Zatrzymywanie scrapowania...")
        self.start_btn.config(state="normal")
        self.stop_btn.config(state="disabled")


if __name__ == "__main__":
    root = tk.Tk()
    gui = ScraperGUI(root)
    root.mainloop()
