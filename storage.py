"""Modul penyimpanan data berbasis CSV untuk Aplikasi GUI Toko Sederhana."""

from __future__ import annotations

import csv
import hashlib
import secrets
from datetime import datetime
from pathlib import Path
from typing import Any


def format_rupiah(amount: int) -> str:
    """Format angka integer menjadi string Rupiah, misal 15000 -> 'Rp 15.000'."""
    sign = "-" if amount < 0 else ""
    formatted = f"{abs(int(amount)):,}".replace(",", ".")
    return f"{sign}Rp {formatted}"


def hash_password(password: str, salt: str | None = None) -> str:
    """Hash password menggunakan SHA-256 dengan salt acak."""
    if salt is None:
        salt = secrets.token_hex(8)
    digest = hashlib.sha256(f"{salt}:{password}".encode("utf-8")).hexdigest()
    return f"{salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verifikasi password terhadap hash tersimpan."""
    if "$" not in stored_hash:
        return False
    salt, expected = stored_hash.split("$", 1)
    actual = hashlib.sha256(f"{salt}:{password}".encode("utf-8")).hexdigest()
    return secrets.compare_digest(actual, expected)


def format_receipt(
    trx: dict[str, Any],
    details: list[dict[str, Any]],
    store_name: str = "TOKO SEDERHANA",
    store_subtitle: str = "Struk Pembelian",
) -> str:
    """Susun teks struk belanja berformat rapi untuk preview dan simpan .txt."""
    width = 42
    line_eq = "=" * width
    line_dash = "-" * width

    lines = [
        line_eq,
        store_name.center(width),
        store_subtitle.center(width),
        line_eq,
        f"No. Trx : {trx['id_transaksi']}",
        f"Waktu   : {trx['waktu']}",
        f"Kasir   : {trx['kasir']}",
        line_dash,
    ]

    for item in details:
        nama = str(item["nama_produk"])
        qty = int(item["qty"])
        harga = int(item["harga"])
        subtotal = int(item["subtotal"])

        # Baris 1: nama produk (potong jika sangat panjang)
        lines.append(nama[:width])
        # Baris 2: qty x harga rata kiri, subtotal rata kanan
        left = f"  {qty} x {format_rupiah(harga)}"
        right = format_rupiah(subtotal)
        space = max(1, width - len(left) - len(right))
        lines.append(f"{left}{' ' * space}{right}")

    lines.append(line_dash)

    def _kv_row(label: str, value: str) -> str:
        space = max(1, width - len(label) - len(value))
        return f"{label}{' ' * space}{value}"

    lines.append(_kv_row("TOTAL", format_rupiah(int(trx["total"]))))
    lines.append(_kv_row("BAYAR", format_rupiah(int(trx["bayar"]))))
    lines.append(_kv_row("KEMBALIAN", format_rupiah(int(trx["kembalian"]))))
    lines.append(line_eq)
    lines.append("Terima kasih telah berbelanja!".center(width))
    lines.append("Barang yang sudah dibeli tidak dapat".center(width))
    lines.append("ditukar/dikembalikan.".center(width))
    lines.append(line_eq)
    return "\n".join(lines)


class StoreStorage:
    """Mengelola file CSV untuk produk, pengguna, dan riwayat transaksi."""

    PRODUK_FIELDS = ["kode", "nama", "harga", "stok"]
    USER_FIELDS = ["username", "password_hash", "role", "nama"]
    TRANSAKSI_FIELDS = ["id_transaksi", "waktu", "kasir", "total", "bayar", "kembalian"]
    DETAIL_FIELDS = [
        "id_transaksi",
        "kode_produk",
        "nama_produk",
        "harga",
        "qty",
        "subtotal",
    ]

    def __init__(self, data_dir: str | Path | None = None) -> None:
        base = Path(data_dir) if data_dir is not None else Path(__file__).resolve().parent / "data"
        self.data_dir = base
        self.data_dir.mkdir(parents=True, exist_ok=True)

        self.produk_file = self.data_dir / "produk.csv"
        self.users_file = self.data_dir / "users.csv"
        self.transaksi_file = self.data_dir / "transaksi.csv"
        self.detail_file = self.data_dir / "transaksi_detail.csv"

        self._ensure_initialized()

    def _ensure_initialized(self) -> None:
        if not self.produk_file.exists():
            sample_products = [
                {"kode": "BRG001", "nama": "Beras Premium 5kg", "harga": 68000, "stok": 25},
                {"kode": "BRG002", "nama": "Minyak Goreng 1L", "harga": 17500, "stok": 40},
                {"kode": "BRG003", "nama": "Gula Pasir 1kg", "harga": 16000, "stok": 35},
                {"kode": "BRG004", "nama": "Telur Ayam 1kg", "harga": 28000, "stok": 20},
                {"kode": "BRG005", "nama": "Mie Instan Goreng", "harga": 3500, "stok": 100},
                {"kode": "BRG006", "nama": "Kopi Sachet Pack", "harga": 14000, "stok": 30},
                {"kode": "BRG007", "nama": "Teh Celup Kotak", "harga": 8500, "stok": 45},
                {"kode": "BRG008", "nama": "Air Mineral 600ml", "harga": 4000, "stok": 80},
            ]
            self._write_csv(self.produk_file, self.PRODUK_FIELDS, sample_products)

        if not self.users_file.exists():
            default_users = [
                {
                    "username": "admin",
                    "password_hash": hash_password("admin123"),
                    "role": "admin",
                    "nama": "Administrator",
                },
                {
                    "username": "kasir1",
                    "password_hash": hash_password("kasir123"),
                    "role": "kasir",
                    "nama": "Kasir 1",
                },
            ]
            self._write_csv(self.users_file, self.USER_FIELDS, default_users)

        if not self.transaksi_file.exists():
            self._write_csv(self.transaksi_file, self.TRANSAKSI_FIELDS, [])

        if not self.detail_file.exists():
            self._write_csv(self.detail_file, self.DETAIL_FIELDS, [])

    @staticmethod
    def _read_csv(filepath: Path) -> list[dict[str, str]]:
        if not filepath.exists():
            return []
        with filepath.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            return [dict(row) for row in reader if any(v.strip() for v in row.values() if v is not None)]

    @staticmethod
    def _write_csv(filepath: Path, fieldnames: list[str], rows: list[dict[str, Any]], encoding: str = "utf-8") -> None:
        with filepath.open("w", encoding=encoding, newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for row in rows:
                writer.writerow({k: row.get(k, "") for k in fieldnames})

    @staticmethod
    def _append_csv(filepath: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
        file_exists = filepath.exists() and filepath.stat().st_size > 0
        with filepath.open("a", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            if not file_exists:
                writer.writeheader()
            for row in rows:
                writer.writerow({k: row.get(k, "") for k in fieldnames})

    # ==================== PRODUK ====================

    def get_products(self, query: str = "") -> list[dict[str, Any]]:
        rows = self._read_csv(self.produk_file)
        products: list[dict[str, Any]] = []
        q = query.strip().lower()
        for row in rows:
            item = {
                "kode": row["kode"].strip(),
                "nama": row["nama"].strip(),
                "harga": int(row["harga"]),
                "stok": int(row["stok"]),
            }
            if not q or q in item["kode"].lower() or q in item["nama"].lower():
                products.append(item)
        return products

    def get_product_by_code(self, kode: str) -> dict[str, Any] | None:
        target = kode.strip().upper()
        for item in self.get_products():
            if item["kode"].upper() == target:
                return item
        return None

    def add_product(self, kode: str, nama: str, harga: int, stok: int) -> None:
        kode = kode.strip().upper()
        nama = nama.strip()
        if not kode:
            raise ValueError("Kode barang tidak boleh kosong.")
        if not nama:
            raise ValueError("Nama barang tidak boleh kosong.")
        if harga < 0:
            raise ValueError("Harga tidak boleh negatif.")
        if stok < 0:
            raise ValueError("Stok tidak boleh negatif.")

        products = self.get_products()
        if any(p["kode"].upper() == kode for p in products):
            raise ValueError(f"Kode barang '{kode}' sudah digunakan.")

        products.append({"kode": kode, "nama": nama, "harga": int(harga), "stok": int(stok)})
        self._write_csv(self.produk_file, self.PRODUK_FIELDS, products)

    def update_product(self, old_kode: str, new_kode: str, nama: str, harga: int, stok: int) -> None:
        old_kode_u = old_kode.strip().upper()
        new_kode_u = new_kode.strip().upper()
        nama = nama.strip()
        if not new_kode_u:
            raise ValueError("Kode barang tidak boleh kosong.")
        if not nama:
            raise ValueError("Nama barang tidak boleh kosong.")
        if harga < 0:
            raise ValueError("Harga tidak boleh negatif.")
        if stok < 0:
            raise ValueError("Stok tidak boleh negatif.")

        products = self.get_products()
        found = False
        for p in products:
            if p["kode"].upper() != old_kode_u and p["kode"].upper() == new_kode_u:
                raise ValueError(f"Kode barang '{new_kode_u}' sudah digunakan produk lain.")

        for p in products:
            if p["kode"].upper() == old_kode_u:
                p["kode"] = new_kode_u
                p["nama"] = nama
                p["harga"] = int(harga)
                p["stok"] = int(stok)
                found = True
                break

        if not found:
            raise ValueError(f"Produk dengan kode '{old_kode}' tidak ditemukan.")
        self._write_csv(self.produk_file, self.PRODUK_FIELDS, products)

    def adjust_stock(self, kode: str, delta: int) -> int:
        kode_u = kode.strip().upper()
        products = self.get_products()
        for p in products:
            if p["kode"].upper() == kode_u:
                new_stok = p["stok"] + int(delta)
                if new_stok < 0:
                    raise ValueError("Stok akhir tidak boleh kurang dari 0.")
                p["stok"] = new_stok
                self._write_csv(self.produk_file, self.PRODUK_FIELDS, products)
                return new_stok
        raise ValueError(f"Produk dengan kode '{kode}' tidak ditemukan.")

    def delete_product(self, kode: str) -> None:
        kode_u = kode.strip().upper()
        products = self.get_products()
        remaining = [p for p in products if p["kode"].upper() != kode_u]
        if len(remaining) == len(products):
            raise ValueError(f"Produk dengan kode '{kode}' tidak ditemukan.")
        self._write_csv(self.produk_file, self.PRODUK_FIELDS, remaining)

    # ==================== PENGGUNA / AKUN ====================

    def get_users(self) -> list[dict[str, str]]:
        rows = self._read_csv(self.users_file)
        return [
            {
                "username": r["username"].strip(),
                "password_hash": r["password_hash"].strip(),
                "role": r["role"].strip().lower(),
                "nama": r["nama"].strip(),
            }
            for r in rows
        ]

    def authenticate(self, username: str, password: str, required_role: str | None = None) -> dict[str, str] | None:
        uname = username.strip().lower()
        for user in self.get_users():
            if user["username"].lower() == uname:
                if verify_password(password, user["password_hash"]):
                    if required_role and user["role"] != required_role:
                        return None
                    return user
                return None
        return None

    def add_user(self, username: str, password: str, nama: str, role: str = "kasir") -> None:
        username = username.strip()
        nama = nama.strip()
        role = role.strip().lower()
        if not username:
            raise ValueError("Username tidak boleh kosong.")
        if " " in username:
            raise ValueError("Username tidak boleh mengandung spasi.")
        if len(password) < 4:
            raise ValueError("Password minimal 4 karakter.")
        if not nama:
            raise ValueError("Nama lengkap tidak boleh kosong.")
        if role not in ("admin", "kasir"):
            raise ValueError("Role harus 'admin' atau 'kasir'.")

        users = self.get_users()
        if any(u["username"].lower() == username.lower() for u in users):
            raise ValueError(f"Username '{username}' sudah terdaftar.")

        users.append(
            {
                "username": username,
                "password_hash": hash_password(password),
                "role": role,
                "nama": nama,
            }
        )
        self._write_csv(self.users_file, self.USER_FIELDS, users)

    def update_user(
        self,
        username: str,
        nama: str,
        new_password: str | None = None,
        role: str | None = None,
    ) -> None:
        nama = nama.strip()
        if not nama:
            raise ValueError("Nama lengkap tidak boleh kosong.")
        if new_password is not None and new_password != "" and len(new_password) < 4:
            raise ValueError("Password baru minimal 4 karakter.")

        users = self.get_users()
        target = None
        for u in users:
            if u["username"].lower() == username.strip().lower():
                target = u
                break
        if target is None:
            raise ValueError(f"Akun '{username}' tidak ditemukan.")

        if role is not None:
            role_l = role.strip().lower()
            if role_l not in ("admin", "kasir"):
                raise ValueError("Role harus 'admin' atau 'kasir'.")
            if target["role"] == "admin" and role_l != "admin":
                admin_count = sum(1 for u in users if u["role"] == "admin")
                if admin_count <= 1:
                    raise ValueError("Minimal harus ada 1 akun Admin.")
            target["role"] = role_l

        target["nama"] = nama
        if new_password:
            target["password_hash"] = hash_password(new_password)

        self._write_csv(self.users_file, self.USER_FIELDS, users)

    def delete_user(self, username: str, current_admin_username: str | None = None) -> None:
        uname_l = username.strip().lower()
        if current_admin_username and uname_l == current_admin_username.strip().lower():
            raise ValueError("Tidak dapat menghapus akun Admin yang sedang digunakan.")

        users = self.get_users()
        target = next((u for u in users if u["username"].lower() == uname_l), None)
        if target is None:
            raise ValueError(f"Akun '{username}' tidak ditemukan.")

        if target["role"] == "admin":
            admin_count = sum(1 for u in users if u["role"] == "admin")
            if admin_count <= 1:
                raise ValueError("Minimal harus tersisa 1 akun Admin.")

        remaining = [u for u in users if u["username"].lower() != uname_l]
        self._write_csv(self.users_file, self.USER_FIELDS, remaining)

    # ==================== TRANSAKSI & RIWAYAT ====================

    def _generate_transaction_id(self, now: datetime) -> str:
        prefix = f"TRX-{now.strftime('%Y%m%d')}-"
        existing = self._read_csv(self.transaksi_file)
        max_seq = 0
        for row in existing:
            trx_id = row.get("id_transaksi", "")
            if trx_id.startswith(prefix):
                try:
                    seq = int(trx_id.split("-")[-1])
                    max_seq = max(max_seq, seq)
                except ValueError:
                    pass
        return f"{prefix}{max_seq + 1:04d}"

    def create_transaction(
        self,
        kasir_name: str,
        cart_items: list[dict[str, Any]],
        bayar: int,
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        """Simpan transaksi, kurangi stok produk, dan kembalikan data transaksi + detail."""
        if not cart_items:
            raise ValueError("Keranjang belanja masih kosong.")

        products = self.get_products()
        product_map = {p["kode"].upper(): p for p in products}

        # Agregasi qty per kode untuk validasi stok
        needed_qty: dict[str, int] = {}
        for item in cart_items:
            kode_u = str(item["kode"]).strip().upper()
            qty = int(item["qty"])
            if qty <= 0:
                raise ValueError("Jumlah barang harus lebih dari 0.")
            needed_qty[kode_u] = needed_qty.get(kode_u, 0) + qty

        for kode_u, qty in needed_qty.items():
            if kode_u not in product_map:
                raise ValueError(f"Barang dengan kode '{kode_u}' tidak ditemukan di data produk.")
            if qty > product_map[kode_u]["stok"]:
                raise ValueError(
                    f"Stok '{product_map[kode_u]['nama']}' tidak mencukupi "
                    f"(tersedia: {product_map[kode_u]['stok']}, diminta: {qty})."
                )

        now = datetime.now()
        trx_id = self._generate_transaction_id(now)
        details: list[dict[str, Any]] = []
        total = 0

        for item in cart_items:
            kode_u = str(item["kode"]).strip().upper()
            prod = product_map[kode_u]
            qty = int(item["qty"])
            harga = int(prod["harga"])
            subtotal = harga * qty
            total += subtotal
            details.append(
                {
                    "id_transaksi": trx_id,
                    "kode_produk": prod["kode"],
                    "nama_produk": prod["nama"],
                    "harga": harga,
                    "qty": qty,
                    "subtotal": subtotal,
                }
            )

        if bayar < total:
            raise ValueError(
                f"Uang bayar kurang. Total {format_rupiah(total)}, dibayar {format_rupiah(bayar)}."
            )

        kembalian = int(bayar) - total

        # Kurangi stok produk dan simpan kembali produk.csv
        for kode_u, qty in needed_qty.items():
            product_map[kode_u]["stok"] -= qty
        self._write_csv(self.produk_file, self.PRODUK_FIELDS, products)

        trx = {
            "id_transaksi": trx_id,
            "waktu": now.strftime("%Y-%m-%d %H:%M:%S"),
            "kasir": kasir_name.strip() or "Kasir",
            "total": total,
            "bayar": int(bayar),
            "kembalian": kembalian,
        }
        self._append_csv(self.transaksi_file, self.TRANSAKSI_FIELDS, [trx])
        self._append_csv(self.detail_file, self.DETAIL_FIELDS, details)
        return trx, details

    def get_transactions(
        self,
        date_from: str = "",
        date_to: str = "",
        search: str = "",
    ) -> list[dict[str, Any]]:
        """Ambil daftar transaksi (terbaru di atas) dengan filter tanggal (YYYY-MM-DD) dan pencarian."""
        rows = self._read_csv(self.transaksi_file)
        df = date_from.strip()
        dt = date_to.strip()
        q = search.strip().lower()

        result: list[dict[str, Any]] = []
        for r in rows:
            waktu = r["waktu"].strip()
            tanggal = waktu[:10]
            if df and tanggal < df:
                continue
            if dt and tanggal > dt:
                continue
            if q and q not in r["id_transaksi"].lower() and q not in r["kasir"].lower():
                continue
            result.append(
                {
                    "id_transaksi": r["id_transaksi"].strip(),
                    "waktu": waktu,
                    "kasir": r["kasir"].strip(),
                    "total": int(r["total"]),
                    "bayar": int(r["bayar"]),
                    "kembalian": int(r["kembalian"]),
                }
            )
        result.reverse()
        return result

    def get_transaction_details(self, id_transaksi: str) -> list[dict[str, Any]]:
        rows = self._read_csv(self.detail_file)
        result: list[dict[str, Any]] = []
        for r in rows:
            if r["id_transaksi"].strip() == id_transaksi.strip():
                result.append(
                    {
                        "id_transaksi": r["id_transaksi"].strip(),
                        "kode_produk": r["kode_produk"].strip(),
                        "nama_produk": r["nama_produk"].strip(),
                        "harga": int(r["harga"]),
                        "qty": int(r["qty"]),
                        "subtotal": int(r["subtotal"]),
                    }
                )
        return result

    def export_transactions_summary_csv(
        self,
        filepath: str | Path,
        transactions: list[dict[str, Any]],
    ) -> int:
        """Export ringkasan transaksi ke file CSV (UTF-8 BOM agar rapi di Excel)."""
        target = Path(filepath)
        self._write_csv(target, self.TRANSAKSI_FIELDS, transactions, encoding="utf-8-sig")
        return len(transactions)

    def export_transactions_detail_csv(
        self,
        filepath: str | Path,
        transactions: list[dict[str, Any]],
    ) -> int:
        """Export detail item transaksi lengkap ke file CSV (UTF-8 BOM agar rapi di Excel)."""
        target = Path(filepath)
        all_details = self._read_csv(self.detail_file)
        details_by_trx: dict[str, list[dict[str, str]]] = {}
        for d in all_details:
            details_by_trx.setdefault(d["id_transaksi"].strip(), []).append(d)

        fieldnames = [
            "id_transaksi",
            "waktu",
            "kasir",
            "kode_produk",
            "nama_produk",
            "harga",
            "qty",
            "subtotal",
            "total_transaksi",
            "bayar",
            "kembalian",
        ]
        export_rows: list[dict[str, Any]] = []
        for trx in transactions:
            tid = trx["id_transaksi"]
            items = details_by_trx.get(tid, [])
            if not items:
                export_rows.append(
                    {
                        "id_transaksi": tid,
                        "waktu": trx["waktu"],
                        "kasir": trx["kasir"],
                        "kode_produk": "",
                        "nama_produk": "",
                        "harga": 0,
                        "qty": 0,
                        "subtotal": 0,
                        "total_transaksi": trx["total"],
                        "bayar": trx["bayar"],
                        "kembalian": trx["kembalian"],
                    }
                )
            else:
                for item in items:
                    export_rows.append(
                        {
                            "id_transaksi": tid,
                            "waktu": trx["waktu"],
                            "kasir": trx["kasir"],
                            "kode_produk": item["kode_produk"],
                            "nama_produk": item["nama_produk"],
                            "harga": int(item["harga"]),
                            "qty": int(item["qty"]),
                            "subtotal": int(item["subtotal"]),
                            "total_transaksi": trx["total"],
                            "bayar": trx["bayar"],
                            "kembalian": trx["kembalian"],
                        }
                    )

        self._write_csv(target, fieldnames, export_rows, encoding="utf-8-sig")
        return len(export_rows)
