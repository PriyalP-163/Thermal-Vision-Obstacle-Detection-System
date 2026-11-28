/*
  Obstacle Detection FYP - Safe / Unsafe Zone LED Indicator
  Board: Arduino Uno
  
  Logic:
    - Receives '1' from Python YOLOv8: Object Detected -> Unsafe Zone -> Red LED ON, Green LED OFF
    - Receives '0' from Python YOLOv8: No Object Detected -> Safe Zone -> Green LED ON, Red LED OFF
*/

// Pin Configurations
const int RED_LED   = 8;   // Digital Pin 8 for Unsafe (Red) LED
const int GREEN_LED = 9;   // Digital Pin 9 for Safe (Green) LED

void setup() {
  Serial.begin(9600);      // Baud rate matching Python (9600)
  
  pinMode(RED_LED, OUTPUT);
  pinMode(GREEN_LED, OUTPUT);

  // Default initial state: Safe Zone (Green ON, Red OFF)
  digitalWrite(GREEN_LED, HIGH);
  digitalWrite(RED_LED, LOW);
}

void loop() {
  if (Serial.available() > 0) {
    char signal = Serial.read();

    if (signal == '1') {
      // Unsafe: Person detected
      digitalWrite(RED_LED, HIGH);
      digitalWrite(GREEN_LED, LOW);
    } 
    else if (signal == '0') {
      // Safe: No person detected
      digitalWrite(RED_LED, LOW);
      digitalWrite(GREEN_LED, HIGH);
    }
  }
}
