import serial
import json
import time

ser = serial.Serial('/dev/ttyUSB0', 9600, timeout=1)
ser.flushInput()

print("Listening for JSON from Arduino...\n")

while True:
    try:
        ser_bytes = ser.readline()
        decoded_bytes = ser_bytes.decode("utf-8").strip()

        if decoded_bytes: 
            print("Raw:", decoded_bytes)

            data = json.loads(decoded_bytes)

            ldr = data["ldr"]
            temp = data["temp"]
            humidity = data["humidity"]
            soil = data["soil"]
            ec = data["ec"]

            print("Parsed Data:")
            print("  LDR:", ldr)
            print("  Temp:", temp)
            print("  Humidity:", humidity)
            print("  Soil:", soil)
            print("  EC:", ec)
            print("----------------------")

    except json.JSONDecodeError:
        print("Invalid JSON received")
    except Exception as e:
        print("Error:", e)