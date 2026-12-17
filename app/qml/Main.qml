import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ApplicationWindow {
 id: root
 visible: true; width: 1440; height: 900; minimumWidth: 900; minimumHeight: 600
 title: "ISL Recognition | " + backend.appVersion + " · " + backend.releaseName
 property color bg: (backend ? backend.dark : true) ? "#0B0915" : "#F7F5FC"
 property color surface: (backend ? backend.dark : true) ? "#171329" : "#FFFFFF"
 property color ink: (backend ? backend.dark : true) ? "#F5F3FF" : "#211A33"
 property color muted: (backend ? backend.dark : true) ? "#A39BB8" : "#655D77"
 property color accent: (backend ? backend.dark : true) ? "#A78BFA" : "#6D28D9"
 property int page: 0
 // ISL_SHARED_SIGN_GROUPS_V1: one taxonomy for library and feedback.
 readonly property var signGroupNames: ["Animals", "Colours", "Pronouns", "Greetings and expressions", "Time"]
 readonly property var signGroupMap: ({
     "Animals": ["animal","bird","cat","cow","dog","fish","horse","mouse"],
     "Colours": ["black","blue","brown","colour","green","grey","orange","pink","red","white","yellow"],
     "Pronouns": ["he","i","it","she","they","we","you","you (plural)"],
     "Time": ["night","second","time","year"]
 })
 function signName(label) {
     var name = String(label).replace(/^\d+\.\s*/, "").trim()
     return name.length ? name.charAt(0).toUpperCase() + name.slice(1) : String(label)
 }
 function signGroup(label) {
     var name = signName(label).toLowerCase()
     for (var i = 0; i < signGroupNames.length; i++) {
         var key = signGroupNames[i]
         if (signGroupMap[key] && signGroupMap[key].indexOf(name) >= 0)
             return key
     }
     return "Greetings and expressions"
 }
 function signsInGroup(labels, category, query) {
     var result = []
     var term = String(query || "").trim().toLowerCase()
     for (var i = 0; i < labels.length; i++) {
         var label = String(labels[i])
         if (signGroup(label) === category && signName(label).toLowerCase().indexOf(term) >= 0)
             result.push(label)
     }
     return result.sort(function(a, b) {
         return signName(a).toLowerCase().localeCompare(signName(b).toLowerCase()) || a.localeCompare(b)
     })
 }
 function correctionOptions(labels, category, query) {
     var result = []
     for (var i = 0; i < signGroupNames.length; i++) {
         var group = signGroupNames[i]
         if (category !== "All categories" && group !== category)
             continue
         var choices = signsInGroup(labels, group, query)
         for (var j = 0; j < choices.length; j++) {
             var raw = choices[j]
             var name = signName(raw)
             // Preserve distinct display names if two raw labels share a name.
             var duplicates = choices.filter(function(v) { return signName(v).toLowerCase() === name.toLowerCase() })
             if (duplicates.length > 1) name = raw
             result.push({ "label": raw, "text": category === "All categories" ? group + "  ·  " + name : name })
         }
     }
     return result
 }
 color: bg
 palette.window: bg; palette.windowText: ink; palette.text: ink; palette.button: surface; palette.buttonText: ink; palette.base: surface; palette.highlight: accent
 font.family: "Segoe UI"
 component Panel: Rectangle { color: root.surface; radius: 12; border.color: (backend ? backend.dark : true) ? "#30254A" : "#DDD6EE" }
 component Heading: Label { color: root.ink; font.pixelSize: 24; font.bold: true }
 component Note: Label { Layout.fillWidth: true; color: root.muted; font.pixelSize: 14; wrapMode: Text.WordWrap }
 component Action: Button { id: action; font.pixelSize: 14; implicitHeight: 44; padding: 10; contentItem: Text { text: action.text; font: action.font; color: action.highlighted ? "#FFFFFF" : root.ink; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight; opacity: action.enabled ? 1 : 0.55 }
 background: Rectangle { radius: 8; color: action.highlighted ? "#6D28D9" : action.down || action.hovered ? ((backend ? backend.dark : true) ? "#30254A" : "#EDE9FE") : root.surface; border.color: action.activeFocus ? root.accent : ((backend ? backend.dark : true) ? "#44365E" : "#DDD6EE"); opacity: action.enabled ? 1 : .4 } }
 Shortcut { sequence: "Space"; enabled: root.page===0 && !feedbackDialog.visible && !live.checked && (backend ? backend.running : false); onActivated: backend.capture() }
 Shortcut { sequence: "Ctrl+T"; onActivated: backend.toggleTheme() }
 Shortcut { sequence: "Ctrl+R"; onActivated: backend.clear() }
 Shortcut { sequence: "Ctrl+Q"; onActivated: root.close() }
 Shortcut { sequence: "Ctrl+Shift+C"; onActivated: backend.toggleCamera() }
 RowLayout {
 anchors.fill: parent; anchors.margins: 16; spacing: 16
 Panel {
 Layout.preferredWidth: 210; Layout.fillHeight: true
 ScrollView {
 anchors.fill: parent; anchors.margins: 12; clip: true; contentWidth: availableWidth; ScrollBar.horizontal.policy: ScrollBar.AlwaysOff; ScrollBar.vertical.policy: ScrollBar.AsNeeded
 ColumnLayout {
 width: parent.width; spacing: 8
 Label { text: "ISL / RECOGNITION"; color: root.accent; font.bold: true; font.pixelSize: 17 }
 Note { text: backend.appVersion + " · " + backend.releaseName }
 Item { Layout.preferredHeight: 18 }
 Repeater { model: ["Recognition", "Sign library", "History", "Analytics", "Learning centre", "Models", "Settings", "About", "Updates"]
 delegate: Action { required property string modelData; required property int index; text: modelData; Layout.fillWidth: true; highlighted: root.page===index; onClicked: root.page=index } }
 Item { Layout.preferredHeight: 12 }
 Panel {
 Layout.fillWidth: true; implicitHeight: guide.implicitHeight+20
 ColumnLayout { id: guide; anchors.fill: parent; anchors.margins: 10
 Action { id: guideToggle; checkable: true; checked: true; text: checked ? "Hide quick guide" : "Show quick guide"; Layout.fillWidth: true }
 Note { visible: guideToggle.checked; text: ["Turn Voice output ON for spoken predictions, or leave it OFF. Start camera, keep hands visible, then press Space to start and finish capture.","Browse categories or search by sign name. Only the listed signs are supported.","Review saved, consented feedback. Ask the administrator to withdraw a sample.","FPS and processing time are live measurements. Validation metrics are historical.","Set or enter the administrator PIN. Review samples and approve or reject them. Approval does not train the model.","Inspect the current model. Promotion is disabled until independent evaluation.","Choose your theme. Space captures; Ctrl+R clears; Ctrl+Shift+C toggles camera.","View application identity, key results, privacy and developer links.","Check GitHub releases and download compatible update packages."][root.page] }
 }
 }
 Note { text: "Designed & developed by" }
 Label { text: "Aribam Aditya Sharma"; color: root.accent; font.bold: true; Layout.fillWidth: true; wrapMode: Text.WordWrap }
 }
 }
 }
 ColumnLayout {
 Layout.fillWidth: true; Layout.fillHeight: true; spacing: 16
 RowLayout { Layout.fillWidth: true; Heading { text: ["Live recognition","Sign library","Feedback history","Runtime analytics","Learning centre","Model registry","Settings","About","Updates"][root.page] }
 Item { Layout.fillWidth: true }
 Action { text: (backend ? backend.dark : true) ? "Light theme" : "Dark theme"; onClicked: backend.toggleTheme() } }
 StackLayout {
 currentIndex: root.page; Layout.fillWidth: true; Layout.fillHeight: true
 ScrollView {
 id: recognitionScroll
 clip: true
 contentWidth: availableWidth
 ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
 ScrollBar.vertical.policy: ScrollBar.AsNeeded
 ColumnLayout {
 width: recognitionScroll.availableWidth - 4
 spacing: 12
 Note { Layout.fillWidth: true; text: "1. Start camera   2. Capture a sign   3. Review the result" }
 Panel {
 Layout.fillWidth: true; implicitHeight: speechBar.implicitHeight + 24
 RowLayout {
 id: speechBar; anchors.fill: parent; anchors.margins: 12; spacing: 12
 ColumnLayout {
 Layout.fillWidth: true; spacing: 3
 Label { text: "Voice output"; color: root.ink; font.bold: true; font.pixelSize: 17 }
 Note { text: backend.speechController.available ? (backend.speechController.automatic ? "Speaks accepted new predictions automatically." : "Muted. Recognition continues normally.") : "Offline speech unavailable. Text recognition remains available." }
 }
 Switch {
 id: voiceToggle; objectName: "voiceOutputSwitch"
 text: checked ? "ON" : "OFF"
 Accessible.name: "Voice output"
 enabled: backend.speechController.available
 checked: backend.speechController.automatic
 onToggled: backend.speechController.setAutomatic(checked)
 }
 }
 }
 Panel {
 Layout.fillWidth: true
 Layout.preferredHeight: Math.max(220, Math.min(420, recognitionScroll.availableWidth * 0.48))
 clip: true
 Image { anchors.fill: parent; anchors.margins: 8; source: (backend ? backend.running : false) ? "image://camera/"+(backend ? backend.revision : 0) : ""; cache: false; fillMode: Image.PreserveAspectFit }
 Column { anchors.centerIn: parent; spacing: 8; visible: !(backend ? backend.running : false)
 Label { anchors.horizontalCenter: parent.horizontalCenter; text: "Camera is off"; color: root.ink; font.pixelSize: 22 }
 Note { text: "Start the camera to begin recognition." }
 }
 }
 RowLayout {
 Layout.fillWidth: true
 Action { Layout.fillWidth: true; highlighted: !(backend ? backend.running : false); text: (backend ? backend.running : false) ? "Stop camera" : "Start camera"; onClicked: backend.toggleCamera() }
 Action { Layout.fillWidth: true; highlighted: true; text: (backend ? backend.status : "") === "Recording sign" ? "Finish capture" : "Capture sign"; enabled: (backend ? backend.running : false) && !live.checked && (backend ? backend.status : "") !== "Processing sign"; onClicked: backend.capture() }
 }
 Note { Layout.fillWidth: true; text: (backend ? backend.status : "") }
 Panel {
 Layout.fillWidth: true
 implicitHeight: resultColumn.implicitHeight + 32
 ColumnLayout {
 id: resultColumn
 anchors.fill: parent; anchors.margins: 16; spacing: 10
 Note { text: "Recognition result" }
 Heading { Layout.fillWidth: true; wrapMode: Text.WordWrap; text: (backend ? backend.prediction : "No prediction") }
 Note { text: (backend ? backend.canFeedback : false) ? "Model score: " + ((backend ? backend.confidence : 0)*100).toFixed(1) + "% (uncalibrated)" : "Capture a sign to see a result." }
 ProgressBar { Layout.fillWidth: true; value: (backend ? backend.confidence : 0); visible: (backend ? backend.canFeedback : false) }
 RowLayout {
 Layout.fillWidth: true
 Action { Layout.fillWidth: true; text: "Review prediction"; enabled: (backend ? backend.canFeedback : false) && !live.checked; onClicked: feedbackDialog.open() }
 Action { text: "Clear"; onClicked: backend.clear() }
 }
 RowLayout {
 Layout.fillWidth: true
 Action { text: "Repeat sign aloud"; Layout.fillWidth: true; enabled: backend && backend.canSpeak; onClicked: backend.speakPrediction() }
 Action { text: "Stop speech"; enabled: backend && backend.speechController.speaking; onClicked: backend.speechController.stop() }
 }
 Note { Layout.fillWidth: true; text: backend ? backend.speechController.status : "" }

 }
 }
 Panel {
 Layout.fillWidth: true; implicitHeight: advancedColumn.implicitHeight + 24
 ColumnLayout { id: advancedColumn; anchors.fill: parent; anchors.margins: 12
 Switch { id: live; text: "Continuous mode (experimental)"; onToggled: backend.continuous(checked) }
 Note { Layout.fillWidth: true; text: "Optional rolling recognition of isolated signs, not sentence translation." }
 }
 }
 }
 }
 ScrollView {
 id: libraryScroll
 clip: true; contentWidth: availableWidth
 ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
 ScrollBar.vertical.policy: ScrollBar.AsNeeded
 ColumnLayout {
 width: Math.max(0, libraryScroll.availableWidth-12); spacing: 16
 Note { text: "Browse the 40 supported signs by category. Search by name to find a sign quickly. Reference videos are not included." }
 TextField { id: signSearch; Layout.fillWidth: true; placeholderText: "Search signs…"; implicitHeight: 44 }
 Repeater {
 model: root.signGroupNames
 delegate: ColumnLayout {
 id: group
 required property string modelData
 Layout.fillWidth: true; spacing: 8
 property var signs: root.signsInGroup(backend ? backend.signLabels : [], group.modelData, signSearch.text)
 visible: signs.length > 0
 Label { text: group.modelData + "  ·  " + group.signs.length; color: root.ink; font.pixelSize: 18; font.bold: true }
 GridLayout {
 Layout.fillWidth: true; columns: Math.max(1, Math.floor((libraryScroll.availableWidth-12)/155)); columnSpacing: 8; rowSpacing: 8
 Repeater {
 model: group.signs
 delegate: Panel {
 required property string modelData
 Layout.fillWidth: true; Layout.preferredWidth: 145; Layout.minimumWidth: 100; Layout.preferredHeight: 64
 Label { anchors.fill: parent; anchors.margins: 10; text: parent.modelData.replace(/^\d+\.\s*/, ""); color: root.ink; font.pixelSize: 15; wrapMode: Text.WordWrap; verticalAlignment: Text.AlignVCenter }
 }
 }
 }
 }
 }
 Note { visible: signSearch.text.trim().length > 0 && !(backend ? backend.signLabels : []).some(function(s) { return s.replace(/^\d+\.\s*/, "").toLowerCase().indexOf(signSearch.text.trim().toLowerCase()) >= 0 }); text: "No matching signs. Try another search." }
 }
 }
 ColumnLayout { Note { text: "Only consented feedback records are persisted." }
 ListView { Layout.fillWidth: true; Layout.fillHeight: true; clip: true; ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
 model: (backend ? backend.history : []); delegate: Label { required property string modelData; width: ListView.view.width; wrapMode: Text.Wrap; text: modelData; color: root.ink; padding: 10 } } }
 ColumnLayout { Heading { text: "Preview update rate: "+(backend ? backend.fps : 0).toFixed(1)+" FPS" }
 Note { text: backend ? backend.runtimeMetrics : "" }
 Action { text: "Export research reports"; enabled: backend && backend.adminActive && !backend.training; onClicked: backend.exportResearch() }
 Note { text: "Unlock administrator access in Learning centre to export aggregate reports." }
 Note { text: backend ? backend.reportMessage : "" }
 Heading { text: "Last processing: "+(backend ? backend.latency : 0).toFixed(0)+" ms" }
 Note { text: "Processing includes landmark extraction and inference, not capture duration. Historical validation accuracy: 90.52%; macro F1: 90.60%." }
 Item { Layout.fillHeight: true } }
 ColumnLayout {
 Note { text: "Review consented samples. Approval does not modify the model." }
 RowLayout {
 visible: !(backend ? backend.adminActive : false)
 TextField { id: pin; Layout.fillWidth: true; echoMode: TextInput.Password; placeholderText: (backend ? backend.adminConfigured : false) ? "Administrator PIN" : "Create PIN (8–32 digits)"; maximumLength: 32 }
 Action { text: "Unlock"; highlighted: true; onClicked: { backend.unlock(pin.text); pin.clear() } }
 }
 Note { text: (backend ? backend.reviewMessage : "") }
 Action { text: "Lock administrator"; visible: (backend ? backend.adminActive : false); onClicked: backend.lockAdmin() }
 ListView {
 Layout.fillWidth: true; Layout.fillHeight: true; clip: true; spacing: 8
 visible: (backend ? backend.adminActive : false)
 model: visible && backend ? backend.reviewRows : []
 ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
 delegate: Panel {
 required property var modelData
 width: ListView.view.width-12; implicitHeight: reviewContent.implicitHeight+24
 ColumnLayout { id: reviewContent; anchors.fill: parent; anchors.margins: 12
 Note { text: modelData.label + " → " + modelData.corrected + " | " + (modelData.score*100).toFixed(1)+"%" }
 Note { text: "Review status: " + modelData.state }
 RowLayout {
 Action { text: "Approve"; enabled: modelData.state!=="approved"; onClicked: backend.decide(modelData.id,"approved") }
 Action { text: "Reject"; enabled: modelData.state!=="rejected"; onClicked: backend.decide(modelData.id,"rejected") }
 Action { text: "Withdraw"; onClicked: { withdrawal.captureId=modelData.id; withdrawal.open() } }
 }
 }
 }
 }
 }
 ScrollView {
 id: modelsScroll; clip: true; contentWidth: availableWidth; ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
 ColumnLayout {
 width: modelsScroll.availableWidth-8; spacing: 12
 Heading { text: "Model registry" }
 Note { text: "Active: Optimized BiGRU v2 | Original checkpoint protected" }
 Note { text: "Candidate training uses original training replay and approved feedback. Historical validation is not independent. Deployment is disabled." }
 Note { text: backend && backend.adminActive ? "Approved samples: " + backend.approvedCount + " / 100 minimum" : "Unlock administrator access in Learning centre." }
 Action { text: "Train candidate"; highlighted: true; enabled: backend && backend.adminActive && !backend.training && !backend.running && backend.approvedCount>=100; onClicked: backend.startTraining() }
 Action { text: "Cancel training"; enabled: backend && backend.adminActive && backend.training; onClicked: backend.cancelTraining() }
 Note { text: backend ? backend.trainingMessage : "" }
 Note { text: backend ? backend.epochProgress : "" }
 Heading { text: "Experimental candidates" }
 Repeater { model: backend ? backend.candidates : []; delegate: Note { required property string modelData; text: modelData } }
 }
 }
 ColumnLayout { Action { text: "Switch theme"; onClicked: backend.toggleTheme() }
 Note { text: "Camera 0 • Manual capture default • 75% provisional score threshold\nSpace: capture | Ctrl+Shift+C: camera | Ctrl+R: clear | Ctrl+T: theme" }
 Heading { text: "Offline speech" }
 Note { text: backend ? backend.speechController.status : "" }
 ComboBox { Layout.fillWidth: true; model: backend ? backend.speechController.voices : []; currentIndex: backend ? backend.speechController.voiceIndex : -1; onActivated: backend.speechController.setVoice(index) }
 Note { text: "Voice output is controlled on the Recognition page. It starts OFF each session." }
 Note { text: "Speech speed" }
 Slider { Layout.fillWidth: true; from: -1; to: 1; stepSize: 0.1; value: backend ? backend.speechController.rate : 0; onMoved: backend.speechController.setRate(value) }
 Note { text: "Speech volume" }
 Slider { Layout.fillWidth: true; from: 0; to: 1; stepSize: 0.05; value: backend ? backend.speechController.volume : 1; onMoved: backend.speechController.setVolume(value) }
 Item { Layout.fillHeight: true } }
 ScrollView {
 id: aboutScroll; clip: true; contentWidth: availableWidth; ScrollBar.horizontal.policy: ScrollBar.AlwaysOff; ScrollBar.vertical.policy: ScrollBar.AsNeeded
 ColumnLayout {
 width: aboutScroll.availableWidth-8; spacing: 16
 Heading { text: "ISL Recognition" }
 Note { text: "Version " + backend.appVersion + " · " + backend.releaseName + " · Alpha research prototype" }
 Note { text: "Local AI-powered Indian Sign Language recognition using a webcam. Supports 40 isolated signs; experimental continuous mode is not sentence translation." }
 GridLayout {
 Layout.fillWidth: true; columns: 3; columnSpacing: 8
 Repeater {
 model: [["40", "Supported signs"], ["90.52%", "Validation accuracy"], ["90.60%", "Macro F1"]]
 delegate: Panel {
 required property var modelData
 Layout.fillWidth: true; Layout.preferredWidth: 140; implicitHeight: metricContent.implicitHeight+24
 ColumnLayout { id: metricContent; anchors.fill: parent; anchors.margins: 12
 Label { text: modelData[0]; color: root.accent; font.pixelSize: 24; font.bold: true }
 Note { text: modelData[1] }
 }
 }
 }
 }
 Note { text: "Historical validation results, not live accuracy. Confidence scores are uncalibrated; signer-independent performance is not verified." }
 Panel {
 Layout.fillWidth: true; implicitHeight: developerContent.implicitHeight+28
 ColumnLayout { id: developerContent; anchors.fill: parent; anchors.margins: 14
 Note { text: "Designed and developed by" }
 Label { text: "Aribam Aditya Sharma"; color: root.ink; font.pixelSize: 20; font.bold: true }
 Note { text: "Publisher · Developer" }
 }
 }
 Note { text: "Privacy: local processing, no raw video saved. Landmarks are stored only with consent for administrator review. Approval does not change the model." }
 Note { text: "Copyright © 2026 Aribam Aditya Sharma · MIT (original code). Third-party licences apply." }
 Action { text: "Open source repository"; onClicked: Qt.openUrlExternally("https://github.com/shadow-leaked/indian-sign-language-recognition-bigru") }
 Action { text: "Developer portfolio"; onClicked: Qt.openUrlExternally("https://noirxgaruda.rjsblog.in/") }
 }
 }
 ScrollView {
 id: updateScroll; clip: true; contentWidth: availableWidth
 ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
 ScrollBar.vertical.policy: ScrollBar.AsNeeded
 ColumnLayout {
 width: Math.max(0,updateScroll.availableWidth-8); spacing: 14
 Panel {
 Layout.fillWidth: true; implicitHeight: versionInfo.implicitHeight+28
 ColumnLayout {
 id: versionInfo; anchors.fill: parent; anchors.margins: 14; spacing: 10
 Label { text: "INSTALLED   /   PRIVATE TEST"; color: root.accent; font.bold: true; font.letterSpacing: 1.5; font.pixelSize: 12 }
 Heading { text: backend.releaseName; font.pixelSize: 29 }
 Note { text: "Midnight Violet theme · Alpha channel" }
 Label { text: "ISL Recognition   •   " + backend.appVersion; color: root.ink; font.pixelSize: 16 }

 RowLayout {
 Layout.fillWidth: true
 Action { text: "Check for updates"; highlighted: true; Layout.fillWidth: true; enabled: !updates.busy; onClicked: updates.checkNow() }
 Action { text: "GitHub releases"; onClicked: Qt.openUrlExternally("https://github.com/shadow-leaked/indian-sign-language-recognition-bigru/releases") }
 }
 Note { text: updates.status; wrapMode: Text.Wrap; textFormat: Text.PlainText }
 ProgressBar { Layout.fillWidth: true; visible: updates.busy; indeterminate: updates.progress===0; from: 0; to: 100; value: updates.progress }
 }
 }
 Panel {
 visible: updates.latestVersion.length>0
 Layout.fillWidth: true; implicitHeight: newRelease.implicitHeight+28
 ColumnLayout {
 id: newRelease; anchors.fill: parent; anchors.margins: 14; spacing: 10
 Heading { text: updates.latestVersion; textFormat: Text.PlainText }
 Note { text: "Published: " + updates.releaseDate; textFormat: Text.PlainText }
 Note { visible: updates.assetSize.length>0; text: "Package size: " + updates.assetSize }
 Action { text: "Download update"; Layout.fillWidth: true; highlighted: true; enabled: updates.canDownload; onClicked: updates.downloadUpdate() }
 Note { visible: updates.savedFile.length>0; wrapMode: Text.Wrap; text: "Saved: " + updates.savedFile; textFormat: Text.PlainText }
 Label { text: "Release notes"; color: root.ink; font.bold: true }
 Note { text: updates.releaseNotes; textFormat: Text.PlainText; wrapMode: Text.Wrap; Layout.fillWidth: true }
 }
 }
 Panel {
 Layout.fillWidth: true; implicitHeight: highlights.implicitHeight+40
 ColumnLayout {
 id: highlights; anchors.fill: parent; anchors.margins: 20; spacing: 14
 Heading { text: "What’s new in this build"; font.pixelSize: 20 }
 Repeater {
 model: [
 {tag:"Added", body:"Offline voice output with an ON/OFF control and voice, rate and volume preferences."},
 {tag:"Improved", body:"Version and Violet Voice build name appear in the title, sidebar, About and Updates. Correction signs are grouped and searchable."},
 {tag:"Fixed", body:"Turning voice output OFF stops active playback and suppresses automatic speech until enabled again."}
 ]
 delegate: RowLayout {
 required property var modelData
 Layout.fillWidth: true; spacing: 12
 Label { text: modelData.tag; color: root.accent; font.bold: true; Layout.preferredWidth: 88; Layout.alignment: Qt.AlignTop }
 Note { text: modelData.body; color: root.ink }
 }
 }
 }
 }
 Panel {
 Layout.fillWidth: true; implicitHeight: updatePrefs.implicitHeight+28
 ColumnLayout {
 id: updatePrefs; anchors.fill: parent; anchors.margins: 14; spacing: 8
 Heading { text: "Update preferences" }
 Switch { text: "Include preview releases"; checked: updates.preview; enabled: !updates.busy; onToggled: updates.setPreview(checked) }
 Switch { text: "Automatically check at startup"; checked: updates.autoCheck; onToggled: updates.setAutoCheck(checked) }
 Switch { text: "Automatically download compatible updates"; checked: updates.autoDownload; onToggled: updates.setAutoDownload(checked) }
 Note { text: "Checking connects to GitHub. No recognition history, model data or feedback is uploaded." }
 }
 }
 Panel {
 Layout.fillWidth: true; implicitHeight: receiptPanel.implicitHeight+32
 ColumnLayout {
 id: receiptPanel; anchors.fill: parent; anchors.margins: 16
 Heading { text: "Private test agreement"; font.pixelSize: 19 }
 Note { text: "Receipt stored locally. Export saves a copy without sending it." }
 RowLayout {
 Action { text: "Read terms"; onClicked: agreement.reviewTerms() }
 Action { text: "Export receipt"; onClicked: agreement.exportReceipt() }
 }
 }
 }
 Note { text: "Downloads are saved as ZIP files. Installation is manual." }
 }
 }
 }
 Note { text: (backend ? backend.status : "") + "  |  Local processing  |  No raw video saved" }
 }
 }
 Dialog { id: withdrawal; property string captureId: ""; title: "Withdraw sample?"; modal: true; anchors.centerIn: parent; standardButtons: Dialog.Ok | Dialog.Cancel
 Label { text: "Remove this feedback record from the active database?"; wrapMode: Text.WordWrap; width: 320 }
 onAccepted: backend.decide(captureId,"withdrawn")
 }
 Dialog {
     id: feedbackDialog
     objectName: "islReviewDialog"
     title: "Review prediction"
     modal: true
     anchors.centerIn: parent
     width: Math.min(540, root.width - 32)
     standardButtons: Dialog.Cancel
     property string selectedLabel: ""
     readonly property var choices: root.correctionOptions(
         backend ? backend.signLabels : [],
         categoryChoice.currentText || "All categories",
         correctionSearch.text)
     function clearSelection() {
         selectedLabel = ""
         if (correction) correction.currentIndex = -1
     }
     onOpened: {
         consent.checked = false
         categoryChoice.currentIndex = 0
         correctionSearch.text = ""
         clearSelection()
     }
     contentItem: ColumnLayout {
         spacing: 12
         Label { text: "Current prediction"; font.bold: true; color: root.ink; Layout.fillWidth: true }
         Label {
             text: backend ? backend.prediction : ""
             color: root.accent; font.pixelSize: 20; font.bold: true
             wrapMode: Text.WordWrap; Layout.fillWidth: true
         }
         Note { text: "If the prediction is incorrect, select the sign you actually performed." }
         Label { text: "Sign category"; color: root.ink; font.bold: true }
         ComboBox {
             id: categoryChoice
             objectName: "islReviewCategory"
             Layout.fillWidth: true; implicitHeight: 44
             model: ["All categories"].concat(root.signGroupNames)
             onCurrentIndexChanged: feedbackDialog.clearSelection()
             Accessible.name: "Sign category"
         }
         TextField {
             id: correctionSearch
             objectName: "islReviewSearch"
             Layout.fillWidth: true; implicitHeight: 44
             placeholderText: "Search signs by name…"
             onTextChanged: feedbackDialog.clearSelection()
             Accessible.name: "Search signs"
         }
         Label { text: "Correct sign"; color: root.ink; font.bold: true }
         ComboBox {
             id: correction
             objectName: "islReviewCorrectSign"
             Layout.fillWidth: true; implicitHeight: 44
             model: feedbackDialog.choices
             textRole: "text"; valueRole: "label"; currentIndex: -1
             enabled: count > 0
             displayText: feedbackDialog.selectedLabel.length > 0
                          ? root.signName(feedbackDialog.selectedLabel)
                          : count > 0 ? "Choose correct sign" : "No matching signs"
             onActivated: feedbackDialog.selectedLabel = String(currentValue || "")
             Accessible.name: "Correct sign"
         }
         Note {
             visible: correction.count === 0
             text: "No matching signs. Try another category or clear the search."
         }
         CheckBox {
             id: consent
             objectName: "islReviewConsent"
             Layout.fillWidth: true
             text: "I consent to storing these landmarks locally"
         }
         Note { text: "Only consented landmarks and labels are saved for administrator review. No raw image is stored." }
         RowLayout {
             Layout.fillWidth: true; spacing: 8
             Action {
                 objectName: "islReviewConfirm"
                 Layout.fillWidth: true
                 text: "Correct prediction"
                 enabled: consent.checked && (backend ? backend.canFeedback : false)
                 onClicked: { backend.feedback("correct", "", true); feedbackDialog.close() }
             }
             Action {
                 objectName: "islReviewSubmit"
                 Layout.fillWidth: true
                 text: "Submit correction"
                 highlighted: true
                 enabled: consent.checked && feedbackDialog.selectedLabel.length > 0 &&
                          (backend ? backend.canFeedback && backend.signLabels.indexOf(feedbackDialog.selectedLabel) >= 0 : false)
                 onClicked: {
                     backend.feedback("incorrect", feedbackDialog.selectedLabel, true)
                     feedbackDialog.close()
                 }
             }
         }
     }
 }
}
