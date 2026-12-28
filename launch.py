"""为组员准备独立的课堂环境，启动只在本机访问的 Python 服务。"""
import argparse
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENV = ROOT / ".venv"
PYTHON = ENV / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
REQUIREMENTS = ROOT / "requirements.txt"


def packages_ready():
    for line in REQUIREMENTS.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        name, wanted = line.strip().split("==")
        try:
            if metadata.version(name) != wanted:
                return False
        except metadata.PackageNotFoundError:
            return False
    return True


def confirm(args, message):
    if args.check:
        raise RuntimeError(message)
    if not (args.prepare or args.install_approved):
        answer = input(message + "\n按回车继续，输入 n 退出并查看离线网页。")
        if answer.strip().lower() not in ("", "y", "yes"):
            raise RuntimeError("已取消。")


def ensure_environment(args):
    wheels = ROOT / "wheels"
    source = "项目里的 wheels 文件夹" if wheels.is_dir() else "网络"
    if sys.prefix != sys.base_prefix and Path(sys.prefix).resolve() == ENV.resolve():
        if not packages_ready():
            confirm(args, f"将从{source}安装依赖，仅写入本项目的 .venv 目录。")
            command = [sys.executable, "-m", "pip", "--disable-pip-version-check",
                       "install", "--only-binary=:all:", "--timeout", "35", "--retries", "1"]
            if wheels.is_dir():
                command += ["--no-index", "--find-links", str(wheels)]
            subprocess.run([*command, "-r", str(REQUIREMENTS)], cwd=ROOT, check=True)
            if not packages_ready():
                raise RuntimeError("依赖版本不匹配，请按 README.md 检查。")
        if args.check or args.prepare:
            subprocess.run([sys.executable, "-m", "pip", "check"], cwd=ROOT, check=True)
        return None

    flags = []
    if not PYTHON.is_file():
        if args.check:
            raise RuntimeError("尚未创建项目环境。双击 start_demo.cmd 可进行首次安装。")
        if ENV.exists():
            raise RuntimeError(".venv 目录不完整。请换一个空文件夹重新解压。")
        confirm(args, f"首次运行将创建本项目的 .venv 目录，并从{source}安装依赖。")
        subprocess.run([sys.executable, "-m", "venv", str(ENV)], cwd=ROOT, check=True)
        # 初次安装已经征得同意，无需第二次确认。
        if not args.prepare:
            flags = ["--install-approved"]
    return subprocess.call([str(PYTHON), "-X", "utf8", str(ROOT / "launch.py"),
                            *sys.argv[1:], *flags], cwd=ROOT)


def serve(open_browser):
    import uvicorn
    from backend.app import app

    host = "127.0.0.1"
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        try:
            sock.bind((host, 8000))
        except OSError:
            sock.bind((host, 0))
        port = sock.getsockname()[1]
        url = f"http://{host}:{port}/"
        server = uvicorn.Server(uvicorn.Config(app, host=host, port=port))

        def ready():
            for _ in range(200):
                if server.started:
                    print(f"请在本机打开 {url}\n演示时保留窗口。结束时按 Ctrl+C。", flush=True)
                    if open_browser:
                        webbrowser.open(url)
                    return
                time.sleep(0.1)

        threading.Thread(target=ready, daemon=True).start()
        server.run(sockets=[sock])
        if not server.started:
            raise RuntimeError("本机服务没有正常启动。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true", help="仅检查环境，不安装或启动服务")
    group.add_argument("--prepare", action="store_true", help="创建环境并安装依赖，不打开浏览器")
    parser.add_argument("--no-browser", action="store_true", help="只打印本机网址")
    parser.add_argument("--install-approved", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if sys.version_info[:2] != (3, 11):
        raise RuntimeError("本启动器使用 Python 3.11，也可以双击 Open.html 直接看结果。")
    code = ensure_environment(args)
    if code is not None:
        return code
    from backend import views
    from backend.app import app
    if not (ROOT / "dashboard/overview.html").is_file() or not views.repositories():
        raise RuntimeError("项目文件不完整，请重新解压。")
    print(f"{app.title}，共 {views.study()['repositories']} 个仓库和 {len(views.charts())} 张图。")
    if not (args.check or args.prepare):
        serve(not args.no_browser)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError, ValueError, KeyError, ImportError, subprocess.CalledProcessError,
            EOFError) as error:
        print(f"未能启动。{error}\n请先双击 Open.html 看结果。安装说明见 README.md。")
        sys.exit(1)
    except KeyboardInterrupt:
        print("已退出。")
