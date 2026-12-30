/* Runs a program on its own invisible Windows desktop, so test runs of the game never pop up over somebody's work or
   steal the keyboard. Output and exit code pass through.
   build: gcc -O2 -municode -o .cache/bin/hidden_run.exe tools/win/hidden_run.c -luser32
   usage: hidden_run.exe [-t seconds] program args... */
#include <windows.h>
#include <stdio.h>
#include <wchar.h>

static void quote(wchar_t *out, size_t cap, const wchar_t *a) {
    wcscat_s(out, cap, L"\"");
    wcscat_s(out, cap, a);
    wcscat_s(out, cap, L"\" ");
}

int wmain(int argc, wchar_t **argv) {
    static wchar_t cmd[32000];
    DWORD timeout = INFINITE;
    int i = 1;
    if (argc > 3 && !wcscmp(argv[1], L"-t")) {
        timeout = (DWORD)(_wtof(argv[2]) * 1000);
        i = 3;
    }
    if (i >= argc) return 2;
    for (int k = i; k < argc; k++) quote(cmd, 32000, argv[k]);

    HDESK desk = CreateDesktopW(L"dead_batteries_tests", NULL, NULL, 0, GENERIC_ALL, NULL);
    if (!desk) { fwprintf(stderr, L"CreateDesktop failed %lu\n", GetLastError()); return 3; }

    HANDLE job = CreateJobObjectW(NULL, NULL);
    JOBOBJECT_EXTENDED_LIMIT_INFORMATION li = {0};
    li.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
    SetInformationJobObject(job, JobObjectExtendedLimitInformation, &li, sizeof li);

    STARTUPINFOW si = {0};
    PROCESS_INFORMATION pi = {0};
    si.cb = sizeof si;
    si.lpDesktop = L"dead_batteries_tests";
    si.dwFlags = STARTF_USESTDHANDLES;
    si.hStdInput = GetStdHandle(STD_INPUT_HANDLE);
    si.hStdOutput = GetStdHandle(STD_OUTPUT_HANDLE);
    si.hStdError = GetStdHandle(STD_ERROR_HANDLE);
    if (!CreateProcessW(NULL, cmd, NULL, NULL, TRUE, CREATE_SUSPENDED | BELOW_NORMAL_PRIORITY_CLASS, NULL, NULL, &si, &pi)) {
        fwprintf(stderr, L"CreateProcess failed %lu\n", GetLastError());
        return 4;
    }
    AssignProcessToJobObject(job, pi.hProcess);
    ResumeThread(pi.hThread);
    DWORD code = 0;
    if (WaitForSingleObject(pi.hProcess, timeout) == WAIT_TIMEOUT) {
        fwprintf(stderr, L"hidden_run: timed out, killing\n");
        TerminateJobObject(job, 124);
        WaitForSingleObject(pi.hProcess, 5000);
        code = 124;
    } else {
        GetExitCodeProcess(pi.hProcess, &code);
    }
    CloseHandle(job);
    CloseDesktop(desk);
    return (int)code;
}
