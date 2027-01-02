{
	"patcher": {
		"fileversion": 1,
		"appversion": {
			"major": 8,
			"minor": 6,
			"revision": 5,
			"architecture": "x64",
			"modernui": 1
		},
		"classnamespace": "box",
		"rect": [
			40.0,
			40.0,
			640.0,
			580.0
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
		"devicewidth": 794.0,
		"deviceheight": 168.0,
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
						4.0,
						260.0,
						18.0
					],
					"text": "HUMPPA EVERYTHING",
					"fontsize": 13.0
				}
			},
			{
				"box": {
					"id": "obj-slot-first-label",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						10.0,
						480.0,
						90.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						8.0,
						92.0,
						88.0,
						16.0
					],
					"text": "first slot to try",
					"varname": "obj-slot-first-label"
				}
			},
			{
				"box": {
					"id": "obj-group-humppa",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						700.0,
						200.0,
						200.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						536.0,
						4.0,
						250.0,
						16.0
					],
					"text": "humppa engine",
					"varname": "obj-group-humppa"
				}
			},
			{
				"box": {
					"id": "obj-group-ableton",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						700.0,
						200.0,
						200.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						536.0,
						4.0,
						250.0,
						16.0
					],
					"text": "ableton engine",
					"varname": "obj-group-ableton",
					"hidden": 1
				}
			},
			{
				"box": {
					"id": "obj-group-imagine",
					"maxclass": "comment",
					"numinlets": 1,
					"numoutlets": 0,
					"outlettype": [],
					"patching_rect": [
						700.0,
						200.0,
						200.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						536.0,
						4.0,
						250.0,
						16.0
					],
					"text": "imagine engine",
					"varname": "obj-group-imagine",
					"hidden": 1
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
						26.0,
						88.0,
						16.0
					],
					"text": "tool",
					"varname": "obj-tool-label"
				}
			},
			{
				"box": {
					"id": "obj-tool",
					"maxclass": "umenu",
					"numinlets": 1,
					"numoutlets": 3,
					"outlettype": [
						"int",
						"",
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
						98.0,
						24.0,
						164.0,
						19.0
					],
					"parameter_enable": 0,
					"items": [
						"humppa: band",
						",",
						"humppa: strings",
						",",
						"humppa: organ",
						",",
						"ableton: chords",
						",",
						"ableton: drums",
						",",
						"ableton: harmonize",
						",",
						"ableton: reharmonize",
						",",
						"imagine: generate"
					],
					"varname": "obj-tool",
					"bgfillcolor_type": "color",
					"bgfillcolor_color": [
						0.16,
						0.16,
						0.16,
						1.0
					],
					"bgfillcolor_color1": [
						0.16,
						0.16,
						0.16,
						1.0
					],
					"bgfillcolor_color2": [
						0.16,
						0.16,
						0.16,
						1.0
					],
					"textcolor": [
						0.92,
						0.92,
						0.92,
						1.0
					]
				}
			},
			{
				"box": {
					"id": "obj-pre-tool",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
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
						48.0,
						88.0,
						16.0
					],
					"text": "source",
					"varname": "obj-source-label"
				}
			},
			{
				"box": {
					"id": "obj-source",
					"maxclass": "umenu",
					"numinlets": 1,
					"numoutlets": 3,
					"outlettype": [
						"int",
						"",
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
						98.0,
						46.0,
						164.0,
						19.0
					],
					"parameter_enable": 0,
					"items": [
						"1"
					],
					"varname": "obj-source",
					"bgfillcolor_type": "color",
					"bgfillcolor_color": [
						0.16,
						0.16,
						0.16,
						1.0
					],
					"bgfillcolor_color1": [
						0.16,
						0.16,
						0.16,
						1.0
					],
					"bgfillcolor_color2": [
						0.16,
						0.16,
						0.16,
						1.0
					],
					"textcolor": [
						0.92,
						0.92,
						0.92,
						1.0
					]
				}
			},
			{
				"box": {
					"id": "obj-pre-source",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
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
						70.0,
						88.0,
						16.0
					],
					"text": "target",
					"varname": "obj-target-label"
				}
			},
			{
				"box": {
					"id": "obj-target",
					"maxclass": "umenu",
					"numinlets": 1,
					"numoutlets": 3,
					"outlettype": [
						"int",
						"",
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
						98.0,
						68.0,
						164.0,
						19.0
					],
					"parameter_enable": 0,
					"items": [
						"1",
						",",
						"2 (new track)"
					],
					"varname": "obj-target",
					"bgfillcolor_type": "color",
					"bgfillcolor_color": [
						0.16,
						0.16,
						0.16,
						1.0
					],
					"bgfillcolor_color1": [
						0.16,
						0.16,
						0.16,
						1.0
					],
					"bgfillcolor_color2": [
						0.16,
						0.16,
						0.16,
						1.0
					],
					"textcolor": [
						0.92,
						0.92,
						0.92,
						1.0
					]
				}
			},
			{
				"box": {
					"id": "obj-pre-target",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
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
						92.0,
						88.0,
						16.0
					],
					"text": "slot",
					"varname": "obj-slot-label",
					"hidden": 1
				}
			},
			{
				"box": {
					"id": "obj-slot",
					"maxclass": "umenu",
					"numinlets": 1,
					"numoutlets": 3,
					"outlettype": [
						"int",
						"",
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
						98.0,
						90.0,
						72.0,
						19.0
					],
					"parameter_enable": 0,
					"items": [
						"1",
						",",
						"2",
						",",
						"3",
						",",
						"4",
						",",
						"5",
						",",
						"6",
						",",
						"7",
						",",
						"8",
						",",
						"9",
						",",
						"10",
						",",
						"11",
						",",
						"12",
						",",
						"13",
						",",
						"14",
						",",
						"15",
						",",
						"16"
					],
					"varname": "obj-slot",
					"bgfillcolor_type": "color",
					"bgfillcolor_color": [
						0.16,
						0.16,
						0.16,
						1.0
					],
					"bgfillcolor_color1": [
						0.16,
						0.16,
						0.16,
						1.0
					],
					"bgfillcolor_color2": [
						0.16,
						0.16,
						0.16,
						1.0
					],
					"textcolor": [
						0.92,
						0.92,
						0.92,
						1.0
					]
				}
			},
			{
				"box": {
					"id": "obj-pre-slot",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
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
						272.0,
						26.0,
						88.0,
						16.0
					],
					"text": "key",
					"varname": "obj-key-label",
					"hidden": 1
				}
			},
			{
				"box": {
					"id": "obj-key",
					"maxclass": "umenu",
					"numinlets": 1,
					"numoutlets": 3,
					"outlettype": [
						"int",
						"",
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
						362.0,
						24.0,
						164.0,
						19.0
					],
					"parameter_enable": 0,
					"items": [
						"auto",
						",",
						"C",
						",",
						"C#",
						",",
						"D",
						",",
						"Eb",
						",",
						"E",
						",",
						"F",
						",",
						"F#",
						",",
						"G",
						",",
						"Ab",
						",",
						"A",
						",",
						"Bb",
						",",
						"B"
					],
					"varname": "obj-key",
					"hidden": 1,
					"bgfillcolor_type": "color",
					"bgfillcolor_color": [
						0.16,
						0.16,
						0.16,
						1.0
					],
					"bgfillcolor_color1": [
						0.16,
						0.16,
						0.16,
						1.0
					],
					"bgfillcolor_color2": [
						0.16,
						0.16,
						0.16,
						1.0
					],
					"textcolor": [
						0.92,
						0.92,
						0.92,
						1.0
					]
				}
			},
			{
				"box": {
					"id": "obj-pre-key",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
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
						272.0,
						48.0,
						88.0,
						16.0
					],
					"text": "scale",
					"varname": "obj-scale-label",
					"hidden": 1
				}
			},
			{
				"box": {
					"id": "obj-scale",
					"maxclass": "umenu",
					"numinlets": 1,
					"numoutlets": 3,
					"outlettype": [
						"int",
						"",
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
						362.0,
						46.0,
						164.0,
						19.0
					],
					"parameter_enable": 0,
					"items": [
						"auto",
						",",
						"major",
						",",
						"minor",
						",",
						"dorian",
						",",
						"phrygian",
						",",
						"lydian",
						",",
						"mixolydian",
						",",
						"locrian",
						",",
						"harmonic_minor",
						",",
						"melodic_minor",
						",",
						"pentatonic_major",
						",",
						"pentatonic_minor",
						",",
						"blues"
					],
					"varname": "obj-scale",
					"hidden": 1,
					"bgfillcolor_type": "color",
					"bgfillcolor_color": [
						0.16,
						0.16,
						0.16,
						1.0
					],
					"bgfillcolor_color1": [
						0.16,
						0.16,
						0.16,
						1.0
					],
					"bgfillcolor_color2": [
						0.16,
						0.16,
						0.16,
						1.0
					],
					"textcolor": [
						0.92,
						0.92,
						0.92,
						1.0
					]
				}
			},
			{
				"box": {
					"id": "obj-pre-scale",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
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
						272.0,
						70.0,
						88.0,
						16.0
					],
					"text": "progression",
					"varname": "obj-progression-label",
					"hidden": 1
				}
			},
			{
				"box": {
					"id": "obj-progression",
					"maxclass": "umenu",
					"numinlets": 1,
					"numoutlets": 3,
					"outlettype": [
						"int",
						"",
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
						362.0,
						68.0,
						164.0,
						19.0
					],
					"parameter_enable": 0,
					"items": [
						"auto",
						",",
						"I IV V vi",
						",",
						"I V vi IV",
						",",
						"ii V I",
						",",
						"I vi IV V",
						",",
						"i VI III VII",
						",",
						"i iv v i",
						",",
						"I IV I V",
						",",
						"vi IV I V",
						",",
						"i VII VI V"
					],
					"varname": "obj-progression",
					"hidden": 1,
					"bgfillcolor_type": "color",
					"bgfillcolor_color": [
						0.16,
						0.16,
						0.16,
						1.0
					],
					"bgfillcolor_color1": [
						0.16,
						0.16,
						0.16,
						1.0
					],
					"bgfillcolor_color2": [
						0.16,
						0.16,
						0.16,
						1.0
					],
					"textcolor": [
						0.92,
						0.92,
						0.92,
						1.0
					]
				}
			},
			{
				"box": {
					"id": "obj-pre-progression",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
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
						272.0,
						26.0,
						88.0,
						16.0
					],
					"text": "clips",
					"varname": "obj-clips-label",
					"hidden": 1
				}
			},
			{
				"box": {
					"id": "obj-clips",
					"maxclass": "umenu",
					"numinlets": 1,
					"numoutlets": 3,
					"outlettype": [
						"int",
						"",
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
						362.0,
						24.0,
						164.0,
						19.0
					],
					"parameter_enable": 0,
					"items": [
						"auto",
						",",
						"1:1,2:1",
						",",
						"1:1,2:2",
						",",
						"1:1,3:1",
						",",
						"2:1,3:1"
					],
					"varname": "obj-clips",
					"hidden": 1,
					"bgfillcolor_type": "color",
					"bgfillcolor_color": [
						0.16,
						0.16,
						0.16,
						1.0
					],
					"bgfillcolor_color1": [
						0.16,
						0.16,
						0.16,
						1.0
					],
					"bgfillcolor_color2": [
						0.16,
						0.16,
						0.16,
						1.0
					],
					"textcolor": [
						0.92,
						0.92,
						0.92,
						1.0
					]
				}
			},
			{
				"box": {
					"id": "obj-pre-clips",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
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
						272.0,
						26.0,
						88.0,
						16.0
					],
					"text": "time-signature",
					"varname": "obj-time-signature-label",
					"hidden": 1
				}
			},
			{
				"box": {
					"id": "obj-time-signature",
					"maxclass": "umenu",
					"numinlets": 1,
					"numoutlets": 3,
					"outlettype": [
						"int",
						"",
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
						362.0,
						24.0,
						164.0,
						19.0
					],
					"parameter_enable": 0,
					"items": [
						"auto",
						",",
						"4/4",
						",",
						"3/4",
						",",
						"6/8",
						",",
						"5/4",
						",",
						"7/8",
						",",
						"2/4",
						",",
						"12/8"
					],
					"varname": "obj-time-signature",
					"hidden": 1,
					"bgfillcolor_type": "color",
					"bgfillcolor_color": [
						0.16,
						0.16,
						0.16,
						1.0
					],
					"bgfillcolor_color1": [
						0.16,
						0.16,
						0.16,
						1.0
					],
					"bgfillcolor_color2": [
						0.16,
						0.16,
						0.16,
						1.0
					],
					"textcolor": [
						0.92,
						0.92,
						0.92,
						1.0
					]
				}
			},
			{
				"box": {
					"id": "obj-pre-time-signature",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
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
						272.0,
						48.0,
						88.0,
						16.0
					],
					"text": "style",
					"varname": "obj-style-label",
					"hidden": 1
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
						104.0,
						248.0,
						200.0,
						20.0
					],
					"presentation": 1,
					"presentation_rect": [
						362.0,
						46.0,
						164.0,
						19.0
					],
					"parameter_enable": 0,
					"items": [
						"auto",
						",",
						"rock",
						",",
						"pop",
						",",
						"jazz",
						",",
						"funk",
						",",
						"hip_hop",
						",",
						"house",
						",",
						"techno",
						",",
						"dnb",
						",",
						"metal",
						",",
						"prog_metal_7_8",
						",",
						"ballad",
						",",
						"waltz",
						",",
						"shuffle"
					],
					"varname": "obj-style",
					"hidden": 1,
					"bgfillcolor_type": "color",
					"bgfillcolor_color": [
						0.16,
						0.16,
						0.16,
						1.0
					],
					"bgfillcolor_color1": [
						0.16,
						0.16,
						0.16,
						1.0
					],
					"bgfillcolor_color2": [
						0.16,
						0.16,
						0.16,
						1.0
					],
					"textcolor": [
						0.92,
						0.92,
						0.92,
						1.0
					]
				}
			},
			{
				"box": {
					"id": "obj-pre-style",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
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
					"id": "obj-write",
					"maxclass": "live.button",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						10.0,
						272.0,
						60.0,
						20.0
					],
					"presentation": 1,
					"presentation_rect": [
						8.0,
						120.0,
						22.0,
						22.0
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
						272.0,
						80.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						34.0,
						123.0,
						48.0,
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
						272.0,
						30.0,
						20.0
					],
					"presentation": 1,
					"presentation_rect": [
						90.0,
						120.0,
						22.0,
						22.0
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
						272.0,
						60.0,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						116.0,
						123.0,
						48.0,
						16.0
					],
					"text": "refresh"
				}
			},
			{
				"box": {
					"id": "obj-pre-write",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						330.0,
						272.0,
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
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						330.0,
						296.0,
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
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						430.0,
						296.0,
						90.0,
						18.0
					],
					"text": "prepend load"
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
						104.0,
						332.0,
						70.0,
						18.0
					],
					"text": "loadmess 1"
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
						180.0,
						332.0,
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
					"numoutlets": 7,
					"outlettype": [
						"",
						"",
						"",
						"",
						"",
						"",
						""
					],
					"patching_rect": [
						430.0,
						296.0,
						210.0,
						18.0
					],
					"text": "route status status-2 status-3 tracks target-tracks panel"
				}
			},
			{
				"box": {
					"id": "obj-patcher",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 2,
					"outlettype": [
						"",
						""
					],
					"patching_rect": [
						700.0,
						296.0,
						80.0,
						18.0
					],
					"text": "thispatcher"
				}
			},
			{
				"box": {
					"id": "obj-this",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 3,
					"outlettype": [
						"bang",
						"",
						""
					],
					"patching_rect": [
						10.0,
						332.0,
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
						356.0,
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
						356.0,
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
						660.0,
						332.0,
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
						720.0,
						332.0,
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
						560.0,
						332.0,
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
						330.0,
						332.0,
						220.0,
						18.0
					],
					"text": "node.script everything.js @autostart 1"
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
						536.0,
						24.0,
						250.0,
						12.0
					],
					"text": "1. pick a tool: only the menus it uses are shown",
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
						536.0,
						36.0,
						250.0,
						12.0
					],
					"text": "2. refresh fills source and target track menus",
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
						536.0,
						48.0,
						250.0,
						12.0
					],
					"text": "3. adjust the menus (no typing needed)",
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
						536.0,
						60.0,
						250.0,
						12.0
					],
					"text": "4. WRITE runs it, and the log says what came back",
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
						174.0,
						114.0,
						612.0,
						15.0
					],
					"text": "ready",
					"fontsize": 10.0
				}
			},
			{
				"box": {
					"id": "obj-set",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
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
						174.0,
						129.0,
						612.0,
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
					"numoutlets": 1,
					"outlettype": [
						""
					],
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
						174.0,
						144.0,
						612.0,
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
					"numoutlets": 1,
					"outlettype": [
						""
					],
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
					"maxclass": "live.toggle",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						700.0,
						220.0,
						20.0,
						20.0
					],
					"presentation": 1,
					"presentation_rect": [
						8.0,
						146.0,
						18.0,
						18.0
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
						30.0,
						147.0,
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
					"numoutlets": 1,
					"outlettype": [
						""
					],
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
						382.0,
						160.0,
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
						406.0,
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
						406.0,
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
						406.0,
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
						406.0,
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
						430.0,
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
						1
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
						1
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
						1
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
						"obj-target",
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
						"obj-source",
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
						"obj-target",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-route-out",
						5
					],
					"destination": [
						"obj-patcher",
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
		],
		"dependency_cache": [
			{
				"name": "everything.js",
				"bootpath": ".",
				"type": "TEXT",
				"implicit": 1
			},
			{
				"name": "panel.js",
				"bootpath": ".",
				"type": "TEXT",
				"implicit": 1
			},
			{
				"name": "cli.js",
				"bootpath": ".",
				"type": "TEXT",
				"implicit": 1
			}
		]
	}
}