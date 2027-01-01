/* Runs a program on its own invisible Windows desktop, so test runs of the game never pop up over somebody's work or
   steal the keyboard. A crash is written to the log with its code instead of putting a box on the screen. Output and
   exit code pass through.

   Whoever plays on this computer comes first: as long as the finished game stands on the real desktop, nothing that needs
   the graphics card is started, and what is running is ended (code 75). Runs with --headless are not affected. PLAYING=1
   in the environment switches this off.

   Everybody stops at once: as long as there is a file .cache/stop in the main folder, nothing is started in any copy of
   the repository and what is running is ended (code 76). tools/dev/stop.sh makes it and takes it away. ANYWAY=1 in the
   environment switches this off.

   The save folder of whoever plays on this computer is not ours: a program that would write there (APPDATA is still the real
   one) gets .cache/devdata instead. Blender is left alone, it has no business there.
   build: gcc -O2 -municode -o .cache/bin/hidden_run.exe tools/win/hidden_run.c -luser32
   usage: hidden_run.exe [-t seconds] program args... */
#include <windows.h>
#include <stdio.h>
#include <string.h>
#include <wchar.h>

static void quote(wchar_t *out, size_t cap, const wchar_t *a) {
    wcscat_s(out, cap, L"\"");
    wcscat_s(out, cap, a);
    wcscat_s(out, cap, L"\" ");
}

/* Is this window one of the finished game's? The tests' windows are on a desktop of their own and never turn up here. */
static BOOL CALLBACK look(HWND w, LPARAM found) {
    DWORD pid = 0, n = MAX_PATH;
    wchar_t path[MAX_PATH] = L"";
    if (!IsWindowVisible(w)) return TRUE;
    GetWindowThreadProcessId(w, &pid);
    HANDLE p = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, FALSE, pid);
    if (!p) return TRUE;
    if (QueryFullProcessImageNameW(p, 0, path, &n)) {
        const wchar_t *name = wcsrchr(path, L'\\');
        name = name ? name + 1 : path;
        if (!_wcsicmp(name, L"DeadBatteries.exe") || !_wcsicmp(name, L"HraCars.exe")) *(int *)found = 1;
    }
    CloseHandle(p);
    return !*(int *)found;
}

static int somebody_plays(void) {
    int found = 0;
    HDESK d = OpenDesktopW(L"Default", 0, FALSE, DESKTOP_READOBJECTS | DESKTOP_ENUMERATE);
    if (!d) return 0;
    EnumDesktopWindows(d, look, (LPARAM)&found);
    CloseDesktop(d);
    return found;
}

/* .cache/stop of the main folder. Copies of the repository have its path in .cache/main_folder.txt (adopt.sh). */
static wchar_t stop_file[MAX_PATH * 2];

static void find_stop_file(void) {
    static wchar_t here[MAX_PATH], note[MAX_PATH * 2];
    char said[MAX_PATH] = "";
    if (_wgetenv(L"ANYWAY") || !GetModuleFileNameW(NULL, here, MAX_PATH)) return;
    for (int up = 0; up < 2; up++) {
        wchar_t *cut = wcsrchr(here, L'\\');
        if (!cut) return;
        *cut = 0;
    }
    swprintf_s(note, MAX_PATH * 2, L"%ls\\main_folder.txt", here);
    swprintf_s(stop_file, MAX_PATH * 2, L"%ls\\stop", here);
    FILE *f = _wfopen(note, L"rb");
    if (!f) return;
    if (fgets(said, sizeof said, f)) {
        wchar_t main_folder[MAX_PATH] = L"";
        said[strcspn(said, "\r\n")] = 0;
        if (*said && MultiByteToWideChar(CP_UTF8, 0, said, -1, main_folder, MAX_PATH))
            swprintf_s(stop_file, MAX_PATH * 2, L"%ls/.cache/stop", main_folder);
    }
    fclose(f);
}

static int told_to_stop(void) {
    return *stop_file && GetFileAttributesW(stop_file) != INVALID_FILE_ATTRIBUTES;
}

/* Logs, settings and progress of our runs go next to this program's folder, unless the script has said where. */
static void own_data(void) {
    static wchar_t now[MAX_PATH], here[MAX_PATH];
    if (!GetEnvironmentVariableW(L"APPDATA", now, MAX_PATH) || !wcsstr(now, L"\\AppData\\Roaming")) return;
    if (!GetModuleFileNameW(NULL, here, MAX_PATH)) return;
    for (int up = 0; up < 2; up++) {
        wchar_t *cut = wcsrchr(here, L'\\');
        if (!cut) return;
        *cut = 0;
    }
    wcscat_s(here, MAX_PATH, L"\\devdata");
    CreateDirectoryW(here, NULL);
    SetEnvironmentVariableW(L"APPDATA", here);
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
    int blender = wcsstr(argv[i], L"lender") != NULL;
    int polite = !_wgetenv(L"PLAYING") && !blender;
    if (!blender) own_data();
    for (int k = i; k < argc; k++) {
        quote(cmd, 32000, argv[k]);
        if (!wcscmp(argv[k], L"--headless") || !wcscmp(argv[k], L"--version")) polite = 0;
    }
    if (polite && somebody_plays()) {
        fwprintf(stderr, L"hidden_run: NOT STARTED, somebody is playing on this computer. Use --headless, or try again later.\n");
        return 75;
    }

    find_stop_file();
    if (told_to_stop()) {
        fwprintf(stderr, L"hidden_run: NOT STARTED, everybody has been told to stop. Stop here as well, and say where you are.\n");
        return 76;
    }

    /* Programs started from here inherit this. Windows shows its crash boxes on the real desktop, whatever desktop the
       program itself is on. */
    SetErrorMode(SEM_FAILCRITICALERRORS | SEM_NOGPFAULTERRORBOX | SEM_NOOPENFILEERRORBOX);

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
    DWORD code = 0, got = WAIT_TIMEOUT;
    ULONGLONG t0 = GetTickCount64();
    int plays = 0, stop = 0;
    while (!plays && !stop && (timeout == INFINITE || GetTickCount64() - t0 < timeout)) {
        DWORD left = timeout == INFINITE ? 4000 : (DWORD)min(4000, timeout - (GetTickCount64() - t0));
        got = WaitForSingleObject(pi.hProcess, left);
        if (got != WAIT_TIMEOUT) break;
        plays = polite && somebody_plays();
        stop = told_to_stop();
    }
    if (plays) {
        fwprintf(stderr, L"hidden_run: ENDED, somebody has started to play on this computer. Use --headless, or try again later.\n");
        TerminateJobObject(job, 75);
        WaitForSingleObject(pi.hProcess, 5000);
        code = 75;
    } else if (stop) {
        fwprintf(stderr, L"hidden_run: ENDED, everybody has been told to stop. Stop here as well, and say where you are.\n");
        TerminateJobObject(job, 76);
        WaitForSingleObject(pi.hProcess, 5000);
        code = 76;
    } else if (got == WAIT_TIMEOUT) {
        fwprintf(stderr, L"hidden_run: timed out, killing\n");
        TerminateJobObject(job, 124);
        WaitForSingleObject(pi.hProcess, 5000);
        code = 124;
    } else {
        GetExitCodeProcess(pi.hProcess, &code);
        if (code >= 0x80000000u && code != 0xFFFFFFFFu) fwprintf(stderr, L"ERROR: CRASHED with code 0x%08lx\n", code);
    }
    CloseHandle(job);
    CloseDesktop(desk);
    return (int)code;
}
