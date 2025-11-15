import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():

    # --- 1. Get the URDF file path ---
    urdf_file_name = 'arm.urdf'
    urdf_path = os.path.join(
        get_package_share_directory('arm_simulation'),
        'urdf',
        urdf_file_name)

    # Read the URDF content
    with open(urdf_path, 'r') as f:
        robot_description_content = f.read()

    # --- 2. Start robot_state_publisher ---
    # This node reads /joint_states and publishes the /tf transforms
    robot_state_publisher_node = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        output='screen',
        parameters=[{'robot_description': robot_description_content}]
    )

    # --- 3. Start RViz ---
    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        arguments=['-d', os.path.join(get_package_share_directory('arm_simulation'), 'launch', 'sim.rviz')],
        output='screen'
    )

    # --- 4. Start joy_node ---
    # This node reads your controller
    joy_node = Node(
        package='joy',
        executable='joy_node',
        name='joy_node',
        output='screen'
    )

    # --- 5. Start your teleop_node ---
    # This node (from your other package) converts joy -> /joint_states
    teleop_node = Node(
        package='arm_teleop',
        executable='teleop_node', # The name from setup.py
        name='arm_teleop_node',
        output='screen'
    )

    return LaunchDescription([
        joy_node,
        teleop_node,
        robot_state_publisher_node,
        rviz_node
    ])
