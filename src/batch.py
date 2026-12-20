"""Run one OCR page per process so large documents release memory promptly."""

from languages import L

from contextlib import contextmanager
import ctypes
import json
import desktop

if desktop.WINDOWS:
    import msvcrt
else:
    import fcntl
from pathlib import Path
import subprocess
import sys
import tempfile
import time

import psutil

GIB = 1024**3


class MemoryStatus(ctypes.Structure):
    """Win32 MEMORYSTATUSEX, in bytes."""

    _fields_ = [
        ("length", ctypes.c_ulong),
        ("load", ctypes.c_ulong),
        ("ram", ctypes.c_ulonglong),
        ("available", ctypes.c_ulonglong),
        ("commit_limit", ctypes.c_ulonglong),
        ("commit_free", ctypes.c_ulonglong),
        ("address_space", ctypes.c_ulonglong),
        ("address_free", ctypes.c_ulonglong),
        ("reserved", ctypes.c_ulonglong),
    ]


def memory_ready():
    if not desktop.WINDOWS:
        memory = psutil.virtual_memory()
        return memory.available >= 8 * GIB and memory.percent < 80
    state = MemoryStatus()
    state.length = ctypes.sizeof(state)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(state)):
        raise OSError(L("无法读取系统内存状态"))
    return state.available >= 8 * GIB and state.commit_free * 5 > state.commit_limit


@contextmanager
def reserve(checkpoint, stop):
    """Keep only one page active per user across application processes."""
    folder = desktop.app_data()
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "queue.lock").open("a+b") as lock:
        while True:
            checkpoint()
            if memory_ready():
                lock.seek(0)
                try:
                    if desktop.WINDOWS:
                        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
                    else:
                        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except (BlockingIOError, PermissionError):
                    pass
                else:
                    break
            stop.wait(2)
        try:
            yield
        finally:
            lock.seek(0)
            if desktop.WINDOWS:
                msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(lock, fcntl.LOCK_UN)


def _run(args, stop):
    limit = time.monotonic() + 120
    with subprocess.Popen(
        args,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=desktop.NO_WINDOW,
    ) as process:
        try:
            while process.poll() is None:
                if stop.wait(0.25):
                    raise InterruptedError(L("任务已取消"))
                if process.poll() is not None:
                    break
                if time.monotonic() >= limit:
                    raise TimeoutError(L("识别超时，请缩小图片或拆分页后重试"))
                try:
                    worker = psutil.Process(process.pid)
                    used = sum(
                        getattr(p.memory_info(), "private" if desktop.WINDOWS else "rss")
                        for p in [worker, *worker.children(recursive=True)]
                    )
                except psutil.NoSuchProcess:
                    continue
                if used > 4 * GIB or not memory_ready():
                    raise MemoryError(L("可用内存不足，当前页已停止"))
            return process.returncode
        finally:
            if process.poll() is None:
                # A Windows virtual environment can use a launcher with a child interpreter.
                try:
                    children = psutil.Process(process.pid).children(recursive=True)
                except psutil.NoSuchProcess:
                    children = []
                process.kill()
                for child in reversed(children):
                    try:
                        child.kill()
                    except psutil.NoSuchProcess:
                        pass
                process.wait()
                if children:
                    psutil.wait_procs(children, timeout=3)


def recognize_page(source, page, profile, stop, language="zh"):
    python = Path(sys.executable)
    if desktop.WINDOWS:
        python = python.with_name("python.exe")
    script = Path(__file__).resolve().with_name("core.py")
    args = [
        python,
        "-B",
        script,
        "--lang",
        language,
        "--profile",
        profile,
        "--page",
        str(page + 1),
        "--",
        Path(source).resolve(),
    ]
    with tempfile.TemporaryDirectory(prefix="shizidesk-") as scratch:
        for attempt in range(2):
            if stop.is_set():
                raise InterruptedError(L("任务已取消"))
            destination = Path(scratch) / f"result-{attempt}.json"
            if _run([*args, destination], stop) == 0 and destination.is_file():
                return json.loads(destination.read_text(encoding="utf-8"))
    raise ValueError(L("无法识别此页，请检查文件格式、尺寸和依赖安装情况"))
