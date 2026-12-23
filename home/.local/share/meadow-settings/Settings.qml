import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import QtQuick.Dialogs

Window {
    id: win
    width: 728; height: 536
    minimumWidth: 688; minimumHeight: 520
    maximumWidth: 896; maximumHeight: 656
    title: "Meadow Settings"
    flags: Qt.Dialog | Qt.FramelessWindowHint
    color: "transparent"
    visible: true
    property int page: 0
    readonly property string uiFamily: original.uiFamily || "JetBrainsMono Nerd Font"
    readonly property int feedbackTime: ready && val("animations") ? 120 : 0
    property date clockTime: new Date()
    Timer { running: win.visible; interval: 10000; repeat:true; onTriggered: win.clockTime=new Date() }
    property bool ready: false
    property bool discardPrompt: false
    onChangedChanged: if(!changed) discardPrompt=false
    onPageChanged: discardPrompt=false
    property string task: "read"
    property string note: ""
    property var original: ({})
    property string theme: "wallpaper"
    property real terminal: 20
    property real fontSize: 16
    property real bar: 35
    property var previews: original.palettes || ({})
    property var colors: previews[theme] || original.colors || ({})
    function wallpaperName() {
        const file = (original.image || "").split("/").pop()
        try { return decodeURIComponent(file) } catch (_) { return file }
    }
    function swatches(id) {
        let pal = previews[id] || colors
        return [pal.primary || "#abd28f", pal.secondary || "#bdcbaf", pal.tertiary || "#a0cfcf"]
    }
    property color base: colors.surface || "#11140e"
    property color ink: colors.foreground || "#e1e4d9"
    property color accent: colors.primary || "#abd28f"
    property color muted: Qt.tint(base, Qt.alpha(ink,0.78))
    property color card: Qt.tint(base,Qt.alpha(ink,0.055))
    property color panelTint: Qt.alpha(ink, 0.052)
    property color edge: Qt.alpha(ink,0.09)
    property var titles: ["Appearance", "Terminal", "Waybar", "Windows", "Effects", "Launcher", "Notifications", "Widgets", "Equalizer", "Sound effects", "Fastfetch", "Fonts"]
    readonly property var tabs: [
        { title: "Desktop", pages: [0,1,2] },
        { title: "Windows", pages: [3,4] },
        { title: "Launcher", pages: [5] },
        { title: "Notifications", pages: [6] },
        { title: "Widgets", pages: [7] },
        { title: "Sound", pages: [8,9] },
        { title: "Fastfetch", pages: [10] },
        { title: "Fonts", pages: [11] }
    ]
    readonly property int tabIndex: tabs.findIndex(t=>t.pages.includes(page))
    readonly property var sections: tabs[tabIndex]?.pages || []
    readonly property int contentY: sections.length>1 ? 48 : 4
    property int pageCount: titles.length
    property var edits: ({})
    function supported(key) { return !(original.unavailable || []).includes(key) }
    function val(key) { return edits[key] ?? original[key] ?? 0 }
    function updateValue(key, value) {
        let copy=Object.assign({},edits)
        if(value===original[key]) delete copy[key]
        else copy[key]=value
        edits=copy
    }
    property var controls: [
        [], [], [],
        [
            ["gap_inner_horizontal","Between windows",0,30," px"],
            ["gap_outer_horizontal","Screen edges",0,36," px"],
            ["border_px","Border thickness",0,8," px"],
            ["border_radius","Corner radius",0,30," px"]
        ],
        [
            ["animations","Window animations","Animate windows when they open, move or close."],
            ["layer_animations","Panel animations","Animate overlays and desktop panels."],
            ["blur","Background blur","Soften the wallpaper behind translucent windows."],
            ["shadows","Window shadows","Add depth around window edges."],
            ["sloppy_focus","Focus follows pointer","Focus a window when the pointer enters it."]
        ],
        [
            ["columns","Launcher width",24,60," columns"],
            ["lines","Visible results",4,14," rows"],
            ["launchFont","Font size",10,19," pt"],
            ["launchRadius","Corner radius",0,30," px"]
        ],
        [
            ["timeout","Notification timeout",1,20," s"],
            ["control-center-width","Panel width",340,560," px",5],
            ["notification-grouping","Group by app","Stack messages from the same app."],
            ["relative-timestamps","Relative times","Show how long ago each message arrived."]
        ]
    ]
    property var eqChoices: original.audio?.choices || ({})
    property string eqTitle: ""
    property var eqValues: []
    property var fx: [0,0,0,0]
    function setEffects(levels) {
        fx=levels.slice()
        if (!eqTitle) eqTitle="Flat"
        updateValue("equalizer",{label:eqTitle,gains:eqValues,effects:fx})
        note=""
    }
    function selectEq(label, values) {
        eqTitle=label
        eqValues=values || eqChoices[label].slice()
        setEffects(label==="live_eq" ? [0,0,0,0] : fx)
        note=""
    }
    property var palettes: ["wallpaper","light purple","black and white"]
    property var dirty: {
        let edits = Object.assign({},win.edits)
        if (ready) {
            let values = {theme: theme, terminal: terminal, font: fontSize, bar: bar}
            for (let key in values) if (values[key] !== original[key]) edits[key] = values[key]
        }
        return edits
    }
    property bool changed: Object.keys(dirty).length > 0
    property bool validLogo: !dirty.logo || dirty.logo.kind!=="ascii" || (art.text.trim().length>0 && art.text.length<=12000 && !/[\x00-\x08\x0b-\x1f\x7f-\x9f]/.test(art.text))
    property bool busy: task.length > 0
    function reset() {
        eqTitle=original.audio?.selected || ""
        fx=original.audio?.effects || [0,0,0,0]
        eqValues=(eqChoices[eqTitle] || eqChoices.Flat || []).slice()
        logoPage.load()
        search.clear()
        if (fonts.visible) Qt.callLater(fonts.reveal)
        edits=({}); theme=original.theme; terminal=original.terminal
        fontSize=original.font; bar=original.bar; note=""
    }
    function run(action) {
        task=action; note=""
        backend.run(action,action==="apply" ? dirty : {})
    }
    Component.onCompleted: run("read")
    onClosing: function(event) {
        event.accepted=!busy && !changed
        if (!busy && changed) discardPrompt=true
    }
    Connections {
        target: backend
        function onResult(data) {
            if (data.audioError) {win.note=data.audioError;win.task="";return}
            if (win.task==="widgets") { win.task="";win.close();return }
            let applied=win.task==="apply"
            win.original=data; win.ready=true; win.reset(); win.task=""
            if (applied) win.note=data.feedback || "Saved"
        }
        function onFailure() {
            win.task=""; win.note="Couldn’t save or load settings"
        }
    }
    Shortcut { sequence: "Escape"; onActivated: { if(discardPrompt) discardPrompt=false; else if(fonts.visible && search.text) search.clear(); else win.close() } }
    Shortcut { sequence: "Ctrl+Tab"; onActivated: win.page=(win.page+1)%win.pageCount }
    Shortcut { sequence: "Ctrl+Shift+Tab"; onActivated: win.page=(win.page+win.pageCount-1)%win.pageCount }
    Shortcut { sequence: "Ctrl+S"; enabled: win.changed && win.validLogo && !win.busy; onActivated: win.run("apply") }
    component LabelText: Text {
        color: win.ink
        font.family: win.uiFamily
        font.pixelSize: 14
        textFormat: Text.PlainText
        verticalAlignment: Text.AlignVCenter
    }
    component Glyph: LabelText {
        font.family: "JetBrainsMono Nerd Font"
        font.pixelSize: 16
        horizontalAlignment: Text.AlignHCenter
    }
    component Action: Button {
        id: ctl
        property bool filled: false
        Accessible.name: text
        property bool quiet: false
        implicitHeight: 32
        implicitWidth: contentItem.implicitWidth+24
        opacity: enabled?1:0.54
        contentItem: LabelText {
            text: ctl.text
            font.weight: Font.Medium
            font.family: ctl.text===""?"JetBrainsMono Nerd Font":win.uiFamily
            font.pixelSize: 13
            elide: Text.ElideRight
            horizontalAlignment: Text.AlignHCenter
            color: !ctl.enabled?win.muted:ctl.filled?win.base:win.ink
        }
        background: Rectangle {
            radius: 6
            Behavior on color { ColorAnimation { duration: win.feedbackTime } }
            color: ctl.filled && ctl.enabled?win.accent:Qt.alpha(win.ink,ctl.hovered?0.13:ctl.quiet?0:0.065)
            border.color: ctl.visualFocus?(ctl.filled?win.ink:win.accent):ctl.quiet||ctl.filled?"transparent":win.edge
            opacity: ctl.down?0.73:1
        }
    }
    component ValueRow: Rectangle {
        id: setting
        property string heading
        property string unit: "%"
        property real amount
        property real low: 0
        property real high: 70
        property real step: 1
        signal adjust(real n)
        width: parent.width; height: 56
        color: "transparent"
        Rectangle { width: parent.width; height: 1; anchors.bottom: parent.bottom; color: win.edge }
        LabelText {
            x: 8; height: parent.height; width: slide.x-16
            text: setting.heading; font.weight: Font.Medium
            wrapMode: Text.WordWrap; maximumLineCount: 2; elide: Text.ElideRight
        }
        LabelText { anchors.right: parent.right; anchors.rightMargin: 8; height: parent.height
            text: setting.amount+setting.unit; color: slide.pressed || slide.visualFocus ? win.accent : win.ink; font.family: "JetBrainsMono Nerd Font" }
        Slider {
            id: slide
            Accessible.name: setting.heading
            x: 192; anchors.verticalCenter: parent.verticalCenter; height: 40
            width: parent.width-x-104; padding: 8
            from: setting.low; to: setting.high; stepSize: setting.step
            value: setting.amount; snapMode: Slider.SnapAlways
            onMoved: setting.adjust(value)
            background: Rectangle {
                x: slide.leftPadding; y: slide.height/2-2
                width: slide.availableWidth; height: 4; radius: 2; color: Qt.alpha(win.ink,0.18)
                Rectangle { width: slide.visualPosition*parent.width; height: 4; radius: 2; color: win.accent }
            }
            handle: Rectangle {
                x: slide.leftPadding+slide.visualPosition*(slide.availableWidth-width)
                y: (slide.height-height)/2; width: 16; height: 16; radius: 8; color: slide.pressed?win.ink:win.accent
                border.color: win.base; border.width: 1
                Rectangle { anchors.fill: parent; anchors.margins: -4; radius: 12
                    color: "transparent"; visible: slide.visualFocus; border.color: win.accent }
            }
        }
    }
    Rectangle {
        anchors.fill: parent
        radius: 12; color: Qt.alpha(win.base,0.92); border.color: win.edge
        MouseArea { anchors.fill: parent; onPressed: win.startSystemMove() }
        Glyph { x: 16; height: 40; text: ""; color: win.accent }
        LabelText { x: 44; height: 40; text: "Meadow Settings"; font.weight: Font.DemiBold }
        Action {
            x: parent.width-40; y: 4; width: 32; text: ""
            Accessible.name: "Close settings"; quiet: true; enabled: !win.busy
            onClicked: win.close()
        }
        Rectangle { y: 79; x: 1; width: parent.width-2; height: 1; color: win.edge }
        RowLayout {
            x: 12; y: 40; width: parent.width-24; height: 40; spacing: 0
            Repeater {
                id: tabButtons
                model: win.tabs
                delegate: Button {
                    id: tab
                    required property var modelData
                    required property int index
                    readonly property bool current: win.tabIndex===index
                    Layout.fillWidth: true; Layout.fillHeight: true
                    Layout.preferredWidth: tabText.implicitWidth+16
                    padding: 0
                    Accessible.role: Accessible.PageTab
                    Accessible.name: modelData.title
                    Accessible.selected: current
                    onClicked: if(!current) win.page=modelData.pages[0]
                    contentItem: LabelText {
                        id: tabText
                        text: tab.modelData.title; font.pixelSize: 13
                        horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight
                        color: tab.current || tab.hovered ? win.ink : win.muted
                        font.weight: tab.current ? Font.DemiBold : Font.Normal
                    }
                    background: Rectangle {
                        color: tab.hovered ? win.panelTint : "transparent"
                        border.color: tab.visualFocus ? win.accent : "transparent"
                        Rectangle {
                            visible: tab.current; height: 2; width: parent.width-8; x: 4
                            anchors.bottom: parent.bottom; color: win.accent
                        }
                    }
                }
            }
        }
        Item {
            id: main
            x: 24; y: 96; width: parent.width-48; height: parent.height-112
            Row {
                visible: win.sections.length>1; spacing: 4
                Repeater {
                    id: subButtons
                    model: win.sections
                    delegate: Action {
                        required property int modelData
                        property bool current: win.page===modelData
                        text: modelData===3?"Layout":modelData===9?"Effects":win.titles[modelData]
                        Accessible.selected: current
                        quiet: true
                        onClicked: win.page=modelData
                        background: Rectangle {
                            radius: 5
                            color: parent.current?Qt.alpha(win.accent,0.16):parent.hovered?win.edge:"transparent"
                            border.color: parent.visualFocus?win.accent:"transparent"
                        }
                    }
                }
            }
            Item {
                id: body; visible: win.page<3
                width: parent.width; y: win.contentY; height: parent.height-y-56
                enabled: win.ready && !win.busy
                Rectangle {
                    id: hero
                    width: win.page===0?Math.round(height*1.78):parent.width
                    height: win.page===0?Math.min(144,parent.height-184):parent.height-128
                    color: win.card; clip: true
                    Image {
                        anchors.fill: parent; source: win.original.image || ""
                        fillMode: Image.PreserveAspectCrop; sourceSize.width: 1250; asynchronous: true
                    }
                    Rectangle {
                        visible: win.page===1; anchors.centerIn: parent; width: parent.width-64; height: parent.height-24
                        radius: 6; color: Qt.alpha(win.base,1-win.terminal/100); clip: true
                        Column {
                            x: 20; anchors.verticalCenter: parent.verticalCenter; spacing: 4
                            Repeater {
                                model: ["╭─ meadow  ~","╰─❯ date +%H:%M",Qt.formatTime(win.clockTime,"HH:mm")]
                                delegate: Glyph {
                                    required property string modelData
                                    required property int index
                                    text: modelData; font.pixelSize: Math.round(win.fontSize * 4 / 3)
                                    color: index===0?win.accent:win.ink
                                }
                            }
                        }
                    }
                    Rectangle {
                        visible: win.page===2; x: 12; y: 12; width: parent.width-24; height: 36; radius: win.val("barRadius")
                        color: Qt.alpha(Qt.tint(win.base,Qt.alpha(win.accent,0.12)),1-win.bar/100)
                        border.color: win.edge
                        Glyph { x: 14; height: parent.height; text: "   ●  •  •  •"; color: win.accent; font.pixelSize: 14 }
                        Glyph { anchors.centerIn: parent; text: Qt.formatDateTime(win.clockTime,"ddd HH:mm"); font.pixelSize: 13 }
                        Glyph { anchors.right: parent.right; anchors.rightMargin: 14; height: parent.height
                            text: (win.original.ram?"ram "+win.original.ram+"   ":"")+(win.original.volume?"vol "+win.original.volume+"   ":"")+"   "; font.pixelSize: 12 }
                    }
                }
                Column {
                    visible: win.page===0
                    x: hero.width+24; y: Math.round((hero.height-height)/2)
                    width: parent.width-x; spacing: 8
                    LabelText { text: "Wallpaper"; font.weight: Font.DemiBold }
                    LabelText {
                        width: parent.width; elide: Text.ElideMiddle
                        color: win.muted; font.pixelSize: 13
                        text: win.changed ? "Apply or revert changes to switch wallpaper" :
                            win.wallpaperName() || "Desktop background"
                    }
                    Action {
                        text: "Choose wallpaper…"; enabled: !win.changed
                        onClicked: win.run("wallpaper")
                    }
                }
                Column {
                    visible: win.page===0
                    y: hero.height+16; width: parent.width
                    Rectangle { width: parent.width; height: 1; color: win.edge }
                    LabelText { text: "Color theme"; height: 40; font.weight: Font.DemiBold }
                    Repeater {
                        model: ["From wallpaper","Light purple","Monochrome"]
                        delegate: Button {
                            id: option
                            required property int index
                            required property string modelData
                            readonly property bool picked: win.theme===win.palettes[index]
                            width: parent.width; height: 36; padding: 0
                            Accessible.role: Accessible.RadioButton
                            Accessible.name: modelData; Accessible.checked: picked
                            onClicked: win.theme=win.palettes[index]
                            background: Rectangle {
                                radius: 4; color: option.hovered?win.panelTint:"transparent"
                                border.color: option.visualFocus?win.accent:"transparent"
                            }
                            contentItem: Item {
                                Rectangle {
                                    x: 4; anchors.verticalCenter: parent.verticalCenter
                                    width: 16; height: 16; radius: 8; color: "transparent"
                                    border.color: option.picked?win.accent:win.muted
                                    Rectangle { anchors.centerIn: parent; width: 8; height: 8; radius: 4
                                        color: win.accent; visible: option.picked }
                                }
                                LabelText { x: 32; height: parent.height; text: option.modelData }
                                Row {
                                    anchors.right: parent.right; anchors.rightMargin: 8
                                    anchors.verticalCenter: parent.verticalCenter; spacing: 4
                                    Repeater {
                                        model: win.swatches(win.palettes[option.index])
                                        delegate: Rectangle {
                                            required property string modelData
                                            width: 20; height: 12; radius: 2; color: modelData
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
                Column {
                    y: hero.height+8; width: parent.width; spacing: 0; visible: win.page!==0
                    ValueRow {
                        enabled: win.supported(win.page===1?"terminal":"bar"); opacity: enabled?1:0.45
                        heading: "Transparency"
                        amount: win.page===1?win.terminal:win.bar
                        onAdjust: n=>{ if(win.page===1) win.terminal=n; else win.bar=n }
                    }
                    ValueRow { visible: win.page===1; enabled: win.supported("font"); opacity: enabled?1:0.45; heading: "Font size"; amount: win.fontSize; unit: " pt"
                        low: 10; high: 24; step: 0.5; onAdjust: n=>win.fontSize=n }
                    ValueRow { visible: win.page===2; enabled: win.supported("barRadius"); opacity: enabled?1:0.45; heading: "Corner radius"; amount: win.val("barRadius"); unit: " px"; high: 20; onAdjust: n=>win.updateValue("barRadius",n) }
                }
            }
            Column {
                width: parent.width; y: win.contentY; spacing: 8
                visible: win.page>=3 && win.page<7; enabled: win.ready && !win.busy
                Rectangle {
                    width: parent.width; height: win.page===3?72:88; radius: 6
                    visible: win.page===3 || win.page===5 || win.page===6
                    color: win.panelTint
                    Item {
                        visible: win.page===3; anchors.fill: parent
                        anchors.margins: 4 + win.val("gap_outer_horizontal")/2
                        RowLayout {
                            anchors.fill: parent; spacing: win.val("gap_inner_horizontal")
                            Repeater {
                                model: 2
                                Rectangle {
                                    required property int index
                                    Layout.fillWidth: true; Layout.fillHeight: true
                                    radius: win.val("border_radius")
                                    border.width: win.val("border_px")
                                    border.color: index===0?win.accent:win.muted
                                    color: win.card
                                    Glyph { anchors.centerIn: parent; text: index===0?"":""; color: parent.border.color; font.pixelSize: 16 }
                                }
                            }
                        }
                    }
                    Rectangle {
                        visible: win.page===5; anchors.centerIn: parent; height: 48
                        width: parent.width*win.val("columns")/66; radius: win.val("launchRadius")
                        color: win.base; border.color: win.edge
                        Glyph { anchors.centerIn: parent; font.pixelSize: win.val("launchFont")
                            font.family:win.uiFamily; color: win.accent; text: "Search" }
                    }
                    Rectangle {
                        visible: win.page===6; anchors.right: parent.right; anchors.rightMargin: 16; y: 16; height: 56
                        width: parent.width*win.val("control-center-width")/600
                        color: win.base; radius: 12
                        Glyph { x: 16; height: parent.height; color: win.accent; text: "" }
                        LabelText { x: 44; height: parent.height; text: "Notifications"; font.weight: Font.DemiBold }
                        LabelText { anchors.right: parent.right; anchors.rightMargin: 16; height: parent.height; color: win.muted
                            text: win.val("relative-timestamps")?"Now":Qt.formatTime(win.clockTime,"HH:mm") }
                    }
                }
                Repeater {
                    model: win.controls[win.page] || []
                    delegate: Item {
                        id: row
                        enabled: win.supported(keyName); opacity: enabled?1:0.45
                        required property var modelData
                        property string keyName: modelData[0]
                        property bool toggle: modelData.length===3
                        width: parent.width; height: win.page===4 ? 52 : win.page===3 ? 48 : 56
                        ValueRow {
                            visible: !row.toggle; height: parent.height
                            heading: row.modelData[1]
                            low: row.toggle?0:row.modelData[2]
                            high: row.modelData[3] ?? 1
                            unit: row.modelData[4] ?? ""
                            step: row.modelData[5] ?? 1
                            amount: win.val(row.keyName)
                            onAdjust: n=>win.updateValue(row.keyName,n)
                        }
                        Button {
                            id: flip; padding: 0
                            anchors.fill: parent; visible: row.toggle
                            property bool active: !!win.val(row.keyName)
                            Accessible.name: row.modelData[1]
                            Accessible.checkable: true
                            Accessible.checked: active
                            onClicked: win.updateValue(row.keyName,active?0:1)
                            background: Rectangle {
                                radius: 8; color: flip.hovered?win.panelTint:"transparent"
                                Rectangle { width: parent.width; height: 1; anchors.bottom: parent.bottom; color: win.edge }
                                Behavior on color { ColorAnimation { duration: win.feedbackTime } }
                                border.color: flip.visualFocus?win.accent:"transparent"
                            }
                            contentItem: Item {
                                Column {
                                    x: 8; anchors.verticalCenter: parent.verticalCenter; spacing: 4
                                    LabelText { text: row.modelData[1]; font.weight: Font.DemiBold }
                                    LabelText { text: row.toggle?row.modelData[2]:""; color: win.muted; font.pixelSize: 12 }
                                }
                                Rectangle {
                                    width: 44; height: 24; radius: 12
                                    anchors.verticalCenter: parent.verticalCenter
                                    anchors.right: parent.right; anchors.rightMargin: 8
                                    color: flip.active?win.accent:Qt.alpha(win.ink,0.18)
                                    Rectangle {
                                        x: flip.active?24:4; y: 4; width: 16; height: 16; radius: 8
                                        color: flip.active?win.base:win.muted
                                        Behavior on x { NumberAnimation { duration: win.feedbackTime; easing.type: Easing.OutCubic } }
                                    }
                                }
                            }
                        }
                    }
                }
            }
            Column {
                visible: win.page===7
                width: parent.width; y: win.contentY; spacing: 16
                Rectangle {
                    width: parent.width; height: 184; color: win.card; radius: 8; clip: true
                    Image {
                        anchors.fill: parent; source: win.original.image || ""; asynchronous: true
                        fillMode: Image.PreserveAspectCrop; sourceSize.width: 1250
                    }
                    Rectangle {
                        x: 24; y: 24; width: 176; height: 88; radius: 16
                        color: Qt.alpha(win.base,0.85)
                        Glyph { y: 8; width: parent.width; text: Qt.formatTime(win.clockTime,"HH:mm")
                            font.pixelSize: 40; font.weight: Font.DemiBold }
                        LabelText { y: 59; anchors.horizontalCenter: parent.horizontalCenter
                            text: Qt.formatDate(win.clockTime,"dddd, MMM d"); color: win.accent; font.weight: Font.DemiBold }
                    }
                    Rectangle {
                        x: 24; y: 124; width: 176; height: 48; radius: 12; color: Qt.alpha(win.base,0.85)
                        Glyph { x: 14; height: parent.height; text: ""; color: win.accent }
                        Row {
                            x: 43; y: 8; spacing: 3
                            Repeater {
                                model: [6,14,24,18,10,22,34,27,18,11,17,26,19,10,5,14,24,15,11,8]
                                Rectangle {
                                    required property int modelData
                                    width: 3; height: modelData; y: (34-height)/2; radius: 2; color: win.accent
                                }
                            }
                        }
                    }
                    Rectangle {
                        anchors.fill: parent; anchors.margins: -15; radius: 23; color: "transparent"
                        border.width: 15; border.color: win.base
                    }
                }
                LabelText { text: "Desktop widgets"; font.pixelSize: 16; font.weight: Font.DemiBold }
                LabelText {
                    width: parent.width; wrapMode: Text.WordWrap; color: win.muted
                    text: "Drag to move, or use the arrow keys. Press 1, 2 or 3 to switch styles and + or − to resize."
                }
                Row {
                    spacing: 12
                    Action { text: "Edit widgets"; filled: true; enabled: !win.changed && !win.busy; onClicked: win.run("widgets") }
                    LabelText { height: 36; text: win.changed ? "Apply or revert your changes first" : "Super + Shift + W"; font.pixelSize: 13; color: win.muted }
                }
            }
            Column {
                visible: win.page===9; enabled: win.ready && !win.busy
                width: parent.width; y: win.contentY; spacing: 8
                RowLayout {
                    width: parent.width
                    LabelText {
                        text: "Equalizer  ·  " + (win.eqTitle==="live_eq" ? "Original" : win.eqTitle || "Flat")
                        color: win.accent; Layout.fillWidth: true
                    }
                    Action {
                        text: "All off"; enabled: win.fx.some(v=>v>0)
                        onClicked: win.setEffects([0,0,0,0])
                    }
                }
                Repeater {
                    model: ["Bass boost","Stereo width","Room reverb","Headphone crossfeed"]
                    delegate: ValueRow {
                        required property int index
                        required property string modelData
                        height: 48; heading: modelData
                        amount: win.fx[index]; high: 100; step: 5
                        onAdjust: n=>{
                            let levels=win.fx.slice()
                            levels[index]=Math.round(n)
                            win.setEffects(levels)
                        }
                    }
                }
                LabelText {
                    width: parent.width; wrapMode: Text.WordWrap; color: win.muted; font.pixelSize: 12
                    text: "Crossfeed blends the left and right channels. Set a slider to 0% to turn it off."
                }
            }
            Column {
                visible: win.page===8
                width: parent.width; y: win.contentY; spacing: 12
                enabled: win.ready && !win.busy
                Row {
                    spacing: 16
                    LabelText { text: "Preset"; height: 32 }
                    ComboBox {
                        id: presets
                        width: 184; height: 32
                        Accessible.name: "Equalizer preset"
                        model: Object.keys(win.eqChoices)
                        currentIndex: model.indexOf(win.eqTitle)
                        displayText: currentText==="live_eq" ? "Original" : currentText || "Flat"
                        onActivated: index => win.selectEq(model[index])
                        contentItem: LabelText {
                            text: presets.displayText; leftPadding: 8; font.pixelSize: 13
                        }
                        indicator: Glyph { x: parent.width-24; height: parent.height; text: ""; font.pixelSize: 14 }
                        background: Rectangle {
                            color: presets.hovered?win.edge:win.panelTint; radius: 6
                            border.color: presets.visualFocus?win.accent:win.edge
                        }
                        delegate: ItemDelegate {
                            required property int index
                            required property string modelData
                            width: presets.width-8; height: 28
                            highlighted: presets.highlightedIndex===index
                            contentItem: LabelText {
                                text: modelData==="live_eq"?"Original":modelData
                                font.pixelSize: 13
                            }
                            background: Rectangle { radius: 4; color: parent.highlighted?Qt.alpha(win.accent,0.18):"transparent" }
                        }
                        popup: Popup {
                            y: presets.height+4; width: presets.width
                            padding: 4; implicitHeight: Math.min(288,contentItem.implicitHeight+8)
                            contentItem: ListView {
                                clip: true; implicitHeight: contentHeight
                                model: presets.popup.visible ? presets.delegateModel : null
                                currentIndex: presets.highlightedIndex
                                ScrollIndicator.vertical: ScrollIndicator {}
                            }
                            background: Rectangle { radius: 6; color: win.card; border.color: win.edge }
                        }
                    }
                }
                Rectangle {
                    width: parent.width; height: main.height-win.contentY-144
                    color: "transparent"; radius: 0
                    Row {
                        anchors.fill: parent; anchors.margins: 12
                        Repeater {
                            model: ["32","64","125","250","500","1k","2k","4k","8k","16k"]
                            delegate: Item {
                                id: band
                                required property int index
                                required property string modelData
                                width: parent.width/10; height: parent.height
                                property int gain: win.eqValues[index] ?? 0
                                Glyph {
                                    width: parent.width; font.pixelSize: 13
                                    text: (band.gain>0?"+":"")+band.gain
                                    color: band.gain===0?win.muted:win.accent
                                }
                                Slider {
                                    id: fader
                                    anchors.fill: parent; anchors.topMargin: 22; anchors.bottomMargin: 24
                                    orientation: Qt.Vertical; from: -9; to: 9; stepSize: 1
                                    value: band.gain; snapMode: Slider.SnapAlways
                                    Accessible.name: band.modelData + " Hz"
                                    onMoved: {
                                        let values=win.eqValues.slice()
                                        values[band.index]=Math.round(value)
                                        win.selectEq("Custom",values)
                                    }
                                    background: Rectangle {
                                        x: (fader.width-width)/2; y: fader.topPadding+8
                                        width: 6; height: fader.availableHeight-16
                                        radius: 3; color: win.edge
                                        Rectangle {
                                            width: parent.width; radius: 3
                                            height: Math.abs(fader.visualPosition-0.5)*parent.height
                                            y: Math.min(fader.visualPosition,0.5)*parent.height
                                            color: win.accent
                                        }
                                        Rectangle {
                                            anchors.centerIn: parent; width: 16; height: 1
                                            color: win.muted
                                        }
                                    }
                                    handle: Rectangle {
                                        x: (fader.width-width)/2
                                        y: fader.topPadding+fader.visualPosition*(fader.availableHeight-height)
                                        width: 16; height: 16; radius: 8
                                        color: fader.pressed?win.ink:win.accent
                                        border.color: fader.visualFocus?win.ink:win.card; border.width: 2
                                    }
                                }
                                Glyph {
                                    anchors.bottom: parent.bottom; width: parent.width
                                    text: band.modelData; color: win.muted; font.pixelSize: 12
                                }
                            }
                        }
                    }
                }
                LabelText {
                    width: parent.width; wrapMode: Text.WordWrap; color: win.muted; font.pixelSize: 13
                    text: win.eqTitle==="live_eq" ? "Original uses your saved preset. Adjust each band by up to 9 dB." :
                          win.eqTitle==="Custom" ? "Apply saves your custom curve. Each band ranges from −9 to +9 dB." :
                          "Move a band to customize the sound. Flat resets all ten bands."
                }
            }
            Item {
                id: fonts
                visible: win.page===11
                enabled: win.ready && !win.busy
                width: parent.width; y: win.contentY; height: parent.height-y-56
                property var options: win.original.families || []
                property string family: win.edits.desktopFont?.family || win.original.desktopFont?.family || ""
                property int points: win.edits.desktopFont?.size || win.original.desktopFont?.size || 10
                property var results: {
                    let query=search.text.toLowerCase().trim()
                    return query ? options.filter(f => f.toLowerCase().includes(query)) : options
                }
                function choose(familyName,pt) {
                    if (!familyName) return
                    let old=win.original.desktopFont
                    let unchanged=win.original.fontLinked && familyName===old.family && pt===old.size
                    win.updateValue("desktopFont",unchanged ? old : {family:familyName, size:pt})
                    win.note=""
                }
                function reveal() {
                    let i=results.indexOf(family)
                    families.currentIndex=Math.max(0,i)
                    families.positionViewAtIndex(families.currentIndex,ListView.Contain)
                }
                onVisibleChanged: if(visible) Qt.callLater(reveal)
                Rectangle {
                    id: chosen
                    width: parent.width; height: 124
                    radius: 6; color: win.panelTint; clip: true
                    LabelText {
                        x: 20; y: 14; width: parent.width-204; elide: Text.ElideRight
                        text: fonts.family; font.pixelSize: 13; color: win.accent
                    }
                    LabelText {
                        x: 20; y: 40; width: parent.width-40; height: 44
                        text: "The quick brown fox"
                        font.family: fonts.family; font.pixelSize: Math.round(fonts.points*2)
                        fontSizeMode: Text.Fit; minimumPixelSize: 16
                    }
                    LabelText {
                        x: 20; y: 86; width: parent.width-40; height: 24
                        text: "Aa Bb Cc   0123456789   ·   1 I l   0 O"
                        font.family: fonts.family; font.pixelSize: Math.min(20,Math.round(fonts.points*4/3))
                        color: win.muted; elide: Text.ElideRight
                    }
                    Row {
                        anchors.right: parent.right; anchors.rightMargin: 12; y: 8; spacing: 4
                        Action { width: 32; height: 32; text: "−"; enabled: fonts.points>8
                            Accessible.name: "Decrease font size"; onClicked: fonts.choose(fonts.family,fonts.points-1) }
                        Glyph { width: 64; height: 32; text: fonts.points+" pt"; font.pixelSize: 13 }
                        Action { width: 32; height: 32; text: "+"; enabled: fonts.points<18
                            Accessible.name: "Increase font size"; onClicked: fonts.choose(fonts.family,fonts.points+1) }
                    }
                }
                Rectangle {
                    id: searchBox
                    y: 136; height: 40; width: parent.width; radius: 8
                    color: Qt.alpha(win.base,.62); border.color: search.activeFocus?win.accent:win.edge
                    Glyph { x: 12; width: 20; height: parent.height; text: ""; font.pixelSize:16; color:win.muted }
                    TextField {
                        id: search
                        x: 40; width: parent.width-128; height: parent.height
                        placeholderText: "Search installed fonts"; placeholderTextColor: win.muted
                        color: win.ink; selectionColor: win.accent; selectedTextColor: win.base
                        font.family: win.uiFamily; font.pixelSize: 14; background: Item {}
                        selectByMouse: true; onTextChanged: families.currentIndex=0
                        onAccepted: if(fonts.results.length) fonts.choose(fonts.results[Math.max(0,families.currentIndex)],fonts.points)
                        Keys.onDownPressed: { families.forceActiveFocus(); if(families.currentIndex<0) families.currentIndex=0 }
                    }
                    Action { visible: !!search.text; text: "Clear"; quiet:true; height:32; y:4
                        anchors.right: parent.right; anchors.rightMargin: 4
                        onClicked: {search.clear();search.forceActiveFocus();fonts.reveal()} }
                    Glyph { visible: !search.text; anchors.right: parent.right; anchors.rightMargin:16
                        height: parent.height; text: fonts.results.length; font.pixelSize:12; color:win.muted }
                }
                ListView {
                    id: families
                    y: 188; width: parent.width; height: parent.height-y-56
                    model: fonts.results; clip: true; spacing: 4
                    boundsBehavior: Flickable.StopAtBounds
                    ScrollBar.vertical: ScrollBar {
                        policy: ScrollBar.AsNeeded; width: 6
                        contentItem: Rectangle { implicitWidth: 4; radius: 2; color: win.muted; opacity: .6 }
                    }
                    Keys.onReturnPressed: if(currentIndex>=0) fonts.choose(fonts.results[currentIndex],fonts.points)
                    Keys.onSpacePressed: if(currentIndex>=0) fonts.choose(fonts.results[currentIndex],fonts.points)
                    delegate: Button {
                        id: familyRow
                        required property string modelData
                        required property int index
                        property bool picked: modelData===fonts.family
                        width: families.width-12; height: 40; padding: 0
                        Accessible.name: modelData; focusPolicy: Qt.ClickFocus
                        onClicked: { families.currentIndex=index; fonts.choose(modelData,fonts.points) }
                        background: Rectangle {
                            radius: 4; color: familyRow.picked?Qt.alpha(win.accent,.15):familyRow.hovered?win.panelTint:"transparent"
                            border.color: families.activeFocus && families.currentIndex===familyRow.index?win.accent:"transparent"
                            Behavior on color { ColorAnimation { duration: win.feedbackTime } }
                        }
                        contentItem: Item {
                            Glyph { width:36; x:4; height:parent.height; font.pixelSize:14; color:win.accent; text:familyRow.picked?"":"" }
                            LabelText { x:40; width:parent.width-172; height:parent.height; text:familyRow.modelData
                                elide:Text.ElideRight; color:familyRow.picked?win.accent:win.ink }
                            LabelText { anchors.right:parent.right; anchors.rightMargin:12; width:112; height:parent.height
                                horizontalAlignment:Text.AlignRight; font.family:familyRow.modelData; font.pixelSize:16
                                elide:Text.ElideRight; text:"Aa 123"; color:win.muted }
                        }
                    }
                    LabelText { visible: !fonts.results.length; anchors.centerIn:parent; color:win.muted; text:"No matching fonts" }
                }
                LabelText {
                    anchors.bottom: parent.bottom; width: parent.width; height:44
                    wrapMode: Text.WordWrap; font.pixelSize: 12; color:win.muted
                    text: "Font size applies to desktop apps. Kitty and ASCII art stay monospace."
                }
            }
            Shortcut { sequence: "Ctrl+F"; enabled: fonts.visible; onActivated: {search.forceActiveFocus();search.selectAll()} }
            Item {
                id: logoPage
                y: win.contentY; width: parent.width; height: parent.height-y-56
                visible: win.page===10
                enabled: win.ready && !win.busy && !!win.original.logo?.kind
                property string kind: "default"
                property string imageUrl: ""
                property int columns: 28
                property bool loading: false
                property bool picture: kind==="image"
                function load() {
                    loading=true
                    let logo=win.original.logo || {}
                    kind=logo.kind || "default"
                    art.text=logo.text || ""
                    imageUrl=logo.image || ""
                    columns=logo.size || 28
                    loading=false
                }
                function sync() {
                    if(loading || !win.ready) return
                    let old=win.original.logo || {}
                    let same=kind===old.kind && (picture ? imageUrl===old.image && columns===old.size : art.text===old.text)
                    let value=picture ? {kind:kind,image:imageUrl,size:columns} : {kind:kind,text:art.text}
                    win.updateValue("logo",same ? old : value)
                    win.note=""
                }
                function useText(t) {
                    loading=true
                    art.text=t
                    kind=t===win.original.logo?.defaultText ? "default" : "ascii"
                    loading=false
                    sync()
                }
                function getInput(url) {
                    let data=backend.logoInput(url)
                    if(data.image) {
                        kind="image"; imageUrl=data.image; sync()
                    } else if(data.text && data.text.trim()) {
                        useText(data.text)
                    } else win.note="Paste text or a supported image"
                }
                FileDialog {
                    id: chooseLogo
                    title: "Choose a Fastfetch logo"
                    nameFilters: ["Images (*.png *.jpg *.jpeg *.webp *.bmp *.gif)", "All files (*)"]
                    onAccepted: logoPage.getInput(selectedFile)
                }
                Row {
                    spacing: 8
                    Action { text: "Paste"; onClicked: logoPage.getInput("") }
                    Action { text: "Choose image"; onClicked: chooseLogo.open() }
                    Action { text: "New ASCII"; onClicked: {logoPage.useText("");art.forceActiveFocus()} }
                    Action { text: "Reset logo"; quiet: true; enabled: logoPage.kind!=="default"; onClicked: logoPage.useText(win.original.logo.defaultText) }
                }
                Rectangle {
                    y: 52; width: parent.width; height: parent.height-128; radius: 6
                    color: Qt.alpha(win.base,0.76)
                    border.color: art.activeFocus && !logoPage.picture ? win.accent : win.edge
                    ScrollView {
                        anchors.fill: parent; anchors.margins: 12; clip: true
                        visible: !logoPage.picture
                        TextArea {
                            id: art
                            Keys.onPressed: event => { if(event.matches(StandardKey.Paste)) {event.accepted=true;logoPage.getInput("")} }
                            wrapMode: TextEdit.NoWrap; textFormat: TextEdit.PlainText
                            selectByMouse: true; color: win.accent
                            font.family: "JetBrainsMono Nerd Font"; font.pixelSize: 13
                            font.preferShaping: false
                            selectionColor: win.accent; selectedTextColor: win.base
                            placeholderText: "Type or paste ASCII art here…"; placeholderTextColor: win.muted
                            background: Item {}
                            onTextChanged: {
                                if(logoPage.loading || !win.ready) return
                                logoPage.kind=text===win.original.logo?.defaultText ? "default" : "ascii"
                                logoPage.sync()
                            }
                        }
                    }
                    Image {
                        anchors.centerIn: parent; visible: logoPage.picture
                        width: Math.min(parent.width-32,logoPage.columns*10)
                        height: parent.height-28; fillMode: Image.PreserveAspectFit
                        source: visible ? logoPage.imageUrl : ""; mipmap:true; cache:false
                    }
                }
                RowLayout {
                    visible: logoPage.picture; width: parent.width; height: 36; y: parent.height-68
                    LabelText { text: "Logo width" }
                    Slider {
                        Layout.fillWidth: true; from:8; to:48; stepSize:1; value:logoPage.columns
                        palette.highlight: win.accent
                        onMoved: {logoPage.columns=Math.round(value);logoPage.sync()}
                    }
                    LabelText { text: logoPage.columns+" columns"; color: win.accent }
                }
                LabelText {
                    visible: !logoPage.picture; y: parent.height-62; color: win.muted
                    text: art.text.split("\n").length+" lines   ·   "+art.text.length+" characters"
                }
                LabelText {
                    anchors.bottom: parent.bottom; anchors.bottomMargin: 5
                    color: win.muted; font.pixelSize: 12
                    text: logoPage.picture ? "Apply, then run fastfetch in Kitty to see the image." : "Ctrl+V replaces the logo. Apply, then run fastfetch."
                }
                Shortcut {
                    sequence: "Ctrl+V"; enabled: logoPage.visible && logoPage.enabled
                    onActivated: logoPage.getInput("")
                }
            }
            Rectangle {
                anchors.bottom: parent.bottom; anchors.bottomMargin: 48
                visible: win.page!==7 || win.changed || win.note!==""
                height: 1; width: parent.width; color: win.edge
            }
            RowLayout {
                visible: win.discardPrompt
                anchors.bottom: parent.bottom; width: parent.width; spacing: 8
                LabelText { Layout.fillWidth:true; font.pixelSize:13; text:"Discard unsaved changes?" }
                Action { text:"Keep editing"; onClicked: win.discardPrompt=false }
                Action { text:"Discard"; onClicked: {win.reset();win.close()} }
            }
            RowLayout {
                visible: !win.discardPrompt && (win.page!==7 || win.changed || win.note!=="")
                anchors.bottom: parent.bottom; width: parent.width; spacing: 8
                LabelText { Layout.fillWidth: true; Layout.minimumWidth: 0; wrapMode: Text.WordWrap; color: win.muted; font.pixelSize: 12
                    text: win.busy?"Working…":!win.validLogo?"Enter plain text up to 12,000 characters":win.changed && (win.note==="" || win.note==="Saved" || win.note.startsWith("Font "))?"Unsaved changes":win.note?win.note:(win.page===8 || win.page===9) && !win.original.audio?.running?"Apply to start EasyEffects":win.note }
                Action { text: "Revert"; quiet: true; enabled: win.changed && !win.busy; onClicked: win.reset() }
                Action { text: "Apply"; implicitWidth: 80; filled: true; enabled: win.changed && win.validLogo && !win.busy; onClicked: win.run("apply") }
            }
        }
    }
}
