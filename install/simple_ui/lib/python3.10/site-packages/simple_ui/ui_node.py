import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, QoSReliabilityPolicy, QoSHistoryPolicy
from sensor_msgs.msg import Image
from std_msgs.msg import Float32
from cv_bridge import CvBridge
import cv2
import numpy as np

class SimpleUINode(Node):
    def __init__(self):
        super().__init__('simple_ui_node')
        self.bridge = CvBridge()
        self.raw_image = None
        self.ai_image = None
        self.heartbeat = 0.0
        # Define a QoS profile for video that drops old frames
        self.video_qos_profile = QoSProfile(
                reliability=QoSReliabilityPolicy.BEST_EFFORT,
                history=QoSHistoryPolicy.KEEP_LAST,
                depth=1
                )

        self.raw_sub = self.create_subscription(Image, '/image_raw', self.raw_callback, self.video_qos_profile)
        self.ai_sub = self.create_subscription(Image, '/ai_feed', self.ai_callback, self.video_qos_profile)
        self.sensor_sub = self.create_subscription(Float32, '/heartbeat', self.sensor_callback, 10)

        self.timer = self.create_timer(0.03, self.draw_ui) # ~30 FPS
        self.get_logger().info('Simple UI Node running. Opening OpenCV window...')

    def raw_callback(self, msg):
        self.raw_image = self.bridge.imgmsg_to_cv2(msg, 'bgr8')

    def ai_callback(self, msg):
        self.ai_image = self.bridge.imgmsg_to_cv2(msg, 'bgr8')

    def sensor_callback(self, msg):
        self.heartbeat = msg.data

    def draw_ui(self):
        # Create a 480x1280 (h x w) main window
        main_window = np.zeros((480, 1280, 3), dtype=np.uint8)

        # --- 1. Raw Feed (Left) ---
        if self.raw_image is not None:
            raw_display = cv2.resize(self.raw_image, (640, 480))
            main_window[0:480, 0:640] = raw_display
        else:
            cv2.putText(main_window, "Waiting for /image_raw...", (50, 240), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

        # --- 2. AI Feed (Right) ---
        if self.ai_image is not None:
            ai_display = cv2.resize(self.ai_image, (640, 480))
            main_window[0:480, 640:1280] = ai_display
        else:
            cv2.putText(main_window, "Waiting for /ai_feed...", (690, 240), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

        # --- 3. Sensor Data Overlay (Bottom-Right) ---
        overlay = main_window[360:470, 650:1270].copy()
        cv2.rectangle(overlay, (0, 0), (620, 110), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.7, main_window[360:470, 650:1270], 0.3, 0, main_window[360:470, 650:1270])

        cv2.putText(main_window, "DIAGNOSTICS", (660, 390), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        hb_text = f"Heartbeat: {self.heartbeat:.1f} BPM"
        cv2.putText(main_window, hb_text, (660, 430), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)

        cv2.imshow("Edge Controlled Arm - Control UI", main_window)
        if cv2.waitKey(1) == ord('q'):
            self.destroy_node()
            rclpy.shutdown()

def main(args=None):
    rclpy.init(args=args)
    node = SimpleUINode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        cv2.destroyAllWindows()
        node.destroy_node()

if __name__ == '__main__':
    main()
