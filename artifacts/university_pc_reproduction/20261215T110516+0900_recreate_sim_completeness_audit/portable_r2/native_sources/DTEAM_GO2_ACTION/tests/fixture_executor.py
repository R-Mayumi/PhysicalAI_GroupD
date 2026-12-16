"""Controlled non-motion backend. No ROS, SDK, or subprocess dependencies."""
import time
from adapter import Measurement

def fixture_executor(run, stopping, audit):
    def execute(received_ns):
        start=time.monotonic()
        audit("dispatch",event="fixture_started",physical_dispatch=False)
        deadline=start+6
        while not (run/"fixture.release").exists() and not stopping.wait(.025) and time.monotonic()<deadline:
            pass
        return Measurement("fixture",time.monotonic()-start,failure="NON_MOTION_FIXTURE",exit_code=0)
    return execute
