# Zippto Night Owl: are late-night orders making or losing money?

**Analyst**: UshaSri Lakshmi Bureddy · **Repo:** https://github.com/Ushabureddy/Zippto--Night-Owl · **Live dashboard:** https://zippto--night-owl-pnbux68d4pyxbntvbs6lyw.streamlit.app/

**Summary.** A night order earns about Rs 49 before the fixed night-store cost. The stores cost about Rs 70 per order, so each night order ends up losing Rs 21.5 (about Rs 0.63M in total over 8 weeks). Free delivery brought in extra orders at first, but the effect fades to zero by week 8 and each night order gives up Rs 25. So the CFO is right about the current numbers and Growth is right that people do order at night. To me the problem is the fixed cost and the pricing, not the idea of night delivery.

## 1. The 12 questions
The queries are in `sql/01_questions.sql`. Question 12 is in `analysis/experiment.py`.

| # | Answer | Query |
|---|---|---|
| 1 | **316,981** delivered orders after cleaning (16 weeks) | Q1 |
| 2 | Net GMV since launch: 1 Bengaluru Rs 32,123,772; 2 Mumbai Rs 29,164,027; 3 Gurugram Rs 17,017,373; 4 Hyderabad Rs 16,815,853 | Q2 |
| 3 | **16.89%** of orders since launch are night (29,343 of 173,726) | Q3 |
| 4 | AOV: night **Rs 475.08**, day **Rs 575.30** | Q4 |
| 5 | On-time: night **80.31%**, day **66.58%** | Q5 |
| 6 | Margin per order: night **-Rs 21.52** (Rs 48.71 before store cost), day **+Rs 97.17** | Q6 |
| 7 | Worst night city: **Hyderabad -Rs 52.14** per order (Gurugram -50.65, Mumbai -9.41, Bengaluru -1.77) | Q7 |
| 8 | Night repeat rate: **85.72%** of 8,968 night customers ordered at night 2+ times | Q8 |
| 9 | Refund rate (refunded GMV / GMV): night **2.719%**, day **1.810%** | Q9 |
| 10 | **3,702** duplicate rows removed (3,579 if you only count order rows, not refunds) | Q10 |
| 11 | **102,224** raw rows are in UTC (all the `legacy_pos` rows, with a Z at the end) | Q11 |
| 12 | Night orders per assigned user: free delivery **0.7467**, control **0.6501**, lift **+14.85%** (95% CI +10.0% to +19.7%) | experiment.py |

I re-calculated Q1, Q3, Q5 and Q6 in pandas with separate code, and they match.

## 2. Data quality
The full log is in `out/data_quality_log.csv`.

| Issue | Rows | What I did |
|---|---|---|
| Duplicate order_ids | 3,702 (340,249 down to 336,547) | The copies only match once the timestamp and city are cleaned up, so I cleaned those first and then kept one row per order_id |
| UTC timestamps (legacy_pos) | 102,224 | Added 5h30m. 17,710 of them would fall on the other side of the 04:00 line if I left them alone |
| City spellings | 102,359 rows, 13 variants | Mapped to 4 cities (BLR/Bangalore, Bombay, Gurgaon, Hyd, different cases) |
| Test orders | 900 after dedup | Dropped |
| Refunds as negative rows | 10,005 | Linked to the original order by order_id. A refund has its own later timestamp, so I used the original order's time and night flag instead |
| Cancelled orders | 8,661 | Left out |

That leaves 316,981 orders to analyse. After the time conversion there are no night orders before launch, which tells me the conversion is right.

## 3. Unit economics
Net revenue per order is 22% of (GMV minus discount) plus the delivery fee. From that I take off the rider cost for the order's hour, Rs 7 for packaging, and the night store cost. The store cost is Rs 2,300 per night-enabled store per night: 16 stores for 56 nights is Rs 2,060,800. I charge it even on nights with no orders.

A night order: Rs 113.71 net revenue, minus Rs 58 rider, minus Rs 7 packaging, gives Rs 48.71. The store cost is Rs 70.23 per order, so the margin is **-Rs 21.52**. A day order: Rs 138.99 minus Rs 34.81 minus Rs 7 gives Rs 97.17. Night has a lower AOV (Rs 475 vs Rs 575), a higher rider cost (Rs 58 vs Rs 34) and a lower average delivery fee (Rs 11.58), but before the store cost it is still positive. It is the fixed store cost that makes it negative.

Break-even is about 47 orders per store per night, and the real average is 32.7. By city it is Bengaluru 45.0, Mumbai 40.1, Gurugram 23.4 and Hyderabad 22.6. So night is not positive overall. It is near break-even in Bengaluru and Mumbai and clearly negative in the other two.

## 4. Experiment
The numbers are in `out/experiment.json`.

- **Was it random?** 21,098 users got free delivery and 20,902 were controls (sample ratio p=0.34). City mix p=0.49, orders before launch 3.41 vs 3.41 (p=0.83). Signup date was slightly different (p=0.009, about 3 days on a spread of 115). With four checks one small miss looks like chance, and when I adjusted for it the lift did not change (+0.0968 vs +0.0966).
- **Effect.** Free delivery users placed +0.097 more night orders each (CI 0.067 to 0.126), which is +14.9% (p<0.001). It came from people ordering more often, not from more people ordering: night conversion was 21.5% vs 21.2% (p=0.38). AOV did not change (Rs 475.5 vs Rs 474.5). I found no clear effect on day orders (+0.033 per user, CI -0.03 to +0.09).
- **Margin.** Before store cost, night margin per assigned user is Rs 27.8 for free delivery and Rs 40.3 for control, so free delivery is Rs 12.5 worse (CI -14.2 to -10.8). Per order it is Rs 37.3 vs Rs 62.0. The Rs 25 fee we give up costs more than the extra orders bring in.
- **Novelty.** The lift by week is +36.6%, +27.2%, +12.0%, +14.4%, +10.2%, +12.5%, +7.5% and then about 0% in week 8. It drops by about 4.3 points a week (p=0.002). The 14.9% is an average of an effect that is fading, so the long-run lift could be close to zero.
- **Could I be wrong?** Yes. It is one test with eight weekly points. The fade looks like novelty wearing off, but it could also be stock or rider limits. The NIGHT15 promo is used in both groups (about 18% of orders), so what I measured is a free delivery vs a Rs 25 fee, not an incentive vs nothing.

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```
## 5. CFO memo
**To:** CFO · **Re:** Night delivery (00:00 to 04:00) · **Recommendation:** stop the free-delivery waiver now, and cut night stores in Gurugram and Hyderabad. Keep nights in Bengaluru and Mumbai.

**Why.**

1. Night loses Rs 21.5 per order (about Rs 0.63M in 8 weeks) while day earns Rs 97. Before the fixed Rs 2,300 per store per night it is +Rs 48.7, so the issue is low volume: 33 orders per store-night against about 47 needed.
2. Free delivery is a bad trade. Orders per user are up 14.9%, but conversion is flat, the lift is gone by week 8, and each night order gives up Rs 25. Margin per user is 31% lower.
3. It depends on the city. Bengaluru (-Rs 1.8) and Mumbai (-Rs 9.4) are near break-even. Gurugram (-Rs 50.7) and Hyderabad (-Rs 52.1) get about half the volume they need. Night customers come back (85.7% repeat) and deliveries are more on time at night (80.3% vs 66.6%), so demand and service are not the problem.

**What it could be worth (rough, and it assumes orders move to the stores that stay open, which I have not tested).** If everyone pays the Rs 25 fee, night margin before store cost goes up by about Rs 13 per order, but night is still about -Rs 8 per order. With 3 stores in Bengaluru and Mumbai and 1 or 2 in Gurugram and Hyderabad, nights get to about break-even or a bit above. I would first check how many orders one store can handle overnight before settling on 1 or 2.

**Risks.** Orders may not move to fewer stores, and longer delivery times would hurt the on-time advantage. The experiment is one 8-week window, so the fade could continue or level off. Refunds are higher at night (2.7% vs 1.8%) and I did not deduct them from margin. If they are fully lost, night falls by about Rs 13 and day by about Rs 10 per order. Stopping nights completely would lose about 17% of orders and the repeat customers.

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```
## 6. How I used AI
- **Where it helped:** looking over the messy columns, drafting the cleaning SQL, and writing the experiment script and dashboard code.
- **How I checked it:** I recalculated Q1, Q3, Q5 and Q6 in a separate pandas script. I checked that no night orders exist before launch after the UTC fix. I also compared row counts before and after each cleaning step.
- **Where it was wrong:** an early version showed 640 night orders at stores that are not open at night. The reason was that refund rows have a later timestamp than the original order, so some refunds landed in the 00:00 to 04:00 window. I fixed it by giving refunds the time of the original order. A first look at refunds also gave 10,164 pairs, but only 10,005 distinct ones, because rows that only differed in timestamp format or city spelling had not been combined.

## 7. Assumptions
- Refunds are not taken off net revenue, because the cost sheet formula does not do it. The sensitivity is in the memo.
- Night store cost covers 56 nights (28 Sep to 22 Nov) for 16 night-enabled stores.
- Rider cost is looked up by the hour of the order, so an order at 03:59 costs Rs 58.
- Duplicates are removed on order_id after the timestamp and city are cleaned.
- I did not build a forecast or a day-spillover model beyond the one spillover check above (bonus items).
