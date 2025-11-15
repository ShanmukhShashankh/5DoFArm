from setuptools import find_packages, setup
import os
from glob import glob

package_name = 'ai_processor'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'ai_processor', 'cnn_model'), 
         glob('ai_processor/cnn_model/*')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='shanmukhshashankh',
    maintainer_email='shanmukhshashankh@proton.me',
    description='TODO: Package description',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'model_node = ai_processor.model_node:main',
        ],
    },
)
