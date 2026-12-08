
import os
import requests
import streamlit as st

from datetime import date, datetime, timezone, timedelta
from concurrent.futures import ThreadPoolExecutor
from dotenv import load_dotenv
from streamlit.errors import StreamlitSecretNotFoundError

AIRPORTS = {
    "CGK": "Jakarta",
    "BDO": "Bandung",
    "KNO": "Medan",
    "DTB": "Silangit",
}
TRAVELOKA_AIRPORTS = {
    "CGK": "JKTA",
    "BDO": "BDO",
    "KNO": "KNO",
    "DTB": "DTB",
}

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

st.title("✈️ Flight Monitor V2")
st.caption("One Way | Nonstop | Economy | 1 Dewasa")

if not API_KEY:
    st.error(
        "API key SerpApi tidak ditemukan. Tambahkan "
        "`SERPAPI_API_KEY` di Streamlit Cloud → App settings → Secrets, "
        "atau isi di file `.env` saat menjalankan lokal."
    )
    st.stop()

departure_airport = st.selectbox(
    "Bandara keberangkatan",
    options=list(AIRPORTS),
    index=0,
    format_func=lambda code: f"{AIRPORTS[code]} ({code})",
)
arrival_airport = st.selectbox(
    "Bandara tujuan",
    options=list(AIRPORTS),
    index=3,
    format_func=lambda code: f"{AIRPORTS[code]} ({code})",
)

if departure_airport == arrival_airport:
    st.warning("Bandara keberangkatan dan tujuan harus berbeda.")
    st.stop()

st.subheader(
    f"{AIRPORTS[departure_airport]} ({departure_airport}) → "
    f"{AIRPORTS[arrival_airport]} ({arrival_airport})"
)

today = date.today()
default_start = max(date(2026, 12, 19), today)
default_end = default_start + timedelta(days=8)
selected_range = st.date_input(
    "Rentang tanggal keberangkatan (maksimal 9 hari)",
    value=(default_start, default_end),
    min_value=today,
)

if (
    not isinstance(selected_range, tuple)
    or len(selected_range) != 2
    or selected_range[0] is None
    or selected_range[1] is None
):
    st.info("Pilih tanggal mulai dan tanggal akhir.")
    st.stop()

start_date, end_date = selected_range
if (end_date - start_date).days + 1 > 9:
    st.warning("Rentang tanggal maksimal 9 hari agar pemakaian API terkendali.")
    st.stop()

dates = [
    start_date + timedelta(days=offset)
    for offset in range((end_date - start_date).days + 1)
]
search_config = (departure_airport, arrival_airport, start_date, end_date)
if st.session_state.get("results_config") not in (None, search_config):
    st.session_state.pop("results", None)
    st.session_state.pop("results_config", None)
    st.session_state.pop("last_check", None)


def check_flights(travel_date, departure_id, arrival_id):

    params = {
        "engine": "google_flights",
        "departure_id": departure_id,
        "arrival_id": arrival_id,
        "outbound_date": travel_date.isoformat(),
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
                "date": travel_date,
                "error": data.get("error", "HTTP Error"),
                "flights": []
            }

        if data.get("search_metadata", {}).get("status") != "Success":
            return {
                "date": travel_date,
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

            if departure.get("id") != departure_id:
                continue

            if arrival.get("id") != arrival_id:
                continue

            results.append({
                "Maskapai": seg.get("airline", "-"),
                "Nomor": seg.get("flight_number", "-"),
                "Berangkat": departure.get("time", "")[-5:],
                "Tiba": arrival.get("time", "")[-5:],
                "Harga": flight.get("price")
            })

        return {
            "date": travel_date,
            "error": None,
            "flights": results
        }

    except (requests.RequestException, ValueError):
        return {
            "date": travel_date,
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

    with ThreadPoolExecutor(max_workers=3) as executor:
        for index, result in enumerate(
            executor.map(
                check_flights,
                dates,
                [departure_airport] * len(dates),
                [arrival_airport] * len(dates),
            )
        ):
            results.append(result)
            progress.progress((index + 1) / len(dates))

    st.session_state["results"] = results
    st.session_state["results_config"] = search_config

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
        f"{dates_available}/{len(results)}"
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

        flight_date = result["date"]
        flights = result["flights"]

        priced = [
            f for f in flights
            if valid_price(f["Harga"])
        ]

        st.subheader(flight_date.strftime("%d-%m-%Y"))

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
            f"?ap={TRAVELOKA_AIRPORTS[departure_airport]}."
            f"{TRAVELOKA_AIRPORTS[arrival_airport]}"
            f"&dt={flight_date.strftime('%d-%m-%Y')}.NA"
            "&ps=1.0.0&sc=ECONOMY"
        )

        st.link_button("Cek di Traveloka", url)

        st.divider()

    st.caption(
        "Sumber: Google Flights via SerpApi. "
        "Jadwal tanpa harga bukan bukti tiket tersedia. "
        "Konfirmasi akhir melalui maskapai atau agen tiket."
    )
