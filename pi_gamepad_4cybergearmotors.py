
import can
import struct
import time
import math
from inputs import get_gamepad

class CyberGearMotor:
    def __init__(self, interface='slcan', channel='/dev/ttyACM1', bitrate=1000000):
        """
        Initialize CyberGear motor with USB-CAN adapter on Raspberry Pi
        """
        try:
            self.bus = can.interface.Bus(
                channel=channel,
                interface=interface,
                bitrate=bitrate,
                ttyBaudrate=115200
            )
            print(f"âœ“ Connected to {interface}:{channel} at {bitrate} bps")
        except Exception as e:
            raise Exception(f"Failed to connect to CAN bus: {e}")
        
        self.master_id = 0x00FD
        self.last_positions = {}  # Track last sent position for each motor
    
    def send_can_frame(self, cmd_id, motor_id, data, retry=3):
        """Send CAN frame with retry logic"""
        can_id = (cmd_id << 24) | (self.master_id << 8) | motor_id
        
        msg = can.Message(
            arbitration_id=can_id,
            data=data,
            is_extended_id=True
        )
        
        for attempt in range(retry):
            try:
                self.bus.send(msg)
                time.sleep(0.015)  # Increased delay between messages
                return True
            except Exception as e:
                if attempt == retry - 1:
                    print(f"Error sending CAN frame after {retry} attempts: {e}")
                    return False
                time.sleep(0.05)
        return False
    
    def clear_can_buffer(self):
        """Clear any pending CAN messages"""
        try:
            while True:
                msg = self.bus.recv(timeout=0.01)
                if msg is None:
                    break
        except:
            pass
    
    def enable_motor(self, motor_id):
        """Enable motor - Command ID: 0x03"""
        data = [0x00] * 8
        self.send_can_frame(0x03, motor_id, data)
        time.sleep(0.3)
        print(f"  âœ“ Motor {motor_id} enabled")
    
    def disable_motor(self, motor_id):
        """Disable motor - Command ID: 0x04"""
        data = [0x00] * 8
        self.send_can_frame(0x04, motor_id, data)
        time.sleep(0.3)
        print(f"  âœ“ Motor {motor_id} disabled")
    
    def stop_motor(self, motor_id):
        """Stop motor immediately"""
        data = [0x00] * 8
        self.send_can_frame(0x00, motor_id, data)
        time.sleep(0.1)
        print(f"  âœ“ Motor {motor_id} stopped")
    
    def reset_position(self, motor_id):
        """Reset position to zero - Command ID: 0x06"""
        data = [0x01] + [0x00] * 7
        self.send_can_frame(0x06, motor_id, data)
        self.last_positions[motor_id] = 0.0
        time.sleep(0.3)
        print(f"  âœ“ Motor {motor_id} position reset to zero")
    
    def set_position_control_mode(self, motor_id):
        """Set motor to position control mode"""
        data = [0x05, 0x70, 0x00, 0x00, 0x01, 0x00, 0x00, 0x00]
        self.send_can_frame(0x12, motor_id, data)
        time.sleep(0.2)
        print(f"  âœ“ Motor {motor_id} set to position control mode")
    
    def set_limit_speed(self, motor_id, speed_rad_s):
        """Set speed limit"""
        speed_bytes = struct.pack('<f', speed_rad_s)
        data = [0x17, 0x70, 0x00, 0x00] + list(speed_bytes)
        self.send_can_frame(0x12, motor_id, data)
        time.sleep(0.05)
    
    def set_limit_torque(self, motor_id, torque_nm):
        """Set torque limit"""
        torque_bytes = struct.pack('<f', torque_nm)
        data = [0x18, 0x70, 0x00, 0x00] + list(torque_bytes)
        self.send_can_frame(0x12, motor_id, data)
        time.sleep(0.05)
    
    def set_target_position(self, motor_id, radians):
        """Set target position - only send if different from last"""
        # Check if position has actually changed
        if motor_id in self.last_positions:
            if abs(self.last_positions[motor_id] - radians) < 0.001:
                return False  # Position hasn't changed significantly
        
        pos_bytes = struct.pack('<f', radians)
        data = [0x16, 0x70, 0x00, 0x00] + list(pos_bytes)
        success = self.send_can_frame(0x12, motor_id, data)
        
        if success:
            self.last_positions[motor_id] = radians
        
        time.sleep(0.05)
        return success
    
    def move_to_position(self, motor_id, radians, speed_rad_s=5.0, torque_nm=12.0, force=False):
        """
        Move motor to target position
        
        Args:
            force: If True, resend limits even if position is the same
        """
        # Check if we need to move
        if not force and motor_id in self.last_positions:
            if abs(self.last_positions[motor_id] - radians) < 0.001:
                return False
        
        # Set limits and position
        self.set_limit_torque(motor_id, torque_nm)
        self.set_limit_speed(motor_id, speed_rad_s)
        self.set_target_position(motor_id, radians)
        
        return True
    
    def move_to_degrees(self, motor_id, degrees, speed_rad_s=5.0, torque_nm=12.0, force=False):
        """Move motor to target position in degrees"""
        radians = math.radians(degrees)
        return self.move_to_position(motor_id, radians, speed_rad_s, torque_nm, force)
    
    def refresh_motor(self, motor_id, speed_rad_s=5.0, torque_nm=12.0):
        """Refresh motor state by resending current position with limits"""
        if motor_id in self.last_positions:
            current_rad = self.last_positions[motor_id]
            self.set_limit_torque(motor_id, torque_nm)
            self.set_limit_speed(motor_id, speed_rad_s)
            # Force resend of position
            pos_bytes = struct.pack('<f', current_rad)
            data = [0x16, 0x70, 0x00, 0x00] + list(pos_bytes)
            self.send_can_frame(0x12, motor_id, data)
    
    def emergency_stop(self, motor_id):
        """Emergency stop"""
        data = [0x00] * 8
        self.send_can_frame(0x00, motor_id, data)
        print(f"  âš  Motor {motor_id} EMERGENCY STOP")
    
    def close(self):
        """Close CAN connection"""
        if hasattr(self, 'bus'):
            self.bus.shutdown()
            print("âœ“ CAN connection closed")


def main():
    # Configuration
    INTERFACE = 'slcan'
    CHANNEL = '/dev/ttyACM1'
    
    MOTOR_IDS = [1, 2, 3, 4]
    FORWARD_MOTORS = [1, 2]
    REVERSE_MOTORS = [3, 4]
    
    SPEED = 2.0
    MAX_TORQUE = 12.0
    
    MIN_POSITION = 0
    MAX_POSITION = 45
    INCREMENT = 15
    
    REFRESH_INTERVAL = 2.0  # Refresh motor state every 2 seconds
    
    print("\n" + "="*60)
    print("CyberGear 4-Motor Controller - Enhanced Version")
    print("="*60)
    print(f"Interface: {INTERFACE}")
    print(f"Channel: {CHANNEL}")
    print(f"Forward Motors: {FORWARD_MOTORS}")
    print(f"Reverse Motors: {REVERSE_MOTORS}")
    print("\n" + "="*60)
    print("GAMEPAD CONTROLS:")
    print("  D-PAD UP    : +15Â°")
    print("  D-PAD DOWN  : -15Â°")
    print("  D-PAD LEFT  : Jump to +45Â°")
    print("  D-PAD RIGHT : Jump to 0Â° (neutral)")
    print("="*60 + "\n")
    
    motor = None
    current_position = 0
    last_hat0y = 0
    last_hat0x = 0
    last_refresh_time = time.time()
    
    try:
        motor = CyberGearMotor(interface=INTERFACE, channel=CHANNEL)
        
        print("\n[Initialization - Enabling Motors]")
        for motor_id in MOTOR_IDS:
            motor.enable_motor(motor_id)
        time.sleep(0.5)
        
        print("\n[Resetting Positions]")
        for motor_id in MOTOR_IDS:
            motor.reset_position(motor_id)
        time.sleep(0.5)
        
        print("\n[Setting Position Control Mode]")
        for motor_id in MOTOR_IDS:
            motor.set_position_control_mode(motor_id)
        time.sleep(0.5)
        
        # Set initial limits
        print("\n[Setting Initial Limits]")
        for motor_id in MOTOR_IDS:
            motor.set_limit_speed(motor_id, SPEED)
            motor.set_limit_torque(motor_id, MAX_TORQUE)
        
        print(f"\nâœ“ All motors initialized at {current_position}Â°")
        print("\n" + "="*60)
        print("Waiting for gamepad input... (Press Ctrl+C to exit)")
        print("="*60 + "\n")
        
        while True:
            try:
                # Periodic motor state refresh
                current_time = time.time()
                if current_time - last_refresh_time > REFRESH_INTERVAL:
                    print(f"\n[Auto-refresh] Refreshing motor states...")
                    for motor_id in MOTOR_IDS:
                        motor.refresh_motor(motor_id, SPEED, MAX_TORQUE)
                    last_refresh_time = current_time
                    motor.clear_can_buffer()  # Clear any accumulated messages
                
                events = get_gamepad()
                
                for event in events:
                    if event.code == 'ABS_HAT0Y':
                        # UP pressed
                        if event.state == -1 and last_hat0y != -1:
                            new_position = current_position + INCREMENT
                            
                            if new_position <= MAX_POSITION:
                                current_position = new_position
                                print(f"\n[D-PAD UP] Moving to {current_position}Â°")
                                
                                for motor_id in FORWARD_MOTORS:
                                    motor.move_to_degrees(motor_id, current_position, SPEED, MAX_TORQUE)
                                
                                for motor_id in REVERSE_MOTORS:
                                    motor.move_to_degrees(motor_id, -current_position, SPEED, MAX_TORQUE)
                                
                                print(f"  â†’ Motors moving...")
                            else:
                                print(f"\nâš  Already at maximum ({MAX_POSITION}Â°)")
                        
                        # DOWN pressed
                        elif event.state == 1 and last_hat0y != 1:
                            new_position = current_position - INCREMENT
                            
                            if new_position >= MIN_POSITION:
                                current_position = new_position
                                print(f"\n[D-PAD DOWN] Moving to {current_position}Â°")
                                
                                for motor_id in FORWARD_MOTORS:
                                    motor.move_to_degrees(motor_id, current_position, SPEED, MAX_TORQUE)
                                
                                for motor_id in REVERSE_MOTORS:
                                    motor.move_to_degrees(motor_id, -current_position, SPEED, MAX_TORQUE)
                                
                                print(f"  â†’ Motors moving...")
                            else:
                                print(f"\nâš  Already at minimum ({MIN_POSITION}Â°)")
                        
                        last_hat0y = event.state
                    
                    elif event.code == 'ABS_HAT0X':
                        # LEFT pressed
                        if event.state == -1 and last_hat0x != -1:
                            if current_position != MAX_POSITION:
                                current_position = MAX_POSITION
                                print(f"\n[D-PAD LEFT] Jumping to {current_position}Â°")
                                
                                for motor_id in FORWARD_MOTORS:
                                    motor.move_to_degrees(motor_id, current_position, SPEED, MAX_TORQUE)
                                
                                for motor_id in REVERSE_MOTORS:
                                    motor.move_to_degrees(motor_id, -current_position, SPEED, MAX_TORQUE)
                                
                                print(f"  â†’ Motors moving...")
                            else:
                                print(f"\nâš  Already at {MAX_POSITION}Â°")
                        
                        # RIGHT pressed
                        elif event.state == 1 and last_hat0x != 1:
                            if current_position != MIN_POSITION:
                                current_position = MIN_POSITION
                                print(f"\n[D-PAD RIGHT] Returning to neutral (0Â°)")
                                
                                for motor_id in MOTOR_IDS:
                                    motor.move_to_degrees(motor_id, 0, SPEED, MAX_TORQUE)
                                
                                print(f"  â†’ Motors moving to neutral...")
                            else:
                                print(f"\nâš  Already at {MIN_POSITION}Â°")
                        
                        last_hat0x = event.state
                
            except Exception as e:
                if "device" in str(e).lower():
                    print("\nâš  Gamepad disconnected.")
                    break
                else:
                    raise
        
    except KeyboardInterrupt:
        print("\n\nâš  Shutdown initiated by user")
        print("\n[Shutdown Sequence]")
        if motor:
            try:
                print("\n[Stopping Motors]")
                for motor_id in MOTOR_IDS:
                    motor.stop_motor(motor_id)
                time.sleep(0.3)
                
                print("\n[Disabling Motors]")
                for motor_id in MOTOR_IDS:
                    motor.disable_motor(motor_id)
                time.sleep(0.3)
                
                motor.close()
                print("\nâœ“ Shutdown completed successfully")
            except Exception as shutdown_error:
                print(f"âœ— Error during shutdown: {shutdown_error}")
        
    except Exception as e:
        print(f"\nâœ— Error: {e}")
        import traceback
        traceback.print_exc()
        if motor:
            try:
                print("\n[Emergency Stop]")
                for motor_id in MOTOR_IDS:
                    motor.emergency_stop(motor_id)
                    motor.disable_motor(motor_id)
            except:
                pass
    
    finally:
        print("\n" + "="*60)
        print("Program ended")
        print("="*60)


if __name__ == "__main__":
    main()
