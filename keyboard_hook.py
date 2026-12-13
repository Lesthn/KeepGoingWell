import ctypes
from ctypes import wintypes
from typing import Callable, FrozenSet, Optional, Set
from PySide6.QtCore import QObject, Signal

WH_KEYBOARD_LL = 13
WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
WM_SYSKEYDOWN = 0x0104
WM_SYSKEYUP = 0x0105

# Sol/sağ değiştirici tuşları genel CTRL/SHIFT/ALT ile eşlemek için
GENERIC_MODIFIER_MAP = {
    0xA0: 0x10,  # LSHIFT -> SHIFT
    0xA1: 0x10,  # RSHIFT -> SHIFT
    0xA2: 0x11,  # LCTRL -> CTRL
    0xA3: 0x11,  # RCTRL -> CTRL
    0xA4: 0x12,  # LALT -> ALT
    0xA5: 0x12,  # RALT -> ALT
}

LRESULT = ctypes.c_ssize_t
HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)


class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("vkCode", wintypes.DWORD),
        ("scanCode", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

user32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD]
user32.SetWindowsHookExW.restype = wintypes.HHOOK

user32.CallNextHookEx.argtypes = [wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
user32.CallNextHookEx.restype = LRESULT

user32.UnhookWindowsHookEx.argtypes = [wintypes.HHOOK]
user32.UnhookWindowsHookEx.restype = wintypes.BOOL

kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
kernel32.GetModuleHandleW.restype = wintypes.HMODULE


class GlobalKeyboardHook(QObject):
    """
    Windows WH_KEYBOARD_LL kullanarak sıfıra yakın CPU tüketimiyle
    kisayollar.txt içinden okunan özelleştirilebilir kısayolları yönetir.
    """

    open_requested = Signal()
    next_requested = Signal()
    prev_requested = Signal()

    def __init__(
        self,
        is_window_open_fn: Callable[[], bool],
        open_keys: FrozenSet[int],
        next_keys: FrozenSet[int],
        prev_keys: FrozenSet[int],
        parent: Optional[QObject] = None,
    ) -> None:
        super().__init__(parent)
        self._is_window_open = is_window_open_fn
        self._open_keys: FrozenSet[int] = open_keys
        self._next_keys: FrozenSet[int] = next_keys
        self._prev_keys: FrozenSet[int] = prev_keys

        self._hook_id: Optional[wintypes.HHOOK] = None
        self._hook_proc: Optional[HOOKPROC] = None

        self._pressed_vks: Set[int] = set()
        self._suppressed_vks: Set[int] = set()
        self._open_combo_active = False
        self._next_combo_active = False
        self._prev_combo_active = False

    def update_shortcuts(
        self,
        open_keys: FrozenSet[int],
        next_keys: FrozenSet[int],
        prev_keys: FrozenSet[int],
    ) -> None:
        self._open_keys = open_keys
        self._next_keys = next_keys
        self._prev_keys = prev_keys
        self._pressed_vks.clear()
        self._suppressed_vks.clear()
        self._open_combo_active = False
        self._next_combo_active = False
        self._prev_combo_active = False

    def _active_tokens(self) -> Set[int]:
        """Basılı fiziksel tuşlarla birlikte genel CTRL/ALT/SHIFT karşılıklarını döndürür."""
        tokens = set(self._pressed_vks)
        for vk in self._pressed_vks:
            if vk in GENERIC_MODIFIER_MAP:
                tokens.add(GENERIC_MODIFIER_MAP[vk])
        return tokens

    def _vk_matches_set(self, vk: int, target: FrozenSet[int]) -> bool:
        if vk in target:
            return True
        return GENERIC_MODIFIER_MAP.get(vk) in target

    def install(self) -> bool:
        """Düşük seviyeli klavye kancasını kurar."""
        if self._hook_id is not None:
            return True

        self._hook_proc = HOOKPROC(self._low_level_handler)
        h_mod = kernel32.GetModuleHandleW(None)
        self._hook_id = user32.SetWindowsHookExW(WH_KEYBOARD_LL, self._hook_proc, h_mod, 0)
        return bool(self._hook_id)

    def uninstall(self) -> None:
        """Kancayı güvenli şekilde kaldırır."""
        if self._hook_id is not None:
            user32.UnhookWindowsHookEx(self._hook_id)
            self._hook_id = None
        self._hook_proc = None

    def _low_level_handler(self, nCode: int, wParam: int, lParam: int) -> int:
        if nCode < 0:
            return user32.CallNextHookEx(self._hook_id, nCode, wParam, lParam)

        kb = ctypes.cast(lParam, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
        vk = kb.vkCode
        gen_vk = GENERIC_MODIFIER_MAP.get(vk, vk)

        relevant = (
            self._vk_matches_set(vk, self._open_keys)
            or self._vk_matches_set(vk, self._next_keys)
            or self._vk_matches_set(vk, self._prev_keys)
        )
        if not relevant:
            return user32.CallNextHookEx(self._hook_id, nCode, wParam, lParam)

        is_down = wParam in (WM_KEYDOWN, WM_SYSKEYDOWN)
        is_up = wParam in (WM_KEYUP, WM_SYSKEYUP)
        window_open = self._is_window_open()
        swallow = False

        if is_down:
            first_press = vk not in self._pressed_vks
            self._pressed_vks.add(vk)
            tokens = self._active_tokens()

            # 1) Açma kısayolu kontrolü (ikili kombinasyon veya çoklu tuş)
            if first_press and self._open_keys and self._open_keys.issubset(tokens):
                if not self._open_combo_active:
                    self._open_combo_active = True
                    # Açma kombinasyonunda yer alan tuşlar bırakıldığında tekli geçiş tetiklemesin
                    if len(self._open_keys) > 1:
                        self._suppressed_vks.update(self._open_keys)
                    if not window_open:
                        self.open_requested.emit()

            # 2) Çoklu tuşla sonraki/önceki video kontrolü
            if window_open and first_press:
                if len(self._next_keys) > 1 and self._next_keys.issubset(tokens):
                    if not self._next_combo_active and self._next_keys != self._open_keys:
                        self._next_combo_active = True
                        self.next_requested.emit()
                if len(self._prev_keys) > 1 and self._prev_keys.issubset(tokens):
                    if not self._prev_combo_active and self._prev_keys != self._open_keys:
                        self._prev_combo_active = True
                        self.prev_requested.emit()

            if window_open and (
                self._vk_matches_set(vk, self._next_keys)
                or self._vk_matches_set(vk, self._prev_keys)
                or self._open_combo_active
            ):
                swallow = True

        elif is_up:
            was_pressed = vk in self._pressed_vks
            self._pressed_vks.discard(vk)
            tokens = self._active_tokens()

            was_suppressed = (vk in self._suppressed_vks) or (gen_vk in self._suppressed_vks)
            self._suppressed_vks.discard(vk)
            self._suppressed_vks.discard(gen_vk)

            # Tek tuşlu sonraki/önceki video kısayolu bırakıldığında çalışır
            if was_pressed and not was_suppressed and not self._open_combo_active and window_open:
                if len(self._next_keys) == 1 and self._vk_matches_set(vk, self._next_keys):
                    self.next_requested.emit()
                elif len(self._prev_keys) == 1 and self._vk_matches_set(vk, self._prev_keys):
                    self.prev_requested.emit()

            if window_open and (
                self._vk_matches_set(vk, self._next_keys)
                or self._vk_matches_set(vk, self._prev_keys)
                or self._open_combo_active
            ):
                swallow = True

            if self._open_keys and not self._open_keys.issubset(tokens):
                self._open_combo_active = False
            if self._next_keys and not self._next_keys.issubset(tokens):
                self._next_combo_active = False
            if self._prev_keys and not self._prev_keys.issubset(tokens):
                self._prev_combo_active = False

        if swallow:
            return 1

        return user32.CallNextHookEx(self._hook_id, nCode, wParam, lParam)
