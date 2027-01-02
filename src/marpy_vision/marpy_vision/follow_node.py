"""Drive to the object on /detections while R1 is held.

Does not care who detected the object (color or YOLO). Stops when the
detections or the controller messages stop coming.
"""

import time

from geometry_msgs.msg import Twist
import rclpy
from rclpy.node import Node
from rclpy.signals import SignalHandlerOptions
from sensor_msgs.msg import Joy
from vision_msgs.msg import Detection2DArray

DETECTION_TIMEOUT = 0.5
ENABLE_BUTTON = 5  # R1
JOY_TIMEOUT = 0.5
SEARCH_TURN = 0.5


def best_score(detection):
    return max((r.hypothesis.score for r in detection.results), default=0.0)


class FollowNode(Node):
    def __init__(self):
        super().__init__("follow_node")
        # Defaults fit the simulation; the real robot needs other values
        self.speed = self.declare_parameter("speed", 0.15).value
        # Stop when the box around the object is this big [pixels]
        self.stop_area = self.declare_parameter("stop_area", 40000).value
        self.turn = self.declare_parameter("turn", 1.0).value
        # Drive forward while |error| is below this (0 = centre, 1 = image edge)
        self.drive_window = self.declare_parameter("drive_window", 0.2).value
        # Simulated and real camera both deliver 320 x 240
        self.image_width = self.declare_parameter("image_width", 320).value
        self.get_logger().info(
            f"speed={self.speed}, stop_area={self.stop_area}, "
            f"turn={self.turn}, drive_window={self.drive_window}, "
            f"image_width={self.image_width}"
        )

        self.enabled = False
        self.last_joy = None
        self.last_detection = None
        self.cmd_pub = self.create_publisher(Twist, "/cmd_vel", 10)
        self.create_subscription(
            Detection2DArray, "/detections", self.on_detections, 10)
        self.create_subscription(Joy, "/joy", self.on_joy, 10)
        self.create_timer(0.1, self.check_timeouts)

    def on_joy(self, msg):
        self.last_joy = time.monotonic()
        pressed = msg.buttons[ENABLE_BUTTON] == 1
        if pressed != self.enabled:
            self.get_logger().info(f"Freigabe: {pressed}")
            if not pressed:
                self.stop()
        self.enabled = pressed

    def on_detections(self, msg):
        self.last_detection = time.monotonic()
        target = max(msg.detections, key=best_score, default=None)
        cmd, text = self.compute_command(target)
        if self.enabled:
            self.cmd_pub.publish(cmd)
        self.get_logger().info(text, throttle_duration_sec=1.0)

    def compute_command(self, target):
        cmd = Twist()
        if target is None:
            cmd.angular.z = SEARCH_TURN
            return cmd, "Nichts gefunden, suche"

        area = target.bbox.size_x * target.bbox.size_y
        if area >= self.stop_area:
            return cmd, f"Angekommen, Flaeche={area:.0f}"

        half = self.image_width / 2
        error = (half - target.bbox.center.position.x) / half
        cmd.angular.z = self.turn * error
        if abs(error) < self.drive_window:
            cmd.linear.x = self.speed
        return cmd, f"Fehler={error:.2f}, Flaeche={area:.0f}"

    def check_timeouts(self):
        if not self.enabled:
            return
        now = time.monotonic()
        if now - self.last_joy > JOY_TIMEOUT:
            self.enabled = False
            self.stop()
            self.get_logger().warn("Controller weg, Not-Stopp")
        elif (self.last_detection is not None
                and now - self.last_detection > DETECTION_TIMEOUT):
            self.stop()
            self.get_logger().warn(
                "Keine Erkennung, Not-Stopp", throttle_duration_sec=1.0
            )

    def stop(self):
        self.cmd_pub.publish(Twist())


def main():
    # Ctrl+C must not shut down ROS before the last stop command is sent
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    node = FollowNode()
    try:
        while True:
            rclpy.spin_once(node, timeout_sec=0.1)
    except KeyboardInterrupt:
        node.stop()


if __name__ == "__main__":
    main()
