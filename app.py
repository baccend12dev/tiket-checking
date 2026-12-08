
import os
import requests
import streamlit as st

from datetime import datetime, timezone, timedelta
from concurrent.futures import ThreadPoolExecutor
from dotenv import load_dotenv
from streamlit.errors import StreamlitSecretNotFoundError

load_dotenv()

API_KEY = os.getenv("SERPAPI_API_KEY", "").strip()
if not API_KEY:
    try:
        API_KEY = st.secrets.get("SERPAPI_API_KEY", "").strip()
    except StreamlitSecretNotFoundError:
        pass

st.set_page_config(
    page_title="Silangit Flight Monitor V2",
    page_icon="✈️",
    layout="wide"
)

st.title("✈️ Silangit Flight Monitor V2")
st.subheader("Jakarta (CGK) → Silangit (DTB)")
st.caption("One Way | Nonstop | Economy | 1 Dewasa")

if not API_KEY:
    st.error(
        "API key SerpApi tidak ditemukan. Tambahkan "
        "`SERPAPI_API_KEY` di Streamlit Cloud → App settings → Secrets, "
        "atau isi di file `.env` saat menjalankan lokal."
    )
    st.stop()


def check_flights(day):
    date = f"2026-12-{day:02d}"

    params = {
        "engine": "google_flights",
        "departure_id": "CGK",
        # "arrival_id": "DTB",
        "arrival_id": "DTB",
        "outbound_date": date,
        "type": 2,
        "stops": 1,
        "travel_class": 1,
        "adults": 1,
        "currency": "IDR",
        "hl": "en",
        "gl": "id",
        "no_cache": "true",
        "api_key": API_KEY
    }

    try:
        response = requests.get(
            "https://serpapi.com/search.json",
            params=params,
            timeout=90
        )

        data = response.json()

        if response.status_code != 200 or data.get("error"):
            return {
                "day": day,
                "error": data.get("error", "HTTP Error"),
                "flights": []
            }

        if data.get("search_metadata", {}).get("status") != "Success":
            return {
                "day": day,
                "error": "Pencarian belum berhasil",
                "flights": []
            }

        flights = (
            data.get("best_flights", [])
            + data.get("other_flights", [])
        )

        results = []

        for flight in flights:
            segments = flight.get("flights", [])

            # Pastikan benar-benar tanpa transit
            if len(segments) != 1:
                continue

            seg = segments[0]

            departure = seg.get("departure_airport", {})
            arrival = seg.get("arrival_airport", {})

            if departure.get("id") != "CGK":
                continue

            if arrival.get("id") != "DTB":
                continue

            results.append({
                "Maskapai": seg.get("airline", "-"),
                "Nomor": seg.get("flight_number", "-"),
                "Berangkat": departure.get("time", "")[-5:],
                "Tiba": arrival.get("time", "")[-5:],
                "Harga": flight.get("price")
            })

        return {
            "day": day,
            "error": None,
            "flights": results
        }

    except (requests.RequestException, ValueError):
        return {
            "day": day,
            "error": "Koneksi API gagal",
            "flights": []
        }


def valid_price(price):
    return isinstance(price, (int, float)) and price > 0


def rupiah(price):
    return f"Rp{price:,.0f}".replace(",", ".")


if st.button(
    "🔄 CEK SEMUA TIKET",
    type="primary",
    use_container_width=True
):
    progress = st.progress(0)
    results = []

    days = list(range(19, 28))

    with ThreadPoolExecutor(max_workers=3) as executor:
        for index, result in enumerate(
            executor.map(check_flights, days)
        ):
            results.append(result)
            progress.progress((index + 1) / len(days))

    st.session_state["results"] = results

    st.session_state["last_check"] = datetime.now(
        timezone(timedelta(hours=7))
    ).strftime("%d-%m-%Y %H:%M:%S WIB")

    progress.empty()


if "results" in st.session_state:

    results = st.session_state["results"]

    all_flights = [
        flight
        for result in results
        for flight in result["flights"]
    ]

    available = [
        f for f in all_flights
        if valid_price(f["Harga"])
    ]

    dates_available = sum(
        any(valid_price(f["Harga"]) for f in r["flights"])
        for r in results
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Jadwal terdeteksi",
        len(all_flights)
    )

    col2.metric(
        "Tanggal dengan harga",
        f"{dates_available}/9"
    )

    col3.metric(
        "Harga termurah",
        rupiah(min(f["Harga"] for f in available))
        if available else "-"
    )

    st.caption(
        "Terakhir diperiksa: "
        + st.session_state["last_check"]
    )

    st.divider()

    for result in results:

        day = result["day"]
        flights = result["flights"]

        priced = [
            f for f in flights
            if valid_price(f["Harga"])
        ]

        st.subheader(f"{day} Desember 2026")

        if result["error"]:
            st.error(result["error"])

        elif priced:
            st.success(
                f"{len(priced)} penerbangan memiliki harga. "
                f"Termurah: "
                f"{rupiah(min(f['Harga'] for f in priced))}"
            )

        elif flights:
            st.warning(
                f"{len(flights)} jadwal ditemukan, "
                "tetapi harga belum tersedia."
            )

        else:
            st.info("Penerbangan nonstop tidak ditemukan.")

        if flights:

            rows = []

            for flight in flights:
                row = flight.copy()

                row["Harga"] = (
                    rupiah(flight["Harga"])
                    if valid_price(flight["Harga"])
                    else "Belum tersedia"
                )

                rows.append(row)

            st.dataframe(
                rows,
                hide_index=True,
                use_container_width=True
            )

        url = (
            "https://www.traveloka.com/en-id/flight/fullsearch"
            f"?ap=JKTA.DTB&dt={day}-12-2026.NA"
            "&ps=1.0.0&sc=ECONOMY"
        )

        st.link_button("Cek di Traveloka", url)

        st.divider()

    st.caption(
        "Sumber: Google Flights via SerpApi. "
        "Jadwal tanpa harga bukan bukti tiket tersedia. "
        "Konfirmasi akhir melalui maskapai atau agen tiket."
    )
