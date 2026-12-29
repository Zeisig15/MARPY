"""Run Nav2 (localization on a saved map + navigation).

Needs a running robot (sim or real) that provides /scan, /odom and the
odom -> base_footprint transform. Do not run SLAM at the same time.

For simulation use sim_nav2.launch.py, which starts everything together.
"""

import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    OpaqueFunction,
)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration


def start_nav2(context):
    map_file = os.path.abspath(
        os.path.expanduser(LaunchConfiguration("map").perform(context))
    )
    if not os.path.isfile(map_file):
        raise RuntimeError(
            f"Map not found: {map_file}. Record one with sim_slam.launch.py "
            "and save it with map_saver_cli, or pass map:=/path/to/map.yaml"
        )

    return [IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                get_package_share_directory("nav2_bringup"),
                "launch",
                "bringup_launch.py",
            )
        ),
        launch_arguments={
            "map": map_file,
            "use_sim_time": LaunchConfiguration("use_sim_time"),
            "params_file": os.path.join(
                get_package_share_directory("marpy_bringup"),
                "config",
                "nav2_params.yaml",
            ),
        }.items(),
    )]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument(
            name="map",
            default_value="~/marpy/testraum_neu.yaml",
            description="Path to the map yaml file",
        ),
        DeclareLaunchArgument(
            name="use_sim_time",
            default_value="false",
            description="Use the Gazebo clock",
        ),
        OpaqueFunction(function=start_nav2),
    ])
