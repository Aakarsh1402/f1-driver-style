# E21: readable per-pair differences at single corners

Full data. Per (pair-season, race, zone): the A − B difference of the mean over clean R laps, ± its standard error, with Welch's t; >= 10 laps a driver. Corner numbers from the circuit metadata where FastF1 has them. Top 10 by |t| per feature; every row is in `E21_differences.csv`.

Braking: a zone where either driver's median onset is beyond 200 m is left out of the ranking (215 cells, `merged_run` in the CSV). There the last braking run reaches back into the previous corner (chicanes, close pairs of corners), so the onset measures whether a driver releases the brake between the two, not where braking starts; typical onsets are ~125 m (Appendix G4). The onset is the start of the last continuous braking run before the apex, and FastF1's brake channel is on/off, so a light early touch that runs into the main braking counts as the start.

30,944 (pair-season, race, zone, feature) cells; |t| > 3 in 27%.

## brake_onset_m

1. ERI starts braking 144.9 ± 2.9 m earlier than LEC into Baku T6 (2018, n = 48 laps, t = 50.2)
2. SIR starts braking 123.9 ± 4.4 m earlier than STR into Singapore T19 (2018, n = 45 laps, t = 28.2)
3. DEV starts braking 145.3 ± 5.8 m later than TSU into Jeddah T2 (2023, n = 88 laps, t = -25.2)
4. ALO starts braking 169.6 ± 7.6 m earlier than OCO into Monza T2 (2021, n = 83 laps, t = 22.3)
5. GAS starts braking 138.2 ± 7.2 m earlier than TSU into Zandvoort T12 (2022, n = 86 laps, t = 19.1)
6. COL starts braking 144.8 ± 7.6 m later than GAS into Zandvoort T12 (2025, n = 89 laps, t = -19.1)
7. HUL starts braking 131.2 ± 7.4 m later than RIC into Monaco T11 (2019, n = 85 laps, t = -17.7)
8. GAS starts braking 128.8 ± 7.4 m earlier than VER into Monaco T11 (2019, n = 125 laps, t = 17.5)
9. RIC starts braking 58.9 ± 3.5 m later than VER into Monaco T19 (2018, n = 106 laps, t = -16.9)
10. COL starts braking 135.6 ± 8.3 m later than GAS into Las Vegas T8 (2025, n = 84 laps, t = -16.4)

## v_apex

1. PER carries 7.5 ± 0.3 km/h less apex speed than VER through Singapore T11 (2024, n = 117 laps, t = -26.8)
2. ALO carries 11.8 ± 0.5 km/h more apex speed than VAN through Singapore T19 (2018, n = 84 laps, t = 23.4)
3. TSU carries 9.7 ± 0.4 km/h less apex speed than VER through Yas Island T16 (2025, n = 110 laps, t = -22.0)
4. PER carries 9.2 ± 0.4 km/h less apex speed than VER through Zandvoort T1 (2024, n = 138 laps, t = -20.5)
5. LEC carries 27.1 ± 1.4 km/h more apex speed than SAI through Spa-Francorchamps T10 (2023, n = 47 laps, t = 19.9)
6. NOR carries 11.5 ± 0.6 km/h more apex speed than RIC through Imola T12 (2022, n = 69 laps, t = 19.6)
7. ALO carries 6.8 ± 0.4 km/h more apex speed than OCO through Baku T6 (2022, n = 84 laps, t = 18.9)
8. ALB carries 13.9 ± 0.7 km/h more apex speed than SAR through Imola T6 (2024, n = 96 laps, t = 18.8)
9. PER carries 4.6 ± 0.3 km/h less apex speed than VER through Singapore T8 (2024, n = 117 laps, t = -18.4)
10. RIC carries 15.8 ± 0.9 km/h more apex speed than VER through Monaco T19 (2018, n = 106 laps, t = 18.3)

## thr_on_m

1. GAS is back on the throttle 8.9 ± 0.7 m earlier than VER out of Sakhir T8 (2019, n = 83 laps, t = -13.0)
2. RAI is back on the throttle 5.3 ± 0.5 m later than VET out of Monaco T6 (2018, n = 110 laps, t = 11.1)
3. PER is back on the throttle 6.7 ± 0.7 m earlier than VER out of Suzuka T11 (2024, n = 90 laps, t = -9.5)
4. ALB is back on the throttle 10.5 ± 1.2 m earlier than SAR out of Budapest T2 (2023, n = 107 laps, t = -8.6)
5. TSU is back on the throttle 4.9 ± 0.6 m earlier than VER out of Sakhir T8 (2025, n = 98 laps, t = -8.0)
6. ALB is back on the throttle 5.3 ± 0.7 m later than VER out of Spa-Francorchamps T19 (2020, n = 75 laps, t = 8.0)
7. MAZ is back on the throttle 10.2 ± 1.3 m earlier than MSC out of Le Castellet T5 (2021, n = 88 laps, t = -7.9)
8. GAS is back on the throttle 3.2 ± 0.4 m earlier than TSU out of Monaco T6 (2021, n = 117 laps, t = -7.9)
9. ALB is back on the throttle 3.4 ± 0.4 m earlier than COL out of Singapore T8 (2024, n = 68 laps, t = -7.8)
10. ALB is back on the throttle 5.9 ± 0.8 m earlier than SAR out of Budapest T1 (2023, n = 107 laps, t = -7.8)

