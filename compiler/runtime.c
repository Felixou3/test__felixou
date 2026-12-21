int sx_rgb(int red, int green, int blue) {
    return red | (green << 8) | (blue << 16);
}

#ifdef _WIN32
#include <windows.h>

static HWND sx_hwnd = NULL;
static HDC sx_window_dc = NULL;
static HDC sx_buffer_dc = NULL;
static HBITMAP sx_buffer_bitmap = NULL;
static HBITMAP sx_old_bitmap = NULL;
static HDC sx_draw_dc = NULL;
static int sx_width = 0;
static int sx_height = 0;
static bool sx_running = false;
static bool sx_click = false;
static bool sx_release = false;
static bool sx_mouse_held = false;
static int sx_mouse_position_x = 0;
static int sx_mouse_position_y = 0;

static LRESULT CALLBACK sx_window_proc(HWND hwnd, UINT message, WPARAM w_param, LPARAM l_param) {
    switch (message) {
        case WM_DESTROY:
            sx_running = false;
            PostQuitMessage(0);
            return 0;
        case WM_CLOSE:
            sx_running = false;
            DestroyWindow(hwnd);
            return 0;
        case WM_LBUTTONDOWN:
            sx_click = true;
            sx_release = false;
            sx_mouse_held = true;
            sx_mouse_position_x = (int)(short)LOWORD(l_param);
            sx_mouse_position_y = (int)(short)HIWORD(l_param);
            SetCapture(hwnd);
            return 0;
        case WM_MOUSEMOVE:
            if (sx_mouse_held) {
                sx_mouse_position_x = (int)(short)LOWORD(l_param);
                sx_mouse_position_y = (int)(short)HIWORD(l_param);
            }
            return 0;
        case WM_LBUTTONUP:
            sx_mouse_position_x = (int)(short)LOWORD(l_param);
            sx_mouse_position_y = (int)(short)HIWORD(l_param);
            sx_mouse_held = false;
            sx_release = true;
            ReleaseCapture();
            return 0;
        case WM_PAINT: {
            PAINTSTRUCT paint;
            BeginPaint(hwnd, &paint);
            EndPaint(hwnd, &paint);
            return 0;
        }
        default:
            return DefWindowProc(hwnd, message, w_param, l_param);
    }
}

bool sx_window_create(int width, int height, const char *title) {
    if (sx_hwnd != NULL) {
        return true;
    }
    sx_width = width;
    sx_height = height;
    HINSTANCE instance = (HINSTANCE)GetModuleHandle(NULL);
    const char *class_name = "SilexWindow";
    WNDCLASSA window_class;
    ZeroMemory(&window_class, sizeof(window_class));
    window_class.lpfnWndProc = sx_window_proc;
    window_class.hInstance = instance;
    window_class.hCursor = LoadCursor(NULL, IDC_ARROW);
    window_class.hbrBackground = (HBRUSH)(COLOR_WINDOW + 1);
    window_class.lpszClassName = class_name;
    if (!RegisterClassA(&window_class) && GetLastError() != ERROR_CLASS_ALREADY_EXISTS) {
        return false;
    }
    RECT rectangle = {0, 0, width, height};
    AdjustWindowRect(&rectangle, WS_OVERLAPPEDWINDOW, FALSE);
    sx_hwnd = CreateWindowExA(
        0,
        class_name,
        title,
        WS_OVERLAPPEDWINDOW,
        CW_USEDEFAULT,
        CW_USEDEFAULT,
        rectangle.right - rectangle.left,
        rectangle.bottom - rectangle.top,
        NULL,
        NULL,
        instance,
        NULL
    );
    if (sx_hwnd == NULL) {
        return false;
    }
    ShowWindow(sx_hwnd, SW_SHOW);
    UpdateWindow(sx_hwnd);
    sx_window_dc = GetDC(sx_hwnd);
    if (sx_window_dc == NULL) {
        return false;
    }
    sx_buffer_dc = CreateCompatibleDC(sx_window_dc);
    sx_buffer_bitmap = CreateCompatibleBitmap(sx_window_dc, width, height);
    sx_old_bitmap = (HBITMAP)SelectObject(sx_buffer_dc, sx_buffer_bitmap);
    sx_running = true;
    sx_click = false;
    sx_release = false;
    sx_mouse_held = false;
    return sx_buffer_dc != NULL && sx_buffer_bitmap != NULL;
}

bool sx_window_should_close(void) {
    MSG message;
    while (PeekMessage(&message, NULL, 0, 0, PM_REMOVE)) {
        if (message.message == WM_QUIT) {
            sx_running = false;
        } else {
            TranslateMessage(&message);
            DispatchMessage(&message);
        }
    }
    if (sx_hwnd == NULL) {
        sx_running = false;
    }
    return !sx_running;
}

void sx_window_begin_frame(void) {
    if (sx_buffer_dc == NULL) {
        return;
    }
    SelectObject(sx_buffer_dc, sx_buffer_bitmap);
    sx_draw_dc = sx_buffer_dc;
    RECT background = {0, 0, sx_width, sx_height};
    HBRUSH brush = CreateSolidBrush((COLORREF)sx_rgb(18, 24, 38));
    FillRect(sx_draw_dc, &background, brush);
    DeleteObject(brush);
}

void sx_draw_rect(int x, int y, int width, int height, int color) {
    if (sx_draw_dc == NULL) {
        return;
    }
    RECT rectangle = {x, y, x + width, y + height};
    HBRUSH brush = CreateSolidBrush((COLORREF)color);
    FillRect(sx_draw_dc, &rectangle, brush);
    DeleteObject(brush);
}

void sx_draw_circle(int x, int y, int radius, int color) {
    if (sx_draw_dc == NULL) {
        return;
    }
    HBRUSH brush = CreateSolidBrush((COLORREF)color);
    HPEN pen = CreatePen(PS_SOLID, 1, (COLORREF)color);
    HGDIOBJ old_brush = SelectObject(sx_draw_dc, brush);
    HGDIOBJ old_pen = SelectObject(sx_draw_dc, pen);
    Ellipse(sx_draw_dc, x - radius, y - radius, x + radius, y + radius);
    SelectObject(sx_draw_dc, old_pen);
    SelectObject(sx_draw_dc, old_brush);
    DeleteObject(pen);
    DeleteObject(brush);
}

void sx_draw_line(int x1, int y1, int x2, int y2, int color) {
    if (sx_draw_dc == NULL) {
        return;
    }
    HPEN pen = CreatePen(PS_SOLID, 2, (COLORREF)color);
    HGDIOBJ old_pen = SelectObject(sx_draw_dc, pen);
    MoveToEx(sx_draw_dc, x1, y1, NULL);
    LineTo(sx_draw_dc, x2, y2);
    SelectObject(sx_draw_dc, old_pen);
    DeleteObject(pen);
}

void sx_draw_text(int x, int y, const char *text, int color) {
    if (sx_draw_dc == NULL) {
        return;
    }
    SetBkMode(sx_draw_dc, TRANSPARENT);
    SetTextColor(sx_draw_dc, (COLORREF)color);
    TextOutA(sx_draw_dc, x, y, text, lstrlenA(text));
}

void sx_draw_int(int x, int y, int value, int color) {
    char buffer[32];
    snprintf(buffer, sizeof(buffer), "%d", value);
    sx_draw_text(x, y, buffer, color);
}

void sx_draw_float(int x, int y, float value, int color) {
    char buffer[32];
    snprintf(buffer, sizeof(buffer), "%.1f", (double)value);
    sx_draw_text(x, y, buffer, color);
}

void sx_window_end_frame(void) {
    if (sx_window_dc == NULL || sx_buffer_dc == NULL) {
        return;
    }
    BitBlt(sx_window_dc, 0, 0, sx_width, sx_height, sx_buffer_dc, 0, 0, SRCCOPY);
    sx_draw_dc = NULL;
}

void sx_sleep(int milliseconds) {
    Sleep((DWORD)milliseconds);
}

bool sx_mouse_clicked(void) {
    bool clicked = sx_click;
    sx_click = false;
    return clicked;
}

bool sx_mouse_released(void) {
    bool released = sx_release;
    sx_release = false;
    return released;
}

bool sx_mouse_down(void) {
    return sx_mouse_held;
}

int sx_mouse_x(void) {
    return sx_mouse_position_x;
}

int sx_mouse_y(void) {
    return sx_mouse_position_y;
}

#else

static int sx_headless_frames = 0;

bool sx_window_create(int width, int height, const char *title) {
    (void)width;
    (void)height;
    (void)title;
    sx_headless_frames = 0;
    sx_print("Graphical window unavailable; running headless.\n");
    return true;
}

bool sx_window_should_close(void) {
    return sx_headless_frames >= 240;
}

void sx_window_begin_frame(void) {
}

void sx_draw_rect(int x, int y, int width, int height, int color) {
    (void)x;
    (void)y;
    (void)width;
    (void)height;
    (void)color;
}

void sx_draw_circle(int x, int y, int radius, int color) {
    (void)x;
    (void)y;
    (void)radius;
    (void)color;
}

void sx_draw_line(int x1, int y1, int x2, int y2, int color) {
    (void)x1;
    (void)y1;
    (void)x2;
    (void)y2;
    (void)color;
}

void sx_draw_text(int x, int y, const char *text, int color) {
    (void)x;
    (void)y;
    (void)text;
    (void)color;
}

void sx_draw_int(int x, int y, int value, int color) {
    (void)x;
    (void)y;
    (void)value;
    (void)color;
}

void sx_draw_float(int x, int y, float value, int color) {
    (void)x;
    (void)y;
    (void)value;
    (void)color;
}

void sx_window_end_frame(void) {
    sx_headless_frames = sx_headless_frames + 1;
}

void sx_sleep(int milliseconds) {
    (void)milliseconds;
}

bool sx_mouse_clicked(void) {
    return false;
}

bool sx_mouse_released(void) {
    return false;
}

bool sx_mouse_down(void) {
    return false;
}

int sx_mouse_x(void) {
    return 0;
}

int sx_mouse_y(void) {
    return 0;
}

#endif
