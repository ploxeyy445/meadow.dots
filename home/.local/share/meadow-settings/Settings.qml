import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import QtQuick.Dialogs

Window {
    id: win
    width: 856; height: 554
    minimumWidth: 754; minimumHeight: 532
    maximumWidth: 940; maximumHeight: 620
    title: "Meadow Settings"
    flags: Qt.Dialog | Qt.FramelessWindowHint
    color: "transparent"
    visible: true
    property int page: 0
    property bool ready: false
    property string task: "read"
    property string note: ""
    property var original: ({})
    property string theme: "wallpaper"
    property real terminal: 20
    property real fontSize: 16
    property real bar: 35
    property var previews: original.palettes || ({})
    property var colors: previews[theme] || original.colors || ({})
    function swatches(id) {
        let pal = previews[id] || colors
        return [pal.primary || "#abd28f", pal.secondary || "#bdcbaf", pal.tertiary || "#a0cfcf"]
    }
    property color base: colors.surface || "#11140e"
    property color ink: colors.foreground || "#e1e4d9"
    property color accent: colors.primary || "#abd28f"
    property color muted: Qt.tint(base, Qt.alpha(ink,0.69))
    property color card: Qt.tint(base,Qt.alpha(ink,0.055))
    property color panelTint: Qt.alpha(ink, 0.065)
    property color edge: Qt.alpha(ink,0.11)
    property var titles: ["Appearance", "Terminal", "Waybar", "Windows", "Effects", "Launcher", "Notifications", "Widgets", "Equalizer", "Sound effects", "Fastfetch"]
    property var icons: ["󰏘", "", "󰍹", "", "", "", "", "", "", "", ""]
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
            ["timeout","Normal notification timeout",1,20," s"],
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
        edits=({}); theme=original.theme; terminal=original.terminal
        fontSize=original.font; bar=original.bar; note=""
    }
    function run(action) {
        task=action; note=""
        backend.run(action,action==="apply" ? dirty : {})
    }
    Component.onCompleted: run("read")
    onClosing: function(event) { event.accepted=!busy }
    Connections {
        target: backend
        function onResult(data) {
            if (data.audioError) {win.note=data.audioError;win.task="";return}
            if (win.task==="widgets") { win.task="";win.close();return }
            let applied=win.task==="apply"
            win.original=data; win.ready=true; win.reset(); win.task=""
            if (applied) win.note="Saved"
        }
        function onFailure() {
            win.task=""; win.note="Couldn’t load changes"
        }
    }
    Shortcut { sequence: "Escape"; onActivated: win.close() }
    Shortcut { sequence: "Ctrl+S"; enabled: win.changed && win.validLogo && !win.busy; onActivated: win.run("apply") }
    component LabelText: Text {
        color: win.ink
        font.family: "JetBrainsMono Nerd Font"
        font.pixelSize: 14
        textFormat: Text.PlainText
        verticalAlignment: Text.AlignVCenter
    }
    component Glyph: LabelText {
        font.family: "JetBrainsMono Nerd Font"
        font.pixelSize: 19
        horizontalAlignment: Text.AlignHCenter
    }
    component Action: Button {
        id: ctl
        property bool filled: false
        property bool quiet: false
        implicitHeight: 36
        implicitWidth: contentItem.implicitWidth+32
        opacity: enabled?1:0.44
        contentItem: LabelText {
            text: ctl.text
            font.weight: Font.DemiBold
            font.family: "JetBrainsMono Nerd Font"
            font.pixelSize: 13
            horizontalAlignment: Text.AlignHCenter
            color: ctl.filled?win.base:win.ink
        }
        background: Rectangle {
            radius: 18
            color: ctl.filled?win.accent:Qt.alpha(win.ink,ctl.hovered?0.13:ctl.quiet?0:0.065)
            border.color: ctl.visualFocus?win.accent:"transparent"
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
        width: parent.width; height: 74
        radius: 15; color: win.panelTint
        LabelText { x: 18; y: 9; text: setting.heading; font.weight: Font.DemiBold }
        LabelText { anchors.right: parent.right; anchors.rightMargin: 18; y: 9
            text: setting.amount+setting.unit; color: win.accent; font.family: "JetBrainsMono Nerd Font" }
        Slider {
            id: slide
            x: 15; y: parent.height-39; height: 36; width: parent.width-30
            from: setting.low; to: setting.high; stepSize: setting.step
            value: setting.amount; snapMode: Slider.SnapAlways
            onMoved: setting.adjust(value)
            background: Rectangle {
                x: slide.leftPadding; y: slide.height/2-3
                width: slide.availableWidth; height: 6; radius: 3; color: win.edge
                Rectangle { width: slide.visualPosition*parent.width; height: 6; radius: 3; color: win.accent }
            }
            handle: Rectangle {
                x: slide.leftPadding+slide.visualPosition*(slide.availableWidth-width)
                y: (slide.height-height)/2; width: 17; height: 17; radius: 9; color: win.accent
                border.color: slide.visualFocus?win.ink:win.card; border.width: 2
            }
        }
    }
    Rectangle {
        anchors.fill: parent
        radius: 24; color: Qt.alpha(win.base, 0.80); border.color: win.edge
        MouseArea { anchors.fill: parent; onPressed: win.startSystemMove() }
        Rectangle {
            x: 9; y: 9; width: 201; height: parent.height-18; radius: 18; color: win.panelTint
            Glyph { x: 21; y: 21; text: ""; color: win.accent; font.pixelSize: 24 }
            LabelText { x: 58; y: 20; text: "Settings"; font.pixelSize: 21; font.bold: true }
            Column {
                x: 10; y: 62; spacing: 2
                Repeater {
                    model: win.titles
                    delegate: Button {
                        id: nav
                        required property int index
                        required property string modelData
                        property bool selected: win.page===index
                        width: 181; height: Math.min(36,Math.floor((win.height-137)/11))
                        onClicked: win.page=index
                        background: Rectangle {
                            color: nav.selected?Qt.alpha(win.accent,0.18):nav.hovered?win.edge:"transparent"
                            border.color: nav.visualFocus?win.accent:"transparent"; radius: 22
                        }
                        contentItem: Row {
                            leftPadding: 11; spacing: 12
                            Glyph { text: win.icons[nav.index]; height: parent.height; width: 22
                                color: nav.selected?win.accent:win.muted }
                            LabelText { text: nav.modelData; height: parent.height
                                font.weight: nav.selected?Font.DemiBold:Font.Normal
                                color: nav.selected?win.accent:win.ink }
                        }
                    }
                }
            }
            Row {
                x: 22; anchors.bottom: parent.bottom; anchors.bottomMargin: 21; spacing: 9
                Rectangle { width: 10; height: 10; radius: 5; y: 5; color: win.accent }
                LabelText { text: "Matugen"; color: win.muted; font.pixelSize: 13 }
            }
        }
        Action { x: parent.width-58; y: 19; width: 36; text: ""; quiet: true; enabled: !win.busy; onClicked: win.close() }
        Item {
            id: main
            x: 239; y: 23; width: parent.width-x-29; height: parent.height-46
            LabelText { text: win.titles[win.page]; font.pixelSize: 23; font.weight: Font.DemiBold }
            Item {
                id: body; visible: win.page<3
                width: parent.width; y: 54; height: parent.height-114
                enabled: win.ready && !win.busy
                Rectangle {
                    id: hero
                    width: parent.width; height: parent.height-181; radius: 17; color: win.card
                    clip: true
                    Image {
                        anchors.fill: parent; source: win.original.image || ""
                        fillMode: Image.PreserveAspectCrop; sourceSize.width: 1250; asynchronous: true
                    }
                    Rectangle {
                        anchors.fill: parent; visible: win.page===0
                        gradient: Gradient {
                            GradientStop { position: 0.35; color: "transparent" }
                            GradientStop { position: 1; color: "#bb000000" }
                        }
                    }
                    Action {
                        visible: win.page===0; x: 17; y: parent.height-height-15; text: "   Choose wallpaper"
                        enabled: !win.changed
                        ToolTip.visible: hovered && win.changed
                        ToolTip.text: "Apply or revert your changes first"
                        background: Rectangle { color: Qt.alpha(win.base,parent.hovered?1:0.91); radius: 18 }
                        onClicked: win.run("wallpaper")
                    }
                    Rectangle {
                        visible: win.page===1; anchors.centerIn: parent; width: parent.width-90; height: parent.height-54
                        radius: 11; color: Qt.alpha(win.base,1-win.terminal/100)
                        Column {
                            x: 18; anchors.verticalCenter: parent.verticalCenter; spacing: 4
                            Repeater {
                                model: ["╭─ meadow  ~","╰─❯ echo hello","hello"]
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
                        visible: win.page===2; x: 10; y: 10; width: parent.width-20; height: 36; radius: win.val("barRadius")
                        color: Qt.alpha(Qt.tint(win.base,Qt.alpha(win.accent,0.12)),1-win.bar/100)
                        border.color: win.edge
                        Glyph { x: 14; height: parent.height; text: "   ●  •  •  •"; color: win.accent; font.pixelSize: 14 }
                        Glyph { anchors.centerIn: parent; text: Qt.formatDateTime(new Date(),"ddd HH:mm"); font.pixelSize: 13 }
                        Glyph { anchors.right: parent.right; anchors.rightMargin: 14; height: parent.height
                            text: "vol 50%      "; font.pixelSize: 13 }
                    }
                    Rectangle {
                        anchors.fill: parent; anchors.margins: -15; radius: 31; color: "transparent"
                        border.width: 15; border.color: win.base
                    }
                }
                Column {
                    y: hero.height+21; width: parent.width; spacing: 11; visible: win.page===0
                    LabelText { text: "Color theme"; font.pixelSize: 16; font.weight: Font.DemiBold }
                    Row {
                        width: parent.width; spacing: 12
                        Repeater {
                            model: ["Wallpaper","Light purple","Monochrome"]
                            delegate: Button {
                                id: tile
                                required property int index
                                required property string modelData
                                property bool picked: win.theme===win.palettes[index]
                                width: (parent.width-24)/3; height: 109
                                onClicked: win.theme=win.palettes[index]
                                background: Rectangle {
                                    radius: 15; color: tile.picked?Qt.alpha(win.accent,0.11):tile.hovered?win.edge:win.panelTint
                                    border.color: tile.picked||tile.visualFocus?win.accent:"transparent"
                                }
                                contentItem: Item {
                                    Row {
                                        x: 11; y: 16; spacing: -5
                                        Repeater {
                                            model: win.swatches(win.palettes[tile.index])
                                            delegate: Rectangle {
                                                required property string modelData
                                                width: 32; height: 32; radius: 16; color: modelData; border.width: 2; border.color: win.card
                                            }
                                        }
                                    }
                                    Glyph { visible: tile.picked; text: ""; color: win.accent; anchors.right: parent.right; anchors.rightMargin: 9; y: 18 }
                                    LabelText { x: 12; y: 62; text: tile.modelData; color: tile.picked?win.accent:win.ink; font.weight: Font.DemiBold }
                                }
                            }
                        }
                    }
                }
                Column {
                    y: hero.height+19; width: parent.width; spacing: 12; visible: win.page!==0
                    ValueRow {
                        enabled: win.supported(win.page===1?"terminal":"bar")
                        opacity: enabled?1:0.45
                        heading: win.page===1?"Terminal transparency":"Bar transparency"
                        amount: win.page===1?win.terminal:win.bar
                        onAdjust: n=>{ if(win.page===1) win.terminal=n; else win.bar=n }
                    }
                    ValueRow { visible: win.page===1; enabled: win.supported("font"); opacity: enabled?1:0.45; heading: "Font size"; amount: win.fontSize; unit: " pt"
                        low: 10; high: 24; step: 0.5; onAdjust: n=>win.fontSize=n }
                    ValueRow { visible: win.page===2; enabled: win.supported("barRadius"); opacity: enabled?1:0.45; heading: "Corner radius"; amount: win.val("barRadius"); unit: " px"; high: 20; onAdjust: n=>win.updateValue("barRadius",n) }
                }
            }
            Column {
                width: parent.width; y: 54; spacing: 10
                visible: win.page>=3 && win.page<7; enabled: win.ready && !win.busy
                Rectangle {
                    width: parent.width; height: 73; radius: 15
                    visible: win.page===3 || win.page===5 || win.page===6
                    color: Qt.alpha(win.accent,0.08)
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
                        visible: win.page===5; anchors.centerIn: parent; height: 49
                        width: parent.width*win.val("columns")/66; radius: win.val("launchRadius")
                        color: win.base; border.color: win.edge
                        Glyph { anchors.centerIn: parent; font.pixelSize: win.val("launchFont")
                            color: win.accent; text: "  Search apps…" }
                    }
                    Rectangle {
                        visible: win.page===6; anchors.right: parent.right; anchors.rightMargin: 12; y: 10; height: 53
                        width: parent.width*win.val("control-center-width")/600
                        color: win.base; radius: 13
                        Glyph { x: 15; height: parent.height; color: win.accent; text: "" }
                        LabelText { x: 46; height: parent.height; text: "Notifications"; font.weight: Font.DemiBold }
                        LabelText { anchors.right: parent.right; anchors.rightMargin: 15; height: parent.height; color: win.muted
                            text: win.val("relative-timestamps")?"2m ago":"12:15" }
                    }
                }
                Repeater {
                    model: win.controls[win.page] || []
                    delegate: Item {
                        id: row
                        required property var modelData
                        property string keyName: modelData[0]
                        enabled: win.supported(keyName)
                        opacity: enabled?1:0.45
                        property bool toggle: modelData.length===3
                        width: parent.width; height: win.page===4 ? 65 : 62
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
                            id: flip
                            anchors.fill: parent; visible: row.toggle
                            property bool active: !!win.val(row.keyName)
                            Accessible.name: row.modelData[1]
                            Accessible.checkable: true
                            Accessible.checked: active
                            onClicked: win.updateValue(row.keyName,active?0:1)
                            background: Rectangle {
                                radius: 15; color: flip.hovered?win.edge:win.panelTint
                                border.color: flip.visualFocus?win.accent:"transparent"
                            }
                            contentItem: Item {
                                Column {
                                    x: 12; anchors.verticalCenter: parent.verticalCenter; spacing: 2
                                    LabelText { text: row.modelData[1]; font.weight: Font.DemiBold }
                                    LabelText { text: row.toggle?row.modelData[2]:""; color: win.muted; font.pixelSize: 12 }
                                }
                                Rectangle {
                                    width: 42; height: 24; radius: 12
                                    anchors.verticalCenter: parent.verticalCenter
                                    anchors.right: parent.right; anchors.rightMargin: 13
                                    color: flip.active?win.accent:win.edge
                                    Rectangle {
                                        x: flip.active?21:3; y: 3; width: 18; height: 18; radius: 9
                                        color: flip.active?win.base:win.muted
                                        Behavior on x { NumberAnimation { duration: 125 } }
                                    }
                                }
                            }
                        }
                    }
                }
            }
            Column {
                visible: win.page===7
                width: parent.width; y: 54; spacing: 16
                Rectangle {
                    width: parent.width; height: 198; color: win.card; radius: 16; clip: true
                    Image {
                        anchors.fill: parent; source: win.original.image || ""; asynchronous: true
                        fillMode: Image.PreserveAspectCrop; sourceSize.width: 1250
                    }
                    Rectangle {
                        x: 22; y: 24; width: 172; height: 90; radius: 16
                        color: Qt.alpha(win.base,0.85)
                        Glyph { y: 8; width: parent.width; text: Qt.formatTime(new Date(),"HH:mm")
                            font.pixelSize: 40; font.bold: true }
                        LabelText { y: 59; anchors.horizontalCenter: parent.horizontalCenter
                            text: Qt.formatDate(new Date(),"dddd, MMM d"); color: win.accent; font.weight: Font.DemiBold }
                    }
                    Rectangle {
                        x: 22; y: 123; width: 172; height: 50; radius: 13; color: Qt.alpha(win.base,0.85)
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
                        anchors.fill: parent; anchors.margins: -15; radius: 31; color: "transparent"
                        border.width: 15; border.color: win.base
                    }
                }
                LabelText { text: "Desktop layout"; font.pixelSize: 17; font.weight: Font.DemiBold }
                LabelText {
                    width: parent.width; wrapMode: Text.WordWrap; color: win.muted
                    text: "Add a custom image, clock, calendar, system meters, music or a CAVA visualizer. Drag to move and resize with + or −."
                }
                Row {
                    spacing: 15
                    Action { text: "Edit widgets   ↗"; filled: true; enabled: !win.changed && !win.busy; onClicked: win.run("widgets") }
                    LabelText { height: 36; text: win.changed ? "Apply or revert your changes first" : "Super + Shift + W"; font.pixelSize: 13; color: win.muted }
                }
            }
            Column {
                visible: win.page===9; enabled: win.ready && !win.busy
                width: parent.width; y: 49; spacing: 9
                RowLayout {
                    width: parent.width
                    LabelText {
                        text: "EQ  ·  " + (win.eqTitle==="live_eq" ? "Original" : win.eqTitle || "Flat")
                        color: win.accent; Layout.fillWidth: true
                    }
                    Action {
                        text: "All off"; enabled: win.fx.some(v=>v>0)
                        onClicked: win.setEffects([0,0,0,0])
                    }
                }
                Repeater {
                    model: ["Bass enhancement","Stereo width","Room reverb","Headphone crossfeed"]
                    delegate: ValueRow {
                        required property int index
                        required property string modelData
                        height: 62; heading: modelData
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
                    text: "Crossfeed mixes a little of each channel into the opposite ear. Set any effect to 0% to turn it off."
                }
            }
            Column {
                visible: win.page===8
                width: parent.width; y: 49; spacing: 12
                enabled: win.ready && !win.busy
                Grid {
                    columns: 5; spacing: 6; width: parent.width
                    Repeater {
                        model: Object.keys(win.eqChoices)
                        delegate: Action {
                            required property string modelData
                            width: (parent.width-24)/5; height: 34
                            text: modelData==="live_eq"?"Original":modelData
                            filled: win.eqTitle===modelData
                            onClicked: win.selectEq(modelData)
                        }
                    }
                }
                Rectangle {
                    width: parent.width; height: main.height-251
                    color: win.panelTint; radius: 18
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
                                        width: 18; height: 16; radius: 7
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
                    text: win.eqTitle==="live_eq" ? "Original uses your saved live_eq preset. The sliders show ten sampled bands." :
                          win.eqTitle==="Custom" ? "Apply saves these gains to your Custom preset. Each band adjusts by up to 9 dB." :
                          "Adjust any band to make a custom preset. Flat removes all EQ boosts and cuts."
                }
            }
            Item {
                id: logoPage
                y: 54; width: parent.width; height: parent.height-112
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
                    spacing: 7
                    Action { text: "Paste"; filled: true; onClicked: logoPage.getInput("") }
                    Action { text: "Choose image"; onClicked: chooseLogo.open() }
                    Action { text: "New ASCII"; onClicked: {logoPage.useText("");art.forceActiveFocus()} }
                    Action { text: "Restore original"; quiet: true; onClicked: logoPage.useText(win.original.logo.defaultText) }
                }
                Rectangle {
                    y: 52; width: parent.width; height: parent.height-128; radius: 16
                    color: Qt.alpha(win.base,0.76)
                    border.color: art.activeFocus && !logoPage.picture ? win.accent : win.edge
                    ScrollView {
                        anchors.fill: parent; anchors.margins: 13; clip: true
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
            RowLayout {
                visible: win.page!==7 || win.changed || win.note!==""
                anchors.bottom: parent.bottom; width: parent.width; spacing: 8
                LabelText { Layout.fillWidth: true; Layout.minimumWidth: 0; wrapMode: Text.WordWrap; color: win.muted; font.pixelSize: 12
                    text: win.busy?"Working…":win.page===10 && !win.original.logo?.kind?"Custom Fastfetch config kept. Editor unavailable.":!win.validLogo?"Enter plain text up to 12,000 characters":win.note && win.note!=="Saved"?win.note:win.changed?"Unsaved changes":(win.page===8 || win.page===9) && !win.original.audio?.running?"Apply to start EasyEffects":win.note }
                Action { text: "Revert"; quiet: true; enabled: win.changed && !win.busy; onClicked: win.reset() }
                Action { text: "Apply"; filled: true; enabled: win.changed && win.validLogo && !win.busy; onClicked: win.run("apply") }
            }
        }
    }
}
