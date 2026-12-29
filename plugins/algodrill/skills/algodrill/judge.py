"""本机受信任 Java 进程。Job 控制资源，不隔离账户权限。"""

import msvcrt
import os
import subprocess
import tempfile
import threading
import time
import uuid
from pathlib import Path

import win32api
import win32con
import win32event
import win32job as job
import win32process

ROOT = Path(os.environ.get("ALGODRILL_TEMP", r"D:\Codex\AlgoDrill\runs"))
OUTPUT = 262144
MIB = 1024**2
COMPILE, RUN = 15, 3


def locate_jdk():
    """仅使用已配置的完整 JDK，避免将 PATH 中的启动器代理误作安装目录。"""
    root = Path(os.environ.get("ALGODRILL_JDK", os.environ.get("JAVA_HOME", "")))
    if not root.is_absolute() or not all(
        (root / "bin" / name).is_file() for name in ("java.exe", "javac.exe")
    ):
        raise ValueError("请将 ALGODRILL_JDK 或 JAVA_HOME 设为完整 JDK 绝对路径")
    return root / "bin"


JDK = locate_jdk()


def limits(seconds, memory):
    """按秒和 MiB 创建单进程作业，句柄关闭即终止。"""
    group = job.CreateJobObject(None, str(uuid.uuid4()))
    info = job.QueryInformationJobObject(group, job.JobObjectExtendedLimitInformation)
    info["BasicLimitInformation"].update(
        ActiveProcessLimit=1,
        PerProcessUserTimeLimit=seconds * 10_000_000,
        LimitFlags=job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        | job.JOB_OBJECT_LIMIT_ACTIVE_PROCESS
        | job.JOB_OBJECT_LIMIT_PROCESS_TIME
        | job.JOB_OBJECT_LIMIT_PROCESS_MEMORY,
    )
    info["ProcessMemoryLimit"] = memory * MIB
    job.SetInformationJobObject(group, job.JobObjectExtendedLimitInformation, info)
    return group


def capture(fd, data, process):
    """读取一个管道至上限，超限立即终止目标进程。"""
    with os.fdopen(fd, "rb", 0) as pipe:
        while chunk := pipe.read(8192):
            data.extend(chunk)
            if len(data) > OUTPUT:
                if win32event.WaitForSingleObject(process, 0) == 258:
                    win32api.TerminateProcess(process, 125)
                break


def execute(folder, args, stdin, seconds, memory):
    """以固定参数启动挂起的 JDK 程序，返回状态、输出及资源记录。"""
    exe = JDK / (args[0] + ".exe")
    env = dict(
        SystemRoot=os.environ["SystemRoot"],
        TEMP=str(folder),
        TMP=str(folder),
        PATH=str(JDK),
    )
    group = limits(seconds, memory)
    start = win32process.STARTUPINFO()
    start.dwFlags = win32con.STARTF_USESTDHANDLES
    streams = [bytearray(), bytearray()]
    readers = []
    handles = []
    process = None
    started = time.monotonic()
    try:
        with (folder / "stdin.txt").open("w+b") as f:
            f.write(stdin.encode())
            f.seek(0)
            for key in ["hStdInput", "hStdOutput", "hStdError"]:
                if key == "hStdInput":
                    fd = os.dup(f.fileno())
                else:
                    read, fd = os.pipe()
                    readers.append(read)
                handles.append(fd)
                os.set_handle_inheritable(msvcrt.get_osfhandle(fd), True)
                setattr(start, key, msvcrt.get_osfhandle(fd))
            process, thread, _, _ = win32process.CreateProcess(
                str(exe),
                subprocess.list2cmdline([str(exe), *args[1:]]),
                None,
                None,
                True,
                win32con.CREATE_SUSPENDED | 0x08000000,
                env,
                str(folder),
                start,
            )
            for fd in handles:
                os.close(fd)
            handles.clear()
            job.AssignProcessToJobObject(group, process)
            workers = [
                threading.Thread(target=capture, args=(fd, data, process))
                for fd, data in zip(readers, streams)
            ]
            for worker in workers:
                worker.start()
            readers.clear()
            win32process.ResumeThread(thread)
            expired = win32event.WaitForSingleObject(process, seconds * 1000) == 258
            if expired:
                job.TerminateJobObject(group, 124)
                win32event.WaitForSingleObject(process, win32event.INFINITE)
            for worker in workers:
                worker.join()
            code = win32process.GetExitCodeProcess(process)
            peak = job.QueryInformationJobObject(group, 9)["PeakProcessMemoryUsed"]
    finally:
        if process and win32event.WaitForSingleObject(process, 0) == 258:
            win32api.TerminateProcess(process, 126)
        group.Close()
        for fd in handles + readers:
            os.close(fd)
    out, err = [data[:OUTPUT].decode("utf8", "replace") for data in streams]
    verdict = "OK"
    if expired or code == 0xC0000044:
        verdict = "TLE"
    elif any(len(data) > OUTPUT for data in streams):
        verdict = "OLE"
    elif code:
        verdict = (
            "MLE"
            if "java.lang.OutOfMemoryError" in err or peak >= memory * MIB * 0.98
            else "RE"
        )
    return dict(
        verdict=verdict,
        stdout=out,
        stderr=err,
        ms=round(1000 * (time.monotonic() - started)),
        mib=round(peak / MIB, 1),
    )


def judge(source, cases, check=None, *, trusted=False):
    """仅编译明确可信的完整 Main，按组运行并用回调校验；首错停止。"""
    if trusted is not True:
        raise PermissionError("仅可运行本人确认可信的 Java")
    ROOT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        path = Path(tmp)
        (path / "Main.java").write_text(source, encoding="utf8")
        build = execute(
            path,
            [
                "javac",
                "-J-Xmx256m",
                "-J-Duser.language=en",
                "-J-Dstdout.encoding=UTF-8",
                "-J-Dstderr.encoding=UTF-8",
                "-J-XX:-UsePerfData",
                "-proc:none",
                "-encoding",
                "UTF-8",
                "-classpath",
                ".",
                "Main.java",
            ],
            "",
            COMPILE,
            640,
        )
        if build["verdict"] != "OK":
            if build["verdict"] == "RE":
                build["verdict"] = "CE"
            return dict(build, passed=0, total=len(cases))
        details = []
        for case in cases:
            result = execute(
                path,
                [
                    "java",
                    "-XX:-UsePerfData",
                    "-XX:+UseSerialGC",
                    "-XX:ActiveProcessorCount=2",
                    "-Xmx128m",
                    "-Xss4m",
                    "-Dfile.encoding=UTF-8",
                    "-Dstdout.encoding=UTF-8",
                    "-Dstderr.encoding=UTF-8",
                    "-cp",
                    ".",
                    "Main",
                ],
                case["input"],
                RUN,
                384,
            )
            if (
                result["verdict"] == "OK"
                and check
                and not check(case, result["stdout"])
            ):
                result["verdict"] = "WA"
            if result["verdict"] != "OK":
                break
            details.append([result["ms"], result["mib"]])
        else:
            if check:
                result["verdict"] = "AC"
        return dict(result, passed=len(details), total=len(cases), resources=details)
