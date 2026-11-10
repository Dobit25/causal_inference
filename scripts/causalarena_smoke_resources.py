"""Windows process-tree resource guard for an authorized statistical smoke fit.

The Job Object includes subprocesses spawned by a fit (notably Rscript). The
worker is assigned immediately after creation; assignment failure is fatal.
This module is also exercised without running a scientific fit.
"""

from __future__ import annotations

import ctypes
import os
import subprocess
import time
from ctypes import wintypes
from dataclasses import dataclass


JOB_OBJECT_LIMIT_JOB_MEMORY = 0x00000200
JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x00002000
JOB_OBJECT_EXTENDED_LIMIT_INFORMATION_CLASS = 9


class BasicLimitInformation(ctypes.Structure):
    _fields_ = [
        ("PerProcessUserTimeLimit", ctypes.c_longlong),
        ("PerJobUserTimeLimit", ctypes.c_longlong),
        ("LimitFlags", wintypes.DWORD),
        ("MinimumWorkingSetSize", ctypes.c_size_t),
        ("MaximumWorkingSetSize", ctypes.c_size_t),
        ("ActiveProcessLimit", wintypes.DWORD),
        ("Affinity", ctypes.c_size_t),
        ("PriorityClass", wintypes.DWORD),
        ("SchedulingClass", wintypes.DWORD),
    ]


class IOCounters(ctypes.Structure):
    _fields_ = [(name, ctypes.c_ulonglong) for name in (
        "ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
        "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]


class ExtendedLimitInformation(ctypes.Structure):
    _fields_ = [
        ("BasicLimitInformation", BasicLimitInformation),
        ("IoInfo", IOCounters),
        ("ProcessMemoryLimit", ctypes.c_size_t),
        ("JobMemoryLimit", ctypes.c_size_t),
        ("PeakProcessMemoryUsed", ctypes.c_size_t),
        ("PeakJobMemoryUsed", ctypes.c_size_t),
    ]


class MemoryStatus(ctypes.Structure):
    _fields_ = [
        ("dwLength", wintypes.DWORD), ("dwMemoryLoad", wintypes.DWORD),
        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


@dataclass(frozen=True)
class ResourceResult:
    returncode: int
    stdout: bytes
    stderr: bytes
    wall_seconds: float
    peak_job_memory_bytes: int
    available_memory_before_bytes: int


def _kernel():
    if os.name != "nt":
        raise RuntimeError("The frozen smoke execution guard requires Windows Job Objects")
    return ctypes.WinDLL("kernel32", use_last_error=True)


def available_physical_memory() -> int:
    kernel = _kernel()
    kernel.GlobalMemoryStatusEx.argtypes = [ctypes.POINTER(MemoryStatus)]
    kernel.GlobalMemoryStatusEx.restype = wintypes.BOOL
    status = MemoryStatus()
    status.dwLength = ctypes.sizeof(MemoryStatus)
    if not kernel.GlobalMemoryStatusEx(ctypes.byref(status)):
        raise OSError(ctypes.get_last_error(), "GlobalMemoryStatusEx failed")
    return int(status.ullAvailPhys)


def run_guarded(command: list[str], *, timeout_seconds: int, job_memory_bytes: int,
                minimum_free_bytes: int) -> ResourceResult:
    """Run one worker with a bounded process tree, or fail closed.

    This does not authorize a scientific fit; the caller enforces the separate
    execution-authorization artifact before calling this function.
    """
    if not command or min(timeout_seconds, job_memory_bytes, minimum_free_bytes) <= 0:
        raise ValueError("Invalid resource limits or command")
    before = available_physical_memory()
    if before < minimum_free_bytes:
        raise RuntimeError(f"Available RAM {before} below frozen minimum {minimum_free_bytes}")
    kernel = _kernel()
    kernel.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    kernel.CreateJobObjectW.restype = wintypes.HANDLE
    kernel.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    kernel.SetInformationJobObject.restype = wintypes.BOOL
    kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    kernel.AssignProcessToJobObject.restype = wintypes.BOOL
    kernel.QueryInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p,
                                                 wintypes.DWORD, ctypes.c_void_p]
    kernel.QueryInformationJobObject.restype = wintypes.BOOL
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.CloseHandle.restype = wintypes.BOOL
    job = kernel.CreateJobObjectW(None, None)
    if not job:
        raise OSError(ctypes.get_last_error(), "CreateJobObjectW failed")
    proc: subprocess.Popen[bytes] | None = None
    started = time.perf_counter()
    try:
        limits = ExtendedLimitInformation()
        limits.BasicLimitInformation.LimitFlags = (JOB_OBJECT_LIMIT_JOB_MEMORY
                                                  | JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE)
        limits.JobMemoryLimit = job_memory_bytes
        if not kernel.SetInformationJobObject(job, JOB_OBJECT_EXTENDED_LIMIT_INFORMATION_CLASS,
                                             ctypes.byref(limits), ctypes.sizeof(limits)):
            raise OSError(ctypes.get_last_error(), "SetInformationJobObject failed")
        proc = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                creationflags=subprocess.CREATE_NO_WINDOW)
        if not kernel.AssignProcessToJobObject(job, wintypes.HANDLE(proc._handle)):
            proc.kill()
            proc.communicate()
            raise OSError(ctypes.get_last_error(), "AssignProcessToJobObject failed; no unguarded fit")
        try:
            stdout, stderr = proc.communicate(timeout=timeout_seconds)
        except subprocess.TimeoutExpired as exc:
            kernel.CloseHandle(job)  # KILL_ON_JOB_CLOSE terminates child R/Java as well.
            job = None
            proc.communicate()
            raise TimeoutError(f"Smoke worker exceeded {timeout_seconds} seconds") from exc
        observed = ExtendedLimitInformation()
        if not kernel.QueryInformationJobObject(job, JOB_OBJECT_EXTENDED_LIMIT_INFORMATION_CLASS,
                                                ctypes.byref(observed), ctypes.sizeof(observed), None):
            raise OSError(ctypes.get_last_error(), "QueryInformationJobObject failed")
        return ResourceResult(proc.returncode, stdout, stderr, time.perf_counter() - started,
                              int(observed.PeakJobMemoryUsed), before)
    finally:
        if job:
            kernel.CloseHandle(job)
