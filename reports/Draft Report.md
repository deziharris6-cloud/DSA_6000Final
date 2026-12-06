# Traffic Volume and Crash Risk in Detroit

DSA 6000 Group Project | December 2, 2026

Team: Dezi Harris, Ilir Biblekaj, Ankith Goutham, Iliyas Haruna

> Draft status: Sections 1 to 5 and 9 use results that already exist in the repo. Sections 6 to 8 are partly placeholders and will be completed as the road matching and modeling work arrives. Anything in \[square brackets\] is still to be filled in.

## 1. Introduction

Road crashes cost lives, money and time. Detroit road agencies have limited budgets, so they need to know where and under what conditions to act first.

A raw crash count is a poor guide, because busy roads will always have more crashes. Think of a mobile network. A tower that carries one million calls will drop more calls than a tower that carries ten thousand, but that alone does not make it a worse tower. What matters is the drop rate per call. In the same way, this project asks about crashes per vehicle, not just crashes.

## 2. Research question and hypotheses

**Question:** Does crash risk per vehicle rise with a road's average daily traffic, and do weather and road type change that relationship?

- **H1:** Crash risk per vehicle increases with average daily traffic (AADT).
- **H2:** The increase is steeper in rain, snow or ice.
- **H3:** The relationship differs between freeways and ramps on one side and surface roads on the other.

## 3. Data sources

| Dataset | Source | Period | Records | One row means |
| --- | --- | --- | --- | --- |
| Crashes | City of Detroit traffic crash layers (SEMCOG / Michigan State Police records) | 2022 to 2024 | 70,731 | One crash |
| Weather | NOAA, Detroit Metro Airport station | 2022 to 2024 | 1,096 | One day |
| Traffic volume | MDOT / SEMCOG traffic volume layers | 2022 to 2024 | 4,324 | One road segment in one year |

The proposal planned to use 2018 to 2022 crashes. The data we prepared covers 2022 to 2024, so the study period and the validation design have been updated (see Section 6).

## 4. Data preparation

Dezi Harris prepared all three files with repeatable scripts. Raw files were never edited. Every change is documented, and every quality problem is flagged rather than silently fixed.

- **Crashes:** All dates are valid and cover every day of the period. No duplicate crash IDs were found. All 70,731 crash points fall inside the official Detroit boundary. A small set of 122 points had tiny coordinate differences (under one metre) between two location fields. These were checked, kept and flagged.
- **Weather:** The calendar is complete, with 1,096 days and no duplicates. Units were checked against NOAA (inches and degrees Fahrenheit). Fourteen unusual days were flagged and kept.
- **Traffic:** There are no duplicate segment records. AADT is present and positive for every record. A few small inconsistencies were flagged and kept.

## 5. Early findings from the prepared data

These results describe the data. They do not yet account for how much traffic each road carries, so they should not be read as risk rates.

### 5.1 When crashes happen

- The three years are very similar: 23,495 crashes in 2022, 23,676 in 2023 and 23,560 in 2024.
- Crashes peak in the afternoon. The busiest hour is 4 pm (5,539 crashes), followed by 3 pm and 5 pm. The quietest hour is 4 am (1,070 crashes). About 199 crashes have no recorded hour and are left out of this count.
- By month, crashes are highest in May (6,531) and lowest in February (5,069). February is also the shortest month.

### 5.2 How serious the crashes are

- About three in four crashes (74.5 percent, or 52,722) involved property damage only. The other 18,009 involved at least one injury.
- There were 335 crashes with a death (115 in 2022, 122 in 2023 and 98 in 2024), and 354 people died in total.
- 1,409 crashes involved at least one suspected serious injury.
- Contributing factors recorded on the crash report include speeding (6,144 crashes, 8.7 percent), distracted driving (3,208, 4.5 percent) and alcohol (1,659, 2.3 percent). Pedestrians were involved in 1,230 crashes and bicycles in 397.

### 5.3 Crashes and weather

We linked each crash to the weather of its day at Detroit Metro Airport. Across the 1,096 days, Detroit averaged about 65 crashes per day, with a low of 30 and a high of 220.

| Condition | Days | Average crashes per day |
| --- | --- | --- |
| No rain | 701 | 62.3 |
| Any rain | 395 | 68.5 |
| No snowfall | 1,003 | 63.6 |
| Any snowfall | 93 | 74.2 |
| Freezing day (low at or below 32 F) | 301 | 62.8 |
| Not freezing | 795 | 65.2 |

On heavy rain days (0.5 inch or more, 62 days) the average was 73.6, compared with 64.0 on other days.

What this shows:

- Rainy days have about 10 percent more crashes than dry days, and snowy days about 17 percent more. The pattern holds on weekdays and weekends.
- Cold alone does not raise crashes. Freezing days actually average slightly fewer.
- The link between daily weather and daily crashes is real but modest. For example, the correlation between snowfall and daily crash count is 0.24.
- Wet and snowy days are not more likely to produce injury crashes. The injury share was 25.3 percent on rain days against 25.6 percent on dry days, and 22.1 percent on snow days against 25.8 percent on other days. Deaths are too few to compare reliably.

Two days stand out as far above the rest: 29 November 2024 (220 crashes) and 22 March 2024 (192 crashes). We will check these before modeling to see whether they reflect real events or data issues.

A note on reading these numbers: days with rain may also have fewer cars on the road, so a rise in crash counts is not the same as a rise in risk per vehicle.

### 5.4 Traffic volumes

- Traffic volume is very uneven. The typical (median) segment carries about 4,200 vehicles a day, while the average is higher at 11,400 to 12,100 because a few segments are extremely busy. The busiest segment carries about 178,000 vehicles a day.
- Volumes are stable between years. Median AADT was 4,200 in 2022, 4,141 in 2023 and 4,189 in 2024.
- By road class, the typical segment is busiest on other principal arterials (about 9,200), then other freeways (7,100) and interstates (6,700). Minor arterials carry about 4,300, and collectors under 2,000.
- State trunkline roads carry far more than local roads. In 2024 the median was about 42,800 on trunklines, 5,500 on ramps and 2,900 on non-trunkline roads.
- Most records are two-way roads (2,420), followed by ramps (1,180) and one-way roads (721).

Because volumes are so skewed, the models will use the logarithm of AADT rather than the raw value.

## 6. Methods

**Planned approach (from the proposal):** match crashes to road segments, calculate exposure (AADT times segment length times days), and fit count models (Poisson and negative binomial) with AADT, lanes, speed, road class, commercial share and weather interactions. A logistic model will compare severe crashes with property damage only.

**Updates:**

- **Study period:** 2022 to 2024.
- **Validation:** fit on 2022 and 2023, test on 2024.
- **Weather:** daily precipitation, snowfall, and the daily high and low. Average temperature is missing for every day, so it is not used.
- **Segment matching:**&#32;
- **Exposure:**

## 7. Results from modeling

- **H1, risk and traffic volume:**
- **H2, weather effect:**&#32;
- **H3, road type:**&#32;
- **Model fit and validation:**
- **High-risk segments:**&#32;

## 8. Recommendations

These are provisional directions based only on the early findings. They will be confirmed or changed once the models are complete.

1. **Time resources for the afternoon.** Crashes peak from 3 pm to 5 pm, so patrols, signal checks and public messages should focus on that window.&#32;
2. **Prepare for snow and heavy rain days.** Snow days carry about 17 percent more crashes. Winter maintenance and warnings should be ready before the first flakes fall.&#32;
3. **Target the worst segments.**&#32;

## 9. Limitations

- Traffic counts are yearly averages. They cannot show rush-hour volume.
- The traffic files have no road shapes, so Detroit coverage and spatial matching are not yet verified. Segment IDs also change between years.
- Weather comes from one airport station outside the city. It describes general conditions, not the weather at each crash.
- Crash records cover reported, mappable crashes only. Surface type is often missing, especially in 2022.
- Some crash codes (such as road condition and weather condition) have no confirmed labels yet, so we have not interpreted them.
- Commercial traffic fields have unresolved year and zero-versus-missing questions.
- Results show association, not cause.

## 10. Next steps

1. Agree the option for matching crashes to road segments.
2. Build the joined dataset and exposure rates.
3. Fit and validate the models.
4. Add charts, finish Sections 6 to 8, then proofread and submit.
