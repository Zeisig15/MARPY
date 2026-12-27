"""Run slam_toolbox (online async mapping) on /scan.

Publishes /map and the map -> odom transform. Needs a running robot (sim or
real) that provides /scan and the odom -> base_footprint transform.

For simulation use sim_slam.launch.py, which starts everything together.
"""

import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration


def generate_launch_description():
    use_sim_time_arg = DeclareLaunchArgument(
        name="use_sim_time",
        default_value="false",
        description="Use the Gazebo clock",
    )

    slam = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                get_package_share_directory("slam_toolbox"),
                "launch",
                "online_async_launch.py",
            )
        ),
        launch_arguments={
            "use_sim_time": LaunchConfiguration("use_sim_time"),
            "slam_params_file": os.path.join(
                get_package_share_directory("marpy_bringup"),
                "config",
                "slam_toolbox.yaml",
            ),
        }.items(),
    )

    return LaunchDescription([use_sim_time_arg, slam])
