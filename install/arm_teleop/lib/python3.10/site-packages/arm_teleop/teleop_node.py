import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Joy, JointState
import math

# --- TUNING PARAMETERS ---
# You MUST update these indices based on your 'ros2 topic echo /joy' results
AXIS_JOINT1 = 0       # Base: Left Stick L/R
AXIS_JOINT2 = 1       # Shoulder: Left Stick U/D
AXIS_JOINT3 = 3       # Elbow: Right Stick U/D
AXIS_JOINT4 = 2       # Wrist: Right Stick L/R
BUTTON_JOINT5_C = 9   # Gripper Close: Left Bumper (LB)
BUTTON_JOINT5_O = 10   # Gripper Open: Right Bumper (RB)

# Speed factor for joint movement (radians per 20ms timer tick)
SPEED_FACTOR = 0.05
GRIPPER_SPEED = 0.02
# --- END TUNING ---

# Joint limits from your URDF
JOINT_LIMITS = {
    'joint1': (-3.14, 3.14),
    'joint2': (-0.92, 0.92),
    'joint3': (-1.4, -0.7),
    'joint4': (-3.14, 3.14),
    'joint5': (-0.5, 0.5), # Gripper
}

# Store joint names in order
JOINT_NAMES = list(JOINT_LIMITS.keys())

# Helper to clamp a value
def clamp(val, min_val, max_val):
    return max(min_val, min(max_val, val))

class ArmTeleopNode(Node):
    def __init__(self):
        super().__init__('arm_teleop_node')
        
        # Initialize joint angles to the middle of their range
        self.joint_angles = {}
        for joint, (min_lim, max_lim) in JOINT_LIMITS.items():
            self.joint_angles[joint] = (min_lim + max_lim) / 2.0
        
        # For joint3, the middle is outside the limit, so let's start at the upper limit
        self.joint_angles['joint3'] = JOINT_LIMITS['joint3'][1] 

        self.last_joy_msg = Joy()

        self.joy_sub = self.create_subscription(Joy, 'joy', self.joy_callback, 10)
        
        # Publish to /joint_states for robot_state_publisher
        self.cmd_pub = self.create_publisher(JointState, 'joint_states', 10)
        
        # This timer will NOW always publish the current state
        self.publish_timer = self.create_timer(0.02, self.publish_commands) # 50Hz
        
        self.get_logger().info('Arm Teleop Node running. Publishing initial state...')

    def joy_callback(self, msg):
        self.last_joy_msg = msg

    def publish_commands(self):
        # --- THIS IS THE FIX ---
        # First, check if we have a valid joy message to update velocities
        if self.last_joy_msg.axes:
            # --- Calculate Velocities ---
            joy_vels = {
                'joint1': self.last_joy_msg.axes[AXIS_JOINT1] * -SPEED_FACTOR,
                'joint2': self.last_joy_msg.axes[AXIS_JOINT2] * SPEED_FACTOR,
                'joint3': self.last_joy_msg.axes[AXIS_JOINT3] * SPEED_FACTOR,
                'joint4': self.last_joy_msg.axes[AXIS_JOINT4] * -SPEED_FACTOR,
                'joint5': 0.0
            }
            
            if self.last_joy_msg.buttons[BUTTON_JOINT5_O]:
                joy_vels['joint5'] = GRIPPER_SPEED
            elif self.last_joy_msg.buttons[BUTTON_JOINT5_C]:
                joy_vels['joint5'] = -GRIPPER_SPEED

            # --- Update and Clamp Joint Angles ---
            for joint in JOINT_NAMES:
                min_lim, max_lim = JOINT_LIMITS[joint]
                new_angle = self.joint_angles[joint] + joy_vels[joint]
                self.joint_angles[joint] = clamp(new_angle, min_lim, max_lim)

        # --- Create and Publish JointState Message (ALWAYS) ---
        # This part now runs every 20ms, regardless of new joy messages.
        # This ensures robot_state_publisher always has data.
        js_msg = JointState()
        js_msg.header.stamp = self.get_clock().now().to_msg()
        js_msg.name = JOINT_NAMES
        js_msg.position = [self.joint_angles[name] for name in JOINT_NAMES]
        
        self.cmd_pub.publish(js_msg)

def main(args=None):
    rclpy.init(args=args)
    node = ArmTeleopNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
