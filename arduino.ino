#include <dht11.h>

#define DHT11PIN 4
#define LDRpin A0
#define SoilSensor A1
#define ECSensor A2

dht11 DHT11;

void setup() {
  Serial.begin(9600);
  randomSeed(analogRead(0)); // Seed for better randomness
  Serial.println("System Initialized: Sending Random Data...");
}

void loop() {
  // -----LDR------ //
  // LDRValue = analogRead(LDRpin);
  // Serial.print("LDR: ");
  // Serial.println(LDRValue);

  // ----DHT11----- //
  // int chk = DHT11.read(DHT11PIN);
  
  // Serial.print("Humidity (%): ");
  // Serial.println((float)DHT11.humidity, 2);

  // Serial.print("Temperature  (C): ");
  // Serial.println((float)DHT11.temperature, 2);


  // Mock sensor values (replace with real sensor readings)
  int ldr = analogRead(LDRpin);
  int chk = DHT11.read(DHT11PIN);
  float temp = (float) DHT11.temperature;     
  float humidity = (float) DHT11.humidity;  
  int soil = analogRead(SoilSensor);
  float ec = analogRead(ECSensor); 

  // Build JSON
  Serial.print("{");
  Serial.print("\"ldr\":"); Serial.print(ldr); Serial.print(",");
  Serial.print("\"temp\":"); Serial.print(temp); Serial.print(",");
  Serial.print("\"humidity\":"); Serial.print(humidity); Serial.print(",");
  Serial.print("\"soil\":"); Serial.print(soil); Serial.print(",");
  Serial.print("\"ec\":"); Serial.print(ec);
  Serial.println("}");



  
  delay(2000); 
}