"""Entry point Aplikasi GUI Toko Sederhana (Python + Tkinter + CSV)."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from storage import StoreStorage
#from ui_dialogs import center_window
from ui_kasir import KasirApp


def configure_style(root: tk.Tk) -> None:
    """Atur tema ttk agar tampilan bersih dan nyaman digunakan."""
    style = ttk.Style(root)
    available = style.theme_names()
    for preferred in ("vista", "clam", "default"):
        if preferred in available:
            style.theme_use(preferred)
            break

    style.configure("Treeview", rowheight=26, font=("Segoe UI", 9))
    style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))
    style.configure("TButton", padding=(8, 4))
    style.configure("TLabelframe.Label", font=("Segoe UI", 10, "bold"))


def main() -> None:
    root = tk.Tk()
    root.title("Aplikasi Kasir Toko Sederhana")
    root.geometry("1120x660")
    root.minsize(960, 580)

    configure_style(root)
    storage = StoreStorage()
    KasirApp(root, storage)
    #center_window(root)
    root.mainloop()


if __name__ == "__main__":
    main()
