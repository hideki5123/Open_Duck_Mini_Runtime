from pypot.feetech import FeetechSTS3215IO
import time

joints = {
    "left_hip_yaw": 20,
    "left_hip_roll": 21,
    "left_hip_pitch": 22,
    "left_knee": 23,
    "left_ankle": 24,
    "neck_pitch": 30,
    "head_pitch": 31,
    "head_yaw": 32,
    "head_roll": 33,
    "right_hip_yaw": 10,
    "right_hip_roll": 11,
    "right_hip_pitch": 12,
    "right_knee": 13,
    "right_ankle": 14,
}

joints_inv = {v: k for k, v in joints.items()}

ids = list(joints.values())
io = FeetechSTS3215IO("/dev/ttyACM0")
stored_offsets = {}

for current_id in ids:
    joint_name = joints_inv[current_id]
    print("Configuring", joint_name)

    io.set_lock({current_id: 0})
    io.set_maximum_acceleration({current_id: 0})
    io.set_acceleration({current_id: 0})
    io.set_P_coefficient({current_id: 32})
    io.set_I_coefficient({current_id: 0})
    io.set_D_coefficient({current_id: 0})
    io.set_offset({current_id: 0})

    io.set_lock({current_id: 1})
    io.enable_torque([current_id])
    io.set_goal_position({current_id: 0})
    time.sleep(1)

    io.disable_torque([current_id])
    print(
        "  -> Torque is now off. Align the joint mechanically to its desired zero,"
        " then press Enter to store it."
    )
    input("Press Enter once the joint is aligned, or Ctrl+C to cancel...")

    try:
        aligned_readings = io.get_present_position([current_id])
    except Exception as exc:
        print(f"  -> Failed to read position ({exc}), skipping offset write for this joint.")
        io.enable_torque([current_id])
        continue

    if not aligned_readings:
        print("  -> No position data returned, skipping offset write for this joint.")
        io.enable_torque([current_id])
        continue

    aligned_position = aligned_readings[0]
    offset = -aligned_position
    try:
        io.set_lock({current_id: 0})
        # Persist the mechanical zero as a firmware-level offset.
        io.set_offset({current_id: offset})
        io.set_lock({current_id: 1})
        time.sleep(0.2)
    except Exception as exc:
        print(f"  -> Failed to write offset ({exc}), skipping this joint.")
        try:
            io.set_lock({current_id: 1})
        except Exception:
            pass
        io.enable_torque([current_id])
        continue

    io.enable_torque([current_id])
    io.set_goal_position({current_id: 0})
    time.sleep(1)
    confirmed_position = io.get_present_position([current_id])[0]
    print(
        f"  -> Stored offset {offset:.2f}°, servo reports {confirmed_position:.2f}° after calibration"
    )
    stored_offsets[joint_name] = offset

print("=== Zero calibration complete ===")
for name, offset in stored_offsets.items():
    print(f"{name}: offset {offset:.2f}°")
