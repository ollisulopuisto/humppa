{
	"patcher": {
		"fileversion": 1,
		"appversion": {
			"major": 8,
			"minor": 6,
			"revision": 2,
			"architecture": "x64",
			"modernui": 1
		},
		"classnamespace": "box",
		"rect": [
			40.0,
			40.0,
			640.0,
			400.0
		],
		"openrect": [
			0.0,
			0.0,
			0.0,
			0.0
		],
		"bglocked": 0,
		"openinpresentation": 1,
		"default_fontsize": 12.0,
		"default_fontface": 0,
		"default_fontname": "Arial",
		"gridonopen": 1,
		"gridsize": [
			8.0,
			8.0
		],
		"gridsnaponopen": 1,
		"objectsnaponopen": 1,
		"statusbarvisible": 0,
		"toolbarvisible": 1,
		"boxanimatetime": 500,
		"enablehscroll": 1,
		"enablevscroll": 1,
		"devicewidth": 914.0,
		"deviceheight": 168.0,
		"description": "Reads MIDI tracks in the set and writes a new part back. Rules only.",
		"digest": "",
		"tags": "",
		"style": "",
		"boxes": [
			{
				"box": {
					"id": "obj-title",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						10.0,
						10.0,
						200.0,
						18.0
					],
					"presentation": 1,
					"presentation_rect": [
						8.0,
						6.0,
						180.0,
						18.0
					],
					"text": "HUMPPA",
					"fontsize": 13.0
				}
			},
			{
				"box": {
					"id": "obj-src-label",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						10.0,
						28.0,
						90.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						8.0,
						20.0,
						74.0,
						16.0
					],
					"text": "source track"
				}
			},
			{
				"box": {
					"id": "obj-src",
					"maxclass": "umenu",
					"numinlets": 1,
					"numoutlets": 3,
					"outlettype": [
						"int",
						"",
						""
					],
					"patching_rect": [
						100.0,
						26.0,
						160.0,
						20.0
					],
					"presentation": 1,
					"presentation_rect": [
						86.0,
						18.0,
						200.0,
						20.0
					],
					"parameter_enable": 0,
					"items": [
						"1"
					]
				}
			},
			{
				"box": {
					"id": "obj-role-label",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						10.0,
						50.0,
						60.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						8.0,
						42.0,
						74.0,
						16.0
					],
					"text": "role"
				}
			},
			{
				"box": {
					"id": "obj-role",
					"maxclass": "umenu",
					"numinlets": 1,
					"numoutlets": 3,
					"outlettype": [
						"int",
						"",
						""
					],
					"patching_rect": [
						100.0,
						48.0,
						160.0,
						20.0
					],
					"presentation": 1,
					"presentation_rect": [
						86.0,
						40.0,
						200.0,
						20.0
					],
					"parameter_enable": 0,
					"items": [
						"band",
						",",
						"bass",
						",",
						"rhythm",
						",",
						"harmony",
						",",
						"melody",
						",",
						"drums"
					]
				}
			},
			{
				"box": {
					"id": "obj-inst-label",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						10.0,
						72.0,
						60.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						8.0,
						64.0,
						74.0,
						16.0
					],
					"text": "instrument"
				}
			},
			{
				"box": {
					"id": "obj-inst",
					"maxclass": "umenu",
					"numinlets": 1,
					"numoutlets": 3,
					"outlettype": [
						"int",
						"",
						""
					],
					"patching_rect": [
						100.0,
						70.0,
						160.0,
						20.0
					],
					"presentation": 1,
					"presentation_rect": [
						86.0,
						62.0,
						200.0,
						20.0
					],
					"parameter_enable": 0,
					"items": [
						"auto",
						",",
						"electric-guitar",
						",",
						"acoustic-guitar",
						",",
						"electric-bass",
						",",
						"drum-kit",
						",",
						"percussion",
						",",
						"piano",
						",",
						"electric-piano",
						",",
						"organ",
						",",
						"strings",
						",",
						"brass"
					]
				}
			},
			{
				"box": {
					"id": "obj-style-label",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						10.0,
						94.0,
						60.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						8.0,
						86.0,
						74.0,
						16.0
					],
					"text": "style"
				}
			},
			{
				"box": {
					"id": "obj-style",
					"maxclass": "umenu",
					"numinlets": 1,
					"numoutlets": 3,
					"outlettype": [
						"int",
						"",
						""
					],
					"patching_rect": [
						100.0,
						92.0,
						160.0,
						20.0
					],
					"presentation": 1,
					"presentation_rect": [
						86.0,
						84.0,
						200.0,
						20.0
					],
					"parameter_enable": 0,
					"items": [
						"auto",
						",",
						"heavy",
						",",
						"sparse",
						",",
						"stabs",
						",",
						"strummed",
						",",
						"picked",
						",",
						"driving",
						",",
						"walking",
						",",
						"rock",
						",",
						"halftime",
						",",
						"busy",
						",",
						"shaker",
						",",
						"tambourine",
						",",
						"comp",
						",",
						"broken",
						",",
						"pad",
						",",
						"swell",
						",",
						"line",
						",",
						"queen"
					]
				}
			},
			{
				"box": {
					"id": "obj-tgt-label",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						10.0,
						144.0,
						60.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						302.0,
						30.0,
						72.0,
						16.0
					],
					"text": "target track"
				}
			},
			{
				"box": {
					"id": "obj-tgt",
					"maxclass": "number",
					"numinlets": 1,
					"numoutlets": 2,
					"outlettype": [
						"",
						"bang"
					],
					"patching_rect": [
						100.0,
						142.0,
						60.0,
						18.0
					],
					"presentation": 1,
					"presentation_rect": [
						396.0,
						28.0,
						52.0,
						20.0
					],
					"parameter_enable": 0,
					"minimum": 1,
					"maximum": 99
				}
			},
			{
				"box": {
					"id": "obj-slot-label",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						170.0,
						144.0,
						40.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						302.0,
						58.0,
						90.0,
						16.0
					],
					"text": "first slot to try"
				}
			},
			{
				"box": {
					"id": "obj-slot",
					"maxclass": "number",
					"numinlets": 1,
					"numoutlets": 2,
					"outlettype": [
						"",
						"bang"
					],
					"patching_rect": [
						210.0,
						142.0,
						50.0,
						18.0
					],
					"presentation": 1,
					"presentation_rect": [
						396.0,
						56.0,
						52.0,
						20.0
					],
					"parameter_enable": 0,
					"minimum": 1,
					"maximum": 16
				}
			},
			{
				"box": {
					"id": "obj-write",
					"maxclass": "live.button",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						10.0,
						176.0,
						60.0,
						20.0
					],
					"presentation": 1,
					"presentation_rect": [
						644.0,
						56.0,
						24.0,
						24.0
					],
					"parameter_enable": 0
				}
			},
			{
				"box": {
					"id": "obj-write-label",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						80.0,
						176.0,
						80.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						672.0,
						60.0,
						60.0,
						16.0
					],
					"text": "WRITE",
					"fontsize": 12.0
				}
			},
			{
				"box": {
					"id": "obj-refresh",
					"maxclass": "live.button",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						170.0,
						176.0,
						30.0,
						20.0
					],
					"presentation": 1,
					"presentation_rect": [
						740.0,
						56.0,
						24.0,
						24.0
					],
					"parameter_enable": 0
				}
			},
			{
				"box": {
					"id": "obj-refresh-label",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						205.0,
						176.0,
						60.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						768.0,
						60.0,
						52.0,
						16.0
					],
					"text": "refresh"
				}
			},
			{
				"box": {
					"id": "obj-folder-label",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						10.0,
						226.0,
						40.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						302.0,
						86.0,
						44.0,
						16.0
					],
					"text": "folder"
				}
			},
			{
				"box": {
					"id": "obj-folder",
					"maxclass": "textedit",
					"numinlets": 1,
					"numoutlets": 4,
					"outlettype": [
						"",
						"int",
						"",
						""
					],
					"patching_rect": [
						60.0,
						224.0,
						260.0,
						18.0
					],
					"presentation": 1,
					"presentation_rect": [
						350.0,
						84.0,
						278.0,
						20.0
					],
					"lines": 1,
					"keymode": 1,
					"outputmode": 1,
					"text": "~/Music/Ableton/User Library/humppa"
				}
			},
			{
				"box": {
					"id": "obj-route-folder",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						310.0,
						280.0,
						70.0,
						18.0
					],
					"text": "route text"
				}
			},
			{
				"box": {
					"id": "obj-python-label",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						10.0,
						246.0,
						40.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						644.0,
						86.0,
						44.0,
						16.0
					],
					"text": "python"
				}
			},
			{
				"box": {
					"id": "obj-python",
					"maxclass": "textedit",
					"numinlets": 1,
					"numoutlets": 4,
					"outlettype": [
						"",
						"int",
						"",
						""
					],
					"patching_rect": [
						60.0,
						244.0,
						120.0,
						18.0
					],
					"presentation": 1,
					"presentation_rect": [
						692.0,
						84.0,
						214.0,
						20.0
					],
					"lines": 1,
					"keymode": 1,
					"outputmode": 1,
					"text": "python3"
				}
			},
			{
				"box": {
					"id": "obj-route-python",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						410.0,
						280.0,
						70.0,
						18.0
					],
					"text": "route text"
				}
			},
			{
				"box": {
					"id": "obj-pre-src",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						10.0,
						206.0,
						90.0,
						18.0
					],
					"text": "prepend source"
				}
			},
			{
				"box": {
					"id": "obj-pre-role",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						110.0,
						206.0,
						90.0,
						18.0
					],
					"text": "prepend role"
				}
			},
			{
				"box": {
					"id": "obj-pre-inst",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						210.0,
						206.0,
						90.0,
						18.0
					],
					"text": "prepend instrument"
				}
			},
			{
				"box": {
					"id": "obj-pre-tgt",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						310.0,
						206.0,
						90.0,
						18.0
					],
					"text": "prepend target"
				}
			},
			{
				"box": {
					"id": "obj-pre-slot",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						410.0,
						206.0,
						90.0,
						18.0
					],
					"text": "prepend slot"
				}
			},
			{
				"box": {
					"id": "obj-pre-write",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						10.0,
						236.0,
						90.0,
						18.0
					],
					"text": "prepend write"
				}
			},
			{
				"box": {
					"id": "obj-pre-refresh",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						110.0,
						236.0,
						90.0,
						18.0
					],
					"text": "prepend refresh"
				}
			},
			{
				"box": {
					"id": "obj-pre-load",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						210.0,
						236.0,
						90.0,
						18.0
					],
					"text": "prepend load"
				}
			},
			{
				"box": {
					"id": "obj-pre-style",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						10.0,
						296.0,
						90.0,
						18.0
					],
					"text": "prepend style"
				}
			},
			{
				"box": {
					"id": "obj-pre-folder",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						310.0,
						266.0,
						90.0,
						18.0
					],
					"text": "prepend folder"
				}
			},
			{
				"box": {
					"id": "obj-pre-python",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						410.0,
						266.0,
						90.0,
						18.0
					],
					"text": "prepend python"
				}
			},
			{
				"box": {
					"id": "obj-feel-label",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						440.0,
						116.0,
						40.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						8.0,
						110.0,
						74.0,
						16.0
					],
					"text": "feel"
				}
			},
			{
				"box": {
					"id": "obj-feel",
					"maxclass": "umenu",
					"numinlets": 1,
					"numoutlets": 3,
					"outlettype": [
						"int",
						"",
						""
					],
					"patching_rect": [
						486.0,
						114.0,
						160.0,
						20.0
					],
					"presentation": 1,
					"presentation_rect": [
						86.0,
						108.0,
						200.0,
						20.0
					],
					"parameter_enable": 0,
					"items": [
						"flat",
						",",
						"sections"
					]
				}
			},
			{
				"box": {
					"id": "obj-pre-feel",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						656.0,
						114.0,
						90.0,
						18.0
					],
					"text": "prepend feel"
				}
			},
			{
				"box": {
					"id": "obj-explore-label",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						440.0,
						140.0,
						46.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						8.0,
						132.0,
						74.0,
						16.0
					],
					"text": "explore"
				}
			},
			{
				"box": {
					"id": "obj-explore",
					"maxclass": "umenu",
					"numinlets": 1,
					"numoutlets": 3,
					"outlettype": [
						"int",
						"",
						""
					],
					"patching_rect": [
						486.0,
						138.0,
						160.0,
						20.0
					],
					"presentation": 1,
					"presentation_rect": [
						86.0,
						130.0,
						200.0,
						20.0
					],
					"parameter_enable": 0,
					"items": [
						"off",
						",",
						"mild",
						",",
						"adventurous",
						",",
						"wild"
					]
				}
			},
			{
				"box": {
					"id": "obj-pre-explore",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						656.0,
						138.0,
						90.0,
						18.0
					],
					"text": "prepend explore"
				}
			},
			{
				"box": {
					"id": "obj-init-tgt",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						100.0,
						124.0,
						70.0,
						18.0
					],
					"text": "loadmess 2"
				}
			},
			{
				"box": {
					"id": "obj-set-tgt",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						176.0,
						124.0,
						70.0,
						18.0
					],
					"text": "prepend set"
				}
			},
			{
				"box": {
					"id": "obj-route-out",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 6,
					"outlettype": [
						"",
						"",
						"",
						"",
						"",
						""
					],
					"patching_rect": [
						310.0,
						250.0,
						120.0,
						18.0
					],
					"text": "route status status-2 status-3 tracks target-name"
				}
			},
			{
				"box": {
					"id": "obj-this",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 2,
					"outlettype": [
						"bang",
						"bang"
					],
					"patching_rect": [
						10.0,
						266.0,
						90.0,
						18.0
					],
					"text": "live.thisdevice"
				}
			},
			{
				"box": {
					"id": "obj-defer",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						10.0,
						290.0,
						60.0,
						18.0
					],
					"text": "deferlow"
				}
			},
			{
				"box": {
					"id": "obj-start",
					"maxclass": "message",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						76.0,
						290.0,
						74.0,
						18.0
					],
					"text": "script start"
				}
			},
			{
				"box": {
					"id": "obj-midiin",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						"int"
					],
					"patching_rect": [
						440.0,
						266.0,
						50.0,
						18.0
					],
					"text": "midiin"
				}
			},
			{
				"box": {
					"id": "obj-midiout",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						500.0,
						266.0,
						55.0,
						18.0
					],
					"text": "midiout"
				}
			},
			{
				"box": {
					"id": "obj-print",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						340.0,
						266.0,
						90.0,
						18.0
					],
					"text": "print humppa"
				}
			},
			{
				"box": {
					"id": "obj-node",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 2,
					"outlettype": [
						"",
						""
					],
					"patching_rect": [
						110.0,
						266.0,
						220.0,
						18.0
					],
					"text": "node.script band.js @autostart 1"
				}
			},
			{
				"box": {
					"id": "obj-step-1",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						700.0,
						10.0,
						280.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						644.0,
						6.0,
						262.0,
						12.0
					],
					"text": "1. put a MIDI clip with your line on a track",
					"fontsize": 9.0
				}
			},
			{
				"box": {
					"id": "obj-step-2",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						700.0,
						28.0,
						280.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						644.0,
						18.0,
						262.0,
						12.0
					],
					"text": "2. refresh, then pick that track as the source",
					"fontsize": 9.0
				}
			},
			{
				"box": {
					"id": "obj-step-3",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						700.0,
						46.0,
						280.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						644.0,
						30.0,
						262.0,
						12.0
					],
					"text": "3. choose what to add, and the track it goes on",
					"fontsize": 9.0
				}
			},
			{
				"box": {
					"id": "obj-step-4",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						700.0,
						64.0,
						280.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						644.0,
						42.0,
						262.0,
						12.0
					],
					"text": "4. WRITE: new clips land in the set, yours stays",
					"fontsize": 9.0
				}
			},
			{
				"box": {
					"id": "obj-status",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						700.0,
						100.0,
						400.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						302.0,
						112.0,
						604.0,
						15.0
					],
					"text": "waiting for Live",
					"fontsize": 10.0
				}
			},
			{
				"box": {
					"id": "obj-set",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						1110.0,
						100.0,
						70.0,
						18.0
					],
					"text": "prepend set"
				}
			},
			{
				"box": {
					"id": "obj-status-2",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						700.0,
						118.0,
						400.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						302.0,
						127.0,
						604.0,
						15.0
					],
					"text": "",
					"fontsize": 10.0
				}
			},
			{
				"box": {
					"id": "obj-set-2",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						1110.0,
						118.0,
						70.0,
						18.0
					],
					"text": "prepend set"
				}
			},
			{
				"box": {
					"id": "obj-status-3",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						700.0,
						136.0,
						400.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						302.0,
						142.0,
						604.0,
						15.0
					],
					"text": "",
					"fontsize": 10.0
				}
			},
			{
				"box": {
					"id": "obj-set-3",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						1110.0,
						136.0,
						70.0,
						18.0
					],
					"text": "prepend set"
				}
			},
			{
				"box": {
					"id": "obj-launch",
					"maxclass": "toggle",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						"int"
					],
					"patching_rect": [
						700.0,
						220.0,
						20.0,
						20.0
					],
					"presentation": 1,
					"presentation_rect": [
						826.0,
						56.0,
						24.0,
						24.0
					],
					"parameter_enable": 0,
					"varname": "obj-launch"
				}
			},
			{
				"box": {
					"id": "obj-launch-label",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						724.0,
						220.0,
						60.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						854.0,
						60.0,
						54.0,
						16.0
					],
					"text": "launch",
					"varname": "obj-launch-label"
				}
			},
			{
				"box": {
					"id": "obj-pre-launch",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						790.0,
						220.0,
						100.0,
						18.0
					],
					"text": "prepend launch"
				}
			},
			{
				"box": {
					"id": "obj-target-name",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						700.0,
						170.0,
						200.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						452.0,
						30.0,
						176.0,
						16.0
					],
					"text": "",
					"varname": "obj-target-name"
				}
			},
			{
				"box": {
					"id": "obj-set-target-name",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						1110.0,
						170.0,
						70.0,
						18.0
					],
					"text": "prepend set"
				}
			},
			{
				"box": {
					"id": "obj-declare-0",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						10.0,
						320.0,
						240.0,
						18.0
					],
					"text": "declare path \"~/Music/Ableton/User Library\""
				}
			},
			{
				"box": {
					"id": "obj-declare-1",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						10.0,
						296.0,
						240.0,
						18.0
					],
					"text": "declare path \"~/Music/Ableton/User Library/humppa/device\""
				}
			},
			{
				"box": {
					"id": "obj-engine",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 3,
					"outlettype": [
						"",
						"",
						""
					],
					"patching_rect": [
						260.0,
						320.0,
						150.0,
						18.0
					],
					"text": "route loadend terminated"
				}
			},
			{
				"box": {
					"id": "obj-engine-ok",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						260.0,
						344.0,
						80.0,
						18.0
					],
					"text": "prepend stop"
				}
			},
			{
				"box": {
					"id": "obj-engine-bang",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						"bang"
					],
					"patching_rect": [
						350.0,
						344.0,
						40.0,
						18.0
					],
					"text": "t b"
				}
			},
			{
				"box": {
					"id": "obj-engine-stopped",
					"maxclass": "message",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						400.0,
						344.0,
						220.0,
						18.0
					],
					"text": "set engine stopped: open Edit in Max for the reason"
				}
			},
			{
				"box": {
					"id": "obj-wait",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						"bang"
					],
					"patching_rect": [
						10.0,
						344.0,
						90.0,
						18.0
					],
					"text": "delay 8000"
				}
			},
			{
				"box": {
					"id": "obj-late",
					"maxclass": "message",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						10.0,
						368.0,
						220.0,
						18.0
					],
					"text": "set engine did not start: open Edit in Max for the reason"
				}
			}
		],
		"lines": [
			{
				"patchline": {
					"source": [
						"obj-src",
						1
					],
					"destination": [
						"obj-pre-src",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-role",
						0
					],
					"destination": [
						"obj-pre-role",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-inst",
						0
					],
					"destination": [
						"obj-pre-inst",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-tgt",
						0
					],
					"destination": [
						"obj-pre-tgt",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-slot",
						0
					],
					"destination": [
						"obj-pre-slot",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-write",
						0
					],
					"destination": [
						"obj-pre-write",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-refresh",
						0
					],
					"destination": [
						"obj-pre-refresh",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-this",
						0
					],
					"destination": [
						"obj-pre-load",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-this",
						0
					],
					"destination": [
						"obj-defer",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-defer",
						0
					],
					"destination": [
						"obj-start",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-start",
						0
					],
					"destination": [
						"obj-node",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-pre-src",
						0
					],
					"destination": [
						"obj-node",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-pre-role",
						0
					],
					"destination": [
						"obj-node",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-pre-inst",
						0
					],
					"destination": [
						"obj-node",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-style",
						0
					],
					"destination": [
						"obj-pre-style",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-pre-style",
						0
					],
					"destination": [
						"obj-node",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-pre-tgt",
						0
					],
					"destination": [
						"obj-node",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-pre-slot",
						0
					],
					"destination": [
						"obj-node",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-pre-write",
						0
					],
					"destination": [
						"obj-node",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-pre-refresh",
						0
					],
					"destination": [
						"obj-node",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-pre-load",
						0
					],
					"destination": [
						"obj-node",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-folder",
						0
					],
					"destination": [
						"obj-route-folder",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-route-folder",
						0
					],
					"destination": [
						"obj-pre-folder",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-python",
						0
					],
					"destination": [
						"obj-route-python",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-route-python",
						0
					],
					"destination": [
						"obj-pre-python",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-feel",
						0
					],
					"destination": [
						"obj-pre-feel",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-pre-feel",
						0
					],
					"destination": [
						"obj-node",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-explore",
						0
					],
					"destination": [
						"obj-pre-explore",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-pre-explore",
						0
					],
					"destination": [
						"obj-node",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-pre-folder",
						0
					],
					"destination": [
						"obj-node",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-pre-python",
						0
					],
					"destination": [
						"obj-node",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-midiin",
						0
					],
					"destination": [
						"obj-midiout",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-init-tgt",
						0
					],
					"destination": [
						"obj-set-tgt",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-set-tgt",
						0
					],
					"destination": [
						"obj-tgt",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-node",
						0
					],
					"destination": [
						"obj-route-out",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-route-out",
						3
					],
					"destination": [
						"obj-src",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-route-out",
						0
					],
					"destination": [
						"obj-set",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-set",
						0
					],
					"destination": [
						"obj-status",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-route-out",
						1
					],
					"destination": [
						"obj-set-2",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-set-2",
						0
					],
					"destination": [
						"obj-status-2",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-route-out",
						2
					],
					"destination": [
						"obj-set-3",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-set-3",
						0
					],
					"destination": [
						"obj-status-3",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-launch",
						0
					],
					"destination": [
						"obj-pre-launch",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-pre-launch",
						0
					],
					"destination": [
						"obj-node",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-route-out",
						4
					],
					"destination": [
						"obj-set-target-name",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-set-target-name",
						0
					],
					"destination": [
						"obj-target-name",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-this",
						0
					],
					"destination": [
						"obj-wait",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-wait",
						0
					],
					"destination": [
						"obj-late",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-late",
						0
					],
					"destination": [
						"obj-status",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-node",
						1
					],
					"destination": [
						"obj-engine",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-engine",
						0
					],
					"destination": [
						"obj-engine-ok",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-engine-ok",
						0
					],
					"destination": [
						"obj-wait",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-engine",
						1
					],
					"destination": [
						"obj-engine-bang",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-engine-bang",
						0
					],
					"destination": [
						"obj-engine-stopped",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-engine-stopped",
						0
					],
					"destination": [
						"obj-status",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-engine",
						2
					],
					"destination": [
						"obj-print",
						0
					]
				}
			}
		]
	}
}