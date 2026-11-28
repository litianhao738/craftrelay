"""Shared conditions, source provenance, and a labelled scripted reviewer."""

import hashlib
import json
import os
from pathlib import Path
import subprocess

from .intervention import write_json


# (coordination_mode, repair_rounds, scope_mode, progress_mode).
# Each condition adds one module to the previous one: legality repair (B: up to two rounds
# of replanning, with the verified repair scope S as a fallback when a plan is still
# illegal afterwards), automatic progress repair for legal but slow plans (C), and a person
# choosing at critical moments (H). A and B record progress problems without acting.
# C and H also show every agent the shared team board (memory_system.team_board; the
# --team_board flag, 'auto' by default, follows the progress mode) and send agents ahead
# to far materials (--progress_prestage). Every run's config.json stores these settings.
MECHANISM_VERSION = '2026-11-19'

CONDITIONS = {
    'A': ('diagnose', 0, 'off', 'log'),
    'B': ('repair', 2, 'auto', 'log'),
    'C': ('repair', 2, 'auto', 'auto'),
    'H': ('repair', 2, 'human', 'human'),
}


def apply_condition(args):
    if args.condition != 'custom':
        args.coordination_mode, args.repair_rounds, args.scope_mode, args.progress_mode = \
            CONDITIONS[args.condition]
    # The shared team board comes with the progress module (C and H) unless set explicitly.
    if getattr(args, 'team_board', None) == 'auto':
        args.team_board = 'on' if args.progress_mode in ('auto', 'human') else 'off'


def experiment_config(args, environment):
    root = Path(__file__).resolve().parents[1]
    paths = subprocess.check_output(
        ['git', 'ls-files', '--cached', '--others', '--exclude-standard', '-z'], cwd=root,
    ).decode('utf-8').split('\0')
    source = {}
    for name in sorted(set(paths) - {''}):
        path = root / name
        if path.is_file() and path.suffix in ('.py', '.yml', '.yaml', '.txt', '.ps1', '.json', '.toml'):
            source[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    return {
        **vars(args), 'environment': environment, 'mechanism_version': MECHANISM_VERSION,
        'git_head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root).decode().strip(),
        'source_sha256': hashlib.sha256(json.dumps(source, sort_keys=True).encode()).hexdigest(),
        'source_files': source,
        # Model names and settings only; keys are never recorded.
        'models': {key: os.getenv(key) for key in (
            'MODEL_PROFILE', 'LLM_PROVIDER', 'OPENAI_MODEL', 'OPENAI_EMBEDDING_MODEL',
            'QWEN_CHAT_MODEL', 'QWEN_EMBEDDING_MODEL', 'LLM_CHAT_MODEL', 'LLM_BASE_URL',
            'EMBEDDING_MODEL', 'EMBEDDING_BASE_URL', 'LLM_JSON_MODE', 'LLM_GENERATE_KWARGS',
            'AZURE_OPENAI_CHAT_DEPLOYMENT', 'AZURE_OPENAI_EMBEDDING_DEPLOYMENT',
        )},
        'execution_guard': True,
    }


class ScriptedReviewer:
    """Approve/reject after a fixed tick delay; never counted as human data.

    For a progress problem, 'approve' takes the recommended option and 'reject' skips
    (the automatic choice applies)."""

    def __init__(self, decision='approve', delay_steps=2):
        self.decision = decision
        self.delay_steps = delay_steps

    def poll(self, controller, step):
        pending = controller.pending
        if pending is None or step - pending['step'] < self.delay_steps:
            return
        path = controller.review_dir / f"{pending['id']}.response.json"
        if not path.exists():
            write_json(path, {
                'request_id': pending['id'], 'decision': self.decision,
                'read_seconds': 0, 'provider': 'scripted', 'delay_steps': self.delay_steps,
            })
