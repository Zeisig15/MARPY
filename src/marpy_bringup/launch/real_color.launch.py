"""Real MARPY drives to a red object.

Starts everything: micro-ROS agent, robot, camera, RViz, PS4 controller, color
detector and follow node.

  ros2 launch marpy_bringup real_color.launch.py

Then switch MARPY off and on, so it connects to the agent. Hold R1 to let
it drive to the red object, L1 to drive by hand.

Dry run, the follow node does not move the robot:
  ros2 launch marpy_bringup real_color.launch.py test:=true

Other object: measure its area at the stop distance and pass stop_area.
"""

import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    GroupAction,
    IncludeLaunchDescription,
)
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PythonExpression
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    pkg_dir = get_package_share_directory("marpy_bringup")

    def argument(name, default, description):
        return DeclareLaunchArgument(
            name=name, default_value=default, description=description)

    def number(name, value_type):
        return ParameterValue(LaunchConfiguration(name), value_type=value_type)

    def include(filename, arguments):
        # Scoped, because joy_teleop has its own "speed" and "turn"
        return GroupAction([IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(pkg_dir, "launch", filename)),
            launch_arguments=arguments.items(),
        )])

    agent = Node(
        package="micro_ros_agent",
        executable="micro_ros_agent",
        output="screen",
        arguments=["udp4", "--port", "8888"],
        condition=IfCondition(LaunchConfiguration("agent")),
    )

    color_detector = Node(
        package="marpy_vision",
        executable="color_detector",
        name="color_detector",
        output="screen",
    )

    follow_node = Node(
        package="marpy_vision",
        executable="follow_node",
        name="follow_node",
        output="screen",
        parameters=[{
            "speed": number("speed", float),
            "stop_area": number("stop_area", int),
            "turn": number("turn", float),
            "drive_window": number("drive_window", float),
        }],
        remappings=[("/cmd_vel", PythonExpression([
            "'/cmd_vel_test' if '", LaunchConfiguration("test"),
            "'.lower() == 'true' else '/cmd_vel'",
        ]))],
    )

    return LaunchDescription([
        argument("speed", "0.5", "Forward command (0.5 is about 10 cm/s)"),
        argument("stop_area", "16000", "Stop at this box area [pixels]"),
        argument("turn", "0.6", "How strongly it steers to the object"),
        argument("drive_window", "0.5",
                 "Drive forward while the object is this close to the centre"),
        argument("test", "false", "true: publish to /cmd_vel_test only"),
        argument("agent", "true", "false: a micro-ROS agent already runs"),
        agent,
        include("real.launch.py", {
            "rviz_config": os.path.join(pkg_dir, "config", "color.rviz")}),
        include("joy_teleop.launch.py", {"speed": "0.5", "turn": "1.0"}),
        color_detector,
        follow_node,
    ])
