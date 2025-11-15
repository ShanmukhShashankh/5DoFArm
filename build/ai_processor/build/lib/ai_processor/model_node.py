import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
import os
from ament_index_python.packages import get_package_share_directory

# --- Imports from your friend's main.py ---
import time
from pathlib import Path
import cv2
import torch
from PIL import Image as PILImage # Renamed to avoid ROS2 conflict
from torchvision import models, transforms

# --- Helper function: build_cnn_from_ckpt ---
def build_cnn_from_ckpt(ckpt_path, device):
    from torchvision import models
    ckpt = torch.load(ckpt_path, map_location=device)
    arch = ckpt.get("arch", "resnet18")
    img_size = ckpt.get("img_size", 224)
    # The model file likely has its own class names
    class_names = ckpt.get("class_names", ["drowsy","non_drowsy"]) 

    if arch == "resnet18":
        m = models.resnet18(weights=None)
    elif arch == "resnet34":
        m = models.resnet34(weights=None)
    elif arch == "resnet50":
        m = models.resnet50(weights=None)
    else:
        raise ValueError(f"Unsupported arch: {arch}")

    in_f = m.fc.in_features
    m.fc = torch.nn.Sequential(torch.nn.Dropout(0.2), torch.nn.Linear(in_f, len(class_names)))
    m.load_state_dict(ckpt["model_state"])
    m.eval().to(device)
    return m, img_size, class_names

# --- Helper function: center_crop_resize ---
def center_crop_resize(pil_img, out_size):
    w, h = pil_img.size; s = min(w, h)
    left, top = (w - s)//2, (h - s)//2
    # Use old syntax for Pillow compatibility
    return pil_img.crop((left, top, left + s, top + s)).resize((out_size, out_size), PILImage.LANCZOS)

# --- Helper function: predict_cnn_from_bgr ---
def predict_cnn_from_bgr(bgr, model, img_size, class_names, device):
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    pil = PILImage.fromarray(rgb) # Use renamed import
    pil = center_crop_resize(pil, img_size)

    tfm = transforms.Compose([
        transforms.ToTensor(),
        transforms.Normalize([0.485,0.456,0.406], [0.229,0.224,0.225]),
    ])
    x = tfm(pil).unsqueeze(0).to(device)
    with torch.cuda.amp.autocast(enabled=(device.type == "cuda")):
        logits = model(x)
        probs = torch.softmax(logits, dim=1)[0].detach().cpu().numpy()

    out = {class_names[i]: float(probs[i]) for i in range(len(class_names))}
    label = max(out, key=out.get)
    return label, out[label], out  # label, confidence, probs

# --- Your ROS2 Node ---
class AIModelNode(Node):
    def __init__(self):
        super().__init__('ai_model_node')
        self.bridge = CvBridge()
        
        # --- 1. Load the Model ---
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.get_logger().info(f"Using device: {self.device}")

        try:
            pkg_path = get_package_share_directory('ai_processor')
            self.ckpt_path = os.path.join(pkg_path, 'ai_processor', 'cnn_model', 'best.pt')
            
            if not os.path.exists(self.ckpt_path):
                self.get_logger().fatal(f"Checkpoint not found at: {self.ckpt_path}")
                raise FileNotFoundError()

            self.model, self.img_size, self.class_names = build_cnn_from_ckpt(self.ckpt_path, self.device)
            self.get_logger().info(f"Loaded CNN model. Classes: {self.class_names}")

        except Exception as e:
            self.get_logger().fatal(f'Failed to load model: {e}')
            return
        
        # --- 2. Create ROS2 Subscribers/Publishers ---
        self.image_sub = self.create_subscription(
            Image, 
            '/image_raw', 
            self.image_callback, 
            10)
        
        self.annotated_pub = self.create_publisher(Image, '/ai_feed', 10)
        
        self.get_logger().info('AI Model node running. Waiting for /image_raw...')

    def image_callback(self, msg):
        try:
            cv_image = self.bridge.imgmsg_to_cv2(msg, 'bgr8')
        except Exception as e:
            self.get_logger().error(f'CV Bridge error: {e}')
            return

        # --- 3. Run Inference ---
        label, conf, _ = predict_cnn_from_bgr(
            cv_image, 
            self.model, 
            self.img_size, 
            self.class_names, 
            self.device
        )

        # --- 4. Annotate the Image (WITH YOUR NEW LABELS) ---
        vis = cv_image.copy()
        
        display_text = ""
        color = (0, 255, 255) # Default: Yellow

        if conf < 0.75:
            display_text = "Not Sure"
        elif "drowsy" in label.lower():
            display_text = "Sick"      # Your new label
            color = (0, 0, 255)     # Red
        elif "non_drowsy" in label.lower():
            display_text = "Not Sick"  # Your new label
            color = (0, 255, 0)     # Green
        
        # Draw the final text on the image
        final_text = f"{display_text}  {conf:.2f}"
        cv2.putText(vis, final_text, (16, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)

        # --- 5. Publish the Annotated Image ---
        try:
            annotated_msg = self.bridge.cv2_to_imgmsg(vis, 'bgr8')
            annotated_msg.header = msg.header
            self.annotated_pub.publish(annotated_msg)
        except Exception as e:
            self.get_logger().error(f'CV Bridge error on publish: {e}')

# --- Standard ROS2 main function ---
def main(args=None):
    rclpy.init(args=args)
    node = AIModelNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
