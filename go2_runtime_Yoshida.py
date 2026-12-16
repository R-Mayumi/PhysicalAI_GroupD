"""実機の時系列ログと、実機で確認した状態表による動作許可。標準ライブラリのみ。"""
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import threading
import time
import uuid


class EventLog:
    def __init__(self, directory):
        directory = Path(directory).expanduser().resolve()
        directory.mkdir(parents=True, exist_ok=True)
        self.path = directory / (datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S_') + uuid.uuid4().hex + '.jsonl')
        self.file = self.path.open('x', encoding='utf-8')
        self.lock = threading.Lock()
        self.started = time.monotonic()
        self.sequence = 0
        self.last = {}
        self.closed = False
        self.failed = None
        self.write('session_start')

    def write(self, event, **data):
        with self.lock:
            if self.failed:
                raise OSError('ログ保存に失敗しています。動作を継続できません。') from self.failed
            if self.closed:
                return
            self.sequence += 1
            record = dict(sequence=self.sequence, utc=datetime.now(timezone.utc).isoformat(),
                          elapsed_s=time.monotonic()-self.started, event=event, **data)
            try:
                self.file.write(json.dumps(record, ensure_ascii=False, allow_nan=False) + '\n')
                self.file.flush()
            except (OSError, ValueError) as exc:
                self.failed = exc
                raise

    def state(self, topic, state):
        # 変化は全件、同じ状態も1秒ごと。20HzのMoveは省略せず別途全送信を記録する。
        signature = (state.get('mode'), state.get('error_code'))
        with self.lock:
            old, at = self.last.get(topic, (None, -math.inf))
            changed = signature != old
            if not changed and state['received'] - at < 1:
                return
            self.last[topic] = signature, state['received']
        self.write('state_change' if changed else 'state_sample', topic=topic, state=state)

    def close(self):
        with self.lock:
            self.closed = True
            self.file.close()


class StatePolicy:
    """カスタム状態表、または識別できた制御系の内蔵ルールで動作を判定。"""
    def __init__(self, document, *, require_robot_verification=True):
        if require_robot_verification and (document.get('verified_on_robot') is not True or not document.get('robot_firmware')):
            raise ValueError('状態表には実機照合済みの印と機体・ファームウェア情報が必要です。')
        self.source = document.get('source', 'custom_state_policy')
        self.states = document['states']
        self.actions = document['actions']
        self.active = None
        self.action = None
        if not self.states or not self.actions:
            raise ValueError('statesとactionsが必要です。')
        for name, match in self.states.items():
            for field in ('mode', 'error_code'):
                values = match[field]
                if not values or any(type(v) is not int or v < 0 for v in values):
                    raise ValueError(f'{name}.{field}は非負整数の配列にしてください。')
            if 'body_height_m' in match:
                lo, hi = match['body_height_m']
                if not all(type(v) in (int, float) and math.isfinite(v) for v in (lo, hi)) or lo >= hi:
                    raise ValueError('body_height_mの範囲が不正です。')
        for action, rule in self.actions.items():
            for key in ('allow_from', 'skip_from', 'transient', 'complete'):
                if not isinstance(rule.get(key), list) or set(rule[key]) - self.states.keys():
                    raise ValueError(f'{action}.{key}の状態名が不正です。')
            if set(rule['allow_from']) & set(rule['skip_from']):
                raise ValueError('allow_fromとskip_fromは重複できません。')
            if not rule['complete'] or type(rule.get('timeout_s')) not in (int, float) or not 0 < rule['timeout_s'] <= 30:
                raise ValueError('completeと0秒超〜30秒のtimeout_sが必要です。')

    @classmethod
    def load(cls, path):
        try:
            return cls(json.loads(Path(path).expanduser().read_text(encoding='utf-8')))
        except (KeyError, TypeError) as exc:
            raise ValueError('状態表の形式が不正です。states/actionsと各必須項目を確認してください。') from exc

    @property
    def codes(self):
        return {code for match in self.states.values() for code in match['error_code']}

    @classmethod
    def for_controller(cls, name):
        """CheckModeでmcfと識別できた場合のみ使用。実機照合済みの表とは区別する。

        対応名の参考（非公式の制御系解析）:
        https://legion1581.github.io/unitree_webrtc_sdk/go2/sport/#current-motion-mode
        """
        if name != 'mcf':
            return None
        states = {
            'ready': {'mode':[0], 'error_code':[100, 1013, 2010]},
            'moving': {'mode':[0], 'error_code':[1005]},
            'locked': {'mode':[0], 'error_code':[1002]},
            'lying': {'mode':[0], 'error_code':[1004]},
            'damping': {'mode':[0], 'error_code':[1001]},
            'lowering': {'mode':[0], 'error_code':[2006]},
            'sitting': {'mode':[0], 'error_code':[1007]},
            'waving': {'mode':[0], 'error_code':[1006]},
            'idle': {'mode':[0], 'error_code':[0]},
        }

        def rule(start, complete, *, skip=(), transient=(), timeout=8):
            return {'allow_from':list(start), 'skip_from':list(skip), 'transient':list(transient),
                    'complete':list(complete), 'timeout_s':timeout}

        actions = {action:rule(['ready', 'locked'], ['ready', 'moving'], timeout=3)
                   for action in ('forward', 'backward', 'left', 'right')}
        actions.update({
            'stand':rule(['lying', 'damping', 'sitting'], ['ready', 'locked'], skip=['ready', 'locked']),
            'sit':rule(['ready', 'locked'], ['lying', 'damping'], skip=['lying', 'damping'], transient=['lowering']),
            'sit_down':rule(['ready', 'locked'], ['sitting'], skip=['sitting']),
            'shake_hand':rule(['ready', 'locked'], ['ready'], transient=['waving']),
        })
        return cls({'source':'builtin_mcf', 'states':states, 'actions':actions},
                   require_robot_verification=False)

    def classify(self, state):
        matches = []
        for name, match in self.states.items():
            if any(state.get(key) not in match[key] for key in ('mode', 'error_code')):
                continue
            if 'body_height_m' in match:
                height = state.get('body_height')
                lo, hi = match['body_height_m']
                if height is None or not math.isfinite(height) or not lo <= height <= hi:
                    continue
            matches.append(name)
        if len(matches) != 1:
            raise ValueError(f'機体状態を一意に判定できません：mode={state.get("mode")}, error_code={state.get("error_code")}')
        return matches[0]

    def check(self, state):
        current = self.classify(state)
        if self.active:
            rule = self.active
            allowed = set(rule['allow_from'] + rule['transient'] + rule['complete'])
            if current not in allowed:
                raise ValueError(f'動作中に想定外の状態へ変化しました：{current}')
        return current

    def begin(self, action, state):
        current = self.check(state)
        rule = self.actions.get(action)
        if rule is None:
            raise ValueError(f'状態表に{action}の許可条件がありません。')
        if current in rule['skip_from']:
            return 'skip', current
        if current not in rule['allow_from']:
            raise ValueError(f'{current}から{action}は開始できません。')
        self.active = rule
        self.action = action
        return 'allow', current


def show_log(path):
    """実機接続なしでJSONLを簡易表示。詳細な速度引数などは元のJSONLに保存。"""
    print('連番   経過秒 イベント                 mode error_code 指令/action 応答 判断・引数')
    for line in Path(path).read_text(encoding='utf-8').splitlines():
        record = json.loads(line)
        state = record.get('state', {})
        action = record.get('action', '')
        if isinstance(action, dict):
            action = action.get('action', '')
        print(f"{record['sequence']:5} {record['elapsed_s']:8.3f} {record['event']:24} "
              f"{str(state.get('mode', '-')):>4} {str(state.get('error_code', '-')):>10} "
              f"{record.get('method', action)} {record.get('return_code', '')} "
              f"{record.get('decision', '')} {record.get('current_state', '')} "
              f"{json.dumps(record['arguments'], ensure_ascii=False) if 'arguments' in record else ''}")


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='Go2の保存済みログを表示。実機へ接続しません。')
    parser.add_argument('--view', required=True, type=Path)
    show_log(parser.parse_args().view)
