#include "HX711.h"

#define MILK_DT     2
#define MILK_SCK    3

#define BATTER_DT   4
#define BATTER_SCK  5

#define VEGGIES_DT   6
#define VEGGIES_SCK  7

#define BATTER_GAS_PIN   A0
#define VEGGIES_GAS_PIN  A1

#define TEMP_PIN A2

const float MILK_PACKET_WEIGHT_G   = 500.0;
const float BATTER_PACKET_WEIGHT_G = 1000.0;

const float MILK_CALIBRATION_FACTOR    = 420.0;
const float BATTER_CALIBRATION_FACTOR  = 420.0;
const float VEGGIES_CALIBRATION_FACTOR = 420.0;

HX711 milkScale;
HX711 batterScale;
HX711 veggiesScale;

void setup() {
  Serial.begin(9600);

  milkScale.begin(MILK_DT, MILK_SCK);
  batterScale.begin(BATTER_DT, BATTER_SCK);
  veggiesScale.begin(VEGGIES_DT, VEGGIES_SCK);

  milkScale.set_scale(MILK_CALIBRATION_FACTOR);
  batterScale.set_scale(BATTER_CALIBRATION_FACTOR);
  veggiesScale.set_scale(VEGGIES_CALIBRATION_FACTOR);

  milkScale.tare();
  batterScale.tare();
  veggiesScale.tare();
}

float readGasPPM(int pin) {
  int raw = analogRead(pin);
  float ppm = map(raw, 0, 1023, 50, 600);
  return ppm;
}

float readTemperatureC() {
  int raw = analogRead(TEMP_PIN);
  float voltage = raw * (5.0 / 1023.0);
  float tempC = voltage * 100.0;
  return tempC;
}

void loop() {
  float milkGrams    = milkScale.get_units(5);
  float batterGrams   = batterScale.get_units(5);
  float veggiesGrams  = veggiesScale.get_units(5);

  float milkQty    = milkGrams / MILK_PACKET_WEIGHT_G;
  float batterQty  = batterGrams / BATTER_PACKET_WEIGHT_G;
  float veggiesQty = veggiesGrams / 1000.0;

  if (milkQty < 0)    milkQty = 0;
  if (batterQty < 0)  batterQty = 0;
  if (veggiesQty < 0) veggiesQty = 0;

  float batterGas   = readGasPPM(BATTER_GAS_PIN);
  float veggiesGas  = readGasPPM(VEGGIES_GAS_PIN);
  float tempC       = readTemperatureC();

  Serial.print(milkQty, 1);
  Serial.print(",");
  Serial.print(batterQty, 1);
  Serial.print(",");
  Serial.print(veggiesQty, 2);
  Serial.print(",");
  Serial.print(batterGas, 1);
  Serial.print(",");
  Serial.print(veggiesGas, 1);
  Serial.print(",");
  Serial.println(tempC, 1);

  delay(2000);
}
