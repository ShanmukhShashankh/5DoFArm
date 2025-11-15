import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():

    urdf_file_name = 'arm.urdf'
    urdf_path = os.path.join(
        get_package_share_directory('arm_simulation'),
        'urdf',
        urdf_file_name)

    with open(urdf_path, 'r') as f:
        robot_description_content = f.read()

    robot_state_publisher_node = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        output='screen',
        parameters=[{'robot_description': robot_description_content}]
    )

    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        arguments=['-d', os.path.join(get_package_share_directory('arm_simulation'), 'launch', 'sim.rviz')],
        output='screen'
    )

    joy_node = Node(
        package='joy',
        executable='joy_node',
        name='joy_node',
        output='screen'
    )

    teleop_node = Node(
        package='arm_teleop',
        executable='teleop_node', 
        name='arm_teleop_node',
        output='screen'
    )

    return LaunchDescription([
        joy_node,
        teleop_node,
        robot_state_publisher_node,
        rviz_node
    ])
