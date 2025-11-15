from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    
    joy_node = Node(
        package='joy',
        executable='joy_node',
        name='joy_node'
    )

    teleop_node = Node(
        package='arm_teleop',
        executable='teleop_node',
        name='arm_teleop_node',
        output='screen'
    )
    
    ai_model_node = Node(
        package='ai_processor',
        executable='model_node',
        name='ai_model_node',
        output='screen'
    )
    
    ui_node = Node(
        package='simple_ui',
        executable='ui_node',
        name='simple_ui_node',
        output='screen'
    )

    return LaunchDescription([
        joy_node,
        teleop_node,
        ai_model_node,
        ui_node
    ])
