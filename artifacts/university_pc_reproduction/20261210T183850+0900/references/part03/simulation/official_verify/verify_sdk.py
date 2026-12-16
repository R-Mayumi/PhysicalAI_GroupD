#!/usr/bin/env python3
"""Read exactly three SDK2 LowState samples from local Unitree MuJoCo Bridge."""
import time
from unitree_sdk2py.core.channel import ChannelFactoryInitialize, ChannelSubscriber
from unitree_sdk2py.idl.unitree_go.msg.dds_ import LowState_


def main():
    count = [0]

    def received(message):
        if count[0] < 3:
            count[0] += 1
            print(
                f"SDK_SAMPLE #{count[0]} slots={len(message.motor_state)} "
                f"motor0_q={message.motor_state[0].q:.6f}", flush=True
            )

    ChannelFactoryInitialize(1, "lo")
    subscriber = ChannelSubscriber("rt/lowstate", LowState_)
    subscriber.Init(received, 10)
    try:
        deadline = time.monotonic() + 15
        while count[0] < 3 and time.monotonic() < deadline:
            time.sleep(0.1)
    finally:
        subscriber.Close()
    if count[0] < 3:
        print("SDK2_LOWSTATE_FAIL", flush=True)
        return 1
    print("SDK2_LOWSTATE_PASS", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
