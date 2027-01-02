"""Find the largest red object in the camera image.

Publishes it on /detections. An empty list means: nothing found.
This node only looks, follow_node does the driving.
"""

import cv2
from cv_bridge import CvBridge
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from vision_msgs.msg import (
    Detection2D,
    Detection2DArray,
    ObjectHypothesisWithPose,
)

MIN_AREA = 200


class ColorDetector(Node):
    def __init__(self):
        super().__init__("color_detector")
        self.bridge = CvBridge()
        self.debug_pub = self.create_publisher(Image, "/camera/debug", 10)
        self.detection_pub = self.create_publisher(
            Detection2DArray, "/detections", 10)
        self.create_subscription(Image, "/camera/image_raw", self.on_image, 10)
        self.get_logger().info("Warte auf Kamerabild ...")

    def on_image(self, msg):
        frame = self.bridge.imgmsg_to_cv2(msg, "bgr8")
        box = self.find_red(frame)

        detections = Detection2DArray()
        detections.header = msg.header
        if box is not None:
            detections.detections.append(self.to_detection(box, msg.header))
            x, y, w, h = box
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

        self.detection_pub.publish(detections)
        self.debug_pub.publish(self.bridge.cv2_to_imgmsg(frame, "bgr8"))

    def find_red(self, frame):
        """Return (x, y, w, h) of the largest red object, or None."""
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        low = cv2.inRange(hsv, (0, 100, 40), (10, 255, 255))
        high = cv2.inRange(hsv, (170, 100, 40), (179, 255, 255))
        mask = cv2.bitwise_or(low, high)

        contours, _ = cv2.findContours(
            mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )
        blob = max(contours, key=cv2.contourArea, default=None)
        if blob is None or cv2.contourArea(blob) < MIN_AREA:
            return None
        return cv2.boundingRect(blob)

    def to_detection(self, box, header):
        x, y, w, h = box
        detection = Detection2D()
        detection.header = header
        detection.bbox.center.position.x = x + w / 2
        detection.bbox.center.position.y = y + h / 2
        detection.bbox.size_x = float(w)
        detection.bbox.size_y = float(h)

        result = ObjectHypothesisWithPose()
        result.hypothesis.class_id = "red"
        result.hypothesis.score = 1.0
        detection.results.append(result)
        return detection


def main():
    rclpy.init()
    node = ColorDetector()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
