#!/usr/bin/env python3
"""
metal_detector_node.py
======================
Simulates a metal detector for the DesertFinder robot.

Algorithm:
  - Reads metal object positions from metal_detectors.yaml
  - Subscribes to /odom (or /gps/fix) to get robot position
  - Computes: signal = max_intensity / (distance + 1)
  - Publishes /metal_detector/signal  (std_msgs/Float64)
  - If signal > threshold for > confirmation_duration seconds:
      Publishes /metal_detector/detection (geometry_msgs/PointStamped)
      Logs detection to console and topic
"""

import rclpy
from rclpy.node import Node
import math
import time
import os
import yaml
import random

from std_msgs.msg import Float64, String
from geometry_msgs.msg import PointStamped, PoseWithCovarianceStamped
from nav_msgs.msg import Odometry
from sensor_msgs.msg import NavSatFix
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy
from ament_index_python.packages import get_package_share_directory


class MetalDetectorNode(Node):

    def __init__(self):
        super().__init__('metal_detector_node')

        # -------------------------------------------------------
        # Load metal objects configuration
        # -------------------------------------------------------
        config_path = os.path.join(
            get_package_share_directory('desert_robot'),
            'config',
            'metal_detectors.yaml'
        )
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)

        self.metal_objects = config['metal_objects']
        params = config['detector_params']

        self.detection_threshold = params['detection_threshold']
        self.confirmation_duration = params['confirmation_duration']
        self.sample_rate_hz = params['sample_rate_hz']
        self.noise_stddev = params['noise_stddev']

        self.get_logger().info(
            f'MetalDetectorNode started. '
            f'Loaded {len(self.metal_objects)} metal objects. '
            f'Threshold: {self.detection_threshold}, '
            f'Confirmation: {self.confirmation_duration}s'
        )

        # -------------------------------------------------------
        # Robot position (updated from odometry)
        # -------------------------------------------------------
        self.robot_x = 0.0
        self.robot_y = 0.0
        self.robot_z = 0.0

        # -------------------------------------------------------
        # Detection state machine
        # -------------------------------------------------------
        self.above_threshold_since: dict = {}   # object_id -> timestamp
        self.already_detected: set = set()       # set of object ids already confirmed

        # -------------------------------------------------------
        # Publishers
        # -------------------------------------------------------
        self.signal_pub = self.create_publisher(
            Float64,
            '/metal_detector/signal',
            10
        )

        self.detection_pub = self.create_publisher(
            PointStamped,
            '/metal_detector/detection',
            10
        )

        self.status_pub = self.create_publisher(
            String,
            '/metal_detector/status',
            10
        )

        # -------------------------------------------------------
        # Subscribers
        # -------------------------------------------------------
        qos = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            history=HistoryPolicy.KEEP_LAST,
            depth=10
        )

        self.odom_sub = self.create_subscription(
            Odometry,
            '/diff_drive_controller/odom',
            self.odom_callback,
            10
        )

        # -------------------------------------------------------
        # Timer - runs the detection logic at sample_rate_hz
        # -------------------------------------------------------
        timer_period = 1.0 / self.sample_rate_hz
        self.timer = self.create_timer(timer_period, self.detection_loop)

    # ===========================================================
    # Callbacks
    # ===========================================================

    def odom_callback(self, msg: Odometry):
        """Update robot world position from odometry."""
        self.robot_x = msg.pose.pose.position.x
        self.robot_y = msg.pose.pose.position.y
        self.robot_z = msg.pose.pose.position.z

    # ===========================================================
    # Main detection loop (called at sample_rate_hz)
    # ===========================================================

    def detection_loop(self):
        """
        For each metal object:
          1. Compute distance from robot to object
          2. Compute signal strength
          3. Track if signal stays above threshold long enough
          4. If confirmed: publish detection event
        Then publish the maximum signal seen across all objects.
        """
        now = self.get_clock().now()
        now_sec = now.nanoseconds / 1e9

        max_signal = 0.0

        for obj in self.metal_objects:
            obj_id = obj['id']

            # Distance in XY plane
            dx = self.robot_x - obj['x']
            dy = self.robot_y - obj['y']
            distance = math.sqrt(dx * dx + dy * dy)

            # Only compute signal within influence radius
            if distance > obj['influence_radius']:
                signal = 0.0
                # Reset above-threshold timer if we move away
                if obj_id in self.above_threshold_since:
                    del self.above_threshold_since[obj_id]
            else:
                # Signal formula: intensity drops with distance
                raw_signal = obj['max_intensity'] / (distance + 1.0)
                # Add gaussian noise
                noise = random.gauss(0.0, self.noise_stddev)
                signal = max(0.0, min(1.0, raw_signal + noise))

            max_signal = max(max_signal, signal)

            # -------------------------------------------------------
            # State machine: track how long above threshold
            # -------------------------------------------------------
            if signal >= self.detection_threshold:
                if obj_id not in self.above_threshold_since:
                    self.above_threshold_since[obj_id] = now_sec
                    self.get_logger().info(
                        f'[DETECTOR] Signal above threshold for object {obj_id} '
                        f'({obj["name"]}): {signal:.3f}'
                    )
                else:
                    elapsed = now_sec - self.above_threshold_since[obj_id]

                    # Confirmed detection!
                    if (elapsed >= self.confirmation_duration
                            and obj_id not in self.already_detected):

                        self.already_detected.add(obj_id)
                        self.publish_detection(obj, signal, now)

            else:
                # Signal dropped below threshold - reset timer
                if obj_id in self.above_threshold_since:
                    del self.above_threshold_since[obj_id]

        # Publish the aggregate signal
        signal_msg = Float64()
        signal_msg.data = max_signal
        self.signal_pub.publish(signal_msg)

    # ===========================================================
    # Publish a confirmed detection
    # ===========================================================

    def publish_detection(self, obj, signal, stamp):
        """Publish a PointStamped with the robot's current position."""

        point_msg = PointStamped()
        point_msg.header.stamp = stamp.to_msg()
        point_msg.header.frame_id = 'map'
        point_msg.point.x = self.robot_x
        point_msg.point.y = self.robot_y
        point_msg.point.z = self.robot_z
        self.detection_pub.publish(point_msg)

        # Status message for display in RViz / console
        status_text = (
            f'🏆 MÉTAL TROUVÉ ! | {obj["name"]} '
            f'| Position: ({self.robot_x:.1f}, {self.robot_y:.1f}) '
            f'| Signal: {signal:.3f} '
            f'| Objet réel: ({obj["x"]}, {obj["y"]})'
        )
        self.get_logger().info(status_text)

        status_msg = String()
        status_msg.data = status_text
        self.status_pub.publish(status_msg)

        # Also print to console in a visible way
        print('\n' + '=' * 60)
        print(status_text)
        print('=' * 60 + '\n')


# ================================================================
# Entry point
# ================================================================

def main(args=None):
    rclpy.init(args=args)
    node = MetalDetectorNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
