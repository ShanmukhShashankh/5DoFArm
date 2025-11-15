import sys
if sys.prefix == '/usr':
    sys.real_prefix = sys.prefix
    sys.prefix = sys.exec_prefix = '/mnt/BambooCopter/Work/5DofArm/armSimulation/install/arm_simulation'
