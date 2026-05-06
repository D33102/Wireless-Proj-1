# Smart Melon Greenhouse Monitoring System

An intelligent IoT-based greenhouse monitoring system for Japanese Premium Melon cultivation. This system provides real-time environmental monitoring, AI-powered agricultural insights, and growth-phase-specific recommendations.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                        GREENHOUSE ENVIRONMENT                       │
│  ┌────────┐  ┌────────┐  ┌────────┐  ┌────────┐  ┌────────┐         │
│  │  DHT11 │  │  LDR   │  │ Soil   │  │   EC   │  │ Other  │         │
│  │ Temp/  │  │ Light  │  │Moisture│  │Sensor  │  │Sensors │         │
│  │Humidity│  │ Sensor │  │ Sensor │  │        │  │        │         │
│  └───┬────┘  └───┬────┘  └───┬────┘  └───┬────┘  └───┬────┘         │
│      │           │           │           │           │              │
│      └───────────┴───────────┴───────────┴───────────┘              │
│                              │                                      │
│                    ┌─────────▼──────────┐                           │
│                    │  Arduino Uno/Nano  │                           │
│                    │  (arduino.ino)     │                           │
│                    │  - Reads sensors   │                           │
│                    │  - Formats JSON    │                           │
│                    │  - Serial output   │                           │
│                    └─────────┬──────────┘                           │
└──────────────────────────────┼───────────────────────────────────────┘
                               │
                               │ USB Serial (9600 baud)
                               │
┌──────────────────────────────▼───────────────────────────────────────┐
│                     RASPBERRY PI / GATEWAY                           │
│                                                                      │
│  ┌──────────────────────────────────────────────────────────────┐    │
│  │  pi.py (Optional Serial Reader)                              │    │
│  │  - Reads from /dev/ttyUSB0                                   │    │
│  │  - Decodes JSON from Arduino                                 │    │
│  │  - For testing/debugging                                     │    │
│  └──────────────────────────────────────────────────────────────┘    │
│                                                                      │
│  ┌──────────────────────────────────────────────────────────────┐    │
│  │  mqtt_listener.py (MQTT Client & Data Ingestion)             │    │
│  │  - Subscribes to MQTT topic                                  │    │
│  │  - Receives sensor data via MQTT                             │    │
│  │  - Stores data in InfluxDB                                   │    │
│  │  - Thread-safe data sharing                                  │    │
│  └─────────────────┬────────────────────────────────────────────┘    │
│                    │                                                 │
│                    │ Thread communication                            │
│                    │                                                 │
│  ┌─────────────────▼────────────────────────────────────────────┐    │
│  │  main.py (Streamlit Dashboard)                               │    │ 
│  │  - Real-time visualization                                   │    │
│  │  - Growth phase tracking                                     │    │
│  │  - Health status assessment                                  │    │
│  │  - AI-powered recommendations (OpenAI GPT-4o-mini)           │    │
│  └──────────────────────────────────────────────────────────────┘    │
└───────────────────────────────────────────────────────────────────────┘
           │                              │
           │                              │
           ▼                              ▼
  ┌─────────────────┐          ┌─────────────────┐
  │  InfluxDB       │          │  OpenAI API     │
  │  Time-series DB │          │  GPT-4o-mini    │
  │  - Port 8086    │          │  - AI Insights  │
  └─────────────────┘          └─────────────────┘
           │
           ▼
  ┌─────────────────┐          ┌─────────────────┐
  │ MQTT Broker     │          │  User Interface │
  │ broker.hivemq   │          │  Web Browser    │
  │ Topic: wireless/│          │  - Dashboard    │
  │ ymuch/project   │          │  - Metrics      │
  └─────────────────┘          │  - Alerts       │
                               └─────────────────┘
```

---

## System Components

### 1. Hardware Layer (Arduino)
**File:** `arduino.ino`

**Components:**
- **DHT11 Sensor (Pin 4):** Temperature and humidity measurement
- **LDR Sensor (A0):** Light intensity detection
- **Soil Moisture Sensor (A1):** Soil water content
- **EC Sensor (A2):** Electrical conductivity (nutrient levels)

**Functionality:**
- Reads sensor data every 2 seconds
- Formats data as JSON
- Sends via Serial at 9600 baud

**Data Format:**
```json
{
  "ldr": 45,
  "temp": 26.5,
  "humidity": 68.0,
  "soil": 120,
  "ec": 512
}
```

### 2. Communication Layer (MQTT)
**Broker:** HiveMQ Public Broker (`broker.hivemq.com:1883`)  
**Topic:** `wireless/ymuch/project`

**Purpose:**
- Decouples sensor data collection from processing
- Enables remote monitoring
- Supports multiple subscribers

### 3. Data Processing Layer
**File:** `mqtt_listener.py`

**Responsibilities:**
- Connects to MQTT broker
- Subscribes to sensor data topic
- Parses incoming JSON messages
- Stores data in InfluxDB time-series database
- Provides thread-safe data access to dashboard

**Key Features:**
- Thread-safe data locking mechanism
- Automatic reconnection handling
- Real-time data buffering

### 4. Presentation Layer
**File:** `main.py` (Streamlit Application)

**Core Features:**
- **Real-time Dashboard:** Live sensor data visualization
- **Growth Phase Tracking:** 5-stage melon growth monitoring
- **Stage-specific Thresholds:** Dynamic optimal ranges
- **Health Assessment:** Multi-parameter plant health scoring
- **AI Assistant:** Automated agronomic recommendations
- **Visual Feedback:** Color-coded status indicators

**Growth Phases:**
1. Germination (0-7 days)
2. Vegetative Growth (8-25 days)
3. Flowering & Pollination (26-40 days)
4. Fruit Set & Early Development (41-55 days)
5. Fruit Maturation (56+ days)

**AI Integration:**
- Uses OpenAI GPT-4o-mini model
- Cooldown period: 5 minutes
- Context-aware recommendations based on growth phase

### 5. Storage Layer
**Database:** InfluxDB (Port 8086)

**Schema:**
```
Measurement: sensors
Fields:
  - temp (float)
  - humidity (float)
  - soil (int)
  - ec (float)
  - ldr (int)
Timestamp: UTC
```

### 6. Debugging Tool
**File:** `pi.py`

**Purpose:**
- Direct serial communication testing
- Arduino output verification
- Development/debugging aid

---

## Data Flow

1. **Sensor Reading**
   - Arduino reads analog/digital sensor values
   - Data collected every 2 seconds

2. **Data Serialization**
   - Arduino formats data as JSON
   - Sends via Serial USB connection

3. **Data Transmission**
   - Gateway (Raspberry Pi) receives serial data
   - Publishes to MQTT broker

4. **Data Ingestion**
   - `mqtt_listener.py` receives MQTT messages
   - Validates and parses JSON
   - Writes to InfluxDB
   - Updates in-memory buffer

5. **Data Visualization**
   - `main.py` reads from shared memory buffer
   - Calculates derived metrics (EC, soil %)
   - Determines optimal ranges based on growth phase
   - Displays real-time metrics

6. **AI Analysis** (on abnormal conditions)
   - Checks health status
   - If issues detected, sends context to OpenAI API
   - Receives actionable recommendations
   - Displays to user with cooldown timer

---

## Technology Stack

### Hardware
- Arduino Uno/Nano
- DHT11 Temperature/Humidity Sensor
- LDR (Light Dependent Resistor)
- Soil Moisture Sensor
- EC (Electrical Conductivity) Sensor

### Software
- **Python 3.x**
- **Streamlit** - Web dashboard framework
- **paho-mqtt** - MQTT client library
- **InfluxDB** - Time-series database
- **OpenAI API** - AI recommendations
- **pyserial** - Serial communication

### Services
- **HiveMQ** - Public MQTT broker
- **OpenAI GPT-4o-mini** - AI model

---

## Installation & Setup

### Prerequisites
```bash
# Install Python dependencies
pip install streamlit paho-mqtt influxdb openai pyserial

# Install InfluxDB
# macOS:
brew install influxdb@1
brew services start influxdb@1

# Linux:
sudo apt-get install influxdb
sudo systemctl start influxdb
```

### Database Setup
```bash
# Create InfluxDB database
influx
> CREATE DATABASE iot
> EXIT
```

### Configuration

1. **Arduino Setup:**
   - Upload `arduino.ino` to your Arduino board
   - Connect sensors to specified pins
   - Note the USB port (e.g., `/dev/ttyUSB0`)

2. **MQTT Configuration:**
   - Default broker: `broker.hivemq.com`
   - Topic: `wireless/ymuch/project`
   - Modify in `mqtt_listener.py` if needed

3. **OpenAI API:**
   - Set environment variable: `export OPENAI_API_KEY="your-key-here"`
   - Or configure in your shell profile

### Running the System

1. **Start MQTT Listener:**
   ```bash
   python mqtt_listener.py
   ```

2. **Launch Dashboard:**
   ```bash
   streamlit run main.py
   ```

3. **Access Interface:**
   - Open browser to `http://localhost:8501`

---

## File Structure

```
Wireless-Proj-1-main/
├── arduino.ino          # Arduino sensor reading code
├── main.py              # Streamlit dashboard application
├── mqtt_listener.py     # MQTT client & InfluxDB writer
├── pi.py                # Serial debugging tool
├── .gitignore          # Git ignore rules
├── res/                # Visual assets
│   ├── seed.png        # Germination phase image
│   ├── vegetative.png  # Vegetative growth image
│   ├── flowering.png   # Flowering phase image
│   ├── fruit.png       # Fruit development image
│   └── mature.png      # Maturation phase image
└── README.md           # This file
```

---

## Key Features

### Real-time Monitoring
- Live sensor data updates every 5 seconds
- Color-coded status indicators (Green/Blue/Red)
- Historical data storage in InfluxDB

### Intelligent Thresholds
- Growth-phase-specific optimal ranges
- Dynamic threshold adjustments
- Multi-parameter health assessment

### AI-Powered Insights
- Contextual agronomic recommendations
- Considers plant age and growth stage
- Rate-limited to prevent API abuse (5-minute cooldown)

### User-Friendly Interface
- Visual growth phase representation
- Plant age calculator
- Clear metric cards with status
- Actionable alerts and recommendations

---

## Sensor Calibration

### Soil Moisture
```python
SOIL_WET = 10    # Sensor value in water
SOIL_DRY = 290   # Sensor value in air
# Percentage = inverse linear mapping
```

### EC (Electrical Conductivity)
```python
# Convert raw ADC to voltage
EC_voltage = (raw_value / 1023) * 5.0
# Units: mS/cm
```

### Temperature & Humidity
- DHT11 provides calibrated values
- Range: 0-50°C, 20-90% RH

### Light (LDR)
- Raw ADC values (0-1023)
- Higher values = more light

---

## Growth Phase Thresholds

| Phase | Temp (°C) | Humidity (%) | Soil (%) | EC (mS/cm) | Light |
|-------|-----------|--------------|----------|------------|-------|
| Germination | 26-30 | 70-80 | 60-80 | 1.2-1.6 | 30-50 |
| Vegetative | 24-28 | 60-75 | 50-70 | 1.6-2.2 | 35-55 |
| Flowering | 24-27 | 60-70 | 45-65 | 2.0-2.4 | 40-60 |
| Fruit Set | 25-30 | 60-70 | 50-70 | 2.2-2.6 | 40-65 |
| Maturation | 26-30 | 55-65 | 40-60 | 2.4-2.8 | 45-70 |

---

## Troubleshooting

### No MQTT Data
- Check broker connectivity
- Verify topic name
- Ensure Arduino is publishing data

### Serial Connection Issues
- Verify USB port: `ls /dev/tty*`
- Check baud rate (9600)
- Ensure correct permissions: `sudo chmod 666 /dev/ttyUSB0`

### InfluxDB Connection Failed
- Confirm InfluxDB is running: `sudo systemctl status influxdb`
- Verify database exists: `influx -execute "SHOW DATABASES"`

### AI Recommendations Not Appearing
- Check OpenAI API key configuration
- Verify plant status is not "HEALTHY"
- Wait for cooldown period (5 minutes) to expire