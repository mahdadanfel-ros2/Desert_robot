# 🤖 DesertFinder — Autonomous Desert Robot Simulation

**ROS2 + Gazebo** — Metal detection simulation in a desert environment

---

## 📋 Project Overview

**DesertFinder** is a simulated 6-wheel autonomous robot that:
- Navigates a desert terrain (dunes, sand, rocks) using **Nav2**
- Avoids obstacles (rocks) detected via a **3D LiDAR**
- Simulates a **metal detector** that signals when near buried gold nuggets
- Logs every detection with GPS coordinates to a CSV file
- Displays everything in **RViz2** (camera, LiDAR, detections map)

---

## 🗂️ Repository Structure

```
desert_robot_ws/
└── src/
    └── desert_robot/
        ├── urdf/               # Robot description (XACRO)
        │   ├── robot.xacro
        │   ├── chassis.xacro
        │   ├── wheels.xacro
        │   └── sensors.xacro
        ├── worlds/             # Gazebo world files
        │   ├── desert_flat.world    ← Simple flat terrain (quick test)
        │   ├── desert_dunes.world   ← Full dune terrain
        │   └── textures/       # Heightmap + texture images (see below)
        ├── config/
        │   ├── nav2_params.yaml        # Nav2 configuration (desert-tuned)
        │   ├── controllers.yaml        # ros2_control diff-drive
        │   ├── metal_detectors.yaml    # Metal object positions & params
        │   ├── waypoints.yaml          # GPS waypoints for the mission
        │   └── desert_robot.rviz       # RViz2 display config
        ├── launch/
        │   ├── simulation.launch.py    # ← MAIN LAUNCH FILE
        │   ├── spawn_robot.launch.py
        │   └── rviz.launch.py
        └── scripts/
            ├── metal_detector_node.py   # Core metal detector logic
            ├── detection_logger.py      # Saves detections to CSV
            └── simple_waypoint_follower.py  # Simple nav (no Nav2)
```

---

## 🔧 Prerequisites

### Ubuntu 22.04 + ROS2 Humble (recommended)

```bash
# ROS2 Humble
sudo apt install ros-humble-desktop

# Gazebo (Classic)
sudo apt install gazebo ros-humble-gazebo-ros-pkgs ros-humble-gazebo-ros2-control

# Nav2
sudo apt install ros-humble-navigation2 ros-humble-nav2-bringup

# ros2_control
sudo apt install ros-humble-ros2-control ros-humble-ros2-controllers

# Robot tools
sudo apt install ros-humble-robot-state-publisher ros-humble-xacro

# Python deps
pip3 install pyyaml
```

---

## 🚀 Build & Install

```bash
cd ~/desert_robot_ws
source /opt/ros/humble/setup.bash
colcon build --symlink-install
source install/setup.bash
```

---

## ▶️ Run the Simulation

### Quick start (flat terrain, no textures needed):
```bash
source ~/desert_robot_ws/install/setup.bash
ros2 launch desert_robot simulation.launch.py world:=desert_flat.world
```

### Full dune terrain (requires heightmap texture):
```bash
# First: add textures to worlds/textures/ (see worlds/textures/README.md)
ros2 launch desert_robot simulation.launch.py world:=desert_dunes.world
```

---

## 🗺️ What Opens Automatically

| Window | Shows |
|--------|-------|
| **Gazebo** | Robot rolling in the desert, gold nuggets, rocks |
| **RViz2** | LiDAR point cloud, odometry path, Nav2 costmaps, detection markers |

---

## 🤖 Autonomous Navigation

### Option A — Nav2 (full obstacle avoidance, recommended)
Waypoints are pre-loaded from `config/waypoints.yaml`.  
In RViz2, use **2D Goal Pose** to send individual goals, or run:

```bash
# Send the robot through all 10 waypoints automatically
ros2 run desert_robot simple_waypoint_follower.py
```

### Option B — Simple follower (no Nav2)
Launch with `use_nav2:=false` and run the simple follower:

```bash
ros2 launch desert_robot simulation.launch.py use_nav2:=false
ros2 run desert_robot simple_waypoint_follower.py
```

---

## 🔍 Metal Detector

### Topics
| Topic | Type | Description |
|-------|------|-------------|
| `/metal_detector/signal` | `std_msgs/Float64` | Current signal (0.0 – 1.0) |
| `/metal_detector/detection` | `geometry_msgs/PointStamped` | Confirmed detection position |
| `/metal_detector/status` | `std_msgs/String` | Human-readable detection message |

### Watch the signal live:
```bash
ros2 topic echo /metal_detector/signal
```

### See detections:
```bash
ros2 topic echo /metal_detector/detection
```

### Detection formula:
```
signal = max_intensity / (distance_to_object + 1.0)
```
Detection is **confirmed** when `signal > 0.3` for more than **2 seconds**.

### Configure objects & thresholds:
Edit `config/metal_detectors.yaml`

---

## 📍 Waypoints

Edit `config/waypoints.yaml` to customize the robot's mission path.  
10 waypoints are pre-configured, passing near all 5 gold nuggets.

---

## 📄 Detection Log

Every confirmed detection is automatically saved to:
```
~/desert_robot_detections_YYYYMMDD_HHMMSS.csv
```

Format:
```
detection_id, timestamp, robot_x, robot_y, robot_z, notes
1, 2024-01-15 10:23:45, 14.7, 21.9, 0.5, sim_time=45.23
```

---

## 🔬 Robot Specifications

| Parameter | Value |
|-----------|-------|
| Type | 6-wheel skid-steer (6x6) |
| Dimensions | 1.2m × 0.8m × 0.5m |
| Mass | 120 kg |
| Ground clearance | 0.35 m |
| Max speed | 2 m/s (sand) / 3 m/s (hard) |
| LiDAR | 360° × 16 channels, 50m range |
| Camera | RGB 640×480 @ 30fps |
| GPS | 5 Hz, ±0.5m accuracy |
| IMU | 100 Hz |
| Metal detector | 10 Hz, radius 2–3.5m |

---

## 🐛 Troubleshooting

### Robot falls through the ground
```bash
# Increase spawn height in spawn_robot.launch.py: -z 1.0
```

### Nav2 doesn't start
```bash
# Check if a map is needed - the config uses empty map for open terrain
ros2 topic list | grep costmap
```

### Metal detector not publishing
```bash
ros2 node list | grep metal
ros2 topic echo /metal_detector/signal
```

### Gazebo very slow
- Use `desert_flat.world` instead of `desert_dunes.world`
- Reduce LiDAR samples in `urdf/sensors.xacro`: `<samples>180</samples>`

---

## 📦 Dependencies Summary

```
ros-humble-desktop
ros-humble-gazebo-ros-pkgs
ros-humble-gazebo-ros2-control
ros-humble-navigation2
ros-humble-nav2-bringup
ros-humble-ros2-control
ros-humble-ros2-controllers
ros-humble-robot-state-publisher
ros-humble-xacro
ros-humble-rviz2
```

---

## 📜 License

MIT License — Free to use, modify, and distribute.

---

## 🗒️ Technical Notes

- **Skid-steer**: The diff_drive_controller averages the 3 wheels per side.  
  For true 6-wheel independent control, replace with a custom skid-steer plugin.
- **Metal detector**: Uses simplified distance-based formula — not real EM simulation.
- **Heightmap**: The dune terrain requires a greyscale PNG — see `worlds/textures/README.md`.
- **Nav2 tuning**: Parameters are tuned for open desert (larger tolerances, faster speed).
