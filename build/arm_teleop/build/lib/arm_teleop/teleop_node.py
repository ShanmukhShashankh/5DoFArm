import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Joy, JointState
import math

# --- 1. Control Mappings ---
AXIS_J1_BASE = 0      # J1 (Base): Left Stick L/R
AXIS_J2_SHOULDER1 = 1 # J2 (Shoulder1): Left Stick U/D
AXIS_J3_SHOULDER2 = 3 # J3 (Shoulder2): Right Stick U/D
AXIS_J4_WRIST1 = 2    # J4 (Wrist1): Right Stick L/R

# J5 (Wrist2): Triggers
AXIS_J5_DEC = 4       # L2 Trigger
AXIS_J5_INC = 5       # R2 Trigger

# J6 (Gripper)
BTN_J6_OPEN = 9       # Open
BTN_J6_CLOSE = 10     # Close

# --- 2. Mode Switch ---
BUTTON_MODE_SWITCH = 4 # L1 Bumper

# --- 3. Tuning ---
JOY_DEADBAND = 0.15   # Ignore joystick noise
SPEED_FACTOR = 0.01   # How fast the arm moves

# Clamp helper
def clamp(val, min_val, max_val):
    return max(min_val, min(max_val, val))

class ArmTeleopNode(Node):
    def __init__(self):
        super().__init__('arm_teleop_node')
        
        self.joint_limits = [ # 6-DOF
            (0.0, 3.14), (0.0, 3.14), (0.0, 3.14),
            (0.0, 3.14), (0.0, 3.14), (0.0, 3.14)
        ]
        self.joint_angles = [math.pi / 2.0] * 6
        
        self.joystick_mode = 0  # 0 = Base/Wrist (J1,J4), 1 = Shoulders (J2,J3)
        self.last_mode_button_state = 0
        
        self.last_joy_msg = Joy()
        self.joy_sub = self.create_subscription(Joy, 'joy', self.joy_callback, 10)
        self.cmd_pub = self.create_publisher(JointState, 'joint_commands', 10)
        self.publish_timer = self.create_timer(0.02, self.publish_commands) # 50Hz
        self.get_logger().info('Arm Teleop Node running with Mode Switching.')

    def apply_deadband(self, val):
        if abs(val) < JOY_DEADBAND:
            return 0.0
        return val

    def joy_callback(self, msg):
        self.last_joy_msg = msg
        try:
            current_button_state = msg.buttons[BUTTON_MODE_SWITCH]
            if current_button_state == 1 and self.last_mode_button_state == 0:
                self.joystick_mode = 1 - self.joystick_mode
                if self.joystick_mode == 0:
                    self.get_logger().info('Mode 0 Active: Controlling Base (J1) & Wrist1 (J4)')
                else:
                    self.get_logger().info('Mode 1 Active: Controlling Shoulders (J2, J3)')
            self.last_mode_button_state = current_button_state
        except IndexError:
            pass 

    def publish_commands(self):
        if not self.last_joy_msg.axes or not self.last_joy_msg.buttons:
            return 

        try:
            vels = [0.0] * 6
            
            # --- 4. Apply Mode Logic ---
            if self.joystick_mode == 0:
                # Mode 0: Control Base (J1) & Wrist1 (J4)
                j1_vel = self.apply_deadband(self.last_joy_msg.axes[AXIS_J1_BASE])
                j4_vel = self.apply_deadband(self.last_joy_msg.axes[AXIS_J4_WRIST1])
                vels[0] = j1_vel * -SPEED_FACTOR 
                vels[3] = j4_vel * -SPEED_FACTOR 
            else:
                # Mode 1: Control Shoulders (J2, J3)
                j2_vel = self.apply_deadband(self.last_joy_msg.axes[AXIS_J2_SHOULDER1])
                j3_vel = self.apply_deadband(self.last_joy_msg.axes[AXIS_J3_SHOULDER2])
                vels[1] = j2_vel * SPEED_FACTOR
                # --- FIX: Invert Shoulder 2 (J3) ---
                vels[2] = j3_vel * -SPEED_FACTOR 
                # ------------------------------------

            # --- 5. Always-On Controls (J5, J6) ---
            
            # J5 (Wrist2): Triggers
            tr_dec = self.last_joy_msg.axes[AXIS_J5_DEC]  # L2
            tr_inc = self.last_joy_msg.axes[AXIS_J5_INC]  # R2
            
            vel_dec = (1.0 - tr_dec) / 2.0
            vel_inc = (1.0 - tr_inc) / 2.0
            
            # --- FIX: Invert Triggers (J5) ---
            # (R2 now decreases, L2 now increases)
            vels[4] = (vel_dec * SPEED_FACTOR) - (vel_inc * SPEED_FACTOR)
            # ---------------------------------

            # J6 (Gripper): Buttons
            if self.last_joy_msg.buttons[BTN_J6_OPEN]:
                vels[5] = SPEED_FACTOR  # Open
            elif self.last_joy_msg.buttons[BTN_J6_CLOSE]:
                vels[5] = -SPEED_FACTOR # Close
                
        except IndexError:
            self.get_logger().warn_once('Joy mapping is incorrect. Check your axis/button IDs.')
            return

        # --- 6. Update and Publish ---
        for i in range(6):
            if vels[i] != 0.0:
                new_angle = self.joint_angles[i] + vels[i]
                self.joint_angles[i] = clamp(new_angle, self.joint_limits[i][0], self.joint_limits[i][1])

        js_msg = JointState()
        js_msg.header.stamp = self.get_clock().now().to_msg()
        js_msg.name = ['j1_base', 'j2_shoulder1', 'j3_shoulder2', 'j4_wrist1', 'j5_wrist2', 'j6_gripper']
        js_msg.position = self.joint_angles
        self.cmd_pub.publish(js_msg)

# --- Main function ---
def main(args=None):
    rclpy.init(args=args)
    node = ArmTeleopNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclcyp.shutdown()

if __name__ == '__main__':
    main()
