import streamlit as st
import threading
import time
from datetime import date
from openai import OpenAI
import mqtt_listener

TEMP_MIN, TEMP_MAX = 24, 30
HUM_MIN, HUM_MAX = 60, 75
SOIL_MIN, SOIL_MAX = 500, 800
EC_MIN, EC_MAX = 1.8, 2.8
LIGHT_MIN, LIGHT_MAX = 35, 55

AI_COOLDOWN = 300

st.set_page_config(page_title="Smart Melon AI Dashboard", layout="wide")
st.title("🍈 Japanese Premium Melon – Intelligent Greenhouse Dashboard")

ai_client = OpenAI()

if "last_ai_call" not in st.session_state:
    st.session_state.last_ai_call = 0
    st.session_state.last_advice = "No AI analysis yet."
    st.session_state.mqtt_started = False

# Start MQTT background thread
if not st.session_state.mqtt_started:
    threading.Thread(target=mqtt_listener.start, daemon=True).start()
    st.session_state.mqtt_started = True

st.sidebar.header("🌱 Plant Information")

birthdate = st.sidebar.date_input(
    "Plant Transplant Date",
    value=date(2026, 1, 1)
)

today = date.today()
plant_age = (today - birthdate).days
st.sidebar.markdown(f"**Plant Age:** {plant_age} days")

def get_growth_phase(days):
    if days <= 7:
        return "🌱 Germination"
    elif days <= 25:
        return "🌿 Vegetative Growth"
    elif days <= 40:
        return "🌸 Flowering & Pollination"
    elif days <= 55:
        return "🍈 Fruit Set & Early Development"
    else:
        return "🍬 Fruit Maturation"

growth_phase = get_growth_phase(plant_age)
st.sidebar.markdown(f"**Growth Phase:** {growth_phase}")

def convert_ec(raw_ec):
    return (raw_ec / 1023) * 5.0

def get_status(value, min_val, max_val):
    if value < min_val:
        return "LOW"
    elif value > max_val:
        return "HIGH"
    else:
        return "OPTIMAL"

def calculate_health(*statuses):
    abnormal = statuses.count("LOW") + statuses.count("HIGH")
    if abnormal == 0:
        return "🌿 HEALTHY", "success"
    elif abnormal <= 2:
        return "⚠ MODERATE STRESS", "warning"
    else:
        return "🚨 UNHEALTHY", "error"

def needs_ai(status):
    return status != "🌿 HEALTHY"

def get_ai_insight(data, ec_ms):
    prompt = f"""
    We are growing Japanese Premium Melon.

    Plant age: {plant_age} days
    Growth phase: {growth_phase}

    Current readings:
    Temperature: {data['temp']} °C
    Humidity: {data['humidity']} %
    Soil Moisture: {data['soil']}
    EC: {ec_ms:.2f} mS/cm
    Light: {data['ldr']}

    Provide short agronomic advice (max 50 words).
    """

    response = ai_client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=120
    )

    return response.choices[0].message.content

with mqtt_listener.data_lock:
    data = mqtt_listener.latest_data.copy()

if data:

    ec_ms = convert_ec(data["ec"])

    temp_status = get_status(data["temp"], TEMP_MIN, TEMP_MAX)
    hum_status = get_status(data["humidity"], HUM_MIN, HUM_MAX)
    soil_status = get_status(data["soil"], SOIL_MIN, SOIL_MAX)
    ec_status = get_status(ec_ms, EC_MIN, EC_MAX)
    light_status = get_status(data["ldr"], LIGHT_MIN, LIGHT_MAX)

    col1, col2, col3, col4, col5 = st.columns(5)

    col1.metric("🌡 Temperature (°C)", f"{data['temp']} °C", temp_status)
    col2.metric("💧 Humidity (%)", f"{data['humidity']} %", hum_status)
    col3.metric("🌱 Soil Moisture", data["soil"], soil_status)
    col4.metric("⚡ EC (mS/cm)", f"{ec_ms:.2f}", ec_status)
    col5.metric("☀ Light (LDR)", data["ldr"], light_status)

    plant_status, status_type = calculate_health(
        temp_status, hum_status, soil_status, ec_status, light_status
    )

    st.divider()
    st.subheader("🌿 Plant Health Status")

    if status_type == "success":
        st.success(plant_status)
    elif status_type == "warning":
        st.warning(plant_status)
    else:
        st.error(plant_status)

    if needs_ai(plant_status):
        current_time = time.time()

        if current_time - st.session_state.last_ai_call > AI_COOLDOWN:
            with st.spinner("Analyzing greenhouse conditions..."):
                advice = get_ai_insight(data, ec_ms)
            st.session_state.last_advice = advice
            st.session_state.last_ai_call = current_time

        st.subheader("Smart Farmer Assistant")
        st.info(st.session_state.last_advice)

else:
    st.warning("Waiting for MQTT sensor data...")

st.caption("Live MQTT Monitoring | Japanese Premium Melon Smart System")

time.sleep(5)
st.rerun()