#!/usr/bin/env python3
"""
simulation.launch.py
=====================
Master launch file for the DesertFinder simulation.
Launches: Gazebo + Robot + Nav2 + Metal Detector + RViz2
"""

import os
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    ExecuteProcess,
    TimerAction
)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():

    pkg_share = get_package_share_directory('desert_robot')
    pkg_gazebo_ros = get_package_share_directory('gazebo_ros')
    pkg_nav2_bringup = get_package_share_directory('nav2_bringup')

    # -------------------------------------------------------
    # Launch Arguments
    # -------------------------------------------------------
    use_sim_time = LaunchConfiguration('use_sim_time', default='true')
    world_file = LaunchConfiguration('world', default='desert_dunes.world')
    use_nav2 = LaunchConfiguration('use_nav2', default='true')

    declare_use_sim_time = DeclareLaunchArgument(
        'use_sim_time',
        default_value='true',
        description='Use simulation (Gazebo) clock'
    )

    declare_world = DeclareLaunchArgument(
        'world',
        default_value='desert_dunes.world',
        description='World file name (desert_flat.world | desert_dunes.world)'
    )

    declare_use_nav2 = DeclareLaunchArgument(
        'use_nav2',
        default_value='true',
        description='Launch Nav2 navigation stack'
    )

    # -------------------------------------------------------
    # World path
    # -------------------------------------------------------
    world_path = PathJoinSubstitution([
        FindPackageShare('desert_robot'),
        'worlds',
        world_file
    ])

    # -------------------------------------------------------
    # 1. Gazebo server
    # -------------------------------------------------------
    gazebo_server = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_gazebo_ros, 'launch', 'gzserver.launch.py')
        ),
        launch_arguments={
            'world': world_path,
            'verbose': 'false'
        }.items()
    )

    # -------------------------------------------------------
    # 2. Gazebo client (GUI)
    # -------------------------------------------------------
    gazebo_client = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_gazebo_ros, 'launch', 'gzclient.launch.py')
        )
    )

    # -------------------------------------------------------
    # 3. Robot State Publisher
    # -------------------------------------------------------
    xacro_file = os.path.join(pkg_share, 'urdf', 'robot.xacro')

    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        output='screen',
        parameters=[{
            'use_sim_time': use_sim_time,
            'robot_description': open(xacro_file).read()
        }]
    )

    # Note: Use xacro to process the file properly
    robot_description_cmd = ExecuteProcess(
        cmd=['xacro', xacro_file],
        output='screen'
    )

    # -------------------------------------------------------
    # 4. Spawn Robot in Gazebo
    # -------------------------------------------------------
    spawn_robot = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_share, 'launch', 'spawn_robot.launch.py')
        ),
        launch_arguments={
            'use_sim_time': use_sim_time
        }.items()
    )

    # -------------------------------------------------------
    # 5. ros2_control - Joint State Broadcaster
    # -------------------------------------------------------
    joint_state_broadcaster = ExecuteProcess(
        cmd=['ros2', 'control', 'load_controller', '--set-state', 'active',
             'joint_state_broadcaster'],
        output='screen'
    )

    # -------------------------------------------------------
    # 6. ros2_control - Diff Drive Controller
    # -------------------------------------------------------
    diff_drive_controller = ExecuteProcess(
        cmd=['ros2', 'control', 'load_controller', '--set-state', 'active',
             'diff_drive_controller'],
        output='screen'
    )

    # -------------------------------------------------------
    # 7. Nav2 Navigation Stack
    # -------------------------------------------------------
    nav2_params_file = os.path.join(pkg_share, 'config', 'nav2_params.yaml')

    nav2_bringup = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_nav2_bringup, 'launch', 'navigation_launch.py')
        ),
        launch_arguments={
            'use_sim_time': use_sim_time,
            'params_file': nav2_params_file,
            'autostart': 'true'
        }.items()
    )

    # -------------------------------------------------------
    # 8. Metal Detector Node
    # -------------------------------------------------------
    metal_detector_node = Node(
        package='desert_robot',
        executable='metal_detector_node.py',
        name='metal_detector_node',
        output='screen',
        parameters=[{'use_sim_time': use_sim_time}]
    )

    # -------------------------------------------------------
    # 9. Detection Logger Node
    # -------------------------------------------------------
    detection_logger = Node(
        package='desert_robot',
        executable='detection_logger.py',
        name='detection_logger',
        output='screen',
        parameters=[{'use_sim_time': use_sim_time}]
    )

    # -------------------------------------------------------
    # 10. RViz2
    # -------------------------------------------------------
    rviz_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_share, 'launch', 'rviz.launch.py')
        ),
        launch_arguments={
            'use_sim_time': use_sim_time
        }.items()
    )

    # -------------------------------------------------------
    # Assemble launch description with proper delays
    # -------------------------------------------------------
    return LaunchDescription([
        declare_use_sim_time,
        declare_world,
        declare_use_nav2,

        # Start Gazebo immediately
        gazebo_server,
        gazebo_client,

        # Robot state publisher
        robot_state_publisher,

        # Spawn robot after 3 seconds (Gazebo needs time to start)
        TimerAction(
            period=3.0,
            actions=[spawn_robot]
        ),

        # Controllers after spawn (5 seconds)
        TimerAction(
            period=5.0,
            actions=[
                joint_state_broadcaster,
                diff_drive_controller
            ]
        ),

        # Nav2 after controllers (7 seconds)
        TimerAction(
            period=7.0,
            actions=[nav2_bringup]
        ),

        # Detector nodes after nav2 (9 seconds)
        TimerAction(
            period=9.0,
            actions=[
                metal_detector_node,
                detection_logger
            ]
        ),

        # RViz last (10 seconds)
        TimerAction(
            period=10.0,
            actions=[rviz_launch]
        ),
    ])
