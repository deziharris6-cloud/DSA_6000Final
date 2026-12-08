# Traffic Volume and Crash Risk in Detroit

DSA 6000 Group Project | December 2026

Team: Dezi Harris, Ilir Biblekaj, Ankith Goutham, Iliyas Haruna

## 1. Introduction

Road crashes cost lives, money and time. Detroit road agencies have limited budgets, so they need to know where and under what conditions to act first.

A raw crash count is a poor guide, because busy roads will always have more crashes. Think of a mobile network. A tower that carries one million calls will drop more calls than a tower that carries ten thousand, but that alone does not make it a worse tower. What matters is the drop rate per call. In the same way, this project asks about crashes per vehicle, not just crashes.

## 2. Research question and hypotheses

**Question:** Does crash risk per vehicle rise with a road's average daily traffic, and do weather and road type change that relationship?

- **H1:** Crash risk per vehicle increases with average daily traffic (AADT).
- **H2:** The increase is steeper in rain, snow or ice.
- **H3:** The relationship differs between freeways and ramps on one side and surface roads on the other.

**Short answer:** H1 is not supported. Busier roads have more crashes but fewer crashes per vehicle-mile. H3 is supported. Surface roads have about 3.5 times the freeway crash rate. H2 is only partly tested. Rain and snow days have more crashes, especially on freeways, but we did not model how weather and traffic volume combine.

## 3. Data sources

| Dataset        | Source                                               | Period       | Records | One row means                |
|----------------|------------------------------------------------------|--------------|---------|------------------------------|
| Crashes        | City of Detroit Traffic Crashes layers, one per year | 2022 to 2024 | 70,731  | One crash                    |
| Weather        | NOAA, Detroit Metro Airport station                  | 2022 to 2024 | 1,096   | One day                      |
| Traffic volume | Traffic volume layers with MDOT segment identifiers  | 2022 to 2024 | 4,324   | One road segment in one year |

Our proposal planned to use 2018 to 2022 crashes. The data we prepared covers 2022 to 2024, so we changed the study period to match.

The traffic volume exports have no road shapes. We took the shapes from yearly GeoJSON files of the same traffic layers. They contain the same segments as the exports (1,458, 1,439 and 1,427), each with a unique ID and the same fields, plus a line shape for each segment. We then matched each crash to a road segment where possible (Section 5.5). The matched file is the main input for the rate and road-type results.

## 4. Data preparation

We prepared all three files with repeatable scripts. Raw files were never edited. Every change is documented, and every quality problem is flagged rather than silently fixed.

- **Crashes:** All dates are valid and cover every day of the period. No duplicate crash IDs were found. All 70,731 crash points fall inside the official Detroit boundary. A small set of 122 points had tiny coordinate differences (under one metre) between two location fields. These were checked, kept and flagged, as were two negative lane values and 566 records where the injury total is larger than the number of occupants.
- **Weather:** The calendar is complete, with 1,096 days and no duplicates. Every value matches NOAA's own records, in inches and degrees Fahrenheit. Fourteen unusual days were flagged and kept.
- **Traffic:** There are no duplicate segment records. AADT is present and positive for every record. Three records whose commercial counts do not add up and 31 tiny negative milepoints in 2023 were flagged and kept.
- **Checks before testing:** every crash ID is unique, every crash date has a weather record, and the matched crash total equals the segment crash total (59,231).

## 5. What the data shows

These results describe the data. They do not account for how much traffic each road carries, so they should not be read as risk rates.

### 5.1 When crashes happen

- The three years are very similar: 23,495 crashes in 2022, 23,676 in 2023 and 23,560 in 2024.
- Crashes peak in the afternoon. The busiest hour is 4 pm (5,539 crashes), followed by 3 pm and 5 pm. The quietest hour is 4 am (1,070 crashes). About 199 crashes have no recorded hour and are left out of this count.
- By month, crashes are highest in May (6,531) and lowest in February (5,069). February is also the shortest month.

### 5.2 How serious the crashes are

- About three in four crashes (74.5 percent, or 52,722) involved property damage only. The other 18,009 involved at least one injury.
- There were 335 crashes with a death (115 in 2022, 122 in 2023 and 98 in 2024), and 354 people died in total.
- 1,409 crashes involved at least one suspected serious injury.
- Contributing factors recorded on the crash report include speeding (6,144 crashes, 8.7 percent), distracted driving (3,208, 4.5 percent) and alcohol (1,659, 2.3 percent). Pedestrians were involved in 1,230 crashes and bicycles in 397.

### 5.3 Crashes and weather (simple averages)

We linked each crash to the weather of its day at Detroit Metro Airport. Across the 1,096 days, Detroit averaged about 65 crashes per day, with a low of 30 and a high of 220.

| Condition                           | Days  | Average crashes per day |
|-------------------------------------|-------|-------------------------|
| No rain                             | 701   | 62.3                    |
| Any rain                            | 395   | 68.5                    |
| No snowfall                         | 1,003 | 63.6                    |
| Any snowfall                        | 93    | 74.2                    |
| Freezing day (low at or below 32 F) | 301   | 62.8                    |
| Not freezing                        | 795   | 65.2                    |

On heavy rain days (0.5 inch or more, 62 days) the average was 73.6, compared with 64.0 on other days.

- On these simple averages, rainy days have about 10 percent more crashes than dry days and snowy days about 17 percent more. These figures are not adjusted for season or weekday, and "any rain" here includes 73 snow days that also had rain. Section 7.2 gives the adjusted figures: 5 percent more on rain days and 28 percent more on snow days.
- Cold alone does not raise crashes. Freezing days actually average slightly fewer.
- The link between daily weather and daily crashes is real but modest. For example, the correlation between snowfall and daily crash count is 0.24.
- Snow days have a lower share of serious crashes, not a higher one. With each day classed as snow, rain or dry (Section 6), 22.1 percent of crashes on snow days involved an injury, against 26.2 percent on rain days and 25.6 percent on dry days. The fatal or serious share was 1.8, 2.2 and 2.6 percent. These differences are statistically significant but very small. Deaths are too few to compare on their own.

Two days stand out as far above the rest: 29 November 2024 (220 crashes) and 22 March 2024 (192 crashes). We kept both in every analysis and did not investigate their causes.

Days with rain may also have fewer cars on the road, so a rise in crash counts is not the same as a rise in risk per vehicle.

### 5.4 Traffic volumes

- Traffic volume is very uneven. The typical (median) segment carries about 4,200 vehicles a day, while the average is higher at 11,400 to 12,100 because a few segments are extremely busy. The busiest segment carries about 178,000 vehicles a day.
- Volumes are stable between years. Median AADT was 4,200 in 2022, 4,141 in 2023 and 4,189 in 2024.
- By road class, the typical segment is busiest on other principal arterials (about 9,200), then other freeways (7,100) and interstates (6,700). Minor arterials carry about 4,300, and collectors under 2,000.
- State trunkline roads carry far more than local roads. In 2024 the median was about 42,800 on trunklines, 5,500 on ramps and 2,900 on non-trunkline roads.
- Most records are two-way roads (2,420), followed by ramps (1,180) and one-way roads (721).

Because volumes are so skewed, the tests in Section 7 use rank-based methods.

### 5.5 Matching crashes to road segments

The matched file keeps all 70,731 crashes and adds the matched road segment, its AADT and a road group (Freeway or Surface Road).

- 59,231 crashes (83.7 percent) were matched to a segment: 82.9 percent in 2022, 83.2 percent in 2023 and 85.1 percent in 2024. The other 11,500 have no segment.
- Matched crashes sit a median of about 0.9 metres from their segment, and none is more than 30 metres away.
- The matched crashes fall on 3,535 of the 4,324 segment records. The other 789 records had no crashes.
- A segment counts as Freeway when its road class name contains "Interstate" or "Freeway". This puts most ramps in the Freeway group: 1,122 of the 1,422 freeway segment-years are ramps. The other 58 ramps sit on surface-road classes. The 36 segment-years with no road class name (2 ramps and 34 ordinary roadways) count as surface roads.
- Freeways hold 16,762 matched crashes and surface roads 42,469. The typical freeway crash happened on a segment carrying about 102,700 vehicles a day, against about 9,000 for surface roads.
- Unmatched crashes are mostly on surface roads, including 7 Mile, 8 Mile, Schaefer, Telegraph and Fenkell. Crashes with road class code 2 matched only 63 percent of the time.
- Injury crashes make up 25.2 percent of matched freeway crashes and 26.9 percent of matched surface road crashes, against 20.4 percent of unmatched crashes. Fatal crashes: 75 on freeways, 214 on surface roads and 46 unmatched (335 in total).

## 6. Methods

Our proposal planned count models (Poisson and negative binomial) of segment crashes with traffic volume, lanes, speed, road class, commercial share and weather-by-volume terms, a logistic model of crash severity, and validation on held-out years. Within the time available we ran a simpler, separate test for each hypothesis instead. These are listed below. The segment count models and the held-out validation are left for future work (Section 10).

- **Study period:** 2022 to 2024.
- **Segment matching:** Road shapes and crash points were converted to metres (UTM zone 17N). Each crash was matched to the nearest segment of its own year, up to 30 metres away. Unmatched crashes are left out of the road-type results but kept in the citywide weather results.
- **Exposure:** vehicle-miles travelled (VMT) = AADT times segment length in miles times days in the year (365, or 366 for 2024). Segment length comes from the map shape, not from milepoints. In the 2023 traffic file many beginning milepoints are reset to 0: the milepoint length differs from the map length on 760 of 1,439 segments and by more than half on 674, and the 2023 milepoint total is 4,525 miles against 807 map miles. In 2022 and 2024 every segment's milepoint length is within 5 percent of its map length. Crash rate = crashes per million VMT.
- **H1:** Spearman rank correlation between AADT and crash count, and between AADT and crash rate. Each year and road group is tested on its own, because the same road appears in all three years.
- **H3, rates:** Mann-Whitney test of surface road against freeway segment rates in each year. A pooled rate (total crashes divided by total VMT) for each group, with a 95 percent interval for the surface-to-freeway ratio from 2,000 bootstrap draws of whole routes, since segments on one route are related. Checks on 2024: ramps removed, segments under 0.1 mile removed, both, and only segments with at least one crash.
- **H3, severity:** chi-square tests of the fatal-or-serious share and the any-injury share, with a route bootstrap interval and p-value.
- **Severity codes:** the City of Detroit's crash layer descriptions define most severe injury code 1 as fatal, 2 as suspected serious, 3 as suspected minor, 4 as possible injury and 5 as no injury. Codes 1 and 2 count as fatal or serious and codes 1 to 4 as any injury. These agree with the injury counts in each record.
- **Weather days:** each day is Snow (any measurable snowfall), Rain (measurable rain, no snow) or Dry. This gives 93 snow, 322 rain and 681 dry days. Trace amounts count as dry.
- **H2, crash counts:** Poisson regression of daily crashes with a separate effect for every month and every weekday, so wet days are compared with dry days in the same month. Newey-West standard errors (7-day lag) allow for overdispersion and for neighbouring days being alike. Checks: trace counted as wet, heavier days only (rain 0.25 inch or more, snow 1 inch or more), and each year on its own.
- **H2, severity:** chi-square tests of severity share by weather type, plus a day-level check, since all crashes on one day share the same weather.
- **Weather by road type:** the same daily model, run separately on freeway and surface road crashes. The difference is tested by resampling whole months 2,000 times.
- **Multiple testing:** a Holm correction across the 13 main tests (Table 5). Sensitivity checks are not corrected.

## 7. Results

Intervals are 95 percent confidence intervals.

### 7.1 H1: risk and traffic volume. Not supported

Busier segments have more crashes, but fewer crashes per vehicle-mile. The pattern is the same for freeways and surface roads and in all three years (Table 1), and all four 2024 tests stay significant after the Holm correction.

*Table 1. Spearman correlation of AADT with crash count and crash rate*

| Year | Road group   | Segments | AADT vs crash count (rho) | AADT vs crash rate (rho) |
|------|--------------|----------|---------------------------|--------------------------|
| 2022 | Freeway      | 476      | 0.60                      | −0.32                    |
| 2022 | Surface road | 982      | 0.57                      | −0.14                    |
| 2023 | Freeway      | 475      | 0.60                      | −0.22                    |
| 2023 | Surface road | 964      | 0.63                      | −0.11                    |
| 2024 | Freeway      | 471      | 0.60                      | −0.29                    |
| 2024 | Surface road | 956      | 0.62                      | −0.11                    |

A caution: AADT is part of the rate's denominator, and short or quiet segments can have extreme rates. Part of the negative link may therefore be built into the measure. A segment count model would test H1 more directly.

### 7.2 H2: weather. Partly tested

Compared with dry days in the same month, and allowing for weekday, daily crashes were **28 percent higher on snow days** (19 to 38 percent) and **5 percent higher on rain days** (3 to 8 percent). The snow result held in every check. The rain result is weaker: it was not significant in 2022 alone or when trace amounts were counted as rain (Table 2).

*Table 2. Change in daily crashes compared with dry days, adjusted for month and weekday*

| Comparison with dry days                        | Rain days                        | Snow days         |
|-------------------------------------------------|----------------------------------|-------------------|
| Main model                                      | +5% (3% to 8%)                   | +28% (19% to 38%) |
| Trace amounts counted as wet                    | +1% (−1% to 4%), not significant | +14% (8% to 20%)  |
| Heavier days only (rain ≥ 0.25 in, snow ≥ 1 in) | +12% (8% to 16%)                 | +54% (34% to 76%) |
| 2022 only                                       | +2% (−2% to 6%), not significant | +21% (9% to 35%)  |
| 2023 only                                       | +8% (4% to 13%)                  | +24% (12% to 38%) |
| 2024 only                                       | +6% (2% to 10%)                  | +41% (22% to 62%) |

Severity moves the other way. Snow days had a lower share of fatal or serious crashes (1.8 percent, against 2.2 on rain days and 2.6 on dry days) and of injury crashes. The differences are significant but very small (Cramér's V about 0.02).

**What we did not test:** H2 as written asks whether the rise in risk with traffic volume is steeper in bad weather. That needs a weather-by-volume term in a segment model, which we did not fit. The results above show that bad-weather days have more crashes. They do not show that busy roads become riskier in bad weather. Because there is no daily traffic data, they also compare crash counts, not rates.

### 7.3 H3: road type. Supported

Surface roads have a much higher crash rate than freeways in every year (Table 3, Figure 1). Across all three years the pooled surface road rate is **3.5 times** the freeway rate (95 percent interval 2.45 to 4.32, resampling whole routes).

*Figure 1. Pooled crash rate per million vehicle-miles by road group and year*

![Pooled crash rate per million vehicle-miles by road group and year](figures/crash_rate_by_road_type.png)

*Table 3. Pooled crash rates per million vehicle-miles*

| Year | Surface road rate | Freeway rate | Ratio | Chance a surface segment has the higher rate |
|------|-------------------|--------------|-------|----------------------------------------------|
| 2022 | 7.64              | 2.18         | 3.51  | 63%                                          |
| 2023 | 7.54              | 2.14         | 3.52  | 65%                                          |
| 2024 | 7.45              | 2.10         | 3.54  | 64%                                          |

Comparing median segment rates instead gives a ratio of 2.6 (8.83 against 3.35 across all years). We report the pooled ratio because it weights each segment by its traffic. Both point the same way.

**Ramps matter.** Removing ramps raises the ratio to about 4.1 and halves the median freeway rate (Table 4). Ramps have higher rates than the main freeway lanes, so any statement about freeways should say whether ramps are included.

*Table 4. 2024 sensitivity checks*

| 2024 check                     | Freeway segments | Ratio | Median freeway rate |
|--------------------------------|------------------|-------|---------------------|
| All segments                   | 471              | 3.54  | 3.20                |
| Ramps removed                  | 100              | 4.14  | 1.69                |
| Segments 0.1 mile or longer    | 444              | 3.54  | 3.01                |
| No ramps, 0.1 mile or longer   | 99               | 4.11  | 1.68                |
| Segments with at least 1 crash | 376              | 3.53  | 5.28                |

**Severity.** Fatal or serious crashes were a larger share on surface roads (2.69 percent against 1.93 percent, a difference of 0.76 points, interval 0.37 to 1.07). The difference in any-injury crashes (26.9 against 25.2 percent) is not significant once crashes on the same route are allowed to be related.

**Weather by road type.** Weather is linked to a much bigger rise on freeways (Figure 2). Snow days had 58 percent more freeway crashes (38 to 81 percent) but 20 percent more surface road crashes (13 to 28 percent). Rain days had 21 percent more freeway crashes (15 to 27 percent) and 2 percent more surface road crashes, which is not significant. The freeway effect is 1.18 times the surface effect for rain and 1.32 times for snow, and both differences are significant.

*Figure 2. Change in daily matched crashes on rain and snow days, by road group*

![Change in daily crashes on rain and snow days, by road group](figures/weather_effect_by_road_type.png)

### 7.4 Where crash rates are highest

Figure 3 maps the 2024 crash rate on each segment. The highest rates appear mostly on surface streets, many of them near the city centre. We did not produce a ranked list of individual segments; doing so, and checking each high-rate segment for short length or low traffic, is left for future work.

*Figure 3. Crash rate per million vehicle-miles by segment, 2024, capped at the 95th percentile*

![Crash rate per million vehicle-miles by segment, 2024](figures/crash_rate_map_2024.png)

### 7.5 All main tests

*Table 5. The 13 main tests with Holm-adjusted p-values*

| Hyp.  | Test                                       | Estimate          | Holm p   | Significant? |
|-------|--------------------------------------------|-------------------|----------|--------------|
| H1    | AADT vs crash count, freeway (2024)        | rho 0.60          | \< 0.001 | Yes          |
| H1    | AADT vs crash count, surface (2024)        | rho 0.62          | \< 0.001 | Yes          |
| H1    | AADT vs crash rate, freeway (2024)         | rho −0.29         | \< 0.001 | Yes          |
| H1    | AADT vs crash rate, surface (2024)         | rho −0.11         | 0.005    | Yes          |
| H2    | Rain vs dry daily crashes                  | ratio 1.05        | \< 0.001 | Yes          |
| H2    | Snow vs dry daily crashes                  | ratio 1.28        | \< 0.001 | Yes          |
| H2    | Weather vs fatal/serious share             | V = 0.018         | 0.002    | Yes          |
| H2    | Weather vs any-injury share                | V = 0.026         | \< 0.001 | Yes          |
| H3    | Surface vs freeway rate (2024)             | 64% chance higher | \< 0.001 | Yes          |
| H3    | Fatal/serious share, surface minus freeway | +0.76 pts         | 0.005    | Yes          |
| H3    | Any-injury share, surface minus freeway    | +1.69 pts         | 0.11     | No           |
| W x R | Rain effect, freeway / surface             | 1.18              | 0.005    | Yes          |
| W x R | Snow effect, freeway / surface             | 1.32              | 0.005    | Yes          |

## 8. Recommendations

These follow from the results in Section 7. They rest on associations, not proven causes.

1.  **Plan snow-day operations around freeways and ramps.** Snow days have 58 percent more freeway crashes, against 20 percent more on surface roads, and rain days 21 percent more on freeways (Section 7.3). Plowing, salting, warning signs and incident response should reach freeways and ramps first when snow or heavy rain is forecast.
2.  **Spend safety money on surface roads, not just the busiest roads.** Surface roads have 3.5 times the freeway crash rate per vehicle-mile and a higher share of fatal or serious crashes (2.69 against 1.93 percent). Busier segments have lower rates (Section 7.1), so a plan that ranks roads by crash counts or traffic alone would miss many risky surface streets.
3.  **Time patrols and public messages for 3 pm to 5 pm.** Crashes peak in that window (Section 5.1). This is a crash count, not a rate, because AADT has no hourly detail.

## 9. Limitations

- Traffic counts are yearly averages. They cannot show rush-hour or daily traffic, so the weather results compare crash counts, not rates. If people drive less in bad weather, the rise in risk per mile would be larger than shown.
- The download source of the road-shape files was not recorded. All segments lie within the area covered by the crash points, but we did not test them against the city boundary, and the traffic layers may not cover every Detroit road. Segment IDs change between years.
- 11,500 crashes (16.3 percent) have no matched segment. They are left out of the road-type results but included in the citywide weather results. If many are on surface roads, surface road rates are too low.
- Each crash goes to its nearest segment within 30 metres, so crashes at intersections, interchanges and overpasses may be assigned to the wrong segment or road group. Short segments with many intersections can look riskier than they are.
- Short or quiet segments can have extreme rates, and AADT is part of the rate formula. This can add to the negative link between AADT and rate.
- The Freeway group is mostly ramps (1,122 of 1,422 segment-years). Segments with no road class name (36 segment-years) are counted as surface roads.
- The same roads repeat across years. Yearly tests and route and month resampling reduce this problem but do not remove it, and the H1 p-values treat segments as independent.
- Weather comes from one airport station outside the city. It describes general conditions, not the weather at each crash. Trace amounts and snow already on the ground count as dry in the main model.
- Injury totals exceed occupants in 566 crash records. Severity tests are not adjusted for speed, lighting or time of day.
- The crash records label road condition, weather at the time of the crash and lighting, but we did not use these fields. Surface type is often missing, especially in 2022.
- Crash records cover reported, mappable crashes only. Minor crashes may be missing more often in some weather or on some roads.
- Commercial traffic fields have unresolved year and zero-versus-missing questions, so we did not use them.
- We did not fit the planned segment count models or test them on held-out years.
- Results show association, not cause.

## 10. Future work

1.  Fit a segment count model with log AADT, lanes, speed, road class and a weather-by-volume term, train it on 2022 and 2023, test it on 2024, and compare it with a volume-only baseline. This would test H1 and H2 directly.
2.  Rank segments by crash rate, or by crashes above what the model predicts, and check the top segments on the ground.
3.  Study where the 11,500 unmatched crashes fall and add traffic counts for those roads where possible.
4.  Use the weather and road condition recorded on each crash report as a check on the airport weather.
5.  Investigate the two unusual days, 29 November 2024 and 22 March 2024.

## Team contributions

- **Dezi Harris (Data Lead):** data collection, cleaning and documentation, and the weather link.
- **Ilir Biblekaj (Spatial / GIS Lead):** crash-to-road matching, exposure and crash rates, and maps.
- **Ankith Goutham (Modeling Lead):** hypothesis tests and statistical models.
- **Iliyas Haruna (Synthesis / Project Manager):** project coordination, charts, recommendations, report and presentation.
