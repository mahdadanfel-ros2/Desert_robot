#!/usr/bin/env python3
"""
rviz.launch.py
==============
Launches RViz2 with the DesertFinder configuration.
"""

import os
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():

    pkg_share = get_package_share_directory('desert_robot')
    rviz_config_file = os.path.join(pkg_share, 'config', 'desert_robot.rviz')

    use_sim_time = LaunchConfiguration('use_sim_time', default='true')

    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        output='screen',
        arguments=['-d', rviz_config_file],
        parameters=[{'use_sim_time': use_sim_time}]
    )

    return LaunchDescription([
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='true',
            description='Use simulation clock'
        ),
        rviz_node,
    ])
