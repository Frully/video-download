#!/usr/bin/env python3
"""Idempotent local bootstrap for the video-download skill.

Creates a project-local virtual environment, installs the pinned Python
dependencies, installs Playwright Chromium when needed, then runs the built-in
dependency doctor. System packages such as FFmpeg are diagnosed but never
installed implicitly.
"""

import argparse
import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
VENV_DIR = ROOT / '.venv'
REQUIREMENTS = ROOT / 'requirements.txt'
DOWNLOAD_SCRIPT = ROOT / 'scripts' / 'download.py'
MIN_PYTHON = (3, 10)
SCOPES_WITH_LOCAL_CHROMIUM = {'all', 'douyin', 'xiaohongshu', 'bilibili', 'login'}
VALID_SCOPES = (
    'all', 'douyin', 'xiaohongshu', 'bilibili', 'tiktok', 'generic', 'login'
)


def venv_python():
    if os.name == 'nt':
        return VENV_DIR / 'Scripts' / 'python.exe'
    return VENV_DIR / 'bin' / 'python'


def run(command, *, check=True):
    printable = ' '.join(str(part) for part in command)
    print(f'\n> {printable}', flush=True)
    return subprocess.run([str(part) for part in command], check=check)


def parse_args():
    parser = argparse.ArgumentParser(
        description='安装 video-download 的本地 Python/Chromium 依赖并运行诊断。'
    )
    parser.add_argument(
        'scope', nargs='?', default='all', choices=VALID_SCOPES,
        help='只为指定平台准备环境（默认: all）',
    )
    return parser.parse_args()


def main():
    args = parse_args()
    if sys.version_info < MIN_PYTHON:
        print(
            f'错误: 需要 Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]} 或更高版本；'
            f'当前为 {sys.version.split()[0]}。',
            file=sys.stderr,
        )
        return 1

    python = venv_python()
    if not python.exists():
        print(f'创建项目虚拟环境: {VENV_DIR}')
        run([sys.executable, '-m', 'venv', VENV_DIR])

    version_check = subprocess.run(
        [str(python), '-c', (
            'import sys; '
            f'raise SystemExit(sys.version_info < {MIN_PYTHON!r})'
        )]
    )
    if version_check.returncode != 0:
        print(
            f'错误: 现有 {VENV_DIR} 使用了过旧的 Python。'
            '请移走该目录后用 Python 3.10+ 重新运行本脚本。',
            file=sys.stderr,
        )
        return 1


    run([
        python, '-m', 'pip', 'install', '--disable-pip-version-check',
        '-r', REQUIREMENTS,
    ])

    if args.scope in SCOPES_WITH_LOCAL_CHROMIUM:
        run([python, '-m', 'playwright', 'install', 'chromium'])

    result = run(
        [python, DOWNLOAD_SCRIPT, 'doctor', args.scope],
        check=False,
    )
    if result.returncode != 0:
        print(
            '\nPython 与浏览器依赖已处理，但仍有系统依赖需要按上方提示安装。',
            file=sys.stderr,
        )
        return result.returncode

    print('\n环境准备完成。')
    return 0


if __name__ == '__main__':
    try:
        exit_code = main()
    except subprocess.CalledProcessError as exc:
        print(
            f'\n安装步骤失败（exit {exc.returncode}）: '
            f"{' '.join(str(part) for part in exc.cmd)}",
            file=sys.stderr,
        )
        exit_code = exc.returncode or 1
    raise SystemExit(exit_code)
