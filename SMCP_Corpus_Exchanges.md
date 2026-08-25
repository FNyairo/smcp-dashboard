# SMCP Corpus — Exchanges in Transcript Form

Extracted from `maritime_vhf_corpus.xlsx` for quick manual testing of the SMCP dashboard and MVP. Regenerate with `dashboard/extract_corpus_transcripts.py`.

**How to use:** copy any exchange's code block and paste it into the *Paste Transcript* box in `mvp/app.py` or the dashboard's *Upload Session* page. The `VESSEL:` / `VTS:` labels are parsed automatically by `smcp_analysis/text_parsing.py`, so the speaker column is populated with no extra formatting.

> **Caveat before comparing to gold numbers.** These transcripts contain **both** speakers, but the WP4.3 corpus annotates **VTS turns only** — vessel turns carry no Expected/Observed values. The engine will flag vessel turns too, so a compliance score shown in the app is **not** comparable to the F1 figures in `Variable_Coverage_Tracker.md`. For gold-comparable scoring use `dashboard/eval_harness_real.py`, which reads the VTS column directly.

The corpus is anonymised: vessel and place names appear as the literal tokens `Vessel`, `Station VTS`, `PlaceName`, and unintelligible speech as `(…)`. That is corpus convention, not corruption — and it is why V1.1 carries a dedicated bare-identifier pattern (see `smcp_analysis/checker.py`).

---

## ⚠ Found while extracting: the eval harness scores header rows as utterances

`dashboard/gold_loader.py` returns **397 turns** for `maritime_vhf_corpus.xlsx`. **103 of them are the literal string `VTS`** — the column header from each exchange's `MOVES` row, one per exchange. They are not speech. They survive the loader's filters because those header cells do carry Expected/Observed values, so the `if not eo: continue` guard never drops them.

So the real content is **294 annotated VTS turns, not 397** — the figure quoted throughout the project docs is inflated by 35%.

**Current scoring impact: none.** A bare `VTS` matches V1.1's `_BARE_IDENTIFIER` pattern (compliant), V2.5's guard requires >4 words, and no other rule finds anything to flag in a one-word token — so these rows contribute 0 TP, 0 FP and 0 FN today. Every number in `Variable_Coverage_Tracker.md` is unaffected.

**Why it still matters:**

1. *It is fragile.* Any future rule that fires on a short bare token would instantly manufacture 103 phantom false positives, with a cause that would be very hard to trace.
2. *It inflates the reported corpus size.* Check whether the full workbook's headline **2,238 turns** has the same problem — the `GENERAL` sheet declares 792 exchanges across all 8 scenarios, which would imply ~792 header rows and a real total nearer ~1,450. **Verify before quoting 2,238 in Article I.**

This extractor excludes them by skipping rows whose column A reads `MOVES`; the same one-line guard would fix `gold_loader.py`.

---

## Summary

| Scenario | Exchanges | Vessel turns | VTS turns | Total turns |
|---|---:|---:|---:|---:|
| Entering VTS area | 89 | 311 | 261 | 572 |
| Traffic info | 14 | 31 | 33 | 64 |
| **Total** | **103** | **342** | **294** | **636** |

## Index

### Entering VTS area

| # | Turns | Opening line | Jump |
|---|---:|---|---|
| 1 | 6 | Station VTS. Vessel. | [open](#entering_vts_area-exchange-1) |
| 2 | 7 | Station VTS. Motor vessel Vessel. | [open](#entering_vts_area-exchange-2) |
| 3 | 7 | Station VTS. Station VTS. Vessel. | [open](#entering_vts_area-exchange-3) |
| 4 | 7 | Station VTS, Station VTS. Vessel. Station VTS. Vessel. | [open](#entering_vts_area-exchange-4) |
| 5 | 5 | Station VTS. Vessel. | [open](#entering_vts_area-exchange-5) |
| 6 | 5 | Station VTS. Station VTS. Vessel. | [open](#entering_vts_area-exchange-6) |
| 7 | 7 | Station VTS. Vessel. Papa Delta (...) | [open](#entering_vts_area-exchange-7) |
| 8 | 5 | Station VTS. Station VTS. Motor vessel Vessel calling. | [open](#entering_vts_area-exchange-8) |
| 9 | 7 | Station VTS. Station VTS. Motor vessel Vessel. Good afternoo… | [open](#entering_vts_area-exchange-9) |
| 10 | 6 | Station VTS. Station VTS. This is Vessel. | [open](#entering_vts_area-exchange-10) |
| 11 | 8 | Station VTS. Vessel. | [open](#entering_vts_area-exchange-11) |
| 12 | 5 | Station VTS. Station VTS. Vessel. Good morning. | [open](#entering_vts_area-exchange-12) |
| 13 | 5 | Station VTS. Vessel. | [open](#entering_vts_area-exchange-13) |
| 14 | 6 | Station VTS. Station VTS. Motor vessel Vessel. | [open](#entering_vts_area-exchange-14) |
| 15 | 6 | Station VTS. Station VTS. Vessel calling. | [open](#entering_vts_area-exchange-15) |
| 16 | 12 | Station VTS. Station VTS. Motor vessel Vessel. | [open](#entering_vts_area-exchange-16) |
| 17 | 2 | Station VTS. Vessel. Entering your monitoring area, bound fo… | [open](#entering_vts_area-exchange-17) |
| 18 | 4 | Station VTS. Station VTS. Vessel. | [open](#entering_vts_area-exchange-18) |
| 19 | 8 | Station VTS. Station VTS. Vessel. Good morning. | [open](#entering_vts_area-exchange-19) |
| 20 | 7 | Station VTS. Station VTS. Motor vessel Vessel calling. | [open](#entering_vts_area-exchange-20) |
| 21 | 5 | Station VTS. Station VTS. Motor vessel (…) calling on 67. Go… | [open](#entering_vts_area-exchange-21) |
| 22 | 5 | Station VTS, this is Vessel. Station VTS, this is Vessel. | [open](#entering_vts_area-exchange-22) |
| 23 | 5 | Station VTS. Station VTS. Vessel. | [open](#entering_vts_area-exchange-23) |
| 24 | 8 | Vessel. Station VTS. | [open](#entering_vts_area-exchange-24) |
| 25 | 6 | Station VTS. Station VTS. Motor vessel Vessel calling. Good … | [open](#entering_vts_area-exchange-25) |
| 26 | 5 | Station VTS. Station VTS. Vessel. Papa Mike Bravo calling yo… | [open](#entering_vts_area-exchange-26) |
| 27 | 4 | Station VTS. Vessel. Good evening. | [open](#entering_vts_area-exchange-27) |
| 28 | 5 | Station VTS. Vessel. | [open](#entering_vts_area-exchange-28) |
| 29 | 10 | Station VTS. Station VTS. This is motor vessel Vessel, Papa,… | [open](#entering_vts_area-exchange-29) |
| 30 | 8 | Station VTS. Station VTS. Vessel. | [open](#entering_vts_area-exchange-30) |
| 31 | 5 | Station VTS. Station VTS. Good morning. Vessel. | [open](#entering_vts_area-exchange-31) |
| 32 | 6 | Station VTS. Station VTS. Vessel. Vessel. Calling you. Over. | [open](#entering_vts_area-exchange-32) |
| 33 | 8 | Station VTS. Station VTS. Vessel. Vessel. | [open](#entering_vts_area-exchange-33) |
| 34 | 8 | Station VTS. Station VTS. Motor vessel Vessel. | [open](#entering_vts_area-exchange-34) |
| 35 | 6 | Station VTS. Station VTS. Motor vessel Vessel. | [open](#entering_vts_area-exchange-35) |
| 36 | 8 | Station VTS. Station VTS. This is motor vessel Vessel callin… | [open](#entering_vts_area-exchange-36) |
| 37 | 11 | Station VTS. Station VTS. Motor vessel Vessel. Call sign Pap… | [open](#entering_vts_area-exchange-37) |
| 38 | 8 | Station VTS. Station VTS. Vessel. Calling you. Over. | [open](#entering_vts_area-exchange-38) |
| 39 | 7 | Station VTS. Vessel. | [open](#entering_vts_area-exchange-39) |
| 40 | 6 | Station VTS. Vessel. | [open](#entering_vts_area-exchange-40) |
| 41 | 6 | Station VTS. Station VTS. Motor vessel Vessel. | [open](#entering_vts_area-exchange-41) |
| 42 | 6 | Station VTS. Station VTS. Vessel. Vessel. | [open](#entering_vts_area-exchange-42) |
| 43 | 8 | Station VTS. Motor vessel Vessel. | [open](#entering_vts_area-exchange-43) |
| 44 | 7 | Station VTS. Motor vessel Vessel. Call sign Papa Hotel Golf … | [open](#entering_vts_area-exchange-44) |
| 45 | 4 | Station VTS. Vessel entering the area. | [open](#entering_vts_area-exchange-45) |
| 46 | 5 | Station VTS. Vessel. | [open](#entering_vts_area-exchange-46) |
| 47 | 5 | Station VTS. Vessel. | [open](#entering_vts_area-exchange-47) |
| 48 | 9 | Station VTS. Station VTS. Vessel. | [open](#entering_vts_area-exchange-48) |
| 49 | 9 | Station VTS. Station VTS. This is Vessel. Vessel calling. | [open](#entering_vts_area-exchange-49) |
| 50 | 5 | Station VTS. Station VTS. Vessel. | [open](#entering_vts_area-exchange-50) |
| 51 | 4 | Station VTS. Station VTS. Vessel. | [open](#entering_vts_area-exchange-51) |
| 52 | 8 | Station VTS. Motor vessel Vessel. Callsign five Bravo golf k… | [open](#entering_vts_area-exchange-52) |
| 53 | 5 | Station VTS. Station VTS. Station VTS. This is Vessel. Vesse… | [open](#entering_vts_area-exchange-53) |
| 54 | 5 | Station VTS. Vessel. | [open](#entering_vts_area-exchange-54) |
| 55 | 9 | Station VTS. Vessel. | [open](#entering_vts_area-exchange-55) |
| 56 | 4 | Station VTS. Vessel. Good evening. | [open](#entering_vts_area-exchange-56) |
| 57 | 6 | Station VTS. Vessel. | [open](#entering_vts_area-exchange-57) |
| 58 | 5 | Station VTS. Station VTS. Vessel. Vessel. Good morning. | [open](#entering_vts_area-exchange-58) |
| 59 | 5 | Station VTS. Station VTS. This is Vessel. Vessel calling. | [open](#entering_vts_area-exchange-59) |
| 60 | 9 | Station VTS. Station VTS. The Vessel. | [open](#entering_vts_area-exchange-60) |
| 61 | 9 | Station VTS. Station VTS. Motor vessel Vessel. | [open](#entering_vts_area-exchange-61) |
| 62 | 3 | Station VTS. Vessel. Good day. Passing PlaceName 3 bound for… | [open](#entering_vts_area-exchange-62) |
| 63 | 7 | Station VTS. Station VTS. Motor vessel Vessel. Vessel callin… | [open](#entering_vts_area-exchange-63) |
| 64 | 24 | Station VTS. Station VTS. This is motor vessel Vessel, call … | [open](#entering_vts_area-exchange-64) |
| 65 | 4 | Station VTS. Station VTS. Motor vessel Vessel. Over. | [open](#entering_vts_area-exchange-65) |
| 66 | 4 | Station VTS. Station VTS. Motor vessel Vessel. Over. | [open](#entering_vts_area-exchange-66) |
| 67 | 5 | Station VTS. Station VTS. Motor vessel Vessel calling you. | [open](#entering_vts_area-exchange-67) |
| 68 | 7 | Station VTS. Station VTS. Motor vessel Vessel, call sign Vic… | [open](#entering_vts_area-exchange-68) |
| 69 | 5 | Station VTS. Motor tanker Vessel. Good morning. | [open](#entering_vts_area-exchange-69) |
| 70 | 5 | Station VTS. Station VTS. Vessel. | [open](#entering_vts_area-exchange-70) |
| 71 | 5 | Station VTS. Station VTS. Motor vessel Vessel. | [open](#entering_vts_area-exchange-71) |
| 72 | 8 | Station VTS. Vessel. | [open](#entering_vts_area-exchange-72) |
| 73 | 6 | Station VTS. Station VTS. Vessel. | [open](#entering_vts_area-exchange-73) |
| 74 | 7 | Station VTS. Station VTS. Motor vessel Vessel. | [open](#entering_vts_area-exchange-74) |
| 75 | 5 | Station VTS. Station VTS. Motor tanker Vessel. Vessel. Call … | [open](#entering_vts_area-exchange-75) |
| 76 | 5 | Station VTS. Motor vessel Vessel. How do you read me? Over. | [open](#entering_vts_area-exchange-76) |
| 77 | 4 | Station VTS. Vessel. | [open](#entering_vts_area-exchange-77) |
| 78 | 10 | Station VTS. Station VTS. Motor vessel Vessel, call sign Vic… | [open](#entering_vts_area-exchange-78) |
| 79 | 5 | Station VTS. Vessel. | [open](#entering_vts_area-exchange-79) |
| 80 | 4 | Station VTS. Vessel. | [open](#entering_vts_area-exchange-80) |
| 81 | 6 | Station VTS. Motor tanker Vessel. Call sign Lima Alpha Kilo … | [open](#entering_vts_area-exchange-81) |
| 82 | 5 | Station VTS. Station VTS. Motor tanker Vessel. Vessel, calli… | [open](#entering_vts_area-exchange-82) |
| 83 | 7 | Station VTS. Motor vessel Vessel. How do you read me? Over. | [open](#entering_vts_area-exchange-83) |
| 84 | 9 | Station VTS. Station VTS. Vessel. Good morning. | [open](#entering_vts_area-exchange-84) |
| 85 | 5 | Station VTS. Vessel. | [open](#entering_vts_area-exchange-85) |
| 86 | 7 | Station VTS. Station VTS. Vessel. | [open](#entering_vts_area-exchange-86) |
| 87 | 5 | Station VTS. Station VTS. Motor vessel Vessel, call sign Osc… | [open](#entering_vts_area-exchange-87) |
| 88 | 7 | Station VTS. Station VTS. Motor vessel Vessel. | [open](#entering_vts_area-exchange-88) |
| 89 | 6 | Station VTS. Station VTS. This is motor tanker Vessel callin… | [open](#entering_vts_area-exchange-89) |

### Traffic info

| # | Turns | Opening line | Jump |
|---|---:|---|---|
| 1 | 4 | Station VTS, good morning. | [open](#traffic_info-exchange-1) |
| 2 | 4 | Vessel. Station VTS. | [open](#traffic_info-exchange-2) |
| 3 | 5 | Vessel. Station VTS. | [open](#traffic_info-exchange-3) |
| 4 | 4 | Vessel. Station VTS. | [open](#traffic_info-exchange-4) |
| 5 | 4 | Vessel. Station VTS. | [open](#traffic_info-exchange-5) |
| 6 | 4 | Vessel. Station VTS. | [open](#traffic_info-exchange-6) |
| 7 | 4 | Vessel. Station VTS. | [open](#traffic_info-exchange-7) |
| 8 | 4 | Vessel. Station VTS. | [open](#traffic_info-exchange-8) |
| 9 | 4 | Vessel. Station VTS. | [open](#traffic_info-exchange-9) |
| 10 | 9 | Vessel. Vessel. Station VTS. | [open](#traffic_info-exchange-10) |
| 11 | 6 | Vessel. Station VTS. | [open](#traffic_info-exchange-11) |
| 12 | 2 | Vessel. Traffic information: Vessel oncoming meeting after 2… | [open](#traffic_info-exchange-12) |
| 13 | 6 | Vessel. Station VTS. | [open](#traffic_info-exchange-13) |
| 14 | 4 | Vessel. Station VTS. | [open](#traffic_info-exchange-14) |

## Entering VTS area

### Entering_VTS_area — Exchange 1

**6 turns** (3 vessel / 3 VTS) · purpose: entering vts area · source row 2

```
VESSEL: Station VTS. Vessel.
VTS: Vessel. Station VTS.
VESSEL: Good morning. I am entering your VTS area.
VTS: Vessel entering the VTS area.
VESSEL: Yes. Correct. (…) accurate position (…).
VTS: Very well. Before you drop your anchor, please call me back and we will confirm your position.
```

### Entering_VTS_area — Exchange 2

**7 turns** (4 vessel / 3 VTS) · purpose: entering vts area · source row 14

```
VESSEL: Station VTS. Motor vessel Vessel.
VTS: Vessel. Station VTS. Good afternoon.
VESSEL: Good afternoon. Coming (…).
VTS: 1600 local time. That's two and a half hours from now. Proceed and when you have roughly half an hour to go to the pilot boarding ground, please call PlaceName pilot on this same channel.
VESSEL: Pilot boarding time call this same channel.
VTS: Yes. Half an hour before arrival, please call PlaceName pilot on this channel.
VESSEL: OK. Half hour before. Thank you.
```

### Entering_VTS_area — Exchange 3

**7 turns** (4 vessel / 3 VTS) · purpose: entering vts area · source row 30

```
VESSEL: Station VTS. Station VTS. Vessel.
VTS: Vessel. Station VTS.
VESSEL: Yes. Station VTS, this is Vessel. We are entering VTS area inbound to PlaceName. Our master, xxx xxxxx, Pec number xxxxxxxx/2024. Over.
VTS: Vessel entering area inbound to PlaceName and proceeding with pilot exemption. That's well received. Station VTS.
VESSEL: Yes. Station VTS. Do you have any traffic information for us in PlaceName?
VTS: Not at the moment. But there is an outbound vessel scheduled to depart 2200 from PlaceName. Sea entrance is outbound vessel leaving 10 o’clock.
VESSEL: OK. One outbound vessel scheduled for leaving 2200. Thank you. Standing by 6716.
```

### Entering_VTS_area — Exchange 4

**7 turns** (4 vessel / 3 VTS) · purpose: entering vts area · source row 46

```
VESSEL: Station VTS, Station VTS. Vessel. Station VTS. Vessel.
VTS: Vessel. Station VTS.
VESSEL: Yes sir good morning. Passing PlaceName 1 bound for PlaceName PlaceName.
VTS: Vessel passing PlaceName 1 destination PlaceName PlaceName, proceeding without a pilot. Could you please give me the pilot exemption number? Station VTS.
VESSEL: Yes, sir. Pilot exemption number xxxxxxx.
VTS: Vessel. Number received. Traffic information. Oncoming Vessel outbound. Station VTS.
VESSEL: Yes, sir. Thank you very much for the information. Vessel is coming out. Thank you.
```

### Entering_VTS_area — Exchange 5

**5 turns** (3 vessel / 2 VTS) · purpose: entering vts area · source row 62

```
VESSEL: Station VTS. Vessel.
VTS: Vessel. Station VTS. Good morning.
VESSEL: Good morning. This is Vessel. Just now entering your monitoring area.
VTS: Entering the area. Very well. Pilotage confirmed at 9 o’clock. That's one hour 15 minutes from now. And when you have roughly half an hour to go, 30 minutes, please call PlaceName pilot on this channel. The pilot will give you boarding instructions.
VESSEL: All copied. Thank you. I will do.
```

### Entering_VTS_area — Exchange 6

**5 turns** (3 vessel / 2 VTS) · purpose: entering vts area · source row 77

```
VESSEL: Station VTS. Station VTS. Vessel.
VTS: Vessel. Station VTS. Morning. Morning.
VESSEL: Yes. Good morning sir. We're entering your VTS area. Inbound vessel to Pietasaari. Pilot station ETA 11:00 local time. Maximum draft 6.28 m, loaded with pulpwood 3677 metric tons over.
VTS: All copied. Proceed. Pilotage confirmed at 11:00 local time and when you have roughly half an hour to go, please call Pietasaari pilots on this channel. The pilot will give you boarding instructions.
VESSEL: OK. Thank you very much. Have a good watch.
```

### Entering_VTS_area — Exchange 7

**7 turns** (4 vessel / 3 VTS) · purpose: entering vts area · source row 93

```
VESSEL: Station VTS. Vessel. Papa Delta (...)
VTS: Vessel. Station VTS. Good morning.
VESSEL: Station VTS. Vessel. Good morning. Entering your monitoring area.
VTS: Entering the area. Thank you. And your pilotage confirmed two hours from now. Please contact PlaceName pilots on this channel when you have roughly 30 minutes, half an hour, to go. The pilot will give you boarding instructions.
VESSEL: Thank you for the information. So we will call to the PlaceName pilot channel six seven, 30 minutes before pilot boarding position.
VTS: That is correct. The pilot will give you further information.
VESSEL: Well understood. Thank you very much. Have a good watch.
```

### Entering_VTS_area — Exchange 8

**5 turns** (3 vessel / 2 VTS) · purpose: entering vts area · source row 108

```
VESSEL: Station VTS. Station VTS. Motor vessel Vessel calling.
VTS: Vessel. Station VTS. Good afternoon.
VESSEL: Good afternoon, sir. I enter your monitoring area. My port destination PlaceName. 82 pilot boarding position 1530 local time. Over.
VTS: Very well. Pilotage confirmed 1530. Proceed and please contact PlaceName pilots on this same channel when you have roughly half an hour to go. The pilot will give you further boarding instructions.
VESSEL: Okay. Thank you for the information. Good work. Sir.
```

### Entering_VTS_area — Exchange 9

**7 turns** (4 vessel / 3 VTS) · purpose: entering vts area · source row 123

```
VESSEL: Station VTS. Station VTS. Motor vessel Vessel. Good afternoon.
VTS: Vessel. Station VTS. Good afternoon.
VESSEL: So, sir, we are entering your monitoring area. Port of destination PlaceName, Jakobstad. ETA to pilot station 1600, 1600 round.
VTS: Entering the area bound for PlaceName. Your pilot is booked at 1700 hours. So that's one, two, three, four hours from now.
VESSEL: Okay, sir. Understood. 1700. 1700. Thank you. For your information, we will reduce our speed. Okay. 1700 pilot boarding time. Okay. Thank you.
VTS: Yes. Correct. 1700. And please call PlaceName pilots on this same channel roughly half an hour before arrival, and the pilot will give you boarding instructions then.
VESSEL: Okay, we will do 30 minutes before we will call PlaceName Pilots. Same channel. Thank you for your information. Good watch.
```

### Entering_VTS_area — Exchange 10

**6 turns** (3 vessel / 3 VTS) · purpose: entering vts area · source row 138

```
VESSEL: Station VTS. Station VTS. This is Vessel.
VTS: Vessel. Station VTS. Good evening.
VESSEL: Yes, sir. Good evening. This is Eikefjord. Soon I'll enter your area and one hour to go to the pilot station. Over.
VTS: Very well. Entering shortly the monitoring area. Pilotage confirmed at 8:00 local time. That's one hour and 15 minutes from now. Proceed, and when you have roughly half an hour to go to the boarding ground, please call PlaceName pilots on this channel. And the pilot will give you boarding instructions.
VESSEL: Copy that sir. 30 minutes from 2000 local time, call PlaceName pilots for pilot boarding arrangement. Thank you. Standing by on six seven and one six.
VTS: Very well. Welcome to the area.
```

### Entering_VTS_area — Exchange 11

**8 turns** (4 vessel / 4 VTS) · purpose: entering vts area · source row 153

```
VESSEL: Station VTS. Vessel.
VTS: Vessel. Station VTS.
VESSEL: Good morning. Entering your area. Bound for PlaceName 050088.
VTS: Vessel. Pilotage at Five. Zero. Zero. You will get your pilot from an outbound vessel called Vessel. And it will be approximately at 0515.
VESSEL: Okay. Copy. About, uh, 0515. Approximate from Vessel. Okay. We will, uh, monitor the vessel outbound. Thank you. Standby.
VTS: Good. Thank you. And, yes, I can see you will probably adjust your speed, because for the moment, it looks like you would be already at 4:00 at the pilot boarding time.
VESSEL: Yeah. We are adjusting the speed. Thank you.
VTS: Okay. Good. Thank you and welcome, Vessel. Standby on channel 67. Station VTS.
```

### Entering_VTS_area — Exchange 12

**5 turns** (3 vessel / 2 VTS) · purpose: entering vts area · source row 168

```
VESSEL: Station VTS. Station VTS. Vessel. Good morning.
VTS: Vessel. Station VTS.
VESSEL: Yes. I'm entering your monitoring area. Bound for PlaceName south. And we have a pilot exemption number for our captain. Pilot exemption number is xxxxxx/2020. Over.
VTS: Vessel. Well understood. Welcome to Station VTS area. And you're going to PlaceName south. Thank you for your pilot exemption number. And, for the moment, I have no reported traffic for you.
VESSEL: Okay. Thank you. No reported inbound or outbound traffic at the moment. Standing by six seven and one six all the time. Good watch.
```

### Entering_VTS_area — Exchange 13

**5 turns** (3 vessel / 2 VTS) · purpose: entering vts area · source row 183

```
VESSEL: Station VTS. Vessel.
VTS: Vessel. Station VTS. Good morning.
VESSEL: Good morning. Vessel. Few minutes before entering your monitoring area. Bound to PlaceName. Light House 0530 with PEC number xxxxxx.
VTS: Vessel. Well understood. Thank you for this. And, for the moment, there's no reported traffic in PlaceName area. Station VTS.
VESSEL: No reported traffic in the area to PlaceName. Stand by six seven one six.
```

### Entering_VTS_area — Exchange 14

**6 turns** (3 vessel / 3 VTS) · purpose: entering vts area · source row 198

```
VESSEL: Station VTS. Station VTS. Motor vessel Vessel.
VTS: Vessel. Station VTS. Good morning.
VESSEL: Hi. Good morning. Entering your monitoring area to pilot station Reiki, uh, 1000 local time, 10:00.
VTS: Entering the VTS area and pilot at 10:00. Okay. Thank you. And please call pilot. Half an hour before pilot boarding position on the same channel. Six seven.
VESSEL: Okay. Copy that. I will call pilot half an hour before pilot boarding position. Thank you.
VTS: Okay. Thank you. Welcome. Station VTS.
```

### Entering_VTS_area — Exchange 15

**6 turns** (3 vessel / 3 VTS) · purpose: entering vts area · source row 213

```
VESSEL: Station VTS. Station VTS. Vessel calling.
VTS: Vessel. Station VTS. Good morning.
VESSEL: Good morning. Vessel crossing report line.
VTS: Entering the area. Okay. Thank you. And please call pilot. Half an hour before pilot boarding position on channel six.
VESSEL: Copy that. 30 minutes before, call the pilot.
VTS: Okay, thanks. Welcome. Station VTS.
```

### Entering_VTS_area — Exchange 16

**12 turns** (6 vessel / 6 VTS) · purpose: entering vts area · source row 228

```
VESSEL: Station VTS. Station VTS. Motor vessel Vessel.
VTS: Vessel. Vessel. Station VTS. Good afternoon.
VESSEL: Good afternoon to you. Have a good watch. We are passing entering line, so we are proceeding to PlaceName. Destination PlaceName port. So, we will board tomorrow due to bad weather conditions.
VTS: Vessel. Yes, you are now entering the area and you will head for PlaceName tomorrow. And because of the bad weather, we don't recommend you to anchor. Better to stay adrift.
VESSEL: May I drop anchor? Can we wait at anchor position?
VTS: No recommended anchorage for you. But if you like, you can. You can decide yourself. But don't come very close to coastline because possible dragging.
VESSEL: Yeah. Okay. I am checking and, if possible, I want to drop anchor out of coast.
VTS: Yes. And if you decide to anchor, please contact us and we will make sure that there are no cables in the area.
VESSEL: We will contact the pilots is correct? We have to contact pilots?
VTS: Negative. If you decide to drop your anchor, contact me. I will check the position before you drop your anchor.
VESSEL: Okay. Okay. First we will ask when we drop anchor. We will ask. We will take your permission to drop anchor.
VTS: Yes. That's correct.
```

### Entering_VTS_area — Exchange 17

**2 turns** (1 vessel / 1 VTS) · purpose: entering vts area · source row 249

```
VESSEL: Station VTS. Vessel. Entering your monitoring area, bound for PlaceName. PEC number xxxxxxxxx.
VTS: Vessel. Good afternoon. Entering the monitoring area. And thanks for PEC number. Welcome. Station VTS.
```

### Entering_VTS_area — Exchange 18

**4 turns** (2 vessel / 2 VTS) · purpose: entering vts area · source row 258

```
VESSEL: Station VTS. Station VTS. Vessel.
VTS: Vessel. Station VTS. Good evening.
VESSEL: Yes. Good evening. This is Vessel. We are now entering the monitoring area, bound for PlaceName with pilot exemption certificate number xxxxxxxxx. Over.
VTS: Vessel entering the monitoring area, bound for PlaceName. Thank you for the PEC number. Station VTS.
```

### Entering_VTS_area — Exchange 19

**8 turns** (5 vessel / 3 VTS) · purpose: entering vts area · source row 273

```
VESSEL: Station VTS. Station VTS. Vessel. Good morning.
VESSEL: Station VTS. Station VTS. Vessel.
VTS: Vessel. Station VTS. Good morning.
VESSEL: Station VTS. Vessel. Good morning. I will be crossing the reporting line, proceeding to the south of boarding ground. But it looks like my pilot will be around 1930, in the evening. So my intention is to drop anchor northwest of the pilot boarding position.
VTS: Vessel. You are entering the area and bound for PlaceName. Yeah. I have the same information that your berth is occupied until the evening. And I have the recommended anchorage position for you. You can drop your anchor to decimal five nautical miles northwest of charted PlaceName south pilot station.
VESSEL: Station VTS. I repeat that it is 2.5 nautical miles northwest of the PlaceName south pilot boarding ground.
VTS: Yes. That's correct. And give me a call before you drop your anchor. I will check your position.
VESSEL: Station VTS. Yeah. Will do. I will be dropping the anchor northwest of the pilot boarding ground. I will call you back before dropping the anchor.
```

### Entering_VTS_area — Exchange 20

**7 turns** (4 vessel / 3 VTS) · purpose: entering vts area · source row 288

```
VESSEL: Station VTS. Station VTS. Motor vessel Vessel calling.
VTS: Yes, Vessel. Station VTS. Did you try to call me?
VESSEL: Good afternoon. Entering your sector.
VTS: Vessel entering the area and bound for PlaceName. Is that correct?
VESSEL: Yes, that's correct.
VTS: Okay. That's well understood. Your pilot boarding time 1700, five o’clock. You can contact PlaceName Pilots about half an hour, three zero minutes, before on this same channel for boarding arrangements.
VESSEL: Copied. Final boarding time 1700. And 30 minutes before, call pilots on this channel. Thank you.
```

### Entering_VTS_area — Exchange 21

**5 turns** (3 vessel / 2 VTS) · purpose: entering vts area · source row 303

```
VESSEL: Station VTS. Station VTS. Motor vessel (…) calling on 67. Good afternoon.
VTS: Vessel. Station VTS. Good afternoon.
VESSEL: Yes. Good afternoon. We are about to pass reporting points and sail for about one hour to the pilot station.
VTS: Vessel entering area and one hour to go to pilot boarding position. Please call pilot on this same channel half an hour before boarding position for boarding arrangements.
VESSEL: Copy that. Thank you.
```

### Entering_VTS_area — Exchange 22

**5 turns** (3 vessel / 2 VTS) · purpose: entering vts area · source row 318

```
VESSEL: Station VTS, this is Vessel. Station VTS, this is Vessel.
VTS: Vessel. Station VTS.
VESSEL: Hello, ma'am. Good evening. We are now entering in your reporting line 20 miles from south west of Nordvalle Lighthouse.
VTS: Vessel, Nordwalle and 20 North bound. Information: this reporting point only used during icebreaking season. Have a safe voyage. Station VTS.
VESSEL: Okay, ma'am. Thank you.
```

### Entering_VTS_area — Exchange 23

**5 turns** (3 vessel / 2 VTS) · purpose: entering vts area · source row 333

```
VESSEL: Station VTS. Station VTS. Vessel.
VTS: Vessel. Station VTS.
VESSEL: Station VTS. Good morning, sir. 20 nautical miles to North Foreland Lighthouse.
VTS: Vessel. Information: this reporting line only during winter time and ice breaking season. Station VTS.
VESSEL: Okay. Well understood. Thank you.
```

### Entering_VTS_area — Exchange 24

**8 turns** (4 vessel / 4 VTS) · purpose: entering vts area · source row 348

```
VTS: Vessel. Station VTS.
VESSEL: Yeah. This is Vessel entering your VTS area.
VTS: Yes, Vessel. You have entered the monitoring area. And do you know the area where you are going to drop the anchor?
VESSEL: Yes, I already called Station VTS and they informed me to drop anchor southeast of PlaceName north pilot station, one mile southeast of PlaceName north pilot station.
VTS: Vessel. Yes, that is correct. And please call me again before you drop the anchor. And information: last red buoy before PlaceName north pilot station is missing. Last red buoy before boarding ground is missing.
VESSEL: Okay. Copied. Last red buoy before pilot boarding ground is missing. And we will call you one more time before dropping anchor.
VTS: That is correct. Yes. And the missing red buoy is drifting somewhere, so please keep a sharp lookout. Station VTS.
VESSEL: Okay. Copied. Red buoy is missing and drifting. We will keep sharp lookout. Thank you.
```

### Entering_VTS_area — Exchange 25

**6 turns** (3 vessel / 3 VTS) · purpose: entering vts area · source row 363

```
VESSEL: Station VTS. Station VTS. Motor vessel Vessel calling. Good evening.
VTS: Vessel. Station VTS. Good evening.
VESSEL: Good evening. Vessel entering Station VTS monitoring area bound to PlaceName and taking pilot at PlaceName south pilot boarding position.
VTS: Vessel. Welcome to Station VTS area. Yes. And you will take pilot at PlaceName south pilot boarding position. I can see that the pilot boat is already moving. So you will get the boarding arrangements directly from the pilot boat. So you can call the pilot boat on this same channel, and the pilot will give you the boarding arrangements.
VESSEL: Okay, I will do. Thank you.
VTS: Thank you.
```

### Entering_VTS_area — Exchange 26

**5 turns** (3 vessel / 2 VTS) · purpose: entering vts area · source row 378

```
VESSEL: Station VTS. Station VTS. Vessel. Papa Mike Bravo calling you. Over.
VTS: Vessel. Station VTS.
VESSEL: Entering monitoring area. Proceeding to pilot station.
VTS: Vessel entering VTS area. Information: the pilot is onboard outbound ship Vessel. Call PlaceName Pilots on this same channel half an hour before arrival for pilot boarding arrangements.
VESSEL: Call the pilot on this same channel half an hour before pilot station for pilot boarding arrangements. Well understood. Thank you.
```

### Entering_VTS_area — Exchange 27

**4 turns** (2 vessel / 2 VTS) · purpose: entering vts area · source row 393

```
VESSEL: Station VTS. Vessel. Good evening.
VTS: Vessel. Station VTS.
VESSEL: Yes. Good evening. Entering monitoring area bound for PlaceName. ETA to lighthouse. Two. Two. Four. Five. No pilot.
VTS: Vessel entering VTS area. Bound for PlaceName. Station VTS.
```

### Entering_VTS_area — Exchange 28

**5 turns** (3 vessel / 2 VTS) · purpose: entering vts area · source row 408

```
VESSEL: Station VTS. Vessel.
VTS: Vessel. Station VTS.
VESSEL: Yes, sir. Vessel is now in your monitoring area.
VTS: Vessel entering VTS area. Thank you. Traffic information: Vessel oncoming. Station VTS.
VESSEL: Yes, sir. (…) is coming. Port to port?
```

### Entering_VTS_area — Exchange 29

**10 turns** (5 vessel / 5 VTS) · purpose: entering vts area · source row 423

```
VESSEL: Station VTS. Station VTS. This is motor vessel Vessel, Papa, Vessel, Zulu, Foxtrot. Over.
VTS: Vessel. Station VTS.
VESSEL: Good morning, sir. Our vessel now is entering your reporting area. Vessel is bound to PlaceName, Finland. Over.
VTS: Yes. you're just entering the monitoring area for PlaceName and your berth is occupied, so you have to drop anchor.
VESSEL: Yes, sir. That's what the agent told us also. We are going to drop in an anchor outside of the area. Do you have a position for us, for dropping the anchor? Over.
VTS: Yes. We usually drop the anchor about two, two and a half nautical miles north of the PlaceName lighthouse. So between 2 and 2 and a half nautical miles north of PlaceName lighthouse.
VESSEL: Thank you so much for the information. And then it's about three hours and 15 minutes in that area. We will drop anchor. Do we need to call you again when we drop anchor? Over.
VTS: Well, you can give us a call before you drop your anchor. So it would be nice.
VESSEL: Well understood. Before dropping anchor. We will call you again. Thank you. We will be standing by on channel one six and six seven. Over.
VTS: Yep. Very good. Thank you.
```

### Entering_VTS_area — Exchange 30

**8 turns** (4 vessel / 4 VTS) · purpose: entering vts area · source row 438

```
VESSEL: Station VTS. Station VTS. Vessel.
VTS: Vessel. Station VTS. Good morning.
VESSEL: thnia VTS. Vessel. Good morning. We are approaching your VTS area again. Destination PlaceName.
VTS: Ah, yes. Just entered the monitoring area. Heading for PlaceName. And I think you will have to drop anchor because your berth is occupied. Are you aware of this?
VESSEL: Copy that. Thank you. And may I have anchorage position?
VTS: Yes. Approximate anchorage position is between 2 and 2 and a half nautical miles north of PlaceName Lighthouse.
VESSEL: Copied. Thank you, I will do. Thank you.
VTS: Yes. Thanks.
```

### Entering_VTS_area — Exchange 31

**5 turns** (3 vessel / 2 VTS) · purpose: entering vts area · source row 453

```
VESSEL: Station VTS. Station VTS. Good morning. Vessel.
VTS: Vessel. Station VTS. Good morning.
VESSEL: Good morning. Still passing VTS reporting area. ETA to pilot station: 0900 local time. Captain PEC number xxxxxxx/2023. Over.
VTS: Vessel entering monitoring area. And at 9:00 o’clock at pilot and will proceed with a PEC. That's well understood. Thank you. Welcome.
VESSEL: Thank you. Vessel standing by Six Seven One six. Over.
```

### Entering_VTS_area — Exchange 32

**6 turns** (3 vessel / 3 VTS) · purpose: entering vts area · source row 468

```
VESSEL: Station VTS. Station VTS. Vessel. Vessel. Calling you. Over.
VTS: Vessel. Station VTS. Good morning.
VESSEL: Good morning. We are now ready to pilot station PlaceName 1015.
VTS: Yes. Vessel. 1015 PlaceName Pilots and enter the area. Thank you. Then, as usual, half an hour before the pilot boarding time, you make contact with pilots on the same channel for boarding arrangements.
VESSEL: Okay, we'll do it. Thank you.
VTS: Thank you.
```

### Entering_VTS_area — Exchange 33

**8 turns** (4 vessel / 4 VTS) · purpose: entering vts area · source row 483

```
VESSEL: Station VTS. Station VTS. Vessel. Vessel.
VTS: Vessel. Station VTS. Good day.
VESSEL: Good day. I'm entering the VTS area. I'm inbound for PlaceName at slow speed. Expecting pilot 1245.
VTS: Vessel. Time is 1245 and 30 minutes before the pilot boarding time, you may contact the pilots on the same channel for boarding arrangements.
VESSEL: Was this channel 67 for calling pilot? 30 minutes.
VTS: Yes, that is correct. This same channel 67.
VESSEL: Okay. Well understood. Thank you.
VTS: Thank you and welcome.
```

### Entering_VTS_area — Exchange 34

**8 turns** (4 vessel / 4 VTS) · purpose: entering vts area · source row 498

```
VESSEL: Station VTS. Station VTS. Motor vessel Vessel.
VTS: Vessel. Station VTS.
VESSEL: Good afternoon, sir. Destination PlaceName. ETA at pilot station 1500 local time.
VTS: Vessel. Destination PlaceName north pilot station. Well understood. Pilot on arrivals. And you may contact the pilot on the same channel. Half an hour, 30 minutes before the pilot boarding time for boarding arrangements.
VESSEL: Okay. 30 minutes before I contact the pilot.
VTS: That's correct. And on the same channel six seven.
VESSEL: Okay. Six seven. Thank you.
VTS: Yes. Thank you and welcome. Station VTS.
```

### Entering_VTS_area — Exchange 35

**6 turns** (3 vessel / 3 VTS) · purpose: entering vts area · source row 513

```
VESSEL: Station VTS. Station VTS. Motor vessel Vessel.
VTS: Vessel. Station VTS.
VESSEL: Station VTS. Motor vessel Vessel. Good afternoon to you, sir. We are entering your VTS monitoring area and our actual ETA to the pilot boarding ground north is 1550. Over.
VTS: Okay. Vessel. Your pilot boarding time is 1600. 1600. And half an hour before the pilot boarding time, you may contact the pilots on the same channel for boarding arrangements.
VESSEL: That's well understood, sir. Our pilot boarding time is 1600 local time and, half an hour before arrival, I will contact the pilot station. The same channel. Over.
VTS: Yes. That's correct. Thank you and welcome. Station VTS.
```

### Entering_VTS_area — Exchange 36

**8 turns** (4 vessel / 4 VTS) · purpose: entering vts area · source row 528

```
VESSEL: Station VTS. Station VTS. This is motor vessel Vessel calling you.
VTS: Vessel. Station VTS.
VESSEL: Good afternoon, sir. Motor vessel Vessel entering to your reporting area. Destination port of PlaceName.
VTS: Vessel entering the area and bound for PlaceName. According to my information, your pilot boarding time is 1800 local time.
VESSEL: Yes. Correct. 1800 local time. We already sent three-hour notice to pilot station.
VTS: Yes. That's correct. And please contact the pilots on the same channel, half an hour before the pilot boarding time for boarding arrangements.
VESSEL: Half an hour before pilot boarding time, call about boarding arrangements. Well received. Thank you.
VTS: Thank you and welcome. Station VTS.
```

### Entering_VTS_area — Exchange 37

**11 turns** (6 vessel / 5 VTS) · purpose: entering vts area · source row 543

```
VESSEL: Station VTS. Station VTS. Motor vessel Vessel. Call sign Papa Hotel Quebec Bravo calling.
VTS: Vessel. Station VTS. Good afternoon, Captain.
VESSEL: Good afternoon, sir. For information, I am crossing the reporting area.
VTS: Yes. Well understood. You are crossing the VTS border. Inbound destination PlaceName.
VESSEL: My destination is in Finland.
VTS: The destination is PlaceName. And what is your ETA for PlaceName pilot?
VESSEL: ETA 1830 local time.
VTS: 1830 local time for the pilots. That is well understood. Please confirm your ETA to the pilot order centre three hours earlier. So please confirm your ETA for the pilot order centre by phone or email. If you don't have any contact for email or phone, I will deliver your ETA.
VESSEL: Okay. Copy that. I will send the ETA three hours before to pilot station.
VTS: Okay. Thank you.
VESSEL: Okay. Thank you very much.
```

### Entering_VTS_area — Exchange 38

**8 turns** (4 vessel / 4 VTS) · purpose: entering vts area · source row 560

```
VESSEL: Station VTS. Station VTS. Vessel. Calling you. Over.
VTS: Vessel. Station VTS.
VESSEL: Good afternoon, sir. This is Vessel. I'm entering your monitoring area. Destination PlaceName. Over.
VTS: Yes, Vessel. You're entering the area. Your destination is PlaceName. That is all well understood. And I can't see and I can't find your ETA to the pilots or pilot order. So what is your ETA for PlaceName pilots?
VESSEL: It's about 2000. We don't need pilots. Captain has PEC.
VTS: Yes, it's well understood Vessel. At 2000 at Kakkola pilots. And you have a PEC. So, please, may I have your PEC number?
VESSEL: Yes. PEC number xxxxxxx. Over.
VTS: xxxxxxxx. That is well understood. Thank you. You're welcome.
```

### Entering_VTS_area — Exchange 39

**7 turns** (4 vessel / 3 VTS) · purpose: entering vts area · source row 575

```
VESSEL: Station VTS. Vessel.
VTS: Vessel. Station VTS. Good evening.
VESSEL: Yes. Good evening. Arriving at your monitoring area and bound for PlaceName.
VTS: Vessel arriving at the area and bound for PlaceName. May I have your PEC number?
VESSEL: Yes. PEC number is xxxxxxxx.
VTS: Vessel. Thank you. Welcome. Station VTS.
VESSEL: Thank you.
```

### Entering_VTS_area — Exchange 40

**6 turns** (3 vessel / 3 VTS) · purpose: entering vts area · source row 590

```
VESSEL: Station VTS. Vessel.
VTS: Vessel. Station VTS. Good evening.
VESSEL: Yes. Good evening. I am now entering your monitoring area and proceeding to PlaceName pilot station.
VTS: Vessel entering the area and proceeding to PlaceName. Thank you. And call pilot on this same channel half an hour, three zero minutes, before.
VESSEL: Well understood. I will call Bothnia pilot 30 minutes before the arrival to pilot station.
VTS: Thank you.
```

### Entering_VTS_area — Exchange 41

**6 turns** (3 vessel / 3 VTS) · purpose: entering vts area · source row 605

```
VESSEL: Station VTS. Station VTS. Motor vessel Vessel.
VTS: Vessel. Station VTS.
VESSEL: Good morning again. Passing report point and entering your monitoring area.
VTS: Vessel. Welcome to area. And, as we spoke earlier, half an hour before, call pilot on this same channel for pilot boarding instructions. Station VTS.
VESSEL: Yes. Understood. Three zero before pilot position. Call pilot.
VTS: Very good.
```

### Entering_VTS_area — Exchange 42

**6 turns** (3 vessel / 3 VTS) · purpose: entering vts area · source row 620

```
VESSEL: Station VTS. Station VTS. Vessel. Vessel.
VTS: Vessel. Station VTS. Good morning.
VESSEL: Yes. Good morning. Entering your VTS area. Proceeding to PlaceName.
VTS: Vessel. Welcome to area. Pilot on arrival 0415 at PlaceName pilot boarding position. And regarding pilot ladder, you can contact pilot boat on this same channel about half an hour before arrival. Station VTS.
VESSEL: Okay, well noted. Pilot on arrival around 0415. And pilot boarding arrangements, 30 minutes before, call pilot boat on the same channel. Thank you.
VTS: You're welcome.
```

### Entering_VTS_area — Exchange 43

**8 turns** (4 vessel / 4 VTS) · purpose: entering vts area · source row 635

```
VESSEL: Station VTS. Motor vessel Vessel.
VTS: Vessel. Station VTS. Good morning.
VESSEL: Good morning. Entering your monitoring area. Bound for PlaceName. No pilot required.
VTS: Vessel. Okay. Welcome to area. You're ready for PlaceName without pilot. Do you have a PEC number for Captain? Station VTS.
VESSEL: Yes. Number is xxxxxxxx.
VTS: xxxxxxxx. Thank you. And there is no other traffic this morning in PlaceName. Station VTS.
VESSEL: Yeah. Thank you. Understood. Standing by six seven one six.
VTS: Thank you.
```

### Entering_VTS_area — Exchange 44

**7 turns** (4 vessel / 3 VTS) · purpose: entering vts area · source row 650

```
VESSEL: Station VTS. Motor vessel Vessel. Call sign Papa Hotel Golf Golf. Over.
VTS: Vessel. Okay. Welcome to area. I see you're heading for PlaceName. So, three hours before arrival, please remember to give notice to Pilot Order Centre. And otherwise, when you come closer, about half an hour before arrival, you can call PlaceName pilots, on this same channel, for pilot boarding instructions. Station VTS.
VESSEL: Copied. Call pilots PlaceName. 1.5 hours before arrival at pilot station.
VTS: Vessel. Yes. First, three-hour notice by email or telephone. And later, call VHF three zero minutes before arrival. Station VTS.
VESSEL: Okay. Send mail. Report. And after one half call pilot.
VTS: Yes. That's correct. Thank you. And have a safe arrival. Station VTS.
VESSEL: Okay. Good watch.
```

### Entering_VTS_area — Exchange 45

**4 turns** (2 vessel / 2 VTS) · purpose: entering vts area · source row 665

```
VESSEL: Station VTS. Vessel entering the area.
VTS: Vessel. Welcome to area. You will call pilot three zero minutes before arrival for pilot boarding arrangements. On this same channel. Station VTS.
VESSEL: Okay, I'll call the pilot. 30 minutes before pilot station. Thank you.
VTS: You're welcome.
```

### Entering_VTS_area — Exchange 46

**5 turns** (3 vessel / 2 VTS) · purpose: entering vts area · source row 680

```
VESSEL: Station VTS. Vessel.
VTS: Vessel. Station VTS.
VESSEL: Yes. Good evening. This is Vessel just entering your area. Bound for PlaceName PlaceName. Will board pilot at PlaceName north.
VTS: Vessel entering the area and bound for PlaceName. Pilot arrival 1900. Station VTS.
VESSEL: All right. Copy that. Thanks.
```

### Entering_VTS_area — Exchange 47

**5 turns** (3 vessel / 2 VTS) · purpose: entering vts area · source row 695

```
VESSEL: Station VTS. Vessel.
VTS: Vessel. Station VTS.
VESSEL: Entering area in about ten minutes. And my intention is to drop anchor about four nautical miles west southwest from (…).
VTS: Vessel. Station VTS. Good evening. Soon entering area. And your intention is to drop anchor. And please call VTS before dropping your anchor.
VESSEL: Copied. Call VTS before dropping anchor.
```

### Entering_VTS_area — Exchange 48

**9 turns** (5 vessel / 4 VTS) · purpose: entering vts area · source row 710

```
VESSEL: Station VTS. Station VTS. Vessel.
VTS: Vessel. Station VTS.
VESSEL: Yes, sir. Good morning. We are entering your area bound for PlaceName and we have PEC number xxxxxxx. And my maximum draft is 9.9 meters.
VTS: Vessel. Station VTS. Good morning. Entering area. Destination PlaceName. Captain has PEC and maximum approximate draft nine decimal nine meters.
VESSEL: Yes, sir. And just for your information, my my ETA to PlaceName lighthouse is 0530 local time. 0530 local time.
VTS: ETA PlaceName lighthouse 0530. Was this correct?
VESSEL: Yes, sir. That is correct.
VTS: Vessel. Station VTS. Thanks for the information. And there is a maximum speed limit of three knots until end of this week inside the harbour basin due to construction work. Please pass this information to your captain.
VESSEL: Okay, sir. Copied. There is a speed limit of three knots in the PlaceName harbour basin, due to construction. Okay. Thank you very much.
```

### Entering_VTS_area — Exchange 49

**9 turns** (5 vessel / 4 VTS) · purpose: entering vts area · source row 725

```
VESSEL: Station VTS. Station VTS. This is Vessel. Vessel calling.
VTS: Vessel. Station VTS.
VESSEL: Yes, sir. Good morning. Passing reporting line. Inbound PlaceName. Over.
VTS: Vessel. Good morning. Entering area. Destination PlaceName. What is your captain's PEC number, please?
VESSEL: Sir, can you repeat your last message? I did not get your last message.
VTS: Vessel. Station VTS. What is your captain's PEC number?
VESSEL: Captain’s PEC number xxxxxxx. Over.
VTS: xxxxxxxx.
VESSEL: That's correct sir. Over.
```

### Entering_VTS_area — Exchange 50

**5 turns** (3 vessel / 2 VTS) · purpose: entering vts area · source row 740

```
VESSEL: Station VTS. Station VTS. Vessel.
VTS: Vessel. Station VTS. Good morning.
VESSEL: Good morning, sir. Now we are entering reporting line and proceeding to the PlaceName north pilot station.
VTS: Entering area for PlaceName north. Contact pilot boat on this same channel, half an hour before pilot boarding position.
VESSEL: Contact pilot boat on the same channel, half an hour before pilot boarding position. Thank you.
```

### Entering_VTS_area — Exchange 51

**4 turns** (2 vessel / 2 VTS) · purpose: entering vts area · source row 755

```
VESSEL: Station VTS. Station VTS. Vessel.
VTS: Vessel. Station VTS. Good afternoon.
VESSEL: Good afternoon. Vessel entering your monitoring area. ETA pilot boarding position PlaceName 1400.
VTS: Vessel. Entering area. ETA 1400. Thank you.
```

### Entering_VTS_area — Exchange 52

**8 turns** (4 vessel / 4 VTS) · purpose: entering vts area · source row 770

```
VESSEL: Station VTS. Motor vessel Vessel. Callsign five Bravo golf kilo six. Over.
VTS: Vessel. Station VTS. Good afternoon.
VESSEL: Good afternoon, Sir. Approaching your monitoring area, my ETA PlaceName North Pilot Station 1630 local time. Question: is my berth free upon arrival or do I need to wait on the roads? Over.
VTS: Yeah, Vessel soon entering the area. Information: Vessel outbound and your berth will be occupied at that time. So, you have to wait.
VESSEL: Okay. Copy that. Berth will be occupied. And can I drop the anchor near the PlaceName North pilot boarding place? Just a little bit easterly. Over.
VTS: Yes. You can drop your anchor approximately one nautical mile southeast from PlaceName north.
VESSEL: Many thanks. One nautical mile southeast from PlaceName north. Thank you. I will inform you before I drop anchor.
VTS: Thank you.
```

### Entering_VTS_area — Exchange 53

**5 turns** (3 vessel / 2 VTS) · purpose: entering vts area · source row 785

```
VESSEL: Station VTS. Station VTS. Station VTS. This is Vessel. Vessel calling.
VTS: Vessel. Station VTS.
VESSEL: Yes, sir. Good morning. Passing reporting line. Destination PlaceName. Over.
VTS: Vessel. Passing reporting line. Bound for PlaceName. Thank you. Welcome. Station VTS.
VESSEL: Thank you, Sir. Standing by six seven.
```

### Entering_VTS_area — Exchange 54

**5 turns** (3 vessel / 2 VTS) · purpose: entering vts area · source row 800

```
VESSEL: Station VTS. Vessel.
VTS: Vessel. Station VTS. Good morning.
VESSEL: Yes. Good morning, just now entering your VTS area. Our ETA to pilot station for the moment is 1245 at PlaceName.
VTS: Vessel entering the area. ETA to PlaceName pilot 1245. Please call pilot on this same channel three zero minutes before the pilot station for boarding instructions. Welcome.
VESSEL: Well understood. Half an hour before, I will call them. Thank you.
```

### Entering_VTS_area — Exchange 55

**9 turns** (5 vessel / 4 VTS) · purpose: entering vts area · source row 815

```
VESSEL: Station VTS. Vessel.
VTS: Vessel. Station VTS. Good evening.
VESSEL: Yeah. Good evening. Vessel. Entering the area, northeast bound, with destination PlaceName.
VTS: Thank you. And your ETA to pilot boarding position?
VESSEL: 1830 local time.
VTS: Thank you. Please call PlaceName Pilots, three zero minutes before the pilot station, on this same channel, for boarding instructions. Welcome.
VESSEL: Yeah. That's understood: 30 minutes before arrival, I will call again on this channel. Standby.
VTS: Yes. You can call directly PlaceName Pilots on this channel, 30 minutes before the pilot station.
VESSEL: Yeah. Understood. PlaceName Pilots. Thank you.
```

### Entering_VTS_area — Exchange 56

**4 turns** (2 vessel / 2 VTS) · purpose: entering vts area · source row 830

```
VESSEL: Station VTS. Vessel. Good evening.
VTS: Vessel. Station VTS. Good evening.
VESSEL: Entering the (…) fairway south of Nahkiainen and bound for PlaceName harbour.
VTS: Entering area south of Nahkiainen and bound for PlaceName. Station VTS.
```

### Entering_VTS_area — Exchange 57

**6 turns** (3 vessel / 3 VTS) · purpose: entering vts area · source row 845

```
VESSEL: Station VTS. Vessel.
VTS: Vessel. Station VTS.
VTS: Vessel. Station VTS.
VESSEL: Yes, sir. Good morning. This is Vessel. Vessel entering monitoring area. Maximum draft 10.05m. ETA to PlaceName pilot station 0600 local time. Pilot exemption number xxxxxxx. Over.
VTS: Vessel entering the area. Bound to PlaceName. PEC number xxxxxxxx. Thank you. Station VTS.
VESSEL: Thank you.
```

### Entering_VTS_area — Exchange 58

**5 turns** (3 vessel / 2 VTS) · purpose: entering vts area · source row 860

```
VESSEL: Station VTS. Station VTS. Vessel. Vessel. Good morning.
VTS: Vessel. Station VTS. Good morning.
VESSEL: Yes. Hello. Good morning. Entering your VTS monitoring area. Bound to Rytikari via pilot station PlaceName south and master has pilot exemption certificate. Number is xxxxxxxxxx. Over.
VTS: Vessel. Message received and PEC number xxxxxxx. Thank you. Station VTS.
VESSEL: Okay. Thank you. Standing by six seven one six all the time. Good watch.
```

### Entering_VTS_area — Exchange 59

**5 turns** (3 vessel / 2 VTS) · purpose: entering vts area · source row 875

```
VESSEL: Station VTS. Station VTS. This is Vessel. Vessel calling.
VTS: Vessel. Station VTS.
VESSEL: Yes. Good morning, sir. Entering now your monitoring area. Bound for PlaceName. Over.
VTS: Vessel. Message received. Thank you. And I have already your PEC number. Station VTS.
VESSEL: Standing by six seven.
```

### Entering_VTS_area — Exchange 60

**9 turns** (5 vessel / 4 VTS) · purpose: entering vts area · source row 890

```
VESSEL: Station VTS. Station VTS. The Vessel.
VTS: Vessel. Station VTS replying. Good morning.
VESSEL: Good morning. Just reporting. We are inbound your VTS area at buoy K3.
VTS: Vessel entering area with destination PlaceName. Pilot boarding time at PlaceName southern pilot boarding position: 0620 local time. And please contact Pilot Boat on this same channel half an hour before boarding time. And for your information, the pilot boat is already underway.
VESSEL: I will call the pilot half an hour before. Thank you.
VTS: Vessel. Station VTS. Pilot boat is already underway.
VESSEL: Pilot boat already underway. Do you know which side they will be boarding?
VTS: Yes. You will get boarding instructions direct from the pilot boat.
VESSEL: Okay. I will contact the pilot boat. Thank you.
```

### Entering_VTS_area — Exchange 61

**9 turns** (6 vessel / 3 VTS) · purpose: entering vts area · source row 905

```
VESSEL: Station VTS. Station VTS. Motor vessel Vessel.
VESSEL: Station VTS. Station VTS. Vessel.
VESSEL: Station VTS. Station VTS. Vessel.
VTS: Vessel. Station VTS. Good morning.
VESSEL: Good morning, sir. Entering your monitoring area. ETA to pilot station in PlaceName 0900 local time.
VTS: Yes, Vessel. Entering area. Destination PlaceName. Yes, confirm pilot boarding time 0900 local time. And you can contact the pilot boat half an hour before boarding time on this same channel to receive boarding instructions. Station VTS.
VESSEL: Okay. Copy that. I will call pilot on the same channel half hour before pilot boarding position. Copied. Thank you.
VTS: Yes. Thank you. And now Vessel on the way to PlaceName. Just now, they are north of the PlaceName lighthouse.
VESSEL: Okay.
```

### Entering_VTS_area — Exchange 62

**3 turns** (2 vessel / 1 VTS) · purpose: entering vts area · source row 920

```
VESSEL: Station VTS. Vessel. Good day. Passing PlaceName 3 bound for PlaceName PlaceName with PEC number xxxxxxxx.
VTS: Vessel. Station VTS. Good day. Entering area. Destination PlaceName and PEC number xxxxxxx. And traffic information: Vessel outbound.
VESSEL: Vessel outbound. Thank you.
```

### Entering_VTS_area — Exchange 63

**7 turns** (4 vessel / 3 VTS) · purpose: entering vts area · source row 935

```
VESSEL: Station VTS. Station VTS. Motor vessel Vessel. Vessel calling you.
VTS: Vessel. Good afternoon. Station VTS.
VESSEL: Yes. Good afternoon, sir. Entering your zone. My ETA to pilot station PlaceName Pilots 1700 local time.
VTS: Vessel. Entering area. ETA pilot boarding position 1700 local time. And pilot confirmed on arrival 1700 local time. Please call directly pilot boat 30 minutes before your boarding time for the boarding arrangements.
VESSEL: Okay. Before 30 minutes. The same channel 67?
VTS: Yes. That's correct.
VESSEL: Okay. Copy that. Thank you. Six seven one six. 30 minutes before.
```

### Entering_VTS_area — Exchange 64

**24 turns** (10 vessel / 14 VTS) · purpose: entering vts area · source row 950

```
VESSEL: Station VTS. Station VTS. This is motor vessel Vessel, call sign Papa Bravo Delta Foxtrot. Calling on channel six seven. Over.
VTS: Vessel. Station VTS.
VESSEL: Good afternoon. Passing your area, sir. Heading northeast bound to PlaceName.
VTS: Vessel. Station VTS. Good afternoon. Entering area. Destination PlaceName and question: what is your ETA?
VESSEL: Sir, for the moment, the latest information is we will be dropping anchor at the position 340 degrees, seven miles northwest of (…) light beacon. ETA to the expected pilot (…) I mean anchorage area, sir, is 1730 UTC (…) I mean 1730 local time.
VTS: Vessel. Station VTS. Understood. Proceeding to anchor. Question: where did you receive the anchorage position?
VESSEL: From Agent. Over.
VTS: Vessel. From agent. Standby, I will provide you with anchorage position.
VESSEL: Okay. Copy that, Sir. You will provide the anchorage position, correct?
VTS: Yes. That's correct.
VESSEL: Okay, sir, please provide the anchorage position. I am ready.
VTS: Vessel. Station VTS. Recommended anchorage position six four degrees four zero decimal five minutes north 024 degrees zero seven decimal five minutes east.
VTS: Vessel. Station VTS.
VTS: Vessel. Station VTS.
VTS: Vessel. Station VTS.
VTS: Vessel. Station VTS.
VTS: Vessel. Station VTS.
VESSEL: Station VTS. This is Vessel.
VTS: Vessel. Station VTS. Recommended anchorage position six four degrees four zero decimal five minutes north 024 degrees zero seven decimal five minutes east.
VESSEL: I thought your message was cut off. Can you please repeat the position, sir?
VTS: Recommended anchorage position six four degrees four zero decimal five minutes north 024 degrees zero seven decimal five minutes east.
VESSEL: Copied, sir. I will repeat the position: six four degrees four zero decimal five minutes north 024 degrees zero seven decimal five minutes east.
VTS: Yes, that's correct. And once you are in the position, contact Station VTS before dropping your anchor to double check the position.
VESSEL: Copy that, Sir, thank you so much. We'll contact Station VTS before dropping anchor.
```

### Entering_VTS_area — Exchange 65

**4 turns** (2 vessel / 2 VTS) · purpose: entering vts area · source row 979

```
VESSEL: Station VTS. Station VTS. Motor vessel Vessel. Over.
VTS: Vessel. Station VTS.
VESSEL: Good afternoon. Vessel is entering your monitoring area. Over.
VTS: Vessel. Station VTS. Good afternoon. Entering area.
```

### Entering_VTS_area — Exchange 66

**4 turns** (2 vessel / 2 VTS) · purpose: entering vts area · source row 994

```
VESSEL: Station VTS. Station VTS. Motor vessel Vessel. Over.
VTS: Vessel. Station VTS.
VESSEL: Vessel enters the PlaceName road.
VTS: Vessel at anchor position. Station VTS.
```

### Entering_VTS_area — Exchange 67

**5 turns** (3 vessel / 2 VTS) · purpose: entering vts area · source row 1009

```
VESSEL: Station VTS. Station VTS. Motor vessel Vessel calling you.
VTS: Vessel. Station VTS. Good evening.
VESSEL: Uh, good evening. Vessel calling you, passing reporting position line this time.
VTS: Okay, thanks. Good watch.
VESSEL: Okay. Thank you.
```

### Entering_VTS_area — Exchange 68

**7 turns** (4 vessel / 3 VTS) · purpose: entering vts area · source row 1024

```
VESSEL: Station VTS. Station VTS. Motor vessel Vessel, call sign Victor two Vessel Quebec Seven. Over.
VTS: Vessel. Station VTS. Good morning.
VESSEL: Good morning, sir. Entering your monitoring area. Destination PlaceName. Maximum draft 3.1. And ETA to pilot boarding position 0500 local time. Over.
VTS: Vessel. Entering area. Bound for PlaceName. Well, it seems that the earliest time when you can get the pilot is 0515. And, later on, contact pilot boat half an hour before pilot boarding position.
VESSEL: Okay. Pilot boarding time 0515 and half an hour before contact pilot channel 6 7 or 1 6?
VTS: 67.
VESSEL: Okay. Six seven. Thank you. Sir.
```

### Entering_VTS_area — Exchange 69

**5 turns** (3 vessel / 2 VTS) · purpose: entering vts area · source row 1039

```
VESSEL: Station VTS. Motor tanker Vessel. Good morning.
VTS: Vessel. Station VTS. Good morning.
VESSEL: Station VTS. Vessel. Good morning sir. Passing reporting line. Entering your monitoring area. Destination PlaceName. Over.
VTS: You're entering the area, bound for PlaceName. You will get the pilot at 6:00 and contact pilot boat. Half an hour before on this same channel.
VESSEL: Roger that. Pilot boarding time 0600. And I will call again half an hour on the same channel.
```

### Entering_VTS_area — Exchange 70

**5 turns** (3 vessel / 2 VTS) · purpose: entering vts area · source row 1054

```
VESSEL: Station VTS. Station VTS. Vessel.
VTS: Vessel. Station VTS. Good morning.
VESSEL: Good morning, Sir. Vessel entering your monitoring area.
VTS: Entering area. Later on, contact pilot boat on this same channel, half an hour before pilot boarding position.
VESSEL: Copied. Contact with pilot half an hour before pilot station. Copied.
```

### Entering_VTS_area — Exchange 71

**5 turns** (3 vessel / 2 VTS) · purpose: entering vts area · source row 1069

```
VESSEL: Station VTS. Station VTS. Motor vessel Vessel.
VTS: Vessel. Station VTS. Good morning.
VESSEL: Station VTS. Good morning. Motor vessel Vessel entering area, bound for PlaceName.
VTS: Vessel entering area. Information: Vessel departing in 15 minutes, 0715.
VESSEL: Understood. Vessel departing 0715. Standing by six seven.
```

### Entering_VTS_area — Exchange 72

**8 turns** (4 vessel / 4 VTS) · purpose: entering vts area · source row 1084

```
VESSEL: Station VTS. Vessel.
VTS: Vessel. Station VTS. Good afternoon.
VTS: Vessel. Entering the area, bound for PlaceName. Your berth is occupied. So your plan is to drop your anchor later on.
VESSEL: Yes. We are planning to drop our anchor and with your permission we could drop anchor outside the fairway. 6.23 nautical miles northeast of (…).
VTS: Vessel. The bridge can repeat anchoring position?
VESSEL: We plan to drop anchor 6.23 miles nautical miles northeast of (…).
VTS: Okay. That position should be fine. Please give us a call before you drop your anchor and we will check the position again. Station VTS.
VESSEL: Okay. Standing by six seven and one six.
```

### Entering_VTS_area — Exchange 73

**6 turns** (3 vessel / 3 VTS) · purpose: entering vts area · source row 1099

```
VESSEL: Station VTS. Station VTS. Vessel.
VTS: Vessel. Station VTS. Good evening.
VESSEL: Station VTS. Vessel. Good evening, sir. Entering your monitoring area. ETA to the pilot station 2000.
VTS: Vessel. Entering the monitoring area, bound for PlaceName. Pilot on arrival at PlaceName south 2000 local time. You can call PlaceName Pilots half an hour before pilot boarding position, on the same channel for boarding arrangements. Station VTS.
VESSEL: Station VTS. Understood. Half hour before I will call PlaceName Pilots on the same channel. Watch on channel 67 16. Good watch for you.
VTS: That's good ones. That'll be good.
```

### Entering_VTS_area — Exchange 74

**7 turns** (4 vessel / 3 VTS) · purpose: entering vts area · source row 1114

```
VESSEL: Station VTS. Station VTS. Motor vessel Vessel.
VTS: Vessel. Station VTS.
VESSEL: Good evening. Vessel passing reporting point now.
VTS: Vessel inbound for PlaceName south and entering the area. And I can see that you have pilot ordered for 0100 local time. So, please call the pilot 30 minutes before pilot boarding time for boarding arrangements. Call on this same channel, six seven. Station VTS.
VESSEL: Okay. Information received. Thank you. We will call pilot three zero minutes before pilot station.
VTS: Yes. That's correct. Thank you.
VESSEL: Thank you.
```

### Entering_VTS_area — Exchange 75

**5 turns** (3 vessel / 2 VTS) · purpose: entering vts area · source row 1129

```
VESSEL: Station VTS. Station VTS. Motor tanker Vessel. Vessel. Call sign Papa Vessel X-ray Whisky, calling on channel six seven. Over.
VTS: Vessel. Station VTS.
VESSEL: Yes, Madam. Good morning. I'm passing reporting line bound to PlaceName, Finland. Over.
VTS: Vessel. Okay. Thank you for your information. Welcome.
VESSEL: Thank you.
```

### Entering_VTS_area — Exchange 76

**5 turns** (3 vessel / 2 VTS) · purpose: entering vts area · source row 1144

```
VESSEL: Station VTS. Motor vessel Vessel. How do you read me? Over.
VTS: Vessel. Station VTS.
VESSEL: Yes. Good morning. Entering your area. No dangerous cargo. Ten persons onboard.
VTS: Vessel. Good morning. Thank you for your information. Welcome.
VESSEL: Good watch.
```

### Entering_VTS_area — Exchange 77

**4 turns** (2 vessel / 2 VTS) · purpose: entering vts area · source row 1159

```
VESSEL: Station VTS. Vessel.
VTS: Vessel. Station VTS.
VESSEL: Station VTS. Vessel. Good morning. Entering area close to PlaceName1, bound for PlaceName. PEC number xxxxxxx. And, for your information, in PlaceName North we are picking up examinator for the pilot test.
VTS: Vessel. Okay. Thank you for your information. Welcome.
```

### Entering_VTS_area — Exchange 78

**10 turns** (5 vessel / 5 VTS) · purpose: entering vts area · source row 1174

```
VESSEL: Station VTS. Station VTS. Motor vessel Vessel, call sign Victor two Vessel Papa three.
VTS: Vessel. Station VTS.
VESSEL: Yes. Good morning, Madam. This is motor vessel Vessel. We are passing your reporting line.
VTS: Vessel. Okay. And where are you going to?
VESSEL: I'm going to Vaasa. Last port of call, Norrköping.
VTS: Vessel. Okay. You should call West coast VTS.
VESSEL: Uh, please repeat.
VTS: You should call West Coast VTS.
VESSEL: Well understood. West coast VTS.
VTS: Yes.
```

### Entering_VTS_area — Exchange 79

**5 turns** (3 vessel / 2 VTS) · purpose: entering vts area · source row 1189

```
VESSEL: Station VTS. Vessel.
VTS: Vessel. Station VTS.
VESSEL: Yes. Good morning to you, sir. Vessel. In a few minutes, we will enter your monitoring area. Destination is PlaceName.
VTS: Vessel. That's well understood. Entering the area, bound for PlaceName. Pilotage on arrival. For the boarding arrangements, call PlaceName Pilots on this same channel, half an hour, three zero minutes, before PlaceName north pilot boarding position.
VESSEL: Thank you. I will call the pilot on the same channel 30 minutes before arrival. Thank you.
```

### Entering_VTS_area — Exchange 80

**4 turns** (2 vessel / 2 VTS) · purpose: entering vts area · source row 1204

```
VESSEL: Station VTS. Vessel.
VTS: Vessel. Station VTS.
VESSEL: Yes. Good morning. Good day. We are arriving in the monitoring area, bound for PlaceName.
VTS: Entering the area. Bound for PlaceName. Station VTS.
```

### Entering_VTS_area — Exchange 81

**6 turns** (3 vessel / 3 VTS) · purpose: entering vts area · source row 1219

```
VESSEL: Station VTS. Motor tanker Vessel. Call sign Lima Alpha Kilo November Six.
VTS: Vessel. Station VTS.
VESSEL: Station VTS. Motor tanker Vessel. Entering your monitoring line. Destination for PlaceName, Finland.
VTS: Vessel entering the area, bound for PlaceName. That's well understood. Pilotage on arrival and for the boarding arrangements, call PlaceName pilots on the same channel half an hour, three zero minutes, before pilot boarding position.
VESSEL: Okay, 30 minutes before, call the pilot station on the same channel. Thank you so much for your information.
VTS: That's correct. Welcome.
```

### Entering_VTS_area — Exchange 82

**5 turns** (3 vessel / 2 VTS) · purpose: entering vts area · source row 1234

```
VESSEL: Station VTS. Station VTS. Motor tanker Vessel. Vessel, calling on channel six seven. Over.
VTS: Vessel. Station VTS. Good afternoon.
VESSEL: Yes, sir. Good afternoon. I'm passing reporting line bound to PlaceName South Pilot station. My ETA 1730.
VTS: Vessel. Entering area, bound for PlaceName southern pilot boarding station. Pilot boarding time 1730 local time, and contact the pilots half an hour before boarding to receive boarding instructions on the same channel. Station VTS.
VESSEL: Copy that, Sir. Thank you.
```

### Entering_VTS_area — Exchange 83

**7 turns** (4 vessel / 3 VTS) · purpose: entering vts area · source row 1249

```
VESSEL: Station VTS. Motor vessel Vessel. How do you read me? Over.
VTS: Vessel. Station VTS.
VESSEL: Good afternoon, sir. Entering area. No dangerous cargo. Ten persons on board. Which side to prepare a pilot ladder?
VTS: Okay. Vessel entering the area. That's well understood. Pilot is on arrival. And for the pilot boarding arrangements, call PlaceName pilots on the same channel. Half an hour, 30 minutes, before boarding, please.
VESSEL: Okay. Pilot call three zero on this channel.
VTS: Yes. Three zero minutes before pilot boarding position. On this same channel.
VESSEL: Three zero minutes. Okay.
```

### Entering_VTS_area — Exchange 84

**9 turns** (5 vessel / 4 VTS) · purpose: entering vts area · source row 1264

```
VESSEL: Station VTS. Station VTS. Vessel. Good morning.
VTS: Vessel. Station VTS.
VESSEL: Approaching your monitoring area. Destination PlaceName. Over.
VTS: Entering the area and destination PlaceName. And what's your ETA to the pilot?
VESSEL: ETA to the pilot station around 1630, 1630 local time. Over.
VTS: 1630 local time. Okay. And please update your ETA to Finpilot. You can do it by telephone or email.
VESSEL: I will do it by email shortly.
VTS: That’s very good. And, later on, you can call the pilot boat about half an hour before on this same channel for boarding arrangements.
VESSEL: Okay. Call the pilot boat, same channel, 30 minutes before. Thank you.
```

### Entering_VTS_area — Exchange 85

**5 turns** (3 vessel / 2 VTS) · purpose: entering vts area · source row 1279

```
VESSEL: Station VTS. Vessel.
VTS: Vessel. Station VTS.
VESSEL: Yes. Good evening. Vessel is entering your VTS area. Bound for PlaceName SL1. PEC number xxxxxxxxx and ETA PlaceName Pilot Station 2305 local time.
VTS: All copied. Welcome to the area. Thank you. Station VTS.
VESSEL: Thank you.
```

### Entering_VTS_area — Exchange 86

**7 turns** (4 vessel / 3 VTS) · purpose: entering vts area · source row 1294

```
VESSEL: Station VTS. Station VTS. Vessel.
VTS: Vessel. Station VTS. Good morning.
VESSEL: Yes. Good morning, sir. Entering your VTS area. Bound for PlaceName. Over.
VTS: Vessel. Pilotage confirmed 6:00 local time. Proceed and when you have roughly half an hour to go, please call PlaceName pilots. And the pilots will give you boarding instructions. This same channel.
VESSEL: Okay. When you have an hour to the pilot station, call PlaceName pilots on this channel for the pilot boarding arrangements.
VTS: Yeah. Correction: half an hour, 30 minutes before.
VESSEL: 30 minutes. Thank you.
```

### Entering_VTS_area — Exchange 87

**5 turns** (3 vessel / 2 VTS) · purpose: entering vts area · source row 1309

```
VESSEL: Station VTS. Station VTS. Motor vessel Vessel, call sign Oscar Zulu 2219.
VTS: Vessel. Station VTS. Good morning.
VESSEL: Station VTS. Motor vessel Vessel. Good morning. Entering your VTS area.
VTS: Okay. Very well. Entering the area. Proceed to pilot ground 8:00. And when you have roughly half an hour to go to the pilot boarding ground, please call PlaceName pilots on this same channel. And the pilots will give you boarding instructions.
VESSEL: Station VTS. Motor vessel Vessel. Copy that. Pilot at 8:00. And call the pilot on this channel, about half an hour. Thank you.
```

### Entering_VTS_area — Exchange 88

**7 turns** (4 vessel / 3 VTS) · purpose: entering vts area · source row 1324

```
VESSEL: Station VTS. Station VTS. Motor vessel Vessel.
VTS: Vessel. Station VTS. Good morning.
VESSEL: Good morning, Sir. Motor vessel Vessel.
VTS: Vessel. Station VTS. Welcome to the area. Pilotage confirmed 0820 local time at PlaceName north. Proceed, and when you have roughly half an hour to go, 30 minutes, please call PlaceName Pilots on this channel and the pilots will give you the boarding instructions.
VESSEL: Confirm call the pilots, please.
VTS: Half an hour, 30 minutes before arrival to the pilot boarding ground, please call the pilots on this channel and the pilots will give you boarding instructions.
VESSEL: Okay. Thank you very much. Thank you very much. Standby on channel six seven.
```

### Entering_VTS_area — Exchange 89

**6 turns** (3 vessel / 3 VTS) · purpose: entering vts area · source row 1339

```
VESSEL: Station VTS. Station VTS. This is motor tanker Vessel calling on 67. Over.
VTS: Vessel. Station VTS. Good morning.
VESSEL: Station VTS. This is Vessel. We are now entering your monitoring area, bound for PlaceName North Pilot. Over.
VTS: Vessel entering VTS area and taking pilot at PlaceName North. And you will get your pilot from outbound vessel Vessel scheduled to depart in about half an hour. So keep clear of the pilot boarding position until the pilot has disembarked the outbound vessel Vessel. You can call the pilots for boarding arrangements with the same channel about 30 minutes before arriving. Station VTS.
VESSEL: Okay. Copy that. We will keep clear with the PlaceName North pilots. And expecting to be there around 0930. Over.
VTS: 0930 approximately. That's message received. Station VTS.
```

## Traffic info

### Traffic_info — Exchange 1

**4 turns** (2 vessel / 2 VTS) · purpose: traffic info · source row 2

```
VESSEL: Station VTS, good morning.
VTS: Good morning sir. For your information, dredging operations are still enforced in (…) harbour area. And I suppose you are going to PlaceName. But anyway, when you're in the basin. Three knots. Maximum speed.
VESSEL: Three knots. Maximum speed. Over.
VTS: Thank you.
```

### Traffic_info — Exchange 2

**4 turns** (2 vessel / 2 VTS) · purpose: traffic info · source row 17

```
VTS: Vessel. Station VTS.
VESSEL: Station VTS. Vessel.
VTS: Vessel. Station VTS. Traffic information: there is Vessel coming via the inner fairway from PlaceName towards PlaceName.
VESSEL: OK. Thank you. Vessel coming.
```

### Traffic_info — Exchange 3

**5 turns** (2 vessel / 3 VTS) · purpose: traffic info · source row 32

```
VTS: Vessel. Station VTS.
VESSEL: Yes, Vessel replying.
VTS: Vessel. Traffic information: there is Vessel, they are coming from PlaceName PlaceName and outbound with pilots and for the moment passing (…) and they are soon coming to PlaceName number three.
VESSEL: Yes. Okay. That is received. Thank you.
VTS: Thank you. Station VTS.
```

### Traffic_info — Exchange 4

**4 turns** (2 vessel / 2 VTS) · purpose: traffic info · source row 47

```
VTS: Vessel. Station VTS.
VESSEL: Vessel replying.
VTS: Yes. Good afternoon. Information: one outbound vessel from PlaceName PlaceName, Vessel.
VESSEL: Vessel outbound from PlaceName. Thank you very much.
```

### Traffic_info — Exchange 5

**4 turns** (2 vessel / 2 VTS) · purpose: traffic info · source row 62

```
VTS: Vessel. Station VTS.
VESSEL: Vessel replying.
VTS: Vessel. Station VTS. You will get your pilot from outbound vessel named Vessel. So you can slow down and wait until Vessel is clear from the fairway.
VESSEL: Yes. Understood. Pilot told me earlier. Thank you.
```

### Traffic_info — Exchange 6

**4 turns** (2 vessel / 2 VTS) · purpose: traffic info · source row 77

```
VTS: Vessel. Station VTS.
VESSEL: Station VTS. Vessel.
VTS: Yes. Good evening. Traffic information: Vessel inbound to PlaceName. It is likely you will meet at (…).
VESSEL: OK. Copy that. Vessel inbound. Thank you.
```

### Traffic_info — Exchange 7

**4 turns** (2 vessel / 2 VTS) · purpose: traffic info · source row 92

```
VTS: Vessel. Station VTS.
VESSEL: Station VTS. Vessel.
VTS: Vessel. Station VTS. Information: Vessel has one hour and 35 minutes to the southern breakwater. So inward bound.
VESSEL: Thank you for information.
```

### Traffic_info — Exchange 8

**4 turns** (2 vessel / 2 VTS) · purpose: traffic info · source row 106

```
VTS: Vessel. Station VTS.
VESSEL: Vessel.
VTS: Vessel, Vessel has around half an hour to the harbour basin.
VESSEL: Okay. That's clear.
```

### Traffic_info — Exchange 9

**4 turns** (2 vessel / 2 VTS) · purpose: traffic info · source row 120

```
VTS: Vessel. Station VTS.
VESSEL: Vessel.
VTS: Yes. Information: Vessel will change departure and move to SL one in about 15 minutes.
VESSEL: Okay. Thank you for your information.
```

### Traffic_info — Exchange 10

**9 turns** (4 vessel / 5 VTS) · purpose: traffic info · source row 134

```
VTS: Vessel. Vessel. Station VTS.
VTS: Vessel. Vessel. Station VTS.
VESSEL: Yes. Station VTS. Vessel. Good afternoon.
VTS: Yes, Vessel. Station VTS. Good afternoon. Information: the vessel (…) that is currently at anchor, will pick up the pilot at PlaceName lighthouse around 1830 local time.
VESSEL: 1830. Understood. That is copied. We will see what time we will be there. We will be also pretty similar time there. But we will see. We get closer and we will be safe.
VTS: Yes. And they are heading to the (…).
VESSEL: Okay. And PEC holder will be on the bridge by PlaceName Lighthouse. PEC number (…).
VTS: Yes, Vessel. That's well noted. Thank you.
VESSEL: Thank you. Good watch.
```

### Traffic_info — Exchange 11

**6 turns** (3 vessel / 3 VTS) · purpose: traffic info · source row 148

```
VTS: Vessel. Station VTS.
VESSEL: Station VTS. Vessel.
VTS: Yes. Information: Vessel will leave (…) in about 20 minutes from now.
VESSEL: Yeah, that is well copied. I am ready for that. I will wait before I enter the (…) fairway. I will wait outside, let them out, and then I go in.
VTS: All right, that's fine. Thank you.
VESSEL: Thank you. Good watch.
```

### Traffic_info — Exchange 12

**2 turns** (1 vessel / 1 VTS) · purpose: traffic info · source row 162

```
VTS: Vessel. Traffic information: Vessel oncoming meeting after 20 minutes. Station VTS.
VESSEL: Station VTS. Vessel. Copy Vessel inbound.
```

### Traffic_info — Exchange 13

**6 turns** (3 vessel / 3 VTS) · purpose: traffic info · source row 176

```
VTS: Vessel. Station VTS.
VESSEL: Vessel replying.
VTS: For your information, the next departure vessel is Vessel, in about 15-20 minutes from now.
VESSEL: Noted. We will be in standby on the work site until departure.
VTS: Okay. Thank you.
VESSEL: Thank you.
```

### Traffic_info — Exchange 14

**4 turns** (2 vessel / 2 VTS) · purpose: traffic info · source row 190

```
VTS: Vessel. Station VTS.
VESSEL: Station VTS. Vessel. Good evening.
VTS: Vessel. Good evening. Information: Vessel departing PlaceName. Station VTS.
VESSEL: Vessel departing PlaceName. Okay. Thank you.
```

