"""Launch MARPY in Gazebo with SLAM and RViz showing the map.

Drive from another terminal:
  ros2 run teleop_twist_keyboard teleop_twist_keyboard

Save the map when done:
  ros2 run nav2_map_server map_saver_cli -f my_map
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

    sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(bringup_dir, "launch", "sim.launch.py")
        ),
        launch_arguments={
            "world_name": LaunchConfiguration("world_name"),
            "rviz_config": os.path.join(bringup_dir, "config", "slam.rviz"),
        }.items(),
    )

    slam = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(bringup_dir, "launch", "slam.launch.py")
        ),
        launch_arguments={"use_sim_time": "true"}.items(),
    )

    return LaunchDescription([world_name_arg, sim, slam])
