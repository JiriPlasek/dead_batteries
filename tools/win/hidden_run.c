/* Runs a program on its own invisible Windows desktop, so test runs of the game never pop up over somebody's work or
   steal the keyboard. A crash is written to the log with its code instead of putting a box on the screen. Output and
   exit code pass through.

   Whoever plays on this computer comes first: as long as the finished game stands on the real desktop, nothing that needs
   the graphics card is started, and what is running is ended (code 75). Runs with --headless are not affected. PLAYING=1
   in the environment switches this off.

   Everybody stops at once: as long as there is a file .cache/stop in the main folder, nothing is started in any copy of
   the repository and what is running is ended (code 76). tools/dev/stop.sh makes it and takes it away. ANYWAY=1 in the
   environment switches this off.

   Everybody waits in the same line, in every copy of the repository. So many single tests run at once: six without
   pictures, three with, and two that only see whether everything compiles. Long measurements (SLOW=1, the scripts in tools/balance) have four places of their own and only get
   the processor time nobody else wants. Several copies of the game that belong to one table, Blender, builds and imports do
   not wait. Nobody waits longer than four minutes, and the time a test may take begins when it starts. On a full computer
   it gets more of it, up to twice as much, as long as it has not used that much processor time.

   What was run is written down in .cache/runs.tsv of the main folder: when, in which copy, the seconds it waited, took and
   kept a processor busy, its exit code and what it was. tools/dev/runs.py reads it.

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

/* .cache/stop and .cache/runs.tsv of the main folder. Copies of the repository have its path in .cache/main_folder.txt
   (adopt.sh). */
static wchar_t stop_file[MAX_PATH * 2], runs_file[MAX_PATH * 2], copy_name[MAX_PATH] = L"?";

static void find_main_folder(void) {
    static wchar_t here[MAX_PATH], note[MAX_PATH * 2];
    char said[MAX_PATH] = "";
    if (!GetModuleFileNameW(NULL, here, MAX_PATH)) return;
    for (int up = 0; up < 2; up++) {
        wchar_t *cut = wcsrchr(here, L'\\');
        if (!cut) return;
        *cut = 0;
    }
    swprintf_s(note, MAX_PATH * 2, L"%ls\\main_folder.txt", here);
    swprintf_s(stop_file, MAX_PATH * 2, L"%ls\\stop", here);
    swprintf_s(runs_file, MAX_PATH * 2, L"%ls\\runs.tsv", here);
    wchar_t *cut = wcsrchr(here, L'\\');
    if (cut) {
        *cut = 0;
        cut = wcsrchr(here, L'\\');
        wcscpy_s(copy_name, MAX_PATH, cut ? cut + 1 : here);
    }
    FILE *f = _wfopen(note, L"rb");
    if (!f) return;
    if (fgets(said, sizeof said, f)) {
        wchar_t main_folder[MAX_PATH] = L"";
        said[strcspn(said, "\r\n")] = 0;
        if (*said && MultiByteToWideChar(CP_UTF8, 0, said, -1, main_folder, MAX_PATH)) {
            swprintf_s(stop_file, MAX_PATH * 2, L"%ls/.cache/stop", main_folder);
            swprintf_s(runs_file, MAX_PATH * 2, L"%ls/.cache/runs.tsv", main_folder);
        }
    }
    fclose(f);
}

static int told_to_stop(void) {
    return *stop_file && !_wgetenv(L"ANYWAY") && GetFileAttributesW(stop_file) != INVALID_FILE_ATTRIBUTES;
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

/* The places of a lane are mutexes: one that belongs to a program somebody has killed is free again by itself. */
typedef struct { const wchar_t *name; int places; } Lane;
static const Lane QUICK = {L"quick", 6}, SCREEN = {L"screen", 3}, LONG_ONE = {L"long", 4}, CHECK = {L"check", 2};

static HANDLE take_a_place(const Lane *lane, int polite, DWORD *waited) {
    HANDLE all[MAXIMUM_WAIT_OBJECTS], mine = NULL;
    ULONGLONG t0 = GetTickCount64();
    wchar_t name[80];
    int n = 0;
    for (int k = 0; k < lane->places; k++) {
        swprintf_s(name, 80, L"Local\\dead_batteries_%ls_%d", lane->name, k);
        HANDLE m = CreateMutexW(NULL, FALSE, name);
        if (m) all[n++] = m;
    }
    while (n && !mine && GetTickCount64() - t0 < (lane == &LONG_ONE ? 7200000u : 240000u)) {
        DWORD got = WaitForMultipleObjects(n, all, FALSE, 2000);
        if (got < WAIT_OBJECT_0 + n) mine = all[got - WAIT_OBJECT_0];
        else if (got >= WAIT_ABANDONED_0 && got < WAIT_ABANDONED_0 + n) mine = all[got - WAIT_ABANDONED_0];
        else if (got == WAIT_FAILED || told_to_stop() || (polite && somebody_plays())) break;
    }
    for (int k = 0; k < n; k++) if (all[k] != mine) CloseHandle(all[k]);
    *waited = (DWORD)(GetTickCount64() - t0);
    return mine;
}

/* Milliseconds all programs of this run have kept a processor busy. */
static ULONGLONG busy(HANDLE job) {
    JOBOBJECT_BASIC_ACCOUNTING_INFORMATION a;
    if (!QueryInformationJobObject(job, JobObjectBasicAccountingInformation, &a, sizeof a, NULL)) return 0;
    return (ULONGLONG)(a.TotalUserTime.QuadPart + a.TotalKernelTime.QuadPart) / 10000;
}

static void write_down(const SYSTEMTIME *at, const wchar_t *lane, DWORD waited, ULONGLONG took, ULONGLONG cpu, DWORD code,
                       const wchar_t *what) {
    static wchar_t line[3000];
    static char out[9000];
    DWORD n;
    if (!*runs_file) return;
    swprintf_s(line, 3000, L"%04d-%02d-%02d %02d:%02d:%02d\t%ls\t%ls\t%.0f\t%.0f\t%.0f\t%lu\t%.1800ls\n", at->wYear, at->wMonth, at->wDay,
               at->wHour, at->wMinute, at->wSecond, copy_name, lane, waited / 1000.0, took / 1000.0, cpu / 1000.0, code, what);
    HANDLE f = CreateFileW(runs_file, FILE_APPEND_DATA, FILE_SHARE_READ | FILE_SHARE_WRITE, NULL, OPEN_ALWAYS, 0, NULL);
    if (f == INVALID_HANDLE_VALUE) return;
    int bytes = WideCharToMultiByte(CP_UTF8, 0, line, -1, out, sizeof out, NULL, NULL);
    if (bytes > 1) WriteFile(f, out, bytes - 1, &n, NULL);
    CloseHandle(f);
}

int wmain(int argc, wchar_t **argv) {
    static wchar_t cmd[32000], what[2000];
    DWORD timeout = INFINITE;
    int i = 1;
    if (argc > 3 && !wcscmp(argv[1], L"-t")) {
        timeout = (DWORD)(_wtof(argv[2]) * 1000);
        i = 3;
    }
    if (i >= argc) return 2;
    int blender = wcsstr(argv[i], L"lender") != NULL;
    int polite = !_wgetenv(L"PLAYING") && !blender;
    int test = 0, table = 0, pictures = 1;
    if (!blender) own_data();
    for (int k = i; k < argc; k++) {
        quote(cmd, 32000, argv[k]);
        if (!wcscmp(argv[k], L"--headless") || !wcscmp(argv[k], L"--version")) polite = pictures = 0;
        if (!wcsncmp(argv[k], L"--role=", 7) || !wcsncmp(argv[k], L"--port=", 7) || !wcscmp(argv[k], L"--internet") ||
            !wcsncmp(argv[k], L"--join", 6) || !wcscmp(argv[k], L"--host")) table = 1;
        if (!wcsncmp(argv[k], L"--dev-script=", 13)) {
            const wchar_t *name = wcsrchr(argv[k], L'/');
            test = 1;
            wcsncpy_s(what, 2000, name ? name + 1 : argv[k] + 13, _TRUNCATE);
        } else if (test) {
            wcsncat_s(what, 2000, L" ", _TRUNCATE);
            wcsncat_s(what, 2000, argv[k], _TRUNCATE);
        }
    }
    if (!test) {
        const wchar_t *name = wcsrchr(argv[i], L'\\');
        wcsncpy_s(what, 2000, name ? name + 1 : argv[i], _TRUNCATE);
        for (int k = i + 1; k < argc; k++) {
            wcsncat_s(what, 2000, L" ", _TRUNCATE);
            wcsncat_s(what, 2000, argv[k], _TRUNCATE);
        }
    }
    for (wchar_t *c = what; *c; c++) if (*c < L' ') *c = L' ';
    if (polite && somebody_plays()) {
        fwprintf(stderr, L"hidden_run: NOT STARTED, somebody is playing on this computer. Use --headless, or try again later.\n");
        return 75;
    }

    find_main_folder();
    const Lane *lane = !test || table ? NULL : _wgetenv(L"SLOW") ? &LONG_ONE : !wcsncmp(what, L"check.gd", 8) ? &CHECK : pictures ? &SCREEN : &QUICK;
    DWORD waited = 0;
    HANDLE place = NULL;
    if (lane && !told_to_stop()) {
        place = take_a_place(lane, polite, &waited);
        if (waited > 3000) fwprintf(stderr, L"hidden_run: waited %lu s for a free place\n", waited / 1000);
        if (polite && somebody_plays()) {
            fwprintf(stderr, L"hidden_run: NOT STARTED, somebody is playing on this computer. Use --headless, or try again later.\n");
            return 75;
        }
    }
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
    if (!CreateProcessW(NULL, cmd, NULL, NULL, TRUE, CREATE_SUSPENDED | (lane == &LONG_ONE ? IDLE_PRIORITY_CLASS : BELOW_NORMAL_PRIORITY_CLASS), NULL, NULL, &si, &pi)) {
        fwprintf(stderr, L"CreateProcess failed %lu\n", GetLastError());
        return 4;
    }
    AssignProcessToJobObject(job, pi.hProcess);
    ResumeThread(pi.hThread);
    DWORD code = 0, got = WAIT_TIMEOUT;
    ULONGLONG t0 = GetTickCount64(), took = 0, most = (ULONGLONG)timeout * 2;
    SYSTEMTIME at;
    GetLocalTime(&at);
    /* Whoever started this gives up after ten minutes, waiting included. */
    if (timeout <= 590000) most = max(timeout, min(most, 590000 - min(waited, 590000)));
    int plays = 0, stop = 0;
    while (!plays && !stop && (timeout == INFINITE || (took = GetTickCount64() - t0) < timeout || (took < most && busy(job) < (ULONGLONG)timeout * 3 / 2))) {
        DWORD left = timeout == INFINITE ? 4000 : took < timeout ? (DWORD)min(4000, timeout - took) : 1000;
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
    write_down(&at, lane ? lane->name : table ? L"table" : L"-", waited, GetTickCount64() - t0, busy(job), code, what);
    if (place) ReleaseMutex(place);
    CloseHandle(job);
    CloseDesktop(desk);
    return (int)code;
}
