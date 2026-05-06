#!/usr/bin/env python3
"""
simple_waypoint_follower.py
============================
Lightweight alternative to Nav2.
Reads waypoints.yaml and sends the robot to each point using
basic proportional control on /cmd_vel.

Use this for quick tests when Nav2 is not needed.
Does NOT do obstacle avoidance - use Nav2 for that.

Usage:
  ros2 run desert_robot simple_waypoint_follower.py
"""

import rclpy
from rclpy.node import Node
import math
import os
import yaml

from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from std_msgs.msg import String
from ament_index_python.packages import get_package_share_directory


class SimpleWaypointFollower(Node):

    def __init__(self):
        super().__init__('simple_waypoint_follower')

        # Load waypoints
        config_path = os.path.join(
            get_package_share_directory('desert_robot'),
            'config',
            'waypoints.yaml'
        )
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)

        self.waypoints = config['waypoints']['points']
        self.nav_params = config['nav_params']

        self.current_waypoint_idx = 0
        self.robot_x = 0.0
        self.robot_y = 0.0
        self.robot_yaw = 0.0

        self.xy_tolerance = self.nav_params['goal_tolerance_xy']
        self.yaw_tolerance = self.nav_params['goal_tolerance_yaw']

        self.finished = False

        self.get_logger().info(
            f'SimpleWaypointFollower: Loaded {len(self.waypoints)} waypoints.'
        )

        # Publishers
        self.cmd_vel_pub = self.create_publisher(Twist, '/cmd_vel', 10)
        self.status_pub = self.create_publisher(String, '/waypoint_follower/status', 10)

        # Subscribers
        self.odom_sub = self.create_subscription(
            Odometry,
            '/diff_drive_controller/odom',
            self.odom_callback,
            10
        )

        # Control loop at 10 Hz
        self.control_timer = self.create_timer(0.1, self.control_loop)

        self.get_logger().info(
            f'Heading to waypoint 1: '
            f'({self.waypoints[0]["x"]}, {self.waypoints[0]["y"]})'
        )

    # -------------------------------------------------------
    # Odometry callback
    # -------------------------------------------------------
    def odom_callback(self, msg: Odometry):
        self.robot_x = msg.pose.pose.position.x
        self.robot_y = msg.pose.pose.position.y
        # Extract yaw from quaternion
        q = msg.pose.pose.orientation
        siny_cosp = 2.0 * (q.w * q.z + q.x * q.y)
        cosy_cosp = 1.0 - 2.0 * (q.y * q.y + q.z * q.z)
        self.robot_yaw = math.atan2(siny_cosp, cosy_cosp)

    # -------------------------------------------------------
    # Main control loop
    # -------------------------------------------------------
    def control_loop(self):
        if self.finished:
            self.stop_robot()
            return

        if self.current_waypoint_idx >= len(self.waypoints):
            self.get_logger().info('All waypoints reached! Mission complete.')
            self.finished = True
            self.stop_robot()
            self.publish_status('MISSION COMPLETE - All waypoints visited.')
            return

        wp = self.waypoints[self.current_waypoint_idx]
        target_x = wp['x']
        target_y = wp['y']

        dx = target_x - self.robot_x
        dy = target_y - self.robot_y
        distance = math.sqrt(dx * dx + dy * dy)

        # Check if we arrived
        if distance < self.xy_tolerance:
            self.get_logger().info(
                f'Reached waypoint {wp["id"]} ({wp["name"]})'
            )
            self.publish_status(
                f'ARRIVED at waypoint {wp["id"]}: {wp["name"]} '
                f'| Robot pos: ({self.robot_x:.1f}, {self.robot_y:.1f})'
            )
            self.current_waypoint_idx += 1
            return

        # Compute heading error
        target_angle = math.atan2(dy, dx)
        angle_error = self.normalize_angle(target_angle - self.robot_yaw)

        # Proportional controller
        # If angle error is large, rotate in place before moving forward
        cmd = Twist()

        angular_gain = 1.2
        linear_gain = 0.8
        max_linear = 1.5   # m/s
        max_angular = 1.0  # rad/s

        cmd.angular.z = max(-max_angular, min(max_angular, angular_gain * angle_error))

        # Only move forward when roughly aligned (within 45 degrees)
        if abs(angle_error) < 0.8:
            forward_speed = linear_gain * distance
            cmd.linear.x = max(0.0, min(max_linear, forward_speed))
        else:
            cmd.linear.x = 0.0

        self.cmd_vel_pub.publish(cmd)

    def stop_robot(self):
        cmd = Twist()
        self.cmd_vel_pub.publish(cmd)

    def normalize_angle(self, angle):
        while angle > math.pi:
            angle -= 2.0 * math.pi
        while angle < -math.pi:
            angle += 2.0 * math.pi
        return angle

    def publish_status(self, text: str):
        msg = String()
        msg.data = text
        self.status_pub.publish(msg)
        self.get_logger().info(f'[STATUS] {text}')


def main(args=None):
    rclpy.init(args=args)
    node = SimpleWaypointFollower()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.stop_robot()
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
