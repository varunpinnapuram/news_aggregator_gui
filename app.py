
import os
import json
import threading
import webbrowser
from tkinter import Tk, StringVar, Listbox, END, SINGLE
from tkinter import ttk, messagebox
import requests

NEWSAPI_KEY = os.environ.get("NEWSAPI_KEY")
CATEGORIES = ["general","business","entertainment","health","science","sports","technology"]
COUNTRIES = ["us","gb","in","au","ca","de","fr","jp"]

APP_DIR = os.path.dirname(os.path.abspath(__file__))
SAMPLE_PATH = os.path.join(APP_DIR, "data", "sample_headlines.json")

def load_sample_data():
    with open(SAMPLE_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

def get_news(category=None, country="us", q=None, page_size=20):
    if not NEWSAPI_KEY:
        data = load_sample_data()
        return data.get("articles", [])

    if q:
        url = "https://newsapi.org/v2/everything"
        params = {"q": q, "pageSize": page_size, "sortBy": "publishedAt", "language": "en", "apiKey": NEWSAPI_KEY}
    else:
        url = "https://newsapi.org/v2/top-headlines"
        params = {"country": country, "category": category or "general", "pageSize": page_size, "apiKey": NEWSAPI_KEY}

    resp = requests.get(url, params=params, timeout=10)
    resp.raise_for_status()
    data = resp.json()
    if data.get("status") != "ok":
        raise RuntimeError(data.get("message", "API error"))
    return data.get("articles", [])

class NewsApp:
    def __init__(self, root):
        self.root = root
        root.title("News Aggregator – Tkinter")
        root.geometry("900x600")

        frame = ttk.Frame(root, padding=10)
        frame.pack(fill="x")

        self.country = StringVar(value="us")
        self.category = StringVar(value="general")
        self.query = StringVar(value="")

        ttk.Label(frame, text="Country").pack(side="left")
        ttk.Combobox(frame, values=COUNTRIES, textvariable=self.country, width=6, state="readonly").pack(side="left", padx=6)

        ttk.Label(frame, text="Category").pack(side="left")
        ttk.Combobox(frame, values=CATEGORIES, textvariable=self.category, width=14, state="readonly").pack(side="left", padx=6)

        ttk.Label(frame, text="Keyword").pack(side="left")
        ttk.Entry(frame, textvariable=self.query, width=24).pack(side="left", padx=6)

        self.fetch_btn = ttk.Button(frame, text="Fetch News", command=self.fetch_news_async)
        self.fetch_btn.pack(side="left", padx=6)

        self.status = StringVar(value="Ready")
        ttk.Label(frame, textvariable=self.status).pack(side="right")

        body = ttk.Panedwindow(root, orient="horizontal")
        body.pack(fill="both", expand=True, padx=10, pady=10)

        left = ttk.Frame(body)
        right = ttk.Frame(body)
        body.add(left, weight=1)
        body.add(right, weight=2)

        self.listbox = Listbox(left, selectmode=SINGLE, height=25)
        self.listbox.pack(fill="both", expand=True)
        self.listbox.bind("<<ListboxSelect>>", self.on_select)

        self.title_var = StringVar(value="Title")
        ttk.Label(right, textvariable=self.title_var, font=("Segoe UI", 14, "bold"), wraplength=500, justify="left").pack(anchor="w", pady=(0,8))
        self.meta_var = StringVar(value="")
        ttk.Label(right, textvariable=self.meta_var).pack(anchor="w", pady=(0,12))
        self.desc = ttk.Label(right, text="", wraplength=520, justify="left")
        self.desc.pack(anchor="w", pady=(0,12))

        self.open_btn = ttk.Button(right, text="Open Article", command=self.open_article, state="disabled")
        self.open_btn.pack(anchor="w")

        self.articles = []
        self.update_list([])

    def fetch_news_async(self):
        def task():
            try:
                self.set_status("Fetching...")
                self.fetch_btn.config(state="disabled")
                arts = get_news(category=self.category.get(), country=self.country.get(), q=self.query.get().strip())
                self.root.after(0, lambda: self.update_list(arts))
                self.set_status(f"Loaded {len(arts)} articles")
            except Exception as e:
                self.set_status("Error")
                messagebox.showerror("Error", str(e))
            finally:
                self.fetch_btn.config(state="normal")
        threading.Thread(target=task, daemon=True).start()

    def set_status(self, text):
        self.status.set(text)

    def update_list(self, articles):
        from tkinter import END
        self.articles = articles or []
        self.listbox.delete(0, END)
        for a in self.articles:
            self.listbox.insert(END, a.get("title") or "(no title)")
        self.title_var.set("Title")
        self.meta_var.set("")
        self.desc.config(text="")
        self.open_btn.config(state="disabled")

    def on_select(self, event):
        sel = self.listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        art = self.articles[idx]
        self.title_var.set(art.get("title") or "")
        source = (art.get("source") or {}).get("name") or "Unknown"
        published = art.get("publishedAt") or ""
        self.meta_var.set(f"{source} | {published}")
        self.desc.config(text=art.get("description") or art.get("content") or "")
        self.open_btn.config(state="normal")

    def open_article(self):
        sel = self.listbox.curselection()
        if not sel:
            return
        url = self.articles[sel[0]].get("url")
        if url:
            webbrowser.open(url)

if __name__ == "__main__":
    root = Tk()
    app = NewsApp(root)
    root.mainloop()
