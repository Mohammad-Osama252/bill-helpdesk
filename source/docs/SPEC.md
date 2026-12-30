# Bill Helpdesk: decisions and interpretations

This file records only what the participant guide leaves open. The guide wins any conflict.
Items marked **(assumption)** have not been checked against the bill images yet.

## 1. Terms
- **This month:** the bill's `bill_month` and printed `units_consumed`.
- **History:** the monthly table printed on the bill. Each row may have units, bill amount and payment.
- **Previous months:** up to 12 history rows before `bill_month`. A row for `bill_month` itself is not counted twice.
- A printed 0 is a value. A blank or unreadable cell is null and is left out, and the answer says so.

## 2. Data captured beyond Level 1
Kept internally, never written to `level1.csv`:
- History rows: month, units, billed amount, payment, and whether a cell is blank or unreadable.
- Which history columns the bill prints at all.
- Multiplying factor.
- Each FPA/FCA line with the month printed for it.
- Each late-payment amount with its date or condition, and any printed surcharge.
- Net-metering evidence: import and export readings or units, labels, credits for export.
- Each meter register separately, when there is more than one.

## 3. Readings for net-metered and multi-register meters (assumption)
The guide does not cover this.
- If the bill prints one total reading pair, use it.
- Net-metered: `previous_reading` and `current_reading` are the import register.
- Several registers (peak and off-peak) with no printed total: readings are null. Do not add them up.
- `units_consumed` is the printed billed-units figure. If only per-register units are printed, it is null.
- The units check runs as the guide describes. If it fails on a net-metered bill, the result stays
  "Doesn't match", with a note that billed units may be net of export.

## 4. Questions

Every answer is plain English, shows the figures used, and says what is missing.

### Q1. Net-metered or standard?
- Net-metered: the bill prints import/export readings or units, a net-metering label, or a credit for exported units.
- Standard: none of these is printed. Say the conclusion rests on their absence.
- A `CR` balance alone is not evidence of solar.

### Q2. Highest month in the last 12
- Window: previous months. List all months that tie.
- If this month is higher than all of them, say that first and give the highest previous month too.

### Q3. FPA/FCA amount and month
- Give each FPA/FCA charge line with its sign, and the total if there are several.
- Give the month printed for it. If none is printed, say so. Never infer it.
- GST or duty on FPA is a tax: mention it separately and do not add it in.
- No line, or a line printed as 0: say the bill shows no fuel adjustment.

### Q4. Late payment surcharges
- List each late amount with its printed date or condition.
- Surcharge: the printed figure, or late amount minus `payable_within_due_date`, labelled as calculated.
- No late amount printed: say so. Do not apply a percentage.

### Q5. Same month last year
- Compare this month with the history row 12 months before `bill_month`.
- Give yes, no or the same, with the difference and percentage of last year's figure.
- Last year is 0: no percentage. Row missing: say the bill does not show it.

### Q6. Average monthly units
- Average of the previous months, excluding this month. State how many were counted.
- Give this month's difference from the average, in units and percent.

### Q7. Summer against winter
- Summer is June to August. Winter is December to February.
- Use history plus this month, taking the most recent value for each calendar month.
- Give the difference in totals and in monthly averages. If winter is higher, say so.
- If a season is incomplete, compare averages only and name the months used.

### Q8. Has every bill been paid?
- Look at the previous months. This month's bill is left out.
- Report how many months show a payment, then name any with a blank or zero payment against a bill,
  or a payment more than PKR 1 short.
- Say "no payment is shown against", not "you did not pay". A payment can appear under another month.
- Unreadable cells are reported as unreadable, not as unpaid.
- No payment column: say the bill does not show payments.

### Q9. Last 3 months
- This month and the two before it, stated in the answer.
- "Up" if each month is higher than the one before, "down" if each is lower.
- Otherwise "mixed", with the change from first to last.

### Q10. Next month's units (estimate)
- Estimate: units in the same calendar month one year before next month.
- Show the average of the last 3 months and of the previous months as cross-checks.
- If last year's month is missing, use the 3-month average and say so.

### Q11. Monthly set-aside (estimate)
- Average of `current_bill` and the billed amounts of the 11 months before it. State the count.
- Exclude this bill's arrears. Say that history amounts may include arrears or other items **(assumption)**.
- No history amounts: say an annual average cannot be worked out, and give this bill's amount.

### Q12. Same units as last month (estimate)
- Rate: `current_bill / units_consumed`.
- "Last month" has two readings, so give both:
  1. Lead: the units on this bill, so roughly `current_bill`.
  2. The calendar month before: that month's history units times the rate. Also show what was billed then.
- Say that tariff slabs, fixed charges, fuel adjustment and taxes can change, and arrears are excluded.
- No estimate if the bill is net-metered, units are 0 or missing, or the current bill is not positive. Say why.

## 5. Numbers
- Calculate with `Decimal`, rounding half up, only at the end.
- Printed amounts are shown as printed. Estimates in whole rupees and whole units.
- Averages of units and percentages to 1 decimal place.

## 6. Answering
1. Python builds the facts for each question, including the calculated figures.
2. One model call per bill words all 12 answers from those facts.
3. Code checks that each number in an answer is in its facts. If not, use a plain answer built in code.
4. Scan every JSON and answer for personal identifiers before writing.

A question typed in the app uses the same facts and checks.

## 7. Bill check and status
- The four checks and the status rule are as in guide section 7.2. Tolerance is PKR 1 (units: 1 unit, **assumption**).
- A null input or an empty tax list gives "Can't check" with the reason.
- "Can't check" alone does not make a case "Needs review".

## 8. CSV generation
- Questions and row order come from the blank templates in `source/templates/`.
- If the bill folder matches the template's bill_ids, keep the template rows and order.
- For any other folder, apply the same 12 questions to each bill, sorted by bill_id.
- A bill that fails to read stops the CSV being written, with a clear message. No empty cells.

## 9. Done means
| Stage | Done when |
| --- | --- |
| 3 Schema and answer key | Every question has its data; 5 training JSONs checked against the images |
| 4 Reading | `eval.py` differences are fixed or explained, history rows included |
| 5 Checks and maths | Tests pass on hand-worked numbers |
| 6 Answers | All 12 verified on one bill per provider |
| 7 CSVs | Validator passes with 10 and 120 rows |
| 8 App | All 7 required functions and error messages work |
| 9 Submit | A fresh clone runs from the README alone |
