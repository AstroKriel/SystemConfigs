## { MODULE

from pathlib import Path
from scripts.setup._extras.config import (
    SYSTEM_DIR,
    WORKAROUNDS_DIR,
    ExtraConfig,
)

EXTRAS: dict[str, ExtraConfig] = {
    "pc/arch-x11/lightdm-locale.xprofile":
    ExtraConfig(
        name="LightDM xprofile locale",
        source_path=SYSTEM_DIR / "pc" / "arch-x11" / "lightdm-locale.xprofile",
        target_path=Path.home() / ".xprofile",
        required_platforms=("linux", "x11", "lightdm"),
    ),
    "pc/arch-x11/mouse-workspace-buttons.xbindkeysrc":
    ExtraConfig(
        name="xbindkeys mouse buttons",
        source_path=SYSTEM_DIR / "pc" / "arch-x11" / "mouse-workspace-buttons.xbindkeysrc",
        target_path=Path.home() / ".xbindkeysrc",
        required_platforms=("linux", "x11"),
    ),
    "pc/arch-x11/touchpad-workspace-gestures.conf":
    ExtraConfig(
        name="libinput-gestures workspaces",
        source_path=SYSTEM_DIR / "pc" / "arch-x11" / "touchpad-workspace-gestures.conf",
        target_path=Path.home() / ".config" / "libinput-gestures.conf",
        required_platforms=("linux", "x11", "xfce"),
    ),
    "pc/arch-x11/xfce-theme-toggle":
    ExtraConfig(
        name="XFCE theme toggle",
        source_path=SYSTEM_DIR / "pc" / "arch-x11" / "xfce-theme-toggle",
        target_path=Path.home() / ".local" / "bin" / "xfce-theme-toggle",
        required_platforms=("linux", "x11", "xfce"),
    ),
    "pc/arch-x11/conky/conky.conf":
    ExtraConfig(
        name="conky config",
        source_path=SYSTEM_DIR / "pc" / "arch-x11" / "conky" / "conky.conf",
        target_path=Path.home() / ".config" / "conky" / "conky.conf",
        required_platforms=("linux", "x11"),
    ),
    "pc/arch-x11/conky/conky.desktop":
    ExtraConfig(
        name="conky autostart",
        source_path=SYSTEM_DIR / "pc" / "arch-x11" / "conky" / "conky.desktop",
        target_path=Path.home() / ".config" / "autostart" / "conky.desktop",
        required_platforms=("linux", "x11"),
    ),
    "pc/arch-x11/conky/conky.service":
    ExtraConfig(
        name="conky user service",
        source_path=SYSTEM_DIR / "pc" / "arch-x11" / "conky" / "conky.service",
        target_path=Path.home() / ".config" / "systemd" / "user" / "conky.service",
        required_platforms=("linux", "x11"),
    ),
    "pc/arch-x11/conky/conky-battery":
    ExtraConfig(
        name="conky battery script",
        source_path=SYSTEM_DIR / "pc" / "arch-x11" / "conky" / "conky-battery",
        target_path=Path.home() / ".local" / "bin" / "conky-battery",
        required_platforms=("linux", "x11"),
    ),
    "pc/arch-x11/conky/conky-gpu":
    ExtraConfig(
        name="conky GPU script",
        source_path=SYSTEM_DIR / "pc" / "arch-x11" / "conky" / "conky-gpu",
        target_path=Path.home() / ".local" / "bin" / "conky-gpu",
        required_platforms=("linux", "x11"),
    ),
    "pc/arch-x11/conky/conky-cpu-temp":
    ExtraConfig(
        name="conky CPU temp script",
        source_path=SYSTEM_DIR / "pc" / "arch-x11" / "conky" / "conky-cpu-temp",
        target_path=Path.home() / ".local" / "bin" / "conky-cpu-temp",
        required_platforms=("linux", "x11"),
    ),
    "pc/arch-x11/conky/conky-gpu-temp":
    ExtraConfig(
        name="conky GPU temp script",
        source_path=SYSTEM_DIR / "pc" / "arch-x11" / "conky" / "conky-gpu-temp",
        target_path=Path.home() / ".local" / "bin" / "conky-gpu-temp",
        required_platforms=("linux", "x11"),
    ),
    "pc/arch-x11/conky/conky-eth":
    ExtraConfig(
        name="conky ethernet script",
        source_path=SYSTEM_DIR / "pc" / "arch-x11" / "conky" / "conky-eth",
        target_path=Path.home() / ".local" / "bin" / "conky-eth",
        required_platforms=("linux", "x11"),
    ),
    "pc/arch-x11/conky/conky-wifi":
    ExtraConfig(
        name="conky Wi-Fi script",
        source_path=SYSTEM_DIR / "pc" / "arch-x11" / "conky" / "conky-wifi",
        target_path=Path.home() / ".local" / "bin" / "conky-wifi",
        required_platforms=("linux", "x11"),
    ),
    "pc/arch-x11/window-management/center-window":
    ExtraConfig(
        name="center-window script",
        source_path=SYSTEM_DIR / "pc" / "arch-x11" / "window-management" / "center-window",
        target_path=Path.home() / ".local" / "bin" / "center-window",
        required_platforms=("linux", "x11"),
    ),
    "pc/arch-x11/window-management/tile-window":
    ExtraConfig(
        name="tile-window script",
        source_path=SYSTEM_DIR / "pc" / "arch-x11" / "window-management" / "tile-window",
        target_path=Path.home() / ".local" / "bin" / "tile-window",
        required_platforms=("linux", "x11"),
    ),
    "pc/arch-x11/autorandr/postswitch":
    ExtraConfig(
        name="autorandr postswitch hook",
        source_path=SYSTEM_DIR / "pc" / "arch-x11" / "autorandr" / "postswitch",
        target_path=Path.home() / ".config" / "autorandr" / "postswitch",
        required_platforms=("linux", "x11"),
    ),
    "pc/arch-x11/autorandr/settings.ini":
    ExtraConfig(
        name="autorandr settings",
        source_path=SYSTEM_DIR / "pc" / "arch-x11" / "autorandr" / "settings.ini",
        target_path=Path.home() / ".config" / "autorandr" / "settings.ini",
        required_platforms=("linux", "x11"),
    ),
    "pc/arch-x11/zathura/zathurarc":
    ExtraConfig(
        name="zathura config",
        source_path=SYSTEM_DIR / "pc" / "arch-x11" / "zathura" / "zathurarc",
        target_path=Path.home() / ".config" / "zathura" / "zathurarc",
        required_platforms=("linux", "x11"),
    ),
    "pc/arch-x11/arch-helpers/config.toml":
    ExtraConfig(
        name="arch_helpers config",
        source_path=SYSTEM_DIR / "pc" / "arch-x11" / "arch-helpers" / "config.toml",
        target_path=Path.home() / ".config" / "arch_helpers" / "config.toml",
        required_platforms=("linux", "arch"),
    ),
    "pc/arch-x11/arch-helpers/extras/x11-amdgpu.toml":
    ExtraConfig(
        name="arch_helpers extras: X11 on AMD",
        source_path=SYSTEM_DIR / "pc" / "arch-x11" / "arch-helpers" / "extras" / "x11-amdgpu.toml",
        target_path=Path.home() / ".config" / "arch_helpers" / "extras" / "x11-amdgpu.toml",
        required_platforms=("linux", "arch", "x11"),
    ),
    "pc/arch-x11/arch-helpers/extras/pipewire-no-ucm.toml":
    ExtraConfig(
        name="arch_helpers extras: internal microphone",
        source_path=SYSTEM_DIR / "pc" / "arch-x11" / "arch-helpers" / "extras" / "pipewire-no-ucm.toml",
        target_path=Path.home() / ".config" / "arch_helpers" / "extras" / "pipewire-no-ucm.toml",
        required_platforms=("linux", "arch"),
    ),
    "pc/arch-x11/arch-helpers/extras/dock.toml":
    ExtraConfig(
        name="arch_helpers extras: dock",
        source_path=SYSTEM_DIR / "pc" / "arch-x11" / "arch-helpers" / "extras" / "dock.toml",
        target_path=Path.home() / ".config" / "arch_helpers" / "extras" / "dock.toml",
        required_platforms=("linux", "arch"),
    ),
    "pc/arch-x11/arch-helpers/extras/mt7925.toml":
    ExtraConfig(
        name="arch_helpers extras: MT7925 Wi-Fi and Bluetooth",
        source_path=SYSTEM_DIR / "pc" / "arch-x11" / "arch-helpers" / "extras" / "mt7925.toml",
        target_path=Path.home() / ".config" / "arch_helpers" / "extras" / "mt7925.toml",
        required_platforms=("linux", "arch"),
    ),
    "pc/arch-x11/arch-helpers/extras/proton-vpn.toml":
    ExtraConfig(
        name="arch_helpers extras: Proton VPN",
        source_path=SYSTEM_DIR / "pc" / "arch-x11" / "arch-helpers" / "extras" / "proton-vpn.toml",
        target_path=Path.home() / ".config" / "arch_helpers" / "extras" / "proton-vpn.toml",
        required_platforms=("linux", "arch"),
    ),
    "workarounds/arch-x11/no-ucm.conf":
    ExtraConfig(
        name="WirePlumber no-UCM workaround",
        source_path=WORKAROUNDS_DIR / "arch-x11" / "no-ucm.conf",
        target_path=Path("/etc") / "wireplumber" / "wireplumber.conf.d" / "no-ucm.conf",
        required_platforms=("linux", "x11"),
        requires_sudo=True,
    ),
    "workarounds/arch-x11/autorandr-override.conf":
    ExtraConfig(
        name="autorandr service override: run as the desktop user",
        source_path=WORKAROUNDS_DIR / "arch-x11" / "autorandr-override.conf",
        target_path=Path("/etc") / "systemd" / "system" / "autorandr.service.d" / "override.conf",
        required_platforms=("linux", "x11"),
        requires_sudo=True,
    ),
    "workarounds/arch-x11/xfce-session.service":
    ExtraConfig(
        name="XFCE graphical-session target activation",
        source_path=WORKAROUNDS_DIR / "arch-x11" / "xfce-session.service",
        target_path=Path.home() / ".config" / "systemd" / "user" / "xfce-session.service",
        required_platforms=("linux", "x11", "xfce"),
    ),
}

## } MODULE
