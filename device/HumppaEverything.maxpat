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
			560.0,
			480.0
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
		"devicewidth": 320.0,
		"deviceheight": 492.0,
		"description": "One panel over humppa, the ableton tools and imagine-music.",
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
						8.0,
						220.0,
						18.0
					],
					"presentation": 1,
					"presentation_rect": [
						8.0,
						6.0,
						300.0,
						18.0
					],
					"text": "HUMPPA EVERYTHING",
					"fontsize": 13.0
				}
			},
			{
				"box": {
					"id": "obj-tool-label",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						10.0,
						32.0,
						90.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						8.0,
						30.0,
						90.0,
						16.0
					],
					"text": "tool"
				}
			},
			{
				"box": {
					"id": "obj-tool",
					"maxclass": "live.menu",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						104.0,
						32.0,
						200.0,
						20.0
					],
					"presentation": 1,
					"presentation_rect": [
						100.0,
						30.0,
						210.0,
						20.0
					],
					"parameter_enable": 0,
					"items": [
						"humppa: band",
						"humppa: strings",
						"humppa: organ",
						"ableton: chords",
						"ableton: drums",
						"ableton: harmonize",
						"ableton: reharmonize",
						"imagine: generate"
					]
				}
			},
			{
				"box": {
					"id": "obj-pre-tool",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						330.0,
						32.0,
						110.0,
						18.0
					],
					"text": "prepend tool"
				}
			},
			{
				"box": {
					"id": "obj-source-label",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						10.0,
						56.0,
						90.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						8.0,
						54.0,
						90.0,
						16.0
					],
					"text": "source"
				}
			},
			{
				"box": {
					"id": "obj-source",
					"maxclass": "live.numbox",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						104.0,
						56.0,
						200.0,
						20.0
					],
					"presentation": 1,
					"presentation_rect": [
						100.0,
						54.0,
						210.0,
						20.0
					],
					"parameter_enable": 0,
					"minimum": 1.0,
					"maximum": 99.0,
					"value": 1.0
				}
			},
			{
				"box": {
					"id": "obj-pre-source",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						330.0,
						56.0,
						110.0,
						18.0
					],
					"text": "prepend source"
				}
			},
			{
				"box": {
					"id": "obj-target-label",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						10.0,
						80.0,
						90.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						8.0,
						78.0,
						90.0,
						16.0
					],
					"text": "target"
				}
			},
			{
				"box": {
					"id": "obj-target",
					"maxclass": "live.numbox",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						104.0,
						80.0,
						200.0,
						20.0
					],
					"presentation": 1,
					"presentation_rect": [
						100.0,
						78.0,
						210.0,
						20.0
					],
					"parameter_enable": 0,
					"minimum": 1.0,
					"maximum": 99.0,
					"value": 2.0
				}
			},
			{
				"box": {
					"id": "obj-pre-target",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						330.0,
						80.0,
						110.0,
						18.0
					],
					"text": "prepend target"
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
						10.0,
						104.0,
						90.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						8.0,
						102.0,
						90.0,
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
						104.0,
						104.0,
						200.0,
						20.0
					],
					"presentation": 1,
					"presentation_rect": [
						100.0,
						102.0,
						210.0,
						20.0
					],
					"parameter_enable": 0,
					"minimum": 1.0,
					"maximum": 99.0,
					"value": 1.0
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
						330.0,
						104.0,
						110.0,
						18.0
					],
					"text": "prepend slot"
				}
			},
			{
				"box": {
					"id": "obj-key-label",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						10.0,
						128.0,
						90.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						8.0,
						126.0,
						90.0,
						16.0
					],
					"text": "key"
				}
			},
			{
				"box": {
					"id": "obj-key",
					"maxclass": "live.textedit",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						104.0,
						128.0,
						200.0,
						20.0
					],
					"presentation": 1,
					"presentation_rect": [
						100.0,
						126.0,
						210.0,
						20.0
					],
					"parameter_enable": 0,
					"text": ""
				}
			},
			{
				"box": {
					"id": "obj-pre-key",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						330.0,
						128.0,
						110.0,
						18.0
					],
					"text": "prepend key"
				}
			},
			{
				"box": {
					"id": "obj-scale-label",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						10.0,
						152.0,
						90.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						8.0,
						150.0,
						90.0,
						16.0
					],
					"text": "scale"
				}
			},
			{
				"box": {
					"id": "obj-scale",
					"maxclass": "live.textedit",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						104.0,
						152.0,
						200.0,
						20.0
					],
					"presentation": 1,
					"presentation_rect": [
						100.0,
						150.0,
						210.0,
						20.0
					],
					"parameter_enable": 0,
					"text": ""
				}
			},
			{
				"box": {
					"id": "obj-pre-scale",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						330.0,
						152.0,
						110.0,
						18.0
					],
					"text": "prepend scale"
				}
			},
			{
				"box": {
					"id": "obj-progression-label",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						10.0,
						176.0,
						90.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						8.0,
						174.0,
						90.0,
						16.0
					],
					"text": "progression"
				}
			},
			{
				"box": {
					"id": "obj-progression",
					"maxclass": "live.textedit",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						104.0,
						176.0,
						200.0,
						20.0
					],
					"presentation": 1,
					"presentation_rect": [
						100.0,
						174.0,
						210.0,
						20.0
					],
					"parameter_enable": 0,
					"text": ""
				}
			},
			{
				"box": {
					"id": "obj-pre-progression",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						330.0,
						176.0,
						110.0,
						18.0
					],
					"text": "prepend progression"
				}
			},
			{
				"box": {
					"id": "obj-clips-label",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						10.0,
						200.0,
						90.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						8.0,
						198.0,
						90.0,
						16.0
					],
					"text": "clips"
				}
			},
			{
				"box": {
					"id": "obj-clips",
					"maxclass": "live.textedit",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						104.0,
						200.0,
						200.0,
						20.0
					],
					"presentation": 1,
					"presentation_rect": [
						100.0,
						198.0,
						210.0,
						20.0
					],
					"parameter_enable": 0,
					"text": ""
				}
			},
			{
				"box": {
					"id": "obj-pre-clips",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						330.0,
						200.0,
						110.0,
						18.0
					],
					"text": "prepend clips"
				}
			},
			{
				"box": {
					"id": "obj-time-signature-label",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						10.0,
						224.0,
						90.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						8.0,
						222.0,
						90.0,
						16.0
					],
					"text": "time-signature"
				}
			},
			{
				"box": {
					"id": "obj-time-signature",
					"maxclass": "live.textedit",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						104.0,
						224.0,
						200.0,
						20.0
					],
					"presentation": 1,
					"presentation_rect": [
						100.0,
						222.0,
						210.0,
						20.0
					],
					"parameter_enable": 0,
					"text": ""
				}
			},
			{
				"box": {
					"id": "obj-pre-time-signature",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						330.0,
						224.0,
						110.0,
						18.0
					],
					"text": "prepend time-signature"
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
						248.0,
						90.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						8.0,
						246.0,
						90.0,
						16.0
					],
					"text": "style"
				}
			},
			{
				"box": {
					"id": "obj-style",
					"maxclass": "live.textedit",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						104.0,
						248.0,
						200.0,
						20.0
					],
					"presentation": 1,
					"presentation_rect": [
						100.0,
						246.0,
						210.0,
						20.0
					],
					"parameter_enable": 0,
					"text": ""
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
						330.0,
						248.0,
						110.0,
						18.0
					],
					"text": "prepend style"
				}
			},
			{
				"box": {
					"id": "obj-humppa-label",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						10.0,
						272.0,
						90.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						8.0,
						270.0,
						90.0,
						16.0
					],
					"text": "humppa"
				}
			},
			{
				"box": {
					"id": "obj-humppa",
					"maxclass": "live.textedit",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						104.0,
						272.0,
						200.0,
						20.0
					],
					"presentation": 1,
					"presentation_rect": [
						100.0,
						270.0,
						210.0,
						20.0
					],
					"parameter_enable": 0,
					"text": "~/Music/Ableton/User Library/humppa"
				}
			},
			{
				"box": {
					"id": "obj-pre-humppa",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						330.0,
						272.0,
						110.0,
						18.0
					],
					"text": "prepend humppa"
				}
			},
			{
				"box": {
					"id": "obj-ableton-label",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						10.0,
						296.0,
						90.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						8.0,
						294.0,
						90.0,
						16.0
					],
					"text": "ableton"
				}
			},
			{
				"box": {
					"id": "obj-ableton",
					"maxclass": "live.textedit",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						104.0,
						296.0,
						200.0,
						20.0
					],
					"presentation": 1,
					"presentation_rect": [
						100.0,
						294.0,
						210.0,
						20.0
					],
					"parameter_enable": 0,
					"text": "~/Documents/koodi/ableton"
				}
			},
			{
				"box": {
					"id": "obj-pre-ableton",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						330.0,
						296.0,
						110.0,
						18.0
					],
					"text": "prepend ableton"
				}
			},
			{
				"box": {
					"id": "obj-imagine-label",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						10.0,
						320.0,
						90.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						8.0,
						318.0,
						90.0,
						16.0
					],
					"text": "imagine"
				}
			},
			{
				"box": {
					"id": "obj-imagine",
					"maxclass": "live.textedit",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						104.0,
						320.0,
						200.0,
						20.0
					],
					"presentation": 1,
					"presentation_rect": [
						100.0,
						318.0,
						210.0,
						20.0
					],
					"parameter_enable": 0,
					"text": "~/Documents/koodi/midi-thinker"
				}
			},
			{
				"box": {
					"id": "obj-pre-imagine",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						330.0,
						320.0,
						110.0,
						18.0
					],
					"text": "prepend imagine"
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
						344.0,
						90.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						8.0,
						342.0,
						90.0,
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
						104.0,
						344.0,
						200.0,
						20.0
					],
					"presentation": 1,
					"presentation_rect": [
						100.0,
						342.0,
						210.0,
						20.0
					],
					"parameter_enable": 0,
					"text": "python3"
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
						330.0,
						344.0,
						110.0,
						18.0
					],
					"text": "prepend python"
				}
			},
			{
				"box": {
					"id": "obj-uv-label",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						10.0,
						368.0,
						90.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						8.0,
						366.0,
						90.0,
						16.0
					],
					"text": "uv"
				}
			},
			{
				"box": {
					"id": "obj-uv",
					"maxclass": "live.textedit",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						104.0,
						368.0,
						200.0,
						20.0
					],
					"presentation": 1,
					"presentation_rect": [
						100.0,
						366.0,
						210.0,
						20.0
					],
					"parameter_enable": 0,
					"text": "uv"
				}
			},
			{
				"box": {
					"id": "obj-pre-uv",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						330.0,
						368.0,
						110.0,
						18.0
					],
					"text": "prepend uv"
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
						392.0,
						60.0,
						20.0
					],
					"presentation": 1,
					"presentation_rect": [
						8.0,
						392.0,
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
						392.0,
						80.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						72.0,
						396.0,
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
						392.0,
						30.0,
						20.0
					],
					"presentation": 1,
					"presentation_rect": [
						168.0,
						392.0,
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
						392.0,
						60.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						200.0,
						396.0,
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
						392.0,
						30.0,
						20.0
					],
					"presentation": 1,
					"presentation_rect": [
						236.0,
						392.0,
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
						392.0,
						60.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						270.0,
						396.0,
						60.0,
						16.0
					],
					"text": "help"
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
						422.0,
						400.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						8.0,
						422.0,
						300.0,
						16.0
					],
					"text": "ready"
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
						330.0,
						392.0,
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
						330.0,
						416.0,
						90.0,
						18.0
					],
					"text": "prepend refresh"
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
						330.0,
						440.0,
						90.0,
						18.0
					],
					"text": "prepend help"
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
						430.0,
						416.0,
						90.0,
						18.0
					],
					"text": "prepend load"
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
						430.0,
						392.0,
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
						452.0,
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
						330.0,
						452.0,
						220.0,
						18.0
					],
					"text": "node.script everything.js @autostart 1"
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
			}
		],
		"lines": [
			{
				"patchline": {
					"source": [
						"obj-tool",
						0
					],
					"destination": [
						"obj-pre-tool",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-pre-tool",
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
						"obj-source",
						0
					],
					"destination": [
						"obj-pre-source",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-pre-source",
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
						"obj-target",
						0
					],
					"destination": [
						"obj-pre-target",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-pre-target",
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
						"obj-key",
						0
					],
					"destination": [
						"obj-pre-key",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-pre-key",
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
						"obj-scale",
						0
					],
					"destination": [
						"obj-pre-scale",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-pre-scale",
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
						"obj-progression",
						0
					],
					"destination": [
						"obj-pre-progression",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-pre-progression",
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
						"obj-clips",
						0
					],
					"destination": [
						"obj-pre-clips",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-pre-clips",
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
						"obj-time-signature",
						0
					],
					"destination": [
						"obj-pre-time-signature",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-pre-time-signature",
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
						"obj-humppa",
						0
					],
					"destination": [
						"obj-pre-humppa",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-pre-humppa",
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
						"obj-ableton",
						0
					],
					"destination": [
						"obj-pre-ableton",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-pre-ableton",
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
						"obj-imagine",
						0
					],
					"destination": [
						"obj-pre-imagine",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-pre-imagine",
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
						"obj-uv",
						0
					],
					"destination": [
						"obj-pre-uv",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-pre-uv",
						0
					],
					"destination": [
						"obj-node",
						0
					]
				}
			}
		]
	}
}