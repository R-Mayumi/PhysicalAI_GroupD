import os
import xacro

from launch import LaunchDescription
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory

def generate_launch_description():
    pkg = get_package_share_directory("go2_description")

    robot_description = xacro.process_file(
        os.path.join(pkg, "xacro", "robot.xacro")
    ).toxml()

    config = os.path.join(
        pkg, "config", "robot_control.yaml"
    )

    return LaunchDescription([
        Node(
            package="robot_state_publisher",
            executable="robot_state_publisher",
            parameters=[{
                "robot_description": robot_description
            }],
            output="screen",
        ),
        Node(
            package="controller_manager",
            executable="ros2_control_node",
            parameters=[config],
            remappings=[
                ("~/robot_description", "/robot_description")
            ],
            output="screen",
        ),
    ])
