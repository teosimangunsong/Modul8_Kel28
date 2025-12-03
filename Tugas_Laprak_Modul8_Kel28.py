#!/usr/bin/env python3
# booking_gedung.py
"""
Sistem Booking Ruangan Gedung Serbaguna
Requirements: Python 3.x (built-in modules used: tkinter, sqlite3, datetime)
Simpan sebagai booking_gedung.py lalu jalankan: python booking_gedung.py
"""

import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, date, time, timedelta

DB_FILE = "bookings.db"
DATE_FORMAT = "%Y-%m-%d"
TIME_FORMAT = "%H:%M"

# ----------------------------------------
# KELOMPOK 28 : TEO, NABIL, WULAN, RIZKY
# ----------------------------------------

# -------------------------------
# Model Classes (OOP1 & OOP2)
# -------------------------------

class Ruangan:
    """Representasi ruangan dasar"""
    def __init__(self, kode: str, nama: str, kapasitas: int = 0, jenis: str = "Umum"):
        self.kode = kode
        self.nama = nama
        self.kapasitas = kapasitas
        self.jenis = jenis

    def __repr__(self):
        return f"{self.kode} - {self.nama}"

class Aula(Ruangan):
    """Contoh inheritance: Aula extends Ruangan"""
    def __init__(self, kode: str, nama: str, kapasitas: int = 0):
        super().__init__(kode, nama, kapasitas, jenis="Aula")

class MeetingRoom(Ruangan):
    def __init__(self, kode: str, nama: str, kapasitas: int = 0):
        super().__init__(kode, nama, kapasitas, jenis="Meeting")

class Booking:
    """Representasi sebuah booking"""
    def __init__(self, ruangan_kode: str, pemesan: str, tanggal: date,
                 mulai: time, selesai: time, keperluan: str = "", id_: int = None):
        self.id = id_
        self.ruangan_kode = ruangan_kode
        self.pemesan = pemesan
        self.tanggal = tanggal
        self.mulai = mulai
        self.selesai = selesai
        self.keperluan = keperluan

    def overlaps(self, other: "Booking") -> bool:
        """Cek apakah booking ini bentrok dengan booking lain (sama ruangan & tanggal)"""
        if self.ruangan_kode != other.ruangan_kode:
            return False
        if self.tanggal != other.tanggal:
            return False
        # Overlap if start < other.end and other.start < end
        return (self.mulai < other.selesai) and (other.mulai < self.selesai)

# -------------------------------
# Booking Manager (DB + logic)
# -------------------------------

class BookingManager:
    """Manajemen booking: simpan ke SQLite, cek bentrok, query"""
    def __init__(self, db_file: str = DB_FILE):
        self.conn = sqlite3.connect(db_file)
        self._create_tables()

    def _create_tables(self):
        c = self.conn.cursor()
        c.execute("""
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ruangan_kode TEXT NOT NULL,
            pemesan TEXT NOT NULL,
            tanggal TEXT NOT NULL,
            mulai TEXT NOT NULL,
            selesai TEXT NOT NULL,
            keperluan TEXT
        )""")
        self.conn.commit()

    def add_booking(self, booking: Booking) -> int:
        """Tambah booking setelah yakin tidak bentrok. Return id baru."""
        if self.is_conflict(booking):
            raise ValueError("Booking bentrok dengan jadwal yang ada.")
        c = self.conn.cursor()
        c.execute(
            "INSERT INTO bookings (ruangan_kode,pemesan,tanggal,mulai,selesai,keperluan) VALUES (?,?,?,?,?,?)",
            (booking.ruangan_kode, booking.pemesan,
             booking.tanggal.strftime(DATE_FORMAT),
             booking.mulai.strftime(TIME_FORMAT),
             booking.selesai.strftime(TIME_FORMAT),
             booking.keperluan)
        )
        self.conn.commit()
        return c.lastrowid

    def is_conflict(self, booking: Booking) -> bool:
        """Cek di DB untuk bentrok. Jika ada overlap return True."""
        c = self.conn.cursor()
        c.execute(
            "SELECT id,ruangan_kode,pemesan,tanggal,mulai,selesai,keperluan FROM bookings WHERE ruangan_kode=? AND tanggal=?",
            (booking.ruangan_kode, booking.tanggal.strftime(DATE_FORMAT))
        )
        rows = c.fetchall()
        for r in rows:
            other = Booking(
                ruangan_kode=r[1],
                pemesan=r[2],
                tanggal=datetime.strptime(r[3], DATE_FORMAT).date(),
                mulai=datetime.strptime(r[4], TIME_FORMAT).time(),
                selesai=datetime.strptime(r[5], TIME_FORMAT).time(),
                keperluan=r[6],
                id_=r[0]
            )
            if booking.overlaps(other):
                return True
        return False

    def list_bookings(self, tanggal_from: date = None, tanggal_to: date = None):
        """Return semua booking (list of Booking) atau filter by date range."""
        c = self.conn.cursor()
        if tanggal_from and tanggal_to:
            c.execute("SELECT id,ruangan_kode,pemesan,tanggal,mulai,selesai,keperluan FROM bookings WHERE tanggal BETWEEN ? AND ? ORDER BY tanggal,mulai",
                      (tanggal_from.strftime(DATE_FORMAT), tanggal_to.strftime(DATE_FORMAT)))
        else:
            c.execute("SELECT id,ruangan_kode,pemesan,tanggal,mulai,selesai,keperluan FROM bookings ORDER BY tanggal,mulai")
        rows = c.fetchall()
        result = []
        for r in rows:
            b = Booking(
                ruangan_kode=r[1],
                pemesan=r[2],
                tanggal=datetime.strptime(r[3], DATE_FORMAT).date(),
                mulai=datetime.strptime(r[4], TIME_FORMAT).time(),
                selesai=datetime.strptime(r[5], TIME_FORMAT).time(),
                keperluan=r[6],
                id_=r[0]
            )
            result.append(b)
        return result

    def delete_booking(self, booking_id: int):
        c = self.conn.cursor()
        c.execute("DELETE FROM bookings WHERE id=?", (booking_id,))
        self.conn.commit()

    def close(self):
        self.conn.close()

# -------------------------------
# GUI
# -------------------------------

class BookingApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Sistem Booking Ruangan - Gedung Serbaguna Kelompok 28")
        self.root.geometry("900x600")
        self.manager = BookingManager()

        # Predefined rooms
        self.rooms = [
            Aula("A01", "Aula Utama", kapasitas=300),
            MeetingRoom("R01", "Ruang Rapat A", kapasitas=20),
            MeetingRoom("R02", "Ruang Rapat B", kapasitas=12),
            Ruangan("W01", "Workshop Room", kapasitas=40),
            Ruangan("MH1", "Mini Hall 1", kapasitas=80),
            Ruangan("SR1", "Ruang Serbaguna 1", kapasitas=50),
        ]

        self._build_gui()

    def _build_gui(self):
        # Top frame: form booking
        frm_top = ttk.LabelFrame(self.root, text="Form Booking")
        frm_top.pack(fill="x", padx=10, pady=8)

        # Left form fields
        left = ttk.Frame(frm_top)
        left.pack(side="left", padx=10, pady=10, anchor="n")

        ttk.Label(left, text="Pilih Ruangan:").grid(row=0, column=0, sticky="w")
        self.room_var = tk.StringVar()
        room_names = [f"{r.kode} - {r.nama}" for r in self.rooms]
        self.cmb_room = ttk.Combobox(left, values=room_names, state="readonly", textvariable=self.room_var, width=35)
        self.cmb_room.grid(row=1, column=0, sticky="w")
        self.cmb_room.current(0)

        ttk.Label(left, text="Nama Pemesan:").grid(row=2, column=0, sticky="w", pady=(6,0))
        self.entry_pemesan = ttk.Entry(left, width=40)
        self.entry_pemesan.grid(row=3, column=0, sticky="w")

        ttk.Label(left, text="Keperluan:").grid(row=4, column=0, sticky="w", pady=(6,0))
        self.entry_keperluan = ttk.Entry(left, width=40)
        self.entry_keperluan.grid(row=5, column=0, sticky="w")

        # Right form fields
        right = ttk.Frame(frm_top)
        right.pack(side="left", padx=20, pady=10, anchor="n")

        ttk.Label(right, text="Tanggal (YYYY-MM-DD):").grid(row=0, column=0, sticky="w")
        self.entry_tanggal = ttk.Entry(right, width=20)
        self.entry_tanggal.grid(row=1, column=0, sticky="w")
        self.entry_tanggal.insert(0, date.today().strftime(DATE_FORMAT))

        ttk.Label(right, text="Jam Mulai (HH:MM):").grid(row=2, column=0, sticky="w", pady=(6,0))
        self.entry_mulai = ttk.Entry(right, width=20)
        self.entry_mulai.grid(row=3, column=0, sticky="w")
        self.entry_mulai.insert(0, "09:00")

        ttk.Label(right, text="Jam Selesai (HH:MM):").grid(row=4, column=0, sticky="w", pady=(6,0))
        self.entry_selesai = ttk.Entry(right, width=20)
        self.entry_selesai.grid(row=5, column=0, sticky="w")
        self.entry_selesai.insert(0, "11:00")

        btn_book = ttk.Button(right, text="BOOK", command=self.on_book)
        btn_book.grid(row=6, column=0, pady=(12,0), sticky="w")

        btn_clear = ttk.Button(right, text="Clear Form", command=self.clear_form)
        btn_clear.grid(row=6, column=0, pady=(12,0), sticky="e")

        # Middle: Controls and filters
        mid = ttk.Frame(self.root)
        mid.pack(fill="x", padx=10)

        ttk.Label(mid, text="Filter Tanggal dari:").pack(side="left", padx=(0,6))
        self.filter_from = ttk.Entry(mid, width=12)
        self.filter_from.pack(side="left")
        self.filter_from.insert(0, date.today().strftime(DATE_FORMAT))

        ttk.Label(mid, text="s/d:").pack(side="left", padx=(6,6))
        self.filter_to = ttk.Entry(mid, width=12)
        self.filter_to.pack(side="left")
        self.filter_to.insert(0, (date.today() + timedelta(days=7)).strftime(DATE_FORMAT))

        btn_filter = ttk.Button(mid, text="Tampilkan", command=self.load_bookings)
        btn_filter.pack(side="left", padx=8)

        btn_all = ttk.Button(mid, text="Tampilkan Semua", command=lambda: self.load_bookings(None, None))
        btn_all.pack(side="left", padx=8)

        btn_delete = ttk.Button(mid, text="Hapus Booking Terpilih", command=self.delete_selected)
        btn_delete.pack(side="right", padx=8)

        # Bottom: Treeview list
        frm_bottom = ttk.LabelFrame(self.root, text="Riwayat Booking")
        frm_bottom.pack(fill="both", expand=True, padx=10, pady=10)

        columns = ("id", "ruangan", "pemesan", "tanggal", "mulai", "selesai", "keperluan")
        self.tree = ttk.Treeview(frm_bottom, columns=columns, show="headings", selectmode="browse")
        for col in columns:
            self.tree.heading(col, text=col.capitalize())
            # width guesses
            w = 80
            if col == "ruangan":
                w = 180
            elif col == "keperluan":
                w = 220
            elif col == "id":
                w = 40
            self.tree.column(col, width=w, anchor="center")
        self.tree.pack(fill="both", expand=True, side="left")

        # Scrollbar
        vsb = ttk.Scrollbar(frm_bottom, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=vsb.set)
        vsb.pack(side="right", fill="y")

        # Load initial bookings
        self.load_bookings()

    # -------------------------------
    # Helper / Event methods
    # -------------------------------

    def clear_form(self):
        self.entry_pemesan.delete(0, tk.END)
        self.entry_keperluan.delete(0, tk.END)
        self.entry_tanggal.delete(0, tk.END)
        self.entry_tanggal.insert(0, date.today().strftime(DATE_FORMAT))
        self.entry_mulai.delete(0, tk.END)
        self.entry_mulai.insert(0, "09:00")
        self.entry_selesai.delete(0, tk.END)
        self.entry_selesai.insert(0, "11:00")

    def parse_date(self, s: str):
        try:
            return datetime.strptime(s.strip(), DATE_FORMAT).date()
        except Exception:
            return None

    def parse_time(self, s: str):
        try:
            return datetime.strptime(s.strip(), TIME_FORMAT).time()
        except Exception:
            return None

    def on_book(self):
        # ambil data
        room_text = self.room_var.get()
        if not room_text:
            messagebox.showwarning("Validasi", "Pilih ruangan.")
            return
        room_kode = room_text.split(" - ")[0]
        pemesan = self.entry_pemesan.get().strip()
        keperluan = self.entry_keperluan.get().strip()
        tgl = self.parse_date(self.entry_tanggal.get())
        mulai = self.parse_time(self.entry_mulai.get())
        selesai = self.parse_time(self.entry_selesai.get())

        # Validasi
        if not pemesan:
            messagebox.showwarning("Validasi", "Masukkan nama pemesan.")
            return
        if not tgl:
            messagebox.showwarning("Validasi", f"Format tanggal salah. Gunakan {DATE_FORMAT}.")
            return
        if not mulai or not selesai:
            messagebox.showwarning("Validasi", f"Format waktu salah. Gunakan {TIME_FORMAT}.")
            return
        if mulai >= selesai:
            messagebox.showwarning("Validasi", "Jam mulai harus sebelum jam selesai.")
            return
        # Optional: jangan booking di masa lalu (tanggal + jam selesai <= sekarang)
        now = datetime.now()
        booking_end_dt = datetime.combine(tgl, selesai)
        if booking_end_dt <= now:
            if not messagebox.askyesno("Konfirmasi", "Booking di masa lalu/dengan akhir sebelum sekarang. Tetap simpan?"):
                return

        booking = Booking(
            ruangan_kode=room_kode,
            pemesan=pemesan,
            tanggal=tgl,
            mulai=mulai,
            selesai=selesai,
            keperluan=keperluan
        )

        try:
            new_id = self.manager.add_booking(booking)
            messagebox.showinfo("Sukses", f"Booking berhasil disimpan (ID: {new_id}).")
            self.clear_form()
            self.load_bookings()
        except ValueError as e:
            messagebox.showerror("Booking bentrok", str(e))
        except Exception as e:
            messagebox.showerror("Error", f"Gagal menyimpan booking: {e}")

    def load_bookings(self, tanggal_from=None, tanggal_to=None):
        # parse filters
        if tanggal_from is None and tanggal_to is None:
            # try to read from entries
            tf = self.parse_date(self.filter_from.get())
            tt = self.parse_date(self.filter_to.get())
            if tf and tt:
                tanggal_from, tanggal_to = tf, tt
            else:
                tanggal_from, tanggal_to = None, None

        bookings = self.manager.list_bookings(tanggal_from, tanggal_to)
        # Clear tree
        for item in self.tree.get_children():
            self.tree.delete(item)
        # Populate
        for b in bookings:
            self.tree.insert("", tk.END, values=(
                b.id,
                b.ruangan_kode,
                b.pemesan,
                b.tanggal.strftime(DATE_FORMAT),
                b.mulai.strftime(TIME_FORMAT),
                b.selesai.strftime(TIME_FORMAT),
                b.keperluan
            ))

    def delete_selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Hapus", "Pilih booking yg ingin dihapus.")
            return
        item = sel[0]
        vals = self.tree.item(item, "values")
        bid = vals[0]
        ruangan = vals[1]
        tanggal = vals[3]
        mulai = vals[4]
        if messagebox.askyesno("Konfirmasi Hapus", f"Hapus booking {ruangan} tanggal {tanggal} jam {mulai}?"):
            try:
                self.manager.delete_booking(int(bid))
                messagebox.showinfo("Terhapus", "Booking berhasil dihapus.")
                self.load_bookings()
            except Exception as e:
                messagebox.showerror("Error", f"Gagal menghapus booking: {e}")

    def on_close(self):
        self.manager.close()
        self.root.destroy()

# -------------------------------
# Main
# -------------------------------

def main():
    root = tk.Tk()
    app = BookingApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()

if __name__ == "__main__":
    main()

# KELOMPOK 28 : TEO, NABIL, WULAN, RIZKY