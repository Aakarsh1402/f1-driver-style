# E21: readable per-pair differences at single corners

Pilot subset. Per (pair-season, race, zone): the A − B difference of the mean over clean R laps, ± its standard error, with Welch's t; >= 10 laps a driver. Corner numbers from the circuit metadata where FastF1 has them. Top 10 by |t| per feature; every row is in `E21_differences.csv`.

Braking: a zone where either driver's median onset is beyond 200 m is left out of the ranking (83 cells, `merged_run` in the CSV). There the last braking run reaches back into the previous corner (chicanes, close pairs of corners), so the onset measures whether a driver releases the brake between the two, not where braking starts; typical onsets are ~125 m (Appendix G4). The onset is the start of the last continuous braking run before the apex, and FastF1's brake channel is on/off, so a light early touch that runs into the main braking counts as the start.

10,006 (pair-season, race, zone, feature) cells; |t| > 3 in 25%.

## brake_onset_m

1. DEV starts braking 145.3 ± 5.8 m later than TSU into Jeddah T2 (2023, n = 88 laps, t = -25.2)
2. DOO starts braking 33.9 ± 2.2 m earlier than GAS into Sakhir T10 (2025, n = 96 laps, t = 15.6)
3. GAS starts braking 137.1 ± 9.1 m earlier than OCO into Zandvoort T12 (2023, n = 71 laps, t = 15.1)
4. GAS starts braking 150.4 ± 10.0 m earlier than OCO into Monza T2 (2023, n = 80 laps, t = 15.0)
5. HAM starts braking 48.6 ± 3.7 m earlier than LEC into Imola T13 (2025, n = 98 laps, t = 13.3)
6. PER starts braking 17.8 ± 1.5 m earlier than VER into Budapest T6 (2023, n = 125 laps, t = 11.5)
7. BOT starts braking 12.9 ± 1.2 m earlier than ZHO into Singapore T11 (2024, n = 108 laps, t = 10.6)
8. NOR starts braking 45.8 ± 4.4 m later than PIA into Imola T13 (2025, n = 99 laps, t = -10.4)
9. PER starts braking 16.3 ± 1.6 m earlier than VER into Budapest T6 (2024, n = 121 laps, t = 10.3)
10. BOR starts braking 91.2 ± 9.1 m earlier than HUL into Imola T15 (2025, n = 95 laps, t = 10.0)

## v_apex

1. PER carries 7.5 ± 0.3 km/h less apex speed than VER through Singapore T11 (2024, n = 117 laps, t = -26.8)
2. PER carries 9.2 ± 0.4 km/h less apex speed than VER through Zandvoort T1 (2024, n = 138 laps, t = -20.5)
3. LEC carries 27.1 ± 1.4 km/h more apex speed than SAI through Spa-Francorchamps T10 (2023, n = 47 laps, t = 19.9)
4. PER carries 4.6 ± 0.3 km/h less apex speed than VER through Singapore T8 (2024, n = 117 laps, t = -18.4)
5. TSU carries 8.5 ± 0.5 km/h less apex speed than VER through Montréal T8 (2025, n = 118 laps, t = -18.3)
6. TSU carries 13.5 ± 0.8 km/h less apex speed than VER through Montréal T14 (2025, n = 118 laps, t = -18.0)
7. PER carries 7.2 ± 0.4 km/h less apex speed than VER through Singapore T16 (2024, n = 117 laps, t = -17.9)
8. PER carries 6.5 ± 0.4 km/h less apex speed than VER through Singapore T3 (2024, n = 117 laps, t = -17.5)
9. HAD carries 9.1 ± 0.5 km/h more apex speed than LAW through Miami T15 (2025, n = 76 laps, t = 17.5)
10. PER carries 12.7 ± 0.7 km/h less apex speed than VER through Lusail T1 (2024, n = 71 laps, t = -17.3)

## thr_on_m

1. PER is back on the throttle 6.7 ± 0.7 m earlier than VER out of Suzuka T11 (2024, n = 90 laps, t = -9.5)
2. ALB is back on the throttle 10.5 ± 1.2 m earlier than SAR out of Budapest T2 (2023, n = 107 laps, t = -8.6)
3. TSU is back on the throttle 4.9 ± 0.6 m earlier than VER out of Sakhir T8 (2025, n = 98 laps, t = -8.0)
4. ALB is back on the throttle 3.4 ± 0.4 m earlier than COL out of Singapore T8 (2024, n = 68 laps, t = -7.8)
5. ALB is back on the throttle 5.9 ± 0.8 m earlier than SAR out of Budapest T1 (2023, n = 107 laps, t = -7.8)
6. HUL is back on the throttle 5.3 ± 0.7 m earlier than MAG out of Monaco T6 (2023, n = 85 laps, t = -7.5)
7. HUL is back on the throttle 3.2 ± 0.4 m earlier than MAG out of Suzuka T11 (2024, n = 85 laps, t = -7.5)
8. PER is back on the throttle 4.2 ± 0.6 m earlier than VER out of Monaco T18 (2023, n = 86 laps, t = -7.4)
9. ALB is back on the throttle 5.0 ± 0.7 m later than SAR out of Monaco T6 (2023, n = 77 laps, t = 7.0)
10. ALO is back on the throttle 4.1 ± 0.6 m later than STR out of Austin T11 (2023, n = 92 laps, t = 6.6)

