#include <Arduino.h>
#include <ESP32Servo.h>

#define NUM_SERVOS 6
Servo servos[NUM_SERVOS];
// (Base, Shoulder1, Shoulder2, Wrist, GripperRot, GripperOC)
int servoPins[NUM_SERVOS] = {13, 12, 14, 27, 26, 25};

String ser_data;

void setup() {
    // RX2=GPIO 16, TX2=GPIO 17
    Serial2.begin(115200, SERIAL_8N1, 16, 17);
    
    ser_data.reserve(200); 

    Serial2.println("6-DoF Servo Controller Initialized.");

    ESP32PWM::allocateTimer(0);
    ESP32PWM::allocateTimer(1);
    ESP32PWM::allocateTimer(2);
    ESP32PWM::allocateTimer(3);

    for (int i = 0; i < NUM_SERVOS; i++) {
        servos[i].attach(servoPins[i]);
        servos[i].write(90); 
    }
}

void loop() {
    if (Serial2.available() > 0) {
        ser_data = Serial2.readStringUntil('\n');
        int front = ser_data.indexOf('<');
        int back = ser_data.indexOf('>');

        if (front != -1 && back != -1) {
            String data = ser_data.substring(front + 1, back);
            int jointIndex = 0;
            int lastComma = -1;
            
            for (int i = 0; i < data.length(); i++) {
                if (data.charAt(i) == ',') {
                    String angle = data.substring(lastComma + 1, i);
                    int angle = angle.toInt(); 
                    if (jointIndex < NUM_SERVOS) {
                        servos[jointIndex].write(angle);
                    }
                    jointIndex++;
                    lastComma = i;
                }
            }
            String angle = data.substring(lastComma + 1);
            int angle = angle.toInt();
            if (jointIndex < NUM_SERVOS) {
                servos[jointIndex].write(angle);
            }
        }
    }
    
    delay(5);
}