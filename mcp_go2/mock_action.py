"""ROS・カメラを起動せず、呼び出し予定のファイル・引数だけを返す。"""
import json
import sys

print(json.dumps({'simulated': True, 'target_script': sys.argv[1],
                  'arguments': sys.argv[2:], 'hardware_executed': False,
                  'note': '呼び出し経路の模擬確認。移動・認識は実施していません。'}, ensure_ascii=False))
