"""Dialog reusable: Login (Admin/Kasir) dan Preview Struk (.txt)."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Any

from storage import StoreStorage, format_receipt


def center_window(win: tk.Toplevel | tk.Tk, parent: tk.Misc | None = None) -> None:
    """Posisikan jendela di tengah parent (atau layar)."""
    win.update_idletasks()
    w = win.winfo_width()
    h = win.winfo_height()
    if parent is not None and parent.winfo_ismapped():
        px = parent.winfo_rootx()
        py = parent.winfo_rooty()
        pw = parent.winfo_width()
        ph = parent.winfo_height()
        x = px + (pw - w) // 2
        y = py + (ph - h) // 2
    else:
        sw = win.winfo_screenwidth()
        sh = win.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
    win.geometry(f"+{max(0, x)}+{max(0, y)}")


class LoginDialog(tk.Toplevel):
    """Dialog login untuk Admin atau Kasir."""

    def __init__(
        self,
        parent: tk.Misc,
        storage: StoreStorage,
        title: str = "Login",
        subtitle: str = "Masukkan username dan password.",
        required_role: str | None = None,
    ) -> None:
        super().__init__(parent)
        self.storage = storage
        self.required_role = required_role
        self.result: dict[str, str] | None = None

        self.title(title)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        frame = ttk.Frame(self, padding=18)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text=title, font=("Segoe UI", 12, "bold")).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 4)
        )
        ttk.Label(frame, text=subtitle, foreground="#555555").grid(
            row=1, column=0, columnspan=2, sticky="w", pady=(0, 12)
        )

        ttk.Label(frame, text="Username").grid(row=2, column=0, sticky="w", pady=4, padx=(0, 10))
        self.var_user = tk.StringVar()
        self.ent_user = ttk.Entry(frame, textvariable=self.var_user, width=28)
        self.ent_user.grid(row=2, column=1, sticky="ew", pady=4)

        ttk.Label(frame, text="Password").grid(row=3, column=0, sticky="w", pady=4, padx=(0, 10))
        self.var_pass = tk.StringVar()
        self.ent_pass = ttk.Entry(frame, textvariable=self.var_pass, show="*", width=28)
        self.ent_pass.grid(row=3, column=1, sticky="ew", pady=4)

        self.var_error = tk.StringVar()
        ttk.Label(frame, textvariable=self.var_error, foreground="#c62828").grid(
            row=4, column=0, columnspan=2, sticky="w", pady=(6, 4)
        )

        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=5, column=0, columnspan=2, sticky="e", pady=(10, 0))
        ttk.Button(btn_frame, text="Batal", command=self.destroy).pack(side="right", padx=(6, 0))
        ttk.Button(btn_frame, text="Masuk", command=self._submit).pack(side="right")

        self.bind("<Return>", lambda _e: self._submit())
        self.bind("<Escape>", lambda _e: self.destroy())
        self.ent_user.focus_set()

        center_window(self, parent)

    def _submit(self) -> None:
        username = self.var_user.get().strip()
        password = self.var_pass.get()
        if not username or not password:
            self.var_error.set("Username dan password wajib diisi.")
            return

        user = self.storage.authenticate(username, password, required_role=self.required_role)
        if user is None:
            if self.required_role == "admin":
                self.var_error.set("Login gagal. Pastikan akun memiliki hak akses Admin.")
            else:
                self.var_error.set("Username atau password salah.")
            self.var_pass.set("")
            self.ent_pass.focus_set()
            return

        self.result = user
        self.destroy()


class ReceiptDialog(tk.Toplevel):
    """Jendela preview struk belanja dengan tombol simpan ke file .txt."""

    def __init__(
        self,
        parent: tk.Misc,
        trx: dict[str, Any],
        details: list[dict[str, Any]],
    ) -> None:
        super().__init__(parent)
        self.trx = trx
        self.details = details
        self.receipt_text = format_receipt(trx, details)

        self.title(f"Preview Struk - {trx['id_transaksi']}")
        self.minsize(420, 480)
        self.transient(parent)
        self.grab_set()

        container = ttk.Frame(self, padding=14)
        container.pack(fill="both", expand=True)
        container.rowconfigure(1, weight=1)
        container.columnconfigure(0, weight=1)

        ttk.Label(
            container,
            text=f"Struk Transaksi {trx['id_transaksi']}",
            font=("Segoe UI", 11, "bold"),
        ).grid(row=0, column=0, sticky="w", pady=(0, 8))

        text_frame = ttk.Frame(container)
        text_frame.grid(row=1, column=0, sticky="nsew")
        text_frame.rowconfigure(0, weight=1)
        text_frame.columnconfigure(0, weight=1)

        self.txt_receipt = tk.Text(
            text_frame,
            width=46,
            height=22,
            font=("Consolas", 10),
            bg="#ffffff",
            fg="#111111",
            relief="solid",
            borderwidth=1,
            padx=10,
            pady=10,
        )
        self.txt_receipt.insert("1.0", self.receipt_text)
        self.txt_receipt.configure(state="disabled")
        self.txt_receipt.grid(row=0, column=0, sticky="nsew")

        scroll = ttk.Scrollbar(text_frame, orient="vertical", command=self.txt_receipt.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        self.txt_receipt.configure(yscrollcommand=scroll.set)

        btn_bar = ttk.Frame(container)
        btn_bar.grid(row=2, column=0, sticky="ew", pady=(12, 0))
        ttk.Button(btn_bar, text="Simpan ke .txt", command=self._save_txt).pack(side="left")
        ttk.Button(btn_bar, text="Tutup", command=self.destroy).pack(side="right")

        self.bind("<Escape>", lambda _e: self.destroy())
        center_window(self, parent)

    def _save_txt(self) -> None:
        default_name = f"struk_{self.trx['id_transaksi']}.txt"
        filepath = filedialog.asksaveasfilename(
            parent=self,
            title="Simpan Struk sebagai File Teks",
            defaultextension=".txt",
            initialfile=default_name,
            filetypes=[("File Teks (*.txt)", "*.txt"), ("Semua File", "*.*")],
        )
        if not filepath:
            return
        try:
            Path(filepath).write_text(self.receipt_text, encoding="utf-8")
            messagebox.showinfo(
                "Berhasil",
                f"Struk berhasil disimpan ke:\n{filepath}",
                parent=self,
            )
        except OSError as exc:
            messagebox.showerror(
                "Gagal Menyimpan",
                f"Tidak dapat menyimpan file struk:\n{exc}",
                parent=self,
            )
