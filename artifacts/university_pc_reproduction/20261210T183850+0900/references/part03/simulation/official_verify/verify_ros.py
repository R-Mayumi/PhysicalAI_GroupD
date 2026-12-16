#!/usr/bin/env python3
"""Read Unitree LowState and SportModeState from ROS2; never publish controls."""
import time
import rclpy
from unitree_go.msg import LowState, SportModeState


def main():
    count = {"low": 0, "sport": 0}
    rclpy.init()
    node = rclpy.create_node("go2_official_verify_readonly")

    def low_cb(msg):
        if count["low"] < 3:
            count["low"] += 1
            print(
                f"ROS_LOWSTATE #{count['low']} slots={len(msg.motor_state)} "
                f"motor0_q={msg.motor_state[0].q:.6f}", flush=True
            )

    def sport_cb(msg):
        if count["sport"] < 3:
            count["sport"] += 1
            print(
                f"ROS_SPORTSTATE #{count['sport']} mode={msg.mode} "
                f"error_code={msg.error_code} position={list(msg.position)}",
                flush=True,
            )

    low_sub = node.create_subscription(LowState, "/lowstate", low_cb, 10)
    sport_sub = node.create_subscription(SportModeState, "/sportmodestate", sport_cb, 10)
    try:
        deadline = time.monotonic() + 15
        while (count["low"] < 3 or count["sport"] < 3) and time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=0.2)
    finally:
        node.destroy_node()
        rclpy.shutdown()
    if count["low"] >= 3 and count["sport"] >= 3:
        print("ROS2_STATES_PASS", flush=True)
        return 0
    print(f"ROS2_STATES_FAIL low={count['low']} sport={count['sport']}", flush=True)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
