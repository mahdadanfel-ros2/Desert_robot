#!/usr/bin/env python3
"""
detection_logger.py
===================
Subscribes to /metal_detector/detection and logs all
detections to a timestamped CSV file and to the console.

Output file: ~/desert_robot_detections_YYYYMMDD_HHMMSS.csv
"""

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import PointStamped
from std_msgs.msg import String

import csv
import os
from datetime import datetime


class DetectionLoggerNode(Node):

    def __init__(self):
        super().__init__('detection_logger')

        # Create output CSV file
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        home_dir = os.path.expanduser('~')
        self.csv_path = os.path.join(home_dir, f'desert_robot_detections_{timestamp}.csv')

        self.csv_file = open(self.csv_path, 'w', newline='')
        self.csv_writer = csv.writer(self.csv_file)
        self.csv_writer.writerow([
            'detection_id',
            'timestamp',
            'robot_x',
            'robot_y',
            'robot_z',
            'notes'
        ])
        self.csv_file.flush()

        self.detection_count = 0

        self.get_logger().info(
            f'DetectionLogger started. Output file: {self.csv_path}'
        )

        # Subscriptions
        self.detection_sub = self.create_subscription(
            PointStamped,
            '/metal_detector/detection',
            self.detection_callback,
            10
        )

        self.status_sub = self.create_subscription(
            String,
            '/metal_detector/status',
            self.status_callback,
            10
        )

        # Summary timer - prints total count every 30 seconds
        self.summary_timer = self.create_timer(30.0, self.print_summary)

    def detection_callback(self, msg: PointStamped):
        self.detection_count += 1
        ts = msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9
        x = msg.point.x
        y = msg.point.y
        z = msg.point.z
        now_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        self.csv_writer.writerow([
            self.detection_count,
            now_str,
            f'{x:.3f}',
            f'{y:.3f}',
            f'{z:.3f}',
            f'sim_time={ts:.2f}'
        ])
        self.csv_file.flush()

        self.get_logger().info(
            f'[LOG #{self.detection_count}] Detection at ({x:.2f}, {y:.2f}) '
            f'saved to {self.csv_path}'
        )

    def status_callback(self, msg: String):
        # Echo status messages to logger
        self.get_logger().info(f'[STATUS] {msg.data}')

    def print_summary(self):
        self.get_logger().info(
            f'--- SUMMARY: {self.detection_count} detections so far. '
            f'Log: {self.csv_path} ---'
        )

    def destroy_node(self):
        if self.csv_file:
            self.csv_file.close()
        self.get_logger().info(
            f'DetectionLogger stopped. '
            f'Total detections: {self.detection_count}. '
            f'File: {self.csv_path}'
        )
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = DetectionLoggerNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
