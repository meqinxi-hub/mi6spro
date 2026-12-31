#!/usr/bin/env bash
# Configure clean macOS desktop startup on Xiaomi Pad 6S Pro (sheng):
#   1. Disables org.unixnu.sheng-session-restorer LaunchAgent (--manage-tal)
#   2. Disables macOS loginwindow app relaunch & saved window state
#   3. Clears Saved Application State and read-only locks the empty ByHost loginwindow plist
set -euo pipefail

UID_NUM=$(id -u)

# 1. Disable custom session restorer LaunchAgent
if [ -f /Library/LaunchAgents/org.unixnu.sheng-session-restorer.plist ]; then
  launchctl bootout "gui/$UID_NUM" /Library/LaunchAgents/org.unixnu.sheng-session-restorer.plist 2>/dev/null || true
  launchctl disable "gui/$UID_NUM/org.unixnu.sheng-session-restorer" 2>/dev/null || true
  sudo mv /Library/LaunchAgents/org.unixnu.sheng-session-restorer.plist \
          /Library/LaunchAgents/org.unixnu.sheng-session-restorer.plist.disabled
fi

# 2. Disable native macOS app relaunch on reboot/login
defaults write com.apple.loginwindow TALLogoutSavesState -bool false
defaults write com.apple.loginwindow LoginwindowLaunchesRelaunchApps -bool false
defaults write NSGlobalDomain NSQuitAlwaysKeepsWindows -bool false

# 3. Clear Saved Application State and lock empty ByHost loginwindow relaunch array
find "$HOME/Library/Saved Application State" -mindepth 1 -maxdepth 1 -exec rm -rf {} + 2>/dev/null || true

BYHOST="$HOME/Library/Preferences/ByHost"
mkdir -p "$BYHOST"
HW_UUID=$(ioreg -rd1 -c IOPlatformExpertDevice | awk -F\" '/IOPlatformUUID/{print $4}')

for f in "$BYHOST"/com.apple.loginwindow.*.plist; do
  [ -e "$f" ] || continue
  chflags nouchg "$f" 2>/dev/null || true
  chmod 644 "$f" 2>/dev/null || true
  /usr/libexec/PlistBuddy -c "Delete :TALAppsToRelaunchAtLogin" "$f" 2>/dev/null || true
  /usr/libexec/PlistBuddy -c "Add :TALAppsToRelaunchAtLogin array" "$f" 2>/dev/null || true
  chmod 444 "$f"
  chflags uchg "$f"
done

if [ -n "$HW_UUID" ] && [ ! -e "$BYHOST/com.apple.loginwindow.$HW_UUID.plist" ]; then
  TARGET="$BYHOST/com.apple.loginwindow.$HW_UUID.plist"
  /usr/libexec/PlistBuddy -c "Add :TALAppsToRelaunchAtLogin array" "$TARGET"
  chmod 444 "$TARGET"
  chflags uchg "$TARGET"
fi

echo "Clean boot configured for $(whoami) (HW_UUID=$HW_UUID)."
