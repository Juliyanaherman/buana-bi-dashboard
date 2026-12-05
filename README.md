# Buana Coffee BI Dashboard

    pip install -r requirements.txt
    streamlit run app.py

Struktur: `app.py` (navigasi), `core/` (config, data_loader, cleaning, metrics, charts, insights, export, filters, styles, components),
`views/` (7 halaman), `data/` (dataset penjualan & association rules bawaan).

- Semua angka dihitung dari dataset aktif; tanpa dataset → data DEMO (berlabel).
- Unggah dataset lain di *Data Management* lalu petakan kolom; kolom pelanggan membuka Customer Analytics penuh.
