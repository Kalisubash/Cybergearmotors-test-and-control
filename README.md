# Cybergearmotors-test-and-control
This repository contains a fully asynchronous Python controller for 4 CyberGear motors using a USB-CAN adaptor on a Raspberry Pi / Linux system, controlled by a Logitech Wireless Gamepad F710.

The script supports:

✔ Real-time async CAN communication
✔ Auto-detection of /dev/ttyACM* CyberGear ports
✔ Position control mode with torque & speed limits
✔ Refresh & retry system for unreliable CAN packets
✔ Simultaneous movement of all 4 motors
✔ D-PAD button control
✔ Emergency stop + Safe shutdown
✔ Debounce + Rate-limit logic
✔ Background executor threads for non-blocking CAN

📌 Features
🎮 Logitech Gamepad Controls
Button	Action
D-Pad UP	Move +15°
D-Pad DOWN	Move −15°
D-Pad LEFT	Jump to +45°
D-Pad RIGHT	Return to neutral (0°)
⚙️ System Requirements

Python 3.8 or above

Raspberry Pi / Linux PC

USB-CAN Adapter (SLCAN mode)

4× DM6006 CyberGear servo motors

Logitech F710 Wireless Gamepad (X-Input mode recommended)

📚 Required Python Libraries

Install everything using:

sudo apt update
sudo apt install python3-pip python3-setuptools
pip3 install python-can inputs

Libraries used inside the project:
Library	Purpose
python-can	CAN bus communication
inputs	Read gamepad events
asyncio	Asynchronous event handling (built-in, no install needed)
struct	Byte packing/unpacking
glob, os	Port auto-detection
ThreadPoolExecutor	Run CAN I/O in background threads
🔌 Wiring / Hardware Notes
CyberGear Motor Wiring (CAN Bus)
Motor Pin	Connect To
CANH	USB-CAN CANH
CANL	USB-CAN CANL
VCC	24V positive
GND	24V ground + USB-CAN ground
USB-CAN Adapter Setup

Set SLCAN interface:
sudo slcand -o -s8 -t hw /dev/ttyACM0 can0
sudo ifconfig can0 up

Termination Resistors
CAN Bus requires 120Ω at:


Check the small DIP-switch on CyberGear.
🔍 Auto USB Port Detection

The script automatically detects:
/dev/CyberGearUSB (if udev rule created)
Falls back to /dev/ttyACM*
Uses the last ACM port if multiple exist
This makes the code plug-and-play.

🚀 How to Run
1. Plug in:
USB-CAN converter
4 CyberGear motors
Logitech F710 in X-Input Mode (X switch)






Major Components:
1. CyberGearMotor Class
Handles:
CAN connection
Async sending with retries
Speed & torque limiting
Position control mode
Emergency stop
Auto-refresh state
Buffer clearing
Multi-motor concurrency
Uses extended CAN IDs:
| CMD (8 bits) | MASTER ID (16 bits) | MOTOR ID (8 bits) |

2. Initialization
await initialize_motors()
Performs:
Enable motors
Reset position to zero
Set position control mode
Set default torque/speed limits

3. Gamepad Handler

Runs continuously:
Reads gamepad events in async executor
Debounces repeated events
Moves motors in groups:
Motor 1 & 2 → forward
Motor 3 & 4 → reverse
This allows mirror / symmetric movement.

4. Move Motors Simultaneously
await move_motors_simultaneously(...)

Sends commands to all 4 motors in parallel
Detects failures
Automatically resends commands
Ensures synchronized motion

5. Emergency Stop
Any failure triggers:
motor.emergency_stop_async()
motor.disable_motor_async()



🛠 Troubleshooting
❌ Gamepad Not Detected

Run:

sudo chmod 666 /dev/input/event*
lsinput

❌ USB-CAN Not Accessible

Run:

sudo chmod 666 /dev/ttyACM*

❌ Motors Not Moving

Check:

Power supply 24V 10A minimum

CANH ↔ CANH, CANL ↔ CANL GND-GND

120Ω termination enabled




https://github.com/Kalisubash/Cybergearmotors-test-and-control/blob/main/pi_Cybergearmotortest.py
--in this code we can run one xiaomi cybergear motor of can id 01 in position mode by 15 degree clockwise and anticlockwise. And you can use the ucb to can module like this https://github.com/Kalisubash/Cybergearmotors-test-and-control/blob/main/Cybergear%20USB%20to%20CAN.jpeg 

https://github.com/Kalisubash/Cybergearmotors-test-and-control/blob/main/pi_gamepad_4cybergearmotors.py   
--in this code we can run 4 xiaomi cybergear motors of can id 1,2,3 and 4 in position mode by 15 degree and also by 45 degree which can be control by logitech wireless gamepad F710. And you can use the usb to can module like this https://github.com/Kalisubash/Cybergearmotors-test-and-control/blob/main/Cybergear%20USB%20to%20CAN.jpeg  and If you are using more than one motors then you have to connect terminal resisor like this https://github.com/Kalisubash/Cybergearmotors-test-and-control/blob/main/how%20to%20connect%20terminal%20resistor.PNG

https://github.com/Kalisubash/Cybergearmotors-test-and-control/blob/main/pi_gamepad_sync_4cybergearmotors.py
--in this code we can run 4 xiaomi cybergear motors of can id 1,2,3 and 4 in position mode by 15 degree and also by 45 degree which can be control by logitech wireless gamepad F710 and also simultaneously. And you can use the usb to can module like this https://github.com/Kalisubash/Cybergearmotors-test-and-control/blob/main/Cybergear%20USB%20to%20CAN.jpeg  and If you are using more than one motors then you have to connect terminal resisor like this https://github.com/Kalisubash/Cybergearmotors-test-and-control/blob/main/how%20to%20connect%20terminal%20resistor.PNG 

https://github.com/Kalisubash/Cybergearmotors-test-and-control/blob/main/pi_gamepad_sync_autoportdetect_4cybergearmotors.py
--in this code we can run 4 xiaomi cybergear motors of can id 1,2,3 and 4 in position mode by 15 degree and also by 45 degree which can be control by logitech wireless gamepad F710 and also simultaneously. if you have multiple usb port then it can detect the cybergear usb port automatically. And you can use the usb to can module like this https://github.com/Kalisubash/Cybergearmotors-test-and-control/blob/main/Cybergear%20USB%20to%20CAN.jpeg  and If you are using more than one motors then you have to connect terminal resisor like this https://github.com/Kalisubash/Cybergearmotors-test-and-control/blob/main/how%20to%20connect%20terminal%20resistor.PNG 
