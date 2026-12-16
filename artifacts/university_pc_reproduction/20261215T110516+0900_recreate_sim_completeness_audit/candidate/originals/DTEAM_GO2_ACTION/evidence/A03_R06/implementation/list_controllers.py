"""Reuse the Humble list verb and renderer with a process-owned direct node."""
from argparse import ArgumentParser
from ros2controlcli.verb.list_controllers import ListControllersVerb
verb=ListControllersVerb()
parser=ArgumentParser()
verb.add_arguments(parser, "ros2 control list_controllers")
args=parser.parse_args()
args.no_daemon=True
raise SystemExit(verb.main(args=args))
