import rclpy
import cv2
import time
from cv_bridge import CvBridge
from rclpy.node import Node
from sensor_msgs.msg import Image, Joy
from geometry_msgs.msg import Twist
from rclpy.signals import SignalHandlerOptions
MIN_AREA = 200
IMAGE_TIMEOUT = 0.5
ENABLE_BUTTON = 5  # R1
JOY_TIMEOUT = 0.5

class ColorDetector(Node):
    def __init__(self):
        super().__init__("color_detector")
        # Defaults fit the simulation; the real robot needs other values
        self.speed = self.declare_parameter("speed", 0.15).value
        self.stop_area = self.declare_parameter("stop_area", 40000).value
        self.turn = self.declare_parameter("turn", 1.0).value
        # Drive forward while |error| is below this (0 = centre, 1 = image edge)
        self.drive_window = self.declare_parameter("drive_window", 0.2).value
        self.bridge = CvBridge()
        self.create_subscription(Image, "/camera/image_raw", self.on_image, 10)
        self.debug_pub = self.create_publisher(Image, "/camera/debug",10)
        self.cmd_pub = self.create_publisher(Twist, "/cmd_vel", 10)
        self.get_logger().info(
            f"speed={self.speed}, stop_area={self.stop_area}, "
            f"turn={self.turn}, drive_window={self.drive_window}"
        )
        self.get_logger().info("Warte auf Kamerabild ...")
        self.last_image = None
        self.create_timer(0.1, self.check_image)
        self.enabled = False
        self.last_joy = None
        self.create_subscription(Joy, "/joy", self.on_joy, 10)

    def on_joy(self, msg):
        self.last_joy = time.monotonic()
        pressed = msg.buttons[ENABLE_BUTTON] == 1
        if pressed != self.enabled:
            self.get_logger().info(f"Freigabe: {pressed}")
            if not pressed:
                self.cmd_pub.publish(Twist())
        self.enabled = pressed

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

            if area >= self.stop_area:
                text = f"Angekommen, Flaeche={area:.0f}"
            else:
                cmd.angular.z = self.turn * error
                if abs(error) < self.drive_window:
                    cmd.linear.x = self.speed
                text = f"Fehler={error:.2f}, Flaeche={area:.0f}"

        if self.enabled:
            self.cmd_pub.publish(cmd)
        self.get_logger().info(text, throttle_duration_sec=1.0)
        self.debug_pub.publish(self.bridge.cv2_to_imgmsg(frame, "bgr8"))

    def check_image(self):
        if not self.enabled:
            return
        now = time.monotonic()
        if now - self.last_joy > JOY_TIMEOUT:
            self.enabled = False
            self.cmd_pub.publish(Twist())
            self.get_logger().warn("Controller weg, Not-Stopp")
        elif self.last_image is not None and now - self.last_image > IMAGE_TIMEOUT:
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