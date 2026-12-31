"""Drive MARPY with a PS4 controller (USB, attached to WSL via usbipd).

Hold L1 (dead man's switch). Left stick: drive, right stick: turn.

Slower, e.g. for recording a map:
  ros2 launch marpy_bringup joy_teleop.launch.py speed:=0.2 turn:=0.8
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    speed_arg = DeclareLaunchArgument(
        name="speed",
        default_value="0.5",
        description="Speed at full stick [m/s]",
    )

    turn_arg = DeclareLaunchArgument(
        name="turn",
        default_value="2.0",
        description="Turn rate at full stick [rad/s]",
    )

    # Reads the controller (/dev/input/js0) and publishes /joy
    joy_node = Node(
        package="joy",
        executable="joy_node",
        name="joy_node",
        output="screen",
        parameters=[{"deadzone": 0.2, "coalesce_interval_ms": 50}],
    )

    # Turns /joy into /cmd_vel
    teleop_node = Node(
        package="teleop_twist_joy",
        executable="teleop_node",
        name="teleop_twist_joy_node",
        output="screen",
        parameters=[{
            "enable_button": 4,
            "axis_linear.x": 1,
            "axis_angular.yaw": 2,
            "scale_linear.x": ParameterValue(
                LaunchConfiguration("speed"), value_type=float),
            "scale_angular.yaw": ParameterValue(
                LaunchConfiguration("turn"), value_type=float),
        }],
    )

    return LaunchDescription([
        speed_arg,
        turn_arg,
        joy_node,
        teleop_node,
    ])
