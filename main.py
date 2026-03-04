import streamlit as st
import threading
import time
from datetime import date
from openai import OpenAI
import mqtt_listener
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
AI_COOLDOWN = 300

# PAGE SETUP
st.set_page_config(page_title="Smart Melon AI Dashboard", layout="wide")
st.title("🍈 Japanese Premium Melon – Intelligent Greenhouse Dashboard")

st.markdown("""
<style>
.metric-card {
    padding: 20px;
    border-radius: 15px;
    text-align: center;
    font-weight: bold;
    font-size: 20px;
}
.green {
    background-color: #e6f4ea;
    color: #1e7f3e;
}
.red {
    background-color: #fdecea;
    color: #b71c1c;
}
.blue {
    background-color: #e3f2fd;
    color: #0d47a1;
}
</style>
""", unsafe_allow_html=True)

ai_client = OpenAI()

# SESSION STATE
if "last_ai_call" not in st.session_state:
    st.session_state.last_ai_call = 0
    st.session_state.last_advice = "No AI analysis yet."
    st.session_state.mqtt_started = False

if not st.session_state.mqtt_started:
    threading.Thread(target=mqtt_listener.start, daemon=True).start()
    st.session_state.mqtt_started = True

# SIDEBAR - PLANT INFO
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

def get_growth_image(phase):

    if phase == "🌱 Germination":
        return os.path.join(BASE_DIR, "res", "seed.png")

    elif phase == "🌿 Vegetative Growth":
        return os.path.join(BASE_DIR, "res", "vegetative.png")

    elif phase == "🌸 Flowering & Pollination":
        return os.path.join(BASE_DIR, "res", "flowering.png")

    elif phase == "🍈 Fruit Set & Early Development":
        return os.path.join(BASE_DIR, "res", "fruit.png")

    else:
        return os.path.join(BASE_DIR, "res", "mature.png")
    
growth_phase = get_growth_phase(plant_age)
st.sidebar.markdown(f"**Growth Phase:** {growth_phase}")

growth_image = get_growth_image(growth_phase)

st.sidebar.image(
    growth_image,
    caption=growth_phase,
    width=200
)

# STAGE-BASED THRESHOLDS
def get_stage_thresholds(phase):

    if phase == "🌱 Germination":
        return {"TEMP": (26, 30), "HUM": (70, 80),
                "SOIL": (60, 80), "EC": (1.2, 1.6),
                "LIGHT": (30, 50)}

    elif phase == "🌿 Vegetative Growth":
        return {"TEMP": (24, 28), "HUM": (60, 75),
                "SOIL": (50, 70), "EC": (1.6, 2.2),
                "LIGHT": (35, 55)}

    elif phase == "🌸 Flowering & Pollination":
        return {"TEMP": (24, 27), "HUM": (60, 70),
                "SOIL": (45, 65), "EC": (2.0, 2.4),
                "LIGHT": (40, 60)}

    elif phase == "🍈 Fruit Set & Early Development":
        return {"TEMP": (25, 30), "HUM": (60, 70),
                "SOIL": (50, 70), "EC": (2.2, 2.6),
                "LIGHT": (40, 65)}

    else:  # 🍬 Fruit Maturation
        return {"TEMP": (26, 30), "HUM": (55, 65),
                "SOIL": (40, 60), "EC": (2.4, 2.8),
                "LIGHT": (45, 70)}

thresholds = get_stage_thresholds(growth_phase)

# SOIL CALIBRATION
SOIL_WET = 10
SOIL_DRY = 290

# HELPER FUNCTIONS
def convert_ec(raw_ec):
    return (raw_ec / 1023) * 5.0

def soil_percentage(raw):
    percent = (float)( (raw - SOIL_WET) * 100) / (float) (SOIL_DRY - SOIL_WET) 
    percent = max(0, min(100, percent))
    return 100 - percent

def get_status(value, min_val, max_val):
    if value < min_val:
        return "LOW"
    elif value > max_val:
        return "HIGH"
    else:
        return "OPTIMAL"

def status_class(status):
    if status == "OPTIMAL":
        return "green"
    elif status == "HIGH":
        return "red"
    else:
        return "blue"

def metric_card(label, value, status):
    css_class = status_class(status)
    st.markdown(f"""
    <div class="metric-card {css_class}">
        <div>{label}</div>
        <div style="font-size:28px;">{value}</div>
        <div style="font-size:16px;">{status}</div>
    </div>
    """, unsafe_allow_html=True)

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

def get_ai_insight(data, ec_ms, soil_pct):

    prompt = f"""
    We are growing Japanese Premium Melon.

    Plant age: {plant_age} days
    Growth phase: {growth_phase}

    Optimal ranges:
    Temp {thresholds['TEMP'][0]}–{thresholds['TEMP'][1]} °C
    Hum {thresholds['HUM'][0]}–{thresholds['HUM'][1]} %
    Soil {thresholds['SOIL'][0]}–{thresholds['SOIL'][1]} %
    EC {thresholds['EC'][0]}–{thresholds['EC'][1]} mS/cm

    Current:
    Temp {data['temp']} °C
    Hum {data['humidity']} %
    Soil {soil_pct:.1f} %
    EC {ec_ms:.2f}
    Light {data['ldr']}

    Provide short practical agronomic advice (max 50 words).
    """

    response = ai_client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=120
    )

    return response.choices[0].message.content

# DASHBOARD DISPLAY
with mqtt_listener.data_lock:
    data = mqtt_listener.latest_data.copy()

# data = {"temp": 20.5, "humidity": 65, "soil": 120, "ec": 512, "ldr": 45}

if data:

    ec_ms = convert_ec(data["ec"])
    soil_pct = soil_percentage(data["soil"])

    temp_status = get_status(data["temp"], *thresholds["TEMP"])
    hum_status = get_status(data["humidity"], *thresholds["HUM"])
    soil_status = get_status(soil_pct, *thresholds["SOIL"])
    ec_status = get_status(ec_ms, *thresholds["EC"])
    light_status = get_status(data["ldr"], *thresholds["LIGHT"])

    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:
        metric_card("🌡 Temperature", f"{data['temp']} °C", temp_status)
    with col2:
        metric_card("💧 Humidity", f"{data['humidity']} %", hum_status)
    with col3:
        metric_card("🌱 Soil Moisture", f"{soil_pct:.1f} %", soil_status)
    with col4:
        metric_card("⚡ EC (mS/cm)", f"{ec_ms:.2f}", ec_status)
    with col5:
        metric_card("☀ Light (LDR)", data["ldr"], light_status)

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

    # Assistant Section
    st.subheader("Smart Farmer Assistant!")

    if needs_ai(plant_status):

        current_time = time.time()

        if current_time - st.session_state.last_ai_call > AI_COOLDOWN:
            with st.spinner("Analyzing greenhouse conditions..."):
                advice = get_ai_insight(data, ec_ms, soil_pct)
            st.session_state.last_advice = advice
            st.session_state.last_ai_call = current_time

        st.info(st.session_state.last_advice)

    else:
        st.success("Conditions are optimal. No intervention needed.")

else:
    st.warning("Waiting for MQTT sensor data...")

st.caption("Live MQTT Monitoring | Japanese Premium Melon Smart System")

time.sleep(5)
st.rerun()