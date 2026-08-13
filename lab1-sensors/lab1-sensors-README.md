# Lab 1 — Introduction to Sensors and ADC with ESP32

Lab 1 was a research and understanding exercise rather than a standalone
coding deliverable — it establishes the theory and sensor groundwork that the
Lab 2 sketch (`../lab2-adc/MQTT_lab2/`) builds directly on top of. No separate
`.ino` file was produced for this lab; the concepts below were validated
practically once wired into Lab 2's code.

## Objectives

- Understand how analog and digital sensors work
- Read analog and digital values using ESP32 in Arduino IDE
- Understand ADC conversion on ESP32
- Interpret raw sensor data for environmental monitoring

## Core concepts researched

**Analog vs. digital sensors.** Analog sensors (e.g. the LDR) output a
continuous voltage that varies with the measured quantity. Digital sensors
(e.g. the DHT11) instead communicate discrete values over a defined protocol,
so the microcontroller reads a structured signal rather than a raw voltage
level.

**ESP32 ADC.** The ESP32 exposes multiple 12-bit ADC channels, meaning each
analog reading is resolved into one of 4096 discrete steps (0–4095) across a
0–3.3V input range. Two practical implications carried forward into later
labs:
- A raw ADC value only means something once you know what voltage range it's
  sampling and what physical quantity that range maps to (e.g. LDR resistance
  vs. light intensity is inversely related, not linear)
- Noisy or unstable analog signals need care — the voltage divider circuit
  used with the LDR exists specifically to convert its variable resistance
  into a measurable voltage the ADC can sample cleanly

**Sensors used across the project:**
| Sensor | Type | What it measures |
|---|---|---|
| DHT11 | Digital | Temperature and humidity |
| LDR (+ 10kΩ resistor, voltage divider) | Analog | Light intensity (resistance drops as light increases) |
| HC-SR04 Ultrasonic | Digital (timing-based) | Distance, via time-of-flight of a sound pulse |

## Circuit plan (implemented in Lab 2 onward)

- DHT11 → digital pin (D4)
- LDR + resistor voltage divider → analog pin (A0 / GPIO34)
- Ultrasonic: Trig → D5, Echo → D18

## Why no separate sketch here

Lab 1's deliverable was demonstrating understanding of *how* these sensors
and the ADC behave — sensor response under different conditions (covering the
LDR, moving a hand near the ultrasonic sensor, etc.) — rather than producing
a standalone integration. That practical wiring and code is where Lab 2
picks up, using the same pin assignments and sensor set defined here.
