"""Drive a simulated owner in a separate keyboard window using MuJoCo odometry."""

import asyncio
from datetime import datetime,timezone
import math
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time
from types import SimpleNamespace

import pygame
from unitree_sdk2py.core.channel import ChannelFactoryInitialize, ChannelPublisher, ChannelSubscriber
from unitree_sdk2py.idl.default import unitree_go_msg_dds__UwbState_
from unitree_sdk2py.idl.unitree_go.msg.dds_ import SportModeState_, UwbState_

from go2_owner_call import DEFAULT_HOLD_SECONDS, STALE_SECONDS, UWB_TOPIC, monitor
from make_code.perception.src.tts import save_speech


NEAR_M = 2.0
FAR_M = 3.0
HOLD_SECONDS = DEFAULT_HOLD_SECONDS
WALK_SPEED = 1.8
SCALE = 51
CENTER = pygame.Vector2(300, 370)


def draw(screen, fonts, origin, robot, owner, distance, alerts, playing):
    title, body = fonts
    screen.fill('#101921')

    def label(text, point, color='#d7e7ee', font=body):
        screen.blit(font.render(text, True, color), point)

    def point(position):
        delta = (position - origin) * SCALE
        return round(CENTER.x + delta.x), round(CENTER.y - delta.y)

    label('Go2 owner-call test', (24, 16), font=title)
    label('Arrow keys / WASD: walk    R: reset    Esc: quit', (25, 56))
    for offset in range(-5, 6):
        x = int(CENTER.x + offset * SCALE)
        y = int(CENTER.y + offset * SCALE)
        pygame.draw.line(screen, '#263741', (x, 115), (x, 625))
        pygame.draw.line(screen, '#263741', (45, y), (555, y))
    if robot is not None and owner is not None:
        robot_point, owner_point = point(robot), point(owner)
        pygame.draw.circle(screen, '#3e7365', robot_point, round(NEAR_M * SCALE), width=1)
        pygame.draw.circle(screen, '#ac8354', robot_point, round(FAR_M * SCALE), width=2)
        pygame.draw.line(screen, '#a2b9c6', robot_point, owner_point, width=2)
        pygame.draw.circle(screen, '#6fd7ae', robot_point, 11)
        pygame.draw.circle(screen, '#7bc4fb', owner_point, 9)
        label('Go2', (robot_point[0] - 16, robot_point[1] + 14))
        label('You', (owner_point[0] - 15, owner_point[1] - 27))

    if distance is None:
        state = 'Waiting for live Go2 odometry...'
    elif playing:
        state = f'{distance:.2f} m    Playing "Koko da yo"'
    elif distance >= FAR_M:
        state = f'{distance:.2f} m    Far zone (hold {HOLD_SECONDS:g} s to alert)'
    elif distance <= NEAR_M:
        state = f'{distance:.2f} m    Near zone (ready to alert again)'
    else:
        state = f'{distance:.2f} m    Between thresholds'
    label(state, (25, 651))
    label(f'Alerts: {alerts}    Inner ring: 2 m    Outer ring: 3 m', (25, 685))
    pygame.display.flip()


async def interact(sound, session_log):
    screen = pygame.display.set_mode((600, 725))
    pygame.display.set_caption('Go2 owner-call keyboard test')
    pygame.font.init()
    fonts = pygame.font.Font(None, 37), pygame.font.Font(None, 25)
    ChannelFactoryInitialize(1, 'lo')
    uwb = ChannelPublisher(UWB_TOPIC, UwbState_)
    uwb.Init()
    odometer = ChannelSubscriber('rt/sportmodestate', SportModeState_)
    subscriber = ChannelSubscriber(UWB_TOPIC, UwbState_)
    latest = None
    channel = None
    alerts = 0
    last_zone = None
    last_audio_at = None
    directory = session_log.parent
    state_file = directory / "uwb.json"
    trajectory = directory / "owner-trajectory.json"
    trajectory_revision = None

    def receive(state):
        nonlocal latest
        x, y = state.position[:2]
        if math.isfinite(x) and math.isfinite(y):
            latest = (time.monotonic(), (x, y))

    async def play(still_far):
        nonlocal alerts, channel, last_audio_at
        if still_far():
            channel = sound.play()
            if channel is None:
                raise RuntimeError('PC audio playback could not allocate a mixer channel.')
            alerts += 1
            last_audio_at=datetime.now(timezone.utc).isoformat()
            print(f"AUDIO_START {alerts} {time.monotonic():.6f}", flush=True)
            while channel.get_busy():
                await asyncio.sleep(0.05)
            print(f"AUDIO_DONE {alerts} {time.monotonic():.6f}", flush=True)

    odometer.Init(receive)
    args = SimpleNamespace(far_m=FAR_M, near_m=NEAR_M, hold_s=HOLD_SECONDS, check=False)
    notification = asyncio.create_task(monitor(subscriber, args, play))
    origin = owner = robot = None
    previous = time.monotonic()
    next_sample = 0.0
    simulator_ready = False
    print('KEYBOARD_WINDOW_READY', flush=True)
    try:
        while not (directory / "stop.request").exists():
            reset = False
            for event in pygame.event.get():
                if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                    return
                if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                    reset = True
            if notification.done():
                await notification
                return
            now = time.monotonic()
            elapsed, previous = min(now - previous, 0.1), now
            position = latest
            distance = None
            if not simulator_ready and session_log.is_file():
                simulator_ready = 'Viewer ready in FIXEDSTAND' in session_log.read_text()
            if simulator_ready and position is not None and now - position[0] <= STALE_SECONDS:
                robot = pygame.Vector2(position[1])
                if origin is None:
                    origin = robot.copy()
                    print('SIMULATED_UWB_READY', flush=True)
                if owner is None or reset:
                    owner = robot + (1, 0)
                keys = pygame.key.get_pressed()
                direction = pygame.Vector2(
                    int(keys[pygame.K_RIGHT] or keys[pygame.K_d]) - int(keys[pygame.K_LEFT] or keys[pygame.K_a]),
                    int(keys[pygame.K_UP] or keys[pygame.K_w]) - int(keys[pygame.K_DOWN] or keys[pygame.K_s]),
                )
                if direction.length_squared():
                    owner += direction.normalize() * WALK_SPEED * elapsed
                    owner.x = max(origin.x - 4.8, min(origin.x + 4.8, owner.x))
                    owner.y = max(origin.y - 4.8, min(origin.y + 4.8, owner.y))
                if trajectory.is_file():
                    fixture=json.loads(trajectory.read_text())
                    if fixture["revision"] != trajectory_revision:
                        trajectory_revision=fixture["revision"]
                        offset={"near":1.0,"far":4.5}[fixture["owner_position"]]
                        owner=origin+(offset,0)
                        print(f"OWNER_FIXTURE {trajectory_revision} {offset:.3f}",flush=True)
                distance = owner.distance_to(robot)
                zone = 'near' if distance <= NEAR_M else 'far' if distance >= FAR_M else 'between'
                if zone != last_zone:
                    print(f"ZONE {zone} {distance:.3f} {now:.6f}", flush=True)
                    last_zone = zone
                if now >= next_sample:
                    message = unitree_go_msg_dds__UwbState_()
                    message.distance_est = distance
                    message.enabled_from_app = 1
                    if not uwb.Write(message):
                        raise RuntimeError('Could not write simulated UWB sample.')
                    next_sample = now + 0.08
                    staging=state_file.with_suffix(".tmp")
                    staging.write_text(json.dumps(dict(distance=distance, zone=zone, alerts=alerts,
                        playing=bool(channel and channel.get_busy()), mono_ns=time.monotonic_ns(),
                        source="virtual_owner+rt/sportmodestate", session_id=directory.name, last_audio_at=last_audio_at)))
                    staging.replace(state_file)
            draw(screen, fonts, origin, robot, owner, distance, alerts, bool(channel and channel.get_busy()))
            await asyncio.sleep(1 / 30)
    finally:
        notification.cancel()
        await asyncio.gather(notification, return_exceptions=True)
        odometer.Close()
        uwb.Close()


def main(session_log):
    pygame.mixer.pre_init(frequency=48000, size=-16, channels=1)
    pygame.mixer.init()
    try:
        with TemporaryDirectory(prefix='owner-call-sim-') as directory:
            wav = Path(directory) / 'koko-dayo.wav'
            save_speech('ここだよ。', wav)
            asyncio.run(interact(pygame.mixer.Sound(str(wav)), Path(session_log)))
    finally:
        pygame.quit()


if __name__ == '__main__':
    main(sys.argv[1])
