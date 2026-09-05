import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import json
import os
from scraper import YouTubeScraper

# Konfigurasi Halaman Streamlit
st.set_page_config(page_title="YouTube Data Scraper", page_icon="▶️", layout="wide")

# --- FITUR KUNCI PASSWORD ---
PASSWORD_RAHASIA = "smk" # Silakan ganti password ini sesuai keinginan Anda

if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

if not st.session_state.authenticated:
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.title("🔒 Aplikasi Terkunci")
        st.info("Aplikasi ini bersifat privat. Silakan masukkan password untuk melanjutkan.")
        pwd_input = st.text_input("Password", type="password")
        if st.button("Buka Aplikasi", type="primary"):
            if pwd_input == PASSWORD_RAHASIA:
                st.session_state.authenticated = True
                st.rerun()
            else:
                st.error("❌ Password salah!")
    st.stop() # Hentikan kode di bawah ini berjalan jika belum memasukkan password yang benar


st.title("▶️ YouTube Data Scraper")
st.markdown("Aplikasi untuk scraping metadata video YouTube.")

# Fungsi untuk memanajemen API Key
API_KEYS_FILE = "api_keys.json"

def load_api_keys():
    if os.path.exists(API_KEYS_FILE):
        try:
            with open(API_KEYS_FILE, "r") as f:
                return json.load(f)
        except Exception:
            pass
    return []

def save_api_key(new_key):
    keys = load_api_keys()
    if new_key and new_key not in keys:
        keys.append(new_key)
        with open(API_KEYS_FILE, "w") as f:
            json.dump(keys, f)

if "API_KEY" not in st.session_state:
    st.session_state.API_KEY = ""

# Sidebar untuk Pengaturan API Key
with st.sidebar:
    st.header("⚙️ Pengaturan API")
    saved_keys = load_api_keys()
    pilihan_key = st.selectbox("Pilih API Key Tersimpan", ["-- Tambah Baru --"] + saved_keys)
    
    if pilihan_key == "-- Tambah Baru --":
        api_key_input = st.text_input("Masukkan YouTube API Key Baru", type="password")
        if api_key_input:
            save_api_key(api_key_input)
            st.session_state.API_KEY = api_key_input
            st.success("API Key baru berhasil disimpan! Silakan klik tombol 'Mulai Pencarian'.")
    else:
        st.session_state.API_KEY = pilihan_key
        st.info(f"Menggunakan API Key: {pilihan_key[:10]}...{pilihan_key[-5:]}")
        
    st.markdown("---")
    st.markdown("""
    **Info Kuota API:**
    - Aplikasi ini menggunakan sistem *batching* untuk menghemat kuota.
    - Setiap 50 video yang diambil hanya memakan sedikit kuota.
    """)

# --- SISTEM RIWAYAT PENCARIAN (HISTORY) ---
HISTORY_DIR = "history"
if not os.path.exists(HISTORY_DIR):
    os.makedirs(HISTORY_DIR)

def save_history(tipe, query, hasil):
    # tipe: 'Keyword' atau 'Channel'
    timestamp_file = datetime.now().strftime('%Y%m%d_%H%M%S')
    safe_query = "".join([c if c.isalnum() else "_" for c in query[:15]])
    filename = f"{tipe}_{safe_query}_{timestamp_file}.json"
    filepath = os.path.join(HISTORY_DIR, filename)
    
    metadata = {
        "tipe": tipe,
        "query": query,
        "waktu": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        "total": len(hasil),
        "data": hasil
    }
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)

def get_history_list():
    files = [f for f in os.listdir(HISTORY_DIR) if f.endswith('.json')]
    files.sort(reverse=True) # Urutkan dari yang paling baru
    return files

# Helper function untuk render tabel dan tombol download
def render_tabel(hasil, nama_file="youtube_data"):
    df = pd.DataFrame(hasil)
    # Menyesuaikan kolom untuk tabel
    df_tabel = df[["title", "channel_name", "views", "likes", "comments", "duration", "published_at", "url"]].copy()
    df_tabel.index = df_tabel.index + 1 # Mulai No dari 1
    df_tabel.columns = ["Judul", "Channel", "Views", "Likes", "Komentar", "Durasi", "Tgl Upload", "URL"]
    
    # Tombol Download CSV
    csv = df_tabel.to_csv(index=False).encode('utf-8')
    st.download_button(
        label="📥 Download Data (CSV)",
        data=csv,
        file_name=f"{nama_file}_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
        mime="text/csv",
    )
    
    st.dataframe(
        df_tabel, 
        use_container_width=True,
        column_config={
            "URL": st.column_config.LinkColumn("URL", display_text="Buka Video ↗")
        }
    )

# Daftar lengkap negara
DAFTAR_NEGARA = {
    "Semua": "",
    "Afghanistan": "AF", "Albania": "AL", "Algeria": "DZ", "Andorra": "AD", "Angola": "AO",
    "Antigua and Barbuda": "AG", "Argentina": "AR", "Armenia": "AM", "Australia": "AU", "Austria": "AT",
    "Azerbaijan": "AZ", "Bahamas": "BS", "Bahrain": "BH", "Bangladesh": "BD", "Barbados": "BB",
    "Belarus": "BY", "Belgium": "BE", "Belize": "BZ", "Benin": "BJ", "Bhutan": "BT",
    "Bolivia": "BO", "Bosnia and Herzegovina": "BA", "Botswana": "BW", "Brazil": "BR", "Brunei": "BN",
    "Bulgaria": "BG", "Burkina Faso": "BF", "Burundi": "BI", "Cabo Verde": "CV", "Cambodia": "KH",
    "Cameroon": "CM", "Canada": "CA", "Central African Republic": "CF", "Chad": "TD", "Chile": "CL",
    "China": "CN", "Colombia": "CO", "Comoros": "KM", "Congo (Brazzaville)": "CG", "Congo (Kinshasa)": "CD",
    "Costa Rica": "CR", "Croatia": "HR", "Cuba": "CU", "Cyprus": "CY", "Czechia": "CZ",
    "Denmark": "DK", "Djibouti": "DJ", "Dominica": "DM", "Dominican Republic": "DO", "Ecuador": "EC",
    "Egypt": "EG", "El Salvador": "SV", "Equatorial Guinea": "GQ", "Eritrea": "ER", "Estonia": "EE",
    "Eswatini": "SZ", "Ethiopia": "ET", "Fiji": "FJ", "Finland": "FI", "France": "FR",
    "Gabon": "GA", "Gambia": "GM", "Georgia": "GE", "Germany": "DE", "Ghana": "GH",
    "Greece": "GR", "Grenada": "GD", "Guatemala": "GT", "Guinea": "GN", "Guinea-Bissau": "GW",
    "Guyana": "GY", "Haiti": "HT", "Honduras": "HN", "Hungary": "HU", "Iceland": "IS",
    "India": "IN", "Indonesia": "ID", "Iran": "IR", "Iraq": "IQ", "Ireland": "IE",
    "Israel": "IL", "Italy": "IT", "Jamaica": "JM", "Japan": "JP", "Jordan": "JO",
    "Kazakhstan": "KZ", "Kenya": "KE", "Kiribati": "KI", "Korea, North": "KP", "Korea Selatan": "KR",
    "Kuwait": "KW", "Kyrgyzstan": "KG", "Laos": "LA", "Latvia": "LV", "Lebanon": "LB",
    "Lesotho": "LS", "Liberia": "LR", "Libya": "LY", "Liechtenstein": "LI", "Lithuania": "LT",
    "Luxembourg": "LU", "Madagascar": "MG", "Malawi": "MW", "Malaysia": "MY", "Maldives": "MV",
    "Mali": "ML", "Malta": "MT", "Marshall Islands": "MH", "Mauritania": "MR", "Mauritius": "MU",
    "Mexico": "MX", "Micronesia": "FM", "Moldova": "MD", "Monaco": "MC", "Mongolia": "MN",
    "Montenegro": "ME", "Morocco": "MA", "Mozambique": "MZ", "Myanmar": "MM", "Namibia": "NA",
    "Nauru": "NR", "Nepal": "NP", "Netherlands": "NL", "New Zealand": "NZ", "Nicaragua": "NI",
    "Niger": "NE", "Nigeria": "NG", "North Macedonia": "MK", "Norway": "NO", "Oman": "OM",
    "Pakistan": "PK", "Palau": "PW", "Palestine": "PS", "Panama": "PA", "Papua New Guinea": "PG",
    "Paraguay": "PY", "Peru": "PE", "Philippines": "PH", "Poland": "PL", "Portugal": "PT",
    "Qatar": "QA", "Romania": "RO", "Russia": "RU", "Rwanda": "RW", "Saint Kitts and Nevis": "KN",
    "Saint Lucia": "LC", "Saint Vincent and the Grenadines": "VC", "Samoa": "WS", "San Marino": "SM",
    "Sao Tome and Principe": "ST", "Saudi Arabia": "SA", "Senegal": "SN", "Serbia": "RS", "Seychelles": "SC",
    "Sierra Leone": "SL", "Singapura": "SG", "Slovakia": "SK", "Slovenia": "SI", "Solomon Islands": "SB",
    "Somalia": "SO", "Afrika Selatan": "ZA", "South Sudan": "SS", "Spanyol": "ES", "Sri Lanka": "LK",
    "Sudan": "SD", "Suriname": "SR", "Sweden": "SE", "Switzerland": "CH", "Syria": "SY",
    "Taiwan": "TW", "Tajikistan": "TJ", "Tanzania": "TZ", "Thailand": "TH", "Timor-Leste": "TL",
    "Togo": "TG", "Tonga": "TO", "Trinidad and Tobago": "TT", "Tunisia": "TN", "Turki": "TR",
    "Turkmenistan": "TM", "Tuvalu": "TV", "Uganda": "UG", "Ukraine": "UA", "Uni Emirat Arab": "AE",
    "Inggris": "GB", "Amerika Serikat": "US", "Uruguay": "UY", "Uzbekistan": "UZ", "Vanuatu": "VU",
    "Vatican City": "VA", "Venezuela": "VE", "Vietnam": "VN", "Yemen": "YE", "Zambia": "ZM", "Zimbabwe": "ZW"
}

def check_is_short(duration_str):
    parts = str(duration_str).split(":")
    if len(parts) == 2:
        return int(parts[0]) * 60 + int(parts[1]) <= 60
    return False

# --- TABS UNTUK MENU ---
tab1, tab2, tab3 = st.tabs(["🔍 Pencarian Keyword", "📺 Scraper Channel", "📚 Riwayat Tersimpan"])

# TAB 1: PENCARIAN KEYWORD
with tab1:
    with st.form("search_form_keyword"):
        col1, col2 = st.columns(2)
        
        with col1:
            keyword = st.text_input("Keyword / Hashtag", placeholder="Contoh: #matematika atau Python Tutorial")
            nama_negara = st.selectbox("Negara", list(DAFTAR_NEGARA.keys()))
            region_code = DAFTAR_NEGARA[nama_negara]
            jumlah_hasil = st.selectbox("Jumlah hasil", [50, 100, 200, 500, 1000, 2000, 5000])
            urutkan = st.selectbox("Urutkan", ["Relevansi", "Tanggal Upload", "View Count", "Rating"])
            
        with col2:
            st.write("**Filter (Opsional)**")
            min_views = st.number_input("Minimum views", min_value=0, value=0, step=1000)
            max_views = st.number_input("Maximum views (Kosongkan dengan 0)", min_value=0, value=0, step=1000)
            waktu_upload = st.selectbox("Upload", ["Semua waktu", "Hari ini", "Minggu ini", "Bulan ini", "Tahun ini"])
            jenis = st.selectbox("Jenis", ["Semua", "Video Panjang", "Shorts"])
            
        submit_keyword = st.form_submit_button("🔍 MULAI PENCARIAN KEYWORD")

    if submit_keyword:
        if not st.session_state.API_KEY:
            st.warning("⚠️ Silakan masukkan YouTube API Key Anda di panel sebelah kiri.")
        elif not keyword:
            st.warning("⚠️ Keyword tidak boleh kosong.")
        else:
            with st.spinner("⏳ Mengambil data dari YouTube API..."):
                scraper = YouTubeScraper(st.session_state.API_KEY)
                try:
                    order_mapping = {"Relevansi": "relevance", "Tanggal Upload": "date", "View Count": "viewCount", "Rating": "rating"}
                    api_order = order_mapping[urutkan]

                    published_after = None
                    now = datetime.utcnow()
                    if waktu_upload == "Hari ini":
                        published_after = (now - timedelta(days=1)).isoformat("T") + "Z"
                    elif waktu_upload == "Minggu ini":
                        published_after = (now - timedelta(days=7)).isoformat("T") + "Z"
                    elif waktu_upload == "Bulan ini":
                        published_after = (now - timedelta(days=30)).isoformat("T") + "Z"
                    elif waktu_upload == "Tahun ini":
                        published_after = (now - timedelta(days=365)).isoformat("T") + "Z"

                    hasil = scraper.scrape(
                        keyword, total_results=jumlah_hasil, 
                        region_code=region_code, order=api_order,
                        published_after=published_after
                    )
                    
                    if hasil:
                        st.success(f"✅ Berhasil mengambil data! Memproses filter...")
                        
                        # Simpan ke riwayat lokal sebelum filter (atau sesudah filter terserah, lebih baik sesudah API selesai)
                        save_history("Keyword", keyword, hasil)
                        
                        # Terapkan Filter Tambahan (Views & Shorts/Video)
                        df = pd.DataFrame(hasil)
                        if min_views > 0:
                            df = df[df["views"] >= min_views]
                        if max_views > 0:
                            df = df[df["views"] <= max_views]
                            
                        if jenis == "Shorts":
                            df = df[df["duration"].apply(check_is_short)]
                        elif jenis == "Video Panjang":
                            df = df[~df["duration"].apply(check_is_short)]
                            
                        if not df.empty:
                            st.subheader(f"Hasil Pencarian ({len(df)} video):")
                            render_tabel(df.to_dict('records'), nama_file=f"keyword_{keyword[:10]}")
                        else:
                            st.info("Semua video tereliminasi oleh filter Views atau Jenis Video.")
                    else:
                        st.info("Tidak ada video yang ditemukan dari API.")
                except Exception as e:
                    st.error(f"❌ Terjadi kesalahan: {e}")


# TAB 2: SCRAPER CHANNEL
with tab2:
    st.info("💡 **Anda bisa memasukkan:** URL Channel (`https://youtube.com/@nama`), Handle (`@nama`), atau Channel ID (`UC...`).")
    with st.form("search_form_channel"):
        col_c1, col_c2 = st.columns(2)
        
        with col_c1:
            channel_id = st.text_input("URL / Handle / ID Channel", placeholder="Contoh: @GuidanceLight_TV atau URL lengkapnya")
        with col_c2:
            jumlah_hasil_ch = st.selectbox("Jumlah video yang diambil", [50, 100, 200, 500, 1000, 2000, 5000])
            
        submit_channel = st.form_submit_button("📺 MULAI SCRAPE CHANNEL")

    if submit_channel:
        if not st.session_state.API_KEY:
            st.warning("⚠️ Silakan masukkan YouTube API Key Anda di panel sebelah kiri.")
        elif not channel_id:
            st.warning("⚠️ Channel ID tidak boleh kosong.")
        else:
            with st.spinner("⏳ Mengambil data channel dari YouTube API..."):
                scraper = YouTubeScraper(st.session_state.API_KEY)
                try:
                    hasil_ch = scraper.scrape_channel(channel_id, total_results=jumlah_hasil_ch)
                    if hasil_ch:
                        st.success(f"✅ Berhasil mengambil {len(hasil_ch)} video dari channel tersebut!")
                        save_history("Channel", channel_id, hasil_ch)
                        st.subheader("Hasil Scrape Channel:")
                        render_tabel(hasil_ch, nama_file=f"channel_{channel_id[:10]}")
                    else:
                        st.info("Tidak ada video yang ditemukan untuk channel ini.")
                except Exception as e:
                    st.error(f"❌ Terjadi kesalahan (Pastikan Channel valid): {e}")

# TAB 3: RIWAYAT TERSIMPAN
with tab3:
    st.info("?? **Riwayat Scraping Anda (Tidak menggunakan kuota API).**")
    riwayat_files = get_history_list()
    
    if not riwayat_files:
        st.write("Belum ada riwayat scraping. Silakan lakukan pencarian di tab sebelumnya.")
    else:
        # Tampilkan dropdown untuk memilih file riwayat
        selected_file = st.selectbox("Pilih riwayat yang ingin dilihat:", riwayat_files)
        
        if selected_file:
            filepath = os.path.join(HISTORY_DIR, selected_file)
            
            # Tombol hapus riwayat
            col_info, col_hapus = st.columns([4, 1])
            with col_hapus:
                if st.button("🗑️ Hapus Riwayat", type="primary", use_container_width=True):
                    try:
                        os.remove(filepath)
                        st.success("Berhasil dihapus!")
                        st.rerun() # Refresh halaman streamit otomatis
                    except Exception as e:
                        st.error(f"Gagal menghapus: {e}")
            
            with col_info:
                try:
                    with open(filepath, "r", encoding="utf-8") as f:
                        history_data = json.load(f)
                        
                    st.write(f"**Tipe:** {history_data.get('tipe', 'Unknown')} | **Query:** {history_data.get('query', 'Unknown')}")
                    st.write(f"**Waktu Scraping:** {history_data.get('waktu', 'Unknown')} | **Total Video:** {history_data.get('total', 0)}")
                except Exception as e:
                    st.error(f"Gagal memuat info riwayat: {e}")
            
            # Tampilkan tabel data dari riwayat tersebut tanpa menghabiskan kuota lagi
            try:
                hasil_riwayat = history_data.get('data', [])
                if hasil_riwayat:
                    render_tabel(hasil_riwayat, nama_file=selected_file.replace('.json', ''))
            except Exception as e:
                pass
