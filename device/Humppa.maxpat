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
			520.0,
			320.0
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
		"devicewidth": 260.0,
		"deviceheight": 268.0,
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
						240.0,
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
						40.0,
						90.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						8.0,
						30.0,
						70.0,
						16.0
					],
					"text": "source track"
				}
			},
			{
				"box": {
					"id": "obj-src",
					"maxclass": "live.menu",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						100.0,
						38.0,
						160.0,
						20.0
					],
					"presentation": 1,
					"presentation_rect": [
						82.0,
						28.0,
						168.0,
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
						66.0,
						60.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						8.0,
						56.0,
						70.0,
						16.0
					],
					"text": "role"
				}
			},
			{
				"box": {
					"id": "obj-role",
					"maxclass": "live.menu",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						100.0,
						64.0,
						160.0,
						20.0
					],
					"presentation": 1,
					"presentation_rect": [
						82.0,
						54.0,
						168.0,
						20.0
					],
					"parameter_enable": 0,
					"items": [
						"band",
						"bass",
						"rhythm",
						"harmony",
						"melody",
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
						92.0,
						60.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						8.0,
						82.0,
						70.0,
						16.0
					],
					"text": "instrument"
				}
			},
			{
				"box": {
					"id": "obj-inst",
					"maxclass": "live.menu",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						100.0,
						90.0,
						160.0,
						20.0
					],
					"presentation": 1,
					"presentation_rect": [
						82.0,
						80.0,
						168.0,
						20.0
					],
					"parameter_enable": 0,
					"items": [
						"electric-guitar",
						"acoustic-guitar",
						"electric-bass",
						"drum-kit",
						"percussion",
						"piano",
						"electric-piano",
						"organ",
						"strings",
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
						118.0,
						60.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						8.0,
						108.0,
						70.0,
						16.0
					],
					"text": "style"
				}
			},
			{
				"box": {
					"id": "obj-style",
					"maxclass": "live.menu",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						100.0,
						116.0,
						160.0,
						20.0
					],
					"presentation": 1,
					"presentation_rect": [
						82.0,
						106.0,
						168.0,
						20.0
					],
					"parameter_enable": 0,
					"items": [
						"auto",
						"heavy",
						"sparse",
						"stabs",
						"strummed",
						"picked",
						"driving",
						"walking",
						"rock",
						"halftime",
						"busy",
						"shaker",
						"tambourine",
						"comp",
						"broken",
						"pad",
						"swell",
						"line"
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
						8.0,
						134.0,
						70.0,
						16.0
					],
					"text": "target track"
				}
			},
			{
				"box": {
					"id": "obj-tgt",
					"maxclass": "live.numbox",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						100.0,
						142.0,
						60.0,
						18.0
					],
					"presentation": 1,
					"presentation_rect": [
						82.0,
						132.0,
						60.0,
						18.0
					],
					"parameter_enable": 0,
					"minimum": 1.0,
					"maximum": 99.0,
					"value": 2.0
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
						152.0,
						134.0,
						30.0,
						16.0
					],
					"text": "slot"
				}
			},
			{
				"box": {
					"id": "obj-slot",
					"maxclass": "live.numbox",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						210.0,
						142.0,
						50.0,
						18.0
					],
					"presentation": 1,
					"presentation_rect": [
						186.0,
						132.0,
						64.0,
						18.0
					],
					"parameter_enable": 0,
					"minimum": 1.0,
					"maximum": 16.0,
					"value": 1.0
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
						8.0,
						162.0,
						60.0,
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
						72.0,
						166.0,
						80.0,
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
						168.0,
						162.0,
						30.0,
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
						200.0,
						166.0,
						60.0,
						16.0
					],
					"text": "refresh"
				}
			},
			{
				"box": {
					"id": "obj-help",
					"maxclass": "live.button",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						250.0,
						176.0,
						30.0,
						20.0
					],
					"presentation": 1,
					"presentation_rect": [
						236.0,
						162.0,
						30.0,
						24.0
					],
					"parameter_enable": 0
				}
			},
			{
				"box": {
					"id": "obj-help-label",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						285.0,
						176.0,
						60.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						270.0,
						166.0,
						60.0,
						16.0
					],
					"text": "help"
				}
			},
			{
				"box": {
					"id": "obj-pre-help",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						310.0,
						296.0,
						90.0,
						18.0
					],
					"text": "prepend help"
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
						10.0,
						206.0,
						400.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						8.0,
						196.0,
						240.0,
						16.0
					],
					"text": "waiting for Live"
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
						8.0,
						216.0,
						40.0,
						16.0
					],
					"text": "folder"
				}
			},
			{
				"box": {
					"id": "obj-folder",
					"maxclass": "live.textedit",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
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
						50.0,
						214.0,
						198.0,
						18.0
					],
					"parameter_enable": 0,
					"text": "~/Music/Ableton/User Library/humppa"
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
						8.0,
						236.0,
						40.0,
						16.0
					],
					"text": "python"
				}
			},
			{
				"box": {
					"id": "obj-python",
					"maxclass": "live.textedit",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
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
						50.0,
						234.0,
						100.0,
						18.0
					],
					"parameter_enable": 0,
					"text": "python3"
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
					"id": "obj-set",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						310.0,
						236.0,
						70.0,
						18.0
					],
					"text": "prepend set"
				}
			},
			{
				"box": {
					"id": "obj-this",
					"maxclass": "live.thisdevice",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						10.0,
						266.0,
						90.0,
						18.0
					]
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
			}
		],
		"lines": [
			{
				"patchline": {
					"source": [
						"obj-src",
						0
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
						"obj-help",
						0
					],
					"destination": [
						"obj-pre-help",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-pre-help",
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
						"obj-pre-python",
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
						"obj-node",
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
						"obj-node",
						1
					],
					"destination": [
						"obj-src",
						0
					]
				}
			}
		]
	}
}