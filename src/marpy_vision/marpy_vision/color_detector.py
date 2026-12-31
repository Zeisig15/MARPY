import rclpy
import cv2
import time
from cv_bridge import CvBridge
from rclpy.node import Node
from sensor_msgs.msg import Image
from geometry_msgs.msg import Twist
from rclpy.signals import SignalHandlerOptions
MIN_AREA = 200
STOP_AREA = 40000
SPEED = 0.15
TURN = 1.0
IMAGE_TIMEOUT = 0.5

class ColorDetector(Node):
    def __init__(self):
        super().__init__("color_detector")
        self.bridge = CvBridge()
        self.create_subscription(Image, "/camera/image_raw", self.on_image, 10)
        self.debug_pub = self.create_publisher(Image, "/camera/debug",10)
        self.cmd_pub = self.create_publisher(Twist, "/cmd_vel", 10)
        self.get_logger().info("Warte auf Kamerabild ...")
        self.last_image = None
        self.create_timer(0.1, self.check_image)

    def on_image(self, msg):
        self.last_image = time.monotonic()
        frame = self.bridge.imgmsg_to_cv2(msg, "bgr8")
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

        low = cv2.inRange(hsv, (0, 100, 40), (10, 255, 255))
        high = cv2.inRange(hsv, (170, 100, 40), (179, 255, 255))
        mask = cv2.bitwise_or(low, high)

        contours, _ = cv2.findContours(
            mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )
        blob = max(contours, key=cv2.contourArea, default=None)

        cmd = Twist()
        if blob is None or cv2.contourArea(blob) < MIN_AREA:
            text = "Nichts Rotes gefunden"
            cmd.angular.z = 0.5
            
        else:
            area = cv2.contourArea(blob)
            x, y, w, h = cv2.boundingRect(blob)
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

            half = frame.shape[1] / 2
            error = (half - (x + w / 2)) / half

            if area >= STOP_AREA:
                text = f"Angekommen, Flaeche={area:.0f}"
            else:
                cmd.angular.z = TURN * error
                if abs(error) < 0.2:
                    cmd.linear.x = SPEED
                text = f"Fehler={error:.2f}, Flaeche={area:.0f}"

        self.cmd_pub.publish(cmd)
        self.get_logger().info(text, throttle_duration_sec=1.0)
        self.debug_pub.publish(self.bridge.cv2_to_imgmsg(frame, "bgr8"))

    def check_image(self):
        if self.last_image is None:
            return
        if time.monotonic() - self.last_image > IMAGE_TIMEOUT:
            self.cmd_pub.publish(Twist())
            self.get_logger().warn(
                "Kein Bild, Not-Stopp", throttle_duration_sec=1.0
            )

def main():
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    node = ColorDetector()
    try:
        while True:
            rclpy.spin_once(node, timeout_sec=0.1)
    except KeyboardInterrupt:
        node.cmd_pub.publish(Twist())


if __name__ == "__main__":
    main()