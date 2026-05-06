#!/usr/bin/env python3
"""
spawn_robot.launch.py
======================
Spawns the DesertFinder robot URDF into the running Gazebo simulation.
"""

import os
import subprocess

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():

    pkg_share = get_package_share_directory('desert_robot')
    xacro_file = os.path.join(pkg_share, 'urdf', 'robot.xacro')

    use_sim_time = LaunchConfiguration('use_sim_time', default='true')

    # Convert xacro to URDF string
    robot_description = subprocess.check_output(
        ['xacro', xacro_file]
    ).decode('utf-8')

    # Robot State Publisher (publishes TF transforms)
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        output='screen',
        parameters=[{
            'use_sim_time': use_sim_time,
            'robot_description': robot_description
        }]
    )

    # Spawn entity in Gazebo
    spawn_entity = Node(
        package='gazebo_ros',
        executable='spawn_entity.py',
        arguments=[
            '-topic', 'robot_description',
            '-entity', 'desert_finder',
            '-x', '0.0',
            '-y', '0.0',
            '-z', '0.6',   # Spawn above ground to avoid collision on start
            '-R', '0.0',
            '-P', '0.0',
            '-Y', '0.0'
        ],
        output='screen'
    )

    return LaunchDescription([
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='true',
            description='Use simulation clock'
        ),

        robot_state_publisher,
        spawn_entity,
    ])
