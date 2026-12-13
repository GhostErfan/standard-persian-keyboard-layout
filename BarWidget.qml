import QtQuick
import Quickshell
import Quickshell.Io
import qs.Commons
import qs.Commons as Commons
import qs.Ui

// Adds or removes the standard Persian (ISIRI 9147) keyboard layout.
//
// The layout itself is XKB's built-in "ir" (variant "pes"), the same one
// Windows calls Persian (Standard). Only the effective kb_layout line in
// ~/.config/hypr/input.lua is edited, so the change survives reloads and
// logins; the helper also applies it to the running session immediately.
BarWidget {
  id: root
  moduleName: "io.github.ghosterfan.qalam"

  readonly property string pluginDir: {
    var url = String(Qt.resolvedUrl("."))
    if (url.indexOf("file://") === 0) url = url.slice(7)
    if (url.length > 1 && url.charAt(url.length - 1) === "/") url = url.slice(0, -1)
    return decodeURIComponent(url)
  }

  property bool enabled: false
  property bool busy: false
  property bool popupOpen: false
  property bool applyFailed: false
  property string lastError: ""

  implicitWidth: button.implicitWidth
  implicitHeight: button.implicitHeight

  Commons.Translations {
    id: strings
    directory: Qt.resolvedUrl("i18n")
  }

  function close() {
    popupOpen = false
  }

  function refresh() {
    if (statusProcess.running || actionProcess.running) return
    statusProcess.running = true
  }

  function toggle() {
    if (busy || actionProcess.running) return
    lastError = ""
    applyFailed = false
    busy = true
    actionProcess.command = [
      "/usr/bin/python3",
      root.pluginDir + "/bin/qalam.py",
      root.enabled ? "off" : "on"
    ]
    actionProcess.running = true
  }

  function parseStatus(text) {
    var data = null
    try {
      data = JSON.parse(String(text || "").trim())
    } catch (error) {
      data = null
    }
    if (!data || typeof data !== "object" || data.ok !== true) return null
    return data
  }

  function applyStatus(text, fromAction) {
    var data = root.parseStatus(text)
    if (!data) {
      lastError = strings.t("error.status")
      return false
    }
    enabled = data.enabled === true
    applyFailed = fromAction === true && data.applied === false
    lastError = applyFailed ? strings.t("error.apply") : ""
    return true
  }

  Component.onCompleted: refresh()

  WidgetButton {
    id: button
    anchors.fill: parent
    bar: root.bar
    // Filled MDI keyboard: the same glyph the Omarchy OSD uses for a layout change.
    text: "󰌌"
    active: root.enabled
    tooltipText: root.enabled ? strings.t("tooltip.on") : strings.t("tooltip.off")
    onPressed: function(mouseButton) {
      if (mouseButton === Qt.RightButton) {
        root.toggle()
        return
      }
      root.popupOpen = !root.popupOpen
      if (root.popupOpen) root.refresh()
    }
  }

  PopupCard {
    id: popup
    anchorItem: root
    bar: root.bar
    owner: root
    open: root.popupOpen
    contentWidth: popup.fittedContentWidth(Style.space(340))
    contentHeight: popup.fittedContentHeight(column.implicitHeight)

    Column {
      id: column
      width: parent.width
      spacing: Style.space(10)

      Text {
        width: parent.width
        textFormat: Text.PlainText
        text: strings.t("popup.title")
        color: Commons.Color.popups.text
        font.family: Style.font.family
        font.pixelSize: Style.font.subtitle
        font.bold: true
      }

      Toggle {
        width: parent.width
        label: strings.t("popup.toggle")
        description: strings.t("popup.toggle.description")
        checked: root.enabled
        enabled: !root.busy
        opacity: root.busy ? 0.6 : 1
        foreground: Commons.Color.popups.text
        accent: Commons.Color.accent
        onClicked: root.toggle()
      }

      Text {
        width: parent.width
        visible: root.lastError !== ""
        textFormat: Text.PlainText
        text: root.lastError
        color: Commons.Color.urgent
        font.family: Style.font.family
        font.pixelSize: Style.font.caption
        wrapMode: Text.WordWrap
      }
    }
  }

  Process {
    id: statusProcess
    command: ["/usr/bin/python3", root.pluginDir + "/bin/qalam.py", "status"]
    stdout: StdioCollector {
      id: statusStdout
      waitForEnd: true
      onStreamFinished: root.applyStatus(statusStdout.text)
    }
    stderr: StdioCollector {
      id: statusStderr
      waitForEnd: true
      onStreamFinished: {
        var detail = String(statusStderr.text || "").trim()
        if (detail) console.warn("Qalam:", detail)
      }
    }
  }

  Process {
    id: actionProcess
    command: []
    stdout: StdioCollector {
      id: actionStdout
      waitForEnd: true
    }
    stderr: StdioCollector {
      id: actionStderr
      waitForEnd: true
      onStreamFinished: {
        var detail = String(actionStderr.text || "").trim()
        if (detail) console.warn("Qalam:", detail)
      }
    }
    onExited: function(exitCode) {
      root.busy = false
      var parsed = root.applyStatus(actionStdout.text, true)
      if (exitCode !== 0) root.lastError = strings.t("error.action")
      else if (!parsed && root.lastError === "") root.lastError = strings.t("error.action")
    }
  }

  // While the card is open, follow changes made elsewhere (another widget,
  // `omarchy setup keyboard`, a manual edit). Idle otherwise. A shown error is
  // left alone until the next action or reopening, so it does not flash away.
  Timer {
    interval: 2000
    repeat: true
    running: root.popupOpen
    onTriggered: {
      if (root.lastError === "") root.refresh()
    }
  }
}
