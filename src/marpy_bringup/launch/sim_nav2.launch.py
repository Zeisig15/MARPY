"""Launch MARPY in Gazebo with Nav2 and RViz.

Needs a map of the world, recorded with sim_slam.launch.py. Then click
"Nav2 Goal" in RViz and drag an arrow on the map: MARPY drives there.
"""

import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration


def generate_launch_description():
    bringup_dir = get_package_share_directory("marpy_bringup")

    world_name_arg = DeclareLaunchArgument(
        name="world_name",
        default_value="lidar_test",
        description="Gazebo world file name (without .sdf extension)",
    )

    map_arg = DeclareLaunchArgument(
        name="map",
        default_value="~/marpy/testraum_neu.yaml",
        description="Path to the map yaml file",
    )

    # First, so that a missing map stops the launch before Gazebo opens
    nav2 = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(bringup_dir, "launch", "nav2.launch.py")
        ),
        launch_arguments={
            "map": LaunchConfiguration("map"),
            "use_sim_time": "true",
        }.items(),
    )

    sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(bringup_dir, "launch", "sim.launch.py")
        ),
        launch_arguments={
            "world_name": LaunchConfiguration("world_name"),
            "rviz_config": os.path.join(
                get_package_share_directory("nav2_bringup"),
                "rviz",
                "nav2_default_view.rviz",
            ),
        }.items(),
    )

    return LaunchDescription([world_name_arg, map_arg, nav2, sim])
