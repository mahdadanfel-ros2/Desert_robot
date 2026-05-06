from setuptools import setup

package_name = 'desert_robot'

setup(
    name=package_name,
    version='1.0.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='developer',
    maintainer_email='dev@example.com',
    description='DesertFinder - Autonomous desert robot with metal detection',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'metal_detector_node = desert_robot.scripts.metal_detector_node:main',
            'detection_logger = desert_robot.scripts.detection_logger:main',
            'simple_waypoint_follower = desert_robot.scripts.simple_waypoint_follower:main',
        ],
    },
)
