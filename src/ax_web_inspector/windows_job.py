"""An unnamed job for processes started by this application on Windows."""
import asyncio
import ctypes
from ctypes import wintypes


class _BasicLimits(ctypes.Structure):
    _fields_ = [
        ("per_process_time", ctypes.c_int64), ("per_job_time", ctypes.c_int64),
        ("flags", wintypes.DWORD), ("min_working_set", ctypes.c_size_t),
        ("max_working_set", ctypes.c_size_t), ("active_limit", wintypes.DWORD),
        ("affinity", ctypes.c_size_t), ("priority_class", wintypes.DWORD),
        ("scheduling_class", wintypes.DWORD),
    ]


class _ExtendedLimits(ctypes.Structure):
    _fields_ = [
        ("basic", _BasicLimits), ("io_counters", ctypes.c_uint64 * 6),
        ("process_memory", ctypes.c_size_t), ("job_memory", ctypes.c_size_t),
        ("peak_process_memory", ctypes.c_size_t), ("peak_job_memory", ctypes.c_size_t),
    ]


class _Accounting(ctypes.Structure):
    _fields_ = [
        ("times", ctypes.c_int64 * 4), ("page_faults", wintypes.DWORD),
        ("total_processes", wintypes.DWORD), ("active_processes", wintypes.DWORD),
        ("terminated_processes", wintypes.DWORD),
    ]


def _bindings():
    api = ctypes.WinDLL("kernel32", use_last_error=True)
    handle, dword, ptr = (wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p)
    api.CreateJobObjectW.argtypes = (ptr, wintypes.LPCWSTR)
    api.CreateJobObjectW.restype = handle
    api.SetInformationJobObject.argtypes = (handle, ctypes.c_int, ptr, dword)
    api.AssignProcessToJobObject.argtypes = (handle, handle)
    api.IsProcessInJob.argtypes = (handle, handle, ctypes.POINTER(wintypes.BOOL))
    api.QueryInformationJobObject.argtypes = (handle, ctypes.c_int, ptr, dword, ptr)
    api.TerminateJobObject.argtypes = (handle, wintypes.UINT)
    api.OpenProcess.argtypes = (dword, wintypes.BOOL, dword)
    api.OpenProcess.restype = handle
    api.WaitForSingleObject.argtypes = (handle, dword)
    api.WaitForSingleObject.restype = dword
    api.CloseHandle.argtypes = (handle,)
    return api


class WindowsJob:
    def __init__(self):
        self._api = _bindings()
        self._handle = self._api.CreateJobObjectW(None, None)
        if not self._handle:
            raise ctypes.WinError(ctypes.get_last_error())
        limits = _ExtendedLimits()
        limits.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not self._api.SetInformationJobObject(self._handle, 9, ctypes.byref(limits), ctypes.sizeof(limits)):
            error = ctypes.WinError(ctypes.get_last_error())
            self.close()
            raise error

    def attach(self, process):
        # CPython's Windows asyncio transport retains the Popen process handle.
        # Using that handle avoids opening a PID that could have been reused.
        child = process._transport.get_extra_info("subprocess")
        if not self._api.AssignProcessToJobObject(self._handle, int(child._handle)):
            raise ctypes.WinError(ctypes.get_last_error())

    def active(self):
        info = _Accounting()
        if not self._api.QueryInformationJobObject(self._handle, 1, ctypes.byref(info), ctypes.sizeof(info), None):
            raise ctypes.WinError(ctypes.get_last_error())
        return info.active_processes

    def observe(self, pid):
        process = self._api.OpenProcess(0x00101000, False, pid)  # SYNCHRONIZE | PROCESS_QUERY_LIMITED_INFORMATION
        if not process:
            raise ctypes.WinError(ctypes.get_last_error())
        owned = wintypes.BOOL()
        if not self._api.IsProcessInJob(process, self._handle, ctypes.byref(owned)) or not owned.value:
            self._api.CloseHandle(process)
            raise OSError('Process is outside the job')
        return process

    async def wait_for_exit(self, process):
        while True:
            state = self._api.WaitForSingleObject(process, 0)
            if state == 0:  # WAIT_OBJECT_0
                return
            if state != 258:  # WAIT_TIMEOUT
                raise ctypes.WinError(ctypes.get_last_error())
            await asyncio.sleep(.05)

    def forget(self, process):
        self._api.CloseHandle(process)

    async def wait_empty(self, seconds):
        deadline = asyncio.get_running_loop().time() + seconds
        while self.active():
            if asyncio.get_running_loop().time() >= deadline:
                raise TimeoutError
            await asyncio.sleep(.05)

    async def reap(self, seconds):
        if self.active():
            if not self._api.TerminateJobObject(self._handle, 1):
                raise ctypes.WinError(ctypes.get_last_error())
            await self.wait_empty(seconds)

    def close(self):
        self._api.CloseHandle(self._handle)
