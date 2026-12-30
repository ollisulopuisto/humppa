# Arrangement plan

- 96 bpm, 4/4, 16 bars, key A minor
- line: your played line
- arranger: local model at http://127.0.0.1:5801

## Sections

| section | bars | energy | rhythm driver | texture |
| --- | --- | --- | --- | --- |
| A | 1-4 | 0.45 | guitar | keys |
| B | 5-8 | 0.85 | guitar | keys |
| A | 9-12 | 0.60 | guitar | keys |
| C | 13-16 | 0.85 | guitar | keys |

## Chords

| bar | chord | section |
| --- | --- | --- |
| 1 | Am | A |
| 2 | F | A |
| 3 | Dm | A |
| 4 | Am | A |
| 5 | Am | B |
| 6 | G | B |
| 7 | Dm | B |
| 8 | Em | B |
| 9 | Am | A |
| 10 | F | A |
| 11 | Dm | A |
| 12 | Am | A |
| 13 | Am | C |
| 14 | G | C |
| 15 | Dm | C |
| 16 | Em | C |

## Why

Every decision the arranger made, with the reason the rule that made it had. `rules` means no model was involved in it.

| where | what | why | decided by |
| --- | --- | --- | --- |
| the arrangement | A minor | the line's notes weigh toward it (confidence 0.96) | rules |
| section A (bars 1-4) | 4 bars at energy 0.45 | four bars, the length the line repeats in; it opens at 0.45 and states the material | rules |
| section B (bars 5-8) | 4 bars at energy 0.85 | four bars, the length the line repeats in; it lifts to 0.85, which is where the arrangement opens up | rules |
| section A (bars 9-12) | 4 bars at energy 0.60 | four bars, the length the line repeats in; it settles back to 0.60 after a lift | rules |
| section C (bars 13-16) | 4 bars at energy 0.85 | four bars, the length the line repeats in; it lifts to 0.85, which is where the arrangement opens up | rules |
| section A (bars 1-4) | the guitar drives, the keys hold texture | the guitar owns the mid register and the line sits above it, so the keys hold texture | rules |
| section B (bars 5-8) | the guitar drives, the keys hold texture | the guitar owns the mid register and the line sits above it, so the keys hold texture | rules |
| section A (bars 9-12) | the guitar drives, the keys hold texture | the guitar owns the mid register and the line sits above it, so the keys hold texture | rules |
| section C (bars 13-16) | the guitar drives, the keys hold texture | the guitar owns the mid register and the line sits above it, so the keys hold texture | rules |
| bar 1 | Am | it holds 4 of the bar's 5 melody notes, Am7 says the same and adds one tone the bar never plays | rules |
| bar 2 | F | it holds 3 of the bar's 3 melody notes, Am holds 2 | rules |
| bar 3 | Dm | it holds 3 of the bar's 5 melody notes, Am7 holds 4, but it keeps the bar's longest note, which Am7 drops | rules |
| bar 4 | Am | it holds 1 of the bar's 1 melody notes, Am7 says the same and adds one tone the bar never plays, a fifth up from the bar before | rules |
| bar 5 | Am | it holds 3 of the bar's 3 melody notes, Am7 says the same and adds one tone the bar never plays | rules |
| bar 6 | G | it holds 2 of the bar's 3 melody notes, Bdim puts a melody note a semitone over its root | rules |
| bar 7 | Dm | it holds 2 of the bar's 3 melody notes, a fifth up from the bar before | rules |
| bar 8 | Em | it holds 3 of the bar's 3 melody notes, Am7 holds 2 | rules |
| bar 9 | Am | it holds 4 of the bar's 5 melody notes, Am7 says the same and adds one tone the bar never plays, a fourth up from the bar before | rules |
| bar 10 | F | it holds 3 of the bar's 3 melody notes, Am holds 2 | rules |
| bar 11 | Dm | it holds 3 of the bar's 5 melody notes, Am7 holds 4, but it keeps the bar's longest note, which Am7 drops | rules |
| bar 12 | Am | it holds 1 of the bar's 1 melody notes, Am7 says the same and adds one tone the bar never plays, a fifth up from the bar before | rules |
| bar 13 | Am | it holds 3 of the bar's 3 melody notes, Am7 says the same and adds one tone the bar never plays | rules |
| bar 14 | G | it holds 2 of the bar's 3 melody notes, Bdim puts a melody note a semitone over its root | rules |
| bar 15 | Dm | it holds 2 of the bar's 3 melody notes, a fifth up from the bar before | rules |
| bar 16 | Em | it holds 3 of the bar's 3 melody notes, Am7 holds 2 | rules |
| the bass | driving | root and fifth under the kick | rules |
| the guitar | heavy | power chords only, on the beat | rules |
| the keys | comp | block chords | rules |
| the drums | rock | kick, snare, eighth hats | rules |

## Notes

- read 52 notes, 16 bars at 96 bpm
- bar 2 beat 0: nothing playable for the root, left empty
- bar 1 beat 1.5: flourish E2 1:7 f3
- bar 2 beat 1.5: flourish A1 1:0 f0
- bar 3 beat 1.5: flourish A2 3:2 f2
- bar 4 beat 1.5: flourish E2 2:2 f2
- bar 5 beat 1.5: flourish E2 2:2 f2
- bar 6 beat 1.5: flourish D2 2:0 f0
- bar 7 beat 1.5: flourish A2 3:2 f2
- bar 8 beat 1.5: flourish B1 1:2 f2
- bar 9 beat 1.5: flourish E2 2:2 f2
- bar 10 beat 1.5: flourish C2 1:3 f3
- bar 11 beat 1.5: flourish A2 3:2 f2
- bar 12 beat 1.5: flourish E2 2:2 f2
- bar 13 beat 1.5: flourish E2 2:2 f2
- bar 14 beat 1.5: flourish D2 2:0 f0
- bar 15 beat 1.5: flourish A2 3:2 f2
- bar 16 beat 1.5: flourish B1 1:2 f2
- model problems: discovery failed: <urlopen error [Errno 111] Connection refused>
- model unreachable, everything decided by the rules

## Playability

- bass: every note playable, checked from scratch
- guitar: every note playable, checked from scratch
- keys: every note playable, checked from scratch

## Not competing

- no clashes found
