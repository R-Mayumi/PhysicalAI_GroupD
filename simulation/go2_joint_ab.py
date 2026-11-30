"""Go2 joint command A/B experiment.

A: Hold all 12 joints with PD.
B: Same PD, plus +0.1 rad FR_hip target after 0.3 s.
No robot hardware communication.
"""
from pathlib import Path

import mujoco
import numpy as np

# Repositoryと同階層のupstreamディレクトリを参照する
MODEL_PATH = (
    Path(__file__).resolve().parents[2]
    / "upstream/unitree_mujoco"
    / "unitree_robots/go2/scene.xml"
)

KP = 20.0
KD = 1.0
STEP_TIME = 0.3
STEP_ANGLE = 0.1
END_TIME = 1.0


def simulate(model, qadr, vadr, hip_index, step_command):
    data = mujoco.MjData(model)
    mujoco.mj_resetDataKeyframe(model, data, 0)
    mujoco.mj_forward(model, data)

    home = data.qpos[qadr].copy()
    target = home.copy()
    records = []

    while data.time < END_TIME:
        target[:] = home

        if step_command and data.time >= STEP_TIME:
            target[hip_index] += STEP_ANGLE

        torque = (
            KP * (target - data.qpos[qadr])
            - KD * data.qvel[vadr]
        )

        data.ctrl[:] = np.clip(
            torque,
            model.actuator_ctrlrange[:, 0],
            model.actuator_ctrlrange[:, 1],
        )

        mujoco.mj_step(model, data)

        if not (
            np.all(np.isfinite(data.qpos))
            and np.all(np.isfinite(data.qvel))
        ):
            raise RuntimeError("Non-finite simulation state")

        records.append((
            data.time,
            data.qpos[qadr[hip_index]],
            data.qpos[2],
            data.ctrl[hip_index],
        ))

    return np.asarray(records)


def main():
    model = mujoco.MjModel.from_xml_path(str(MODEL_PATH))

    assert model.nu == 12, "Expected 12 actuators"

    names = [model.actuator(i).name for i in range(model.nu)]
    hip_index = names.index("FR_hip")

    qadr = []
    vadr = []

    for i in range(model.nu):
        joint_id = int(model.actuator_trnid[i, 0])
        qadr.append(int(model.jnt_qposadr[joint_id]))
        vadr.append(int(model.jnt_dofadr[joint_id]))

    qadr = np.array(qadr, dtype=int)
    vadr = np.array(vadr, dtype=int)

    a = simulate(model, qadr, vadr, hip_index, False)
    b = simulate(model, qadr, vadr, hip_index, True)

    pre = a[:, 0] <= STEP_TIME + 1e-9
    pre_diff = float(np.max(
        np.abs(a[pre, 1:3] - b[pre, 1:3])
    ))
    final_diff = float(b[-1, 1] - a[-1, 1])

    print("===== GO2 JOINT A/B =====")
    print("Model:", MODEL_PATH)
    print("MuJoCo:", mujoco.__version__)
    print("Actuators:", model.nu)
    print("Pre-step difference:", pre_diff)
    print("Final A hip:", float(a[-1, 1]))
    print("Final B hip:", float(b[-1, 1]))
    print("Final hip difference:", final_diff)
    print("Final base Z difference:", float(b[-1, 2] - a[-1, 2]))

    assert pre_diff < 1e-9, "Pre-step mismatch"
    assert final_diff > 0.02, "No sufficient command response"

    print("GO2_JOINT_AB_PASS")


if __name__ == "__main__":
    main()
