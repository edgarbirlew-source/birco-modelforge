# F-350 identity (R1 input), 2026-11-02

VIN supplied by Edgar: `1FT8W3DT2DEA15681`. Edgar supplied the VIN, but no door-jamb label photo has been seen yet.

| Pos | Value | Decode | Basis |
|---|---|---|---|
| 1-3 | 1FT | Ford Motor Co., USA, truck | Standard WMI |
| 4 | 8 | GVWR / brake class | Ford pattern, not decoded here |
| 5-7 | W3D | F-350 Super Duty, **crew cab, DRW, 4x4** | Dealer listings with the same pattern 1FT8W3DT…DE say "F-350 DRW" and "Crew Cab DRW 4WD" (see sources). The official NHTSA vPIC lookup was blocked from this sandbox. |
| 8 | T | 6.7 L V8 diesel (Power Stroke) | Pattern decodes (truevin, carsbat) |
| 9 | 2 | Check digit | **Recomputed: 2. The VIN is valid.** |
| 10 | D | **Model year 2013** | Standard year code. Agrees with the pattern decodes. |
| 11 | E | Assembly plant | Ford code E (Kentucky Truck). Not independently confirmed. |
| 12-17 | A15681 | Serial | — |

Result:
- The 2013 model year is now confirmed by the VIN. It was assumed before.
- Crew cab, DRW, 4x4 and 6.7 L diesel are well supported, but each is still **pending one confirmation**: the door-jamb label or an NHTSA vPIC decode run by Edgar.
- Trim, box length and wheelbase are not encoded in the VIN.

Consequences for the vehicle model:
- The blueprint context (6.76 m long, AI-rendered sheet) must be re-checked against 2013 crew-cab DRW OEM dimensions. That work is task R1.
- The rear fenders on a DRW truck are dually bed fenders, so they are a different component.
- `fender_FL` is the front fender. Whether SRW and DRW front fenders share a part number is still to be checked against Ford parts data. Do not assume they do.
- Fender accuracy is still **unverified** until F1-F6 are measured.

Sources:
- [truevin 1FT8W3DT2DE pattern](https://truevin.com/vin/ford/f-350-super-duty/2013/1FT8W3DT2DE)
- [carsbat 1FT8W3DT4DEA12412](https://carsbat.com/en/detail/1ft8w3dt4dea12412-effl7f/)
- [Jim Click 1FT8W3DT4DEA04102 "F-350 DRW King Ranch"](https://www.jimclick.com/used-Tucson-2013-Ford-Super+Duty+F+350+DRW-King+Ranch-1FT8W3DT4DEA04102)
- [Denton Ford 1FT8W3DT2DEA02364 "F-350 DRW Lariat"](https://www.dentonford.com/used-Denton+MD-2013-Ford-Super+Duty+F+350+DRW-Lariat-1FT8W3DT2DEA02364)
- [Ken Garff 2013 F-350 Crew Cab DRW 4WD](https://commercial.kengarff.com/work-truck/2013-ford-f-350-crew-cab-drw-4wd-pickup-17441768)
