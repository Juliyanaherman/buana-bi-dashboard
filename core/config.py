"""Konfigurasi global: tema, palet warna, skema kolom, dan alias nama kolom."""

APP_NAME = "Buana Coffee BI"
APP_TAGLINE = "Business Intelligence Dashboard"
CURRENCY = "Rp"

# ---- Palet (navy, putih, abu-abu) ----
NAVY = "#0B2545"
NAVY_2 = "#13315C"
BLUE = "#2F6DB5"
SKY = "#8DA9C4"
GREY = "#8A94A6"
GREY_LIGHT = "#E3E8F0"
BG = "#F4F6FA"
WHITE = "#FFFFFF"
TEXT = "#1B2638"
POS = "#1E8E5A"
NEG = "#C8453B"
AMBER = "#C98A1B"

# urutan warna kategorikal (dominan navy/biru, aksen abu)
COLORWAY = [NAVY, BLUE, SKY, GREY, "#4C7FB8", "#B8C4D6", "#1F4E8C", "#6B7A90"]

# ---- Skema kolom standar ----
# key -> (label, wajib?)
SCHEMA = {
    "date": ("Tanggal", True),
    "product": ("Produk", True),
    "category": ("Kategori", False),
    "qty": ("Jumlah terjual (qty)", True),
    "revenue": ("Revenue / total penjualan", True),
    "cost": ("Biaya / HPP", False),
    "profit": ("Profit", False),
    "orders": ("Jumlah order (per baris)", False),
    "order_id": ("ID order / struk", False),
    "customer": ("ID / nama pelanggan", False),
}

# alias nama kolom (huruf kecil). Dicocokkan persis dulu, lalu berdasarkan kandungan kata.
ALIASES = {
    "date": ["tanggal", "date", "tgl", "order_date", "transaction_date", "tanggal transaksi", "waktu", "datetime"],
    "product": ["product", "produk", "nama produk", "product_name", "nama_produk", "item", "menu"],
    "category": ["group", "kategori", "category", "grup", "jenis"],
    "qty": ["sold qty", "qty", "quantity", "jumlah", "qty_sold", "jumlah terjual", "unit"],
    "revenue": ["total sales amount", "revenue", "pendapatan", "omzet", "total_sales", "total sales", "sales", "amount", "total"],
    "cost": ["total cost price", "cost", "hpp", "biaya", "cogs", "total cost"],
    "profit": ["profit", "laba", "keuntungan"],
    "orders": ["total sales order", "orders", "jumlah order", "transaksi", "total order"],
    "order_id": ["order_id", "order id", "no_transaksi", "no transaksi", "invoice", "receipt", "struk", "bill"],
    "customer": ["customer", "customer_id", "customer id", "pelanggan", "id pelanggan", "nama pelanggan", "member", "customer name"],
}

DAY_ID = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
MONTH_ID = {1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "Mei", 6: "Jun",
            7: "Jul", 8: "Agu", 9: "Sep", 10: "Okt", 11: "Nov", 12: "Des"}

DATA_DIR = "data"
DEFAULT_SALES_FILE = "data/penjualan_april_juni.xlsx"
DEFAULT_RULES_FILE = "data/association_rules.csv"
