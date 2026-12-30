# Bill Helpdesk: decisions and interpretations

This file records only what the participant guide leaves open. The guide wins any conflict.
Items marked **(assumption)** are our reading; the guide gives no answer to check them against.

## 1. Terms
- **This month:** the bill's `bill_month` and printed `units_consumed`.
- **History:** the monthly figures printed on the bill. Each row may have units, bill amount and payment.
- **Previous months:** up to 12 history rows before `bill_month`. A row for `bill_month` itself is not counted twice.
- A printed 0 is a value. A blank or unreadable cell is null and is left out, and the answer says so.

## 2. Data captured beyond Level 1
Defined in `core/schema.py` (`Extras`), never written to `level1.csv`:
- History rows: month, units, billed amount, payment, payment date, and which cells are unreadable.
- Which history columns the bill prints at all.
- Multiplying factor.
- Each meter register separately.
- Each FPA/FCA amount with the month and units printed for it.
- Each late-payment amount with its date or condition, and any printed surcharge.
- Wording printed in place of a late amount.
- Net-metering evidence and any printed net-metering credit.

History from separate chart and payment tables is merged by month.

## 3. Readings for net-metered and multi-register meters (assumption)
The guide does not cover this.
- If the bill prints one total reading pair, use it.
- Net-metered: use the register for energy drawn from the grid, which is the one billed. Do not rely on
  the word "Import": on KE bills the "Import Energy" registers are the customer's export.
- Several billed registers (peak and off-peak) with no printed total: readings are null. Do not add them up.
- `units_consumed` is the printed billed-units total, such as the KE headline. If only per-register
  units are printed, it is null.
- Registers with no labels: readings and units are null, as import cannot be told from export.

- In code: a row labelled "Total" wins, then a single row. Otherwise export rows are dropped
  ("Import" on KE, "Export" elsewhere) and the readings are used only if one labelled row is left.

## 4. Level 1 on particular layouts (assumption)
- LESCO and IESCO summary block: "Total Electricity Charges" is one `energy` line. A printed subsidy is a
  negative `subsidy` line. `total_charges` is "Net Electricity Charges".
- A non-zero "Total FPA" is an `fpa` line, even when it is outside the printed net charges. The charges
  check then shows "Doesn't match", and the app says why.
- A combined "Taxes" figure: `taxes` is `[]` and it goes in `total_taxes`.
- Arrears printed as "amount / number": the first figure is the amount.
- Words such as "NOT TO BE PAID" instead of an amount: null.
- A KE net-metering benefit printed below the current bill is not a charge line.

## 5. Questions

Every answer is plain English, shows the figures used, and says what is missing.

### Q1. Net-metered or standard?
- Net-metered: the bill prints import/export readings or units, a net-metering label, or a credit for exported units.
- Standard: none of these is printed. Say the conclusion rests on their absence.
- A `CR` balance alone is not evidence of solar.

### Q2. Highest month in the last 12
- Window: previous months. List all months that tie.
- If this month is higher than all of them, say that first and give the highest previous month too.
- If some months are negative (net export), say the figures are net units.

### Q3. FPA/FCA amount and month
- Give each FPA/FCA amount with its sign, and the total if there are several.
- Give the month printed for it, including in an Urdu note. If none is printed, say so. Never infer it.
- GST or duty on FPA is a tax: mention it separately and do not add it in.
- No line, or a line printed as 0: say the bill shows no fuel adjustment.

### Q4. Late payment surcharges
- List each late amount with its printed date or condition.
- Date printed with letters missing, such as "01--CT": give the full date only if the letters left fit one
  month and it falls within 31 days after the due date, and say the bill prints it unclearly.
- Surcharge: the printed figure, or late amount minus `payable_within_due_date`, labelled as calculated.
- No late amount printed: say so, and quote any wording printed instead. Do not apply a percentage.

### Q5. Same month last year
- Compare this month with the history row 12 months before `bill_month`.
- Give yes, no or the same, with the difference and percentage of last year's figure.
- Last year is 0 or negative: no percentage. Row missing or unreadable: say so.

### Q6. Average monthly units
- Average of the previous months, excluding this month. State how many were counted.
- Give this month's difference from the average, in units and percent.
- This month's units unknown: give the average only. Average 0 or negative: no percentage.

### Q7. Summer against winter
- Summer is June to August. Winter is December to February.
- Use history plus this month, taking the most recent value for each calendar month.
- Give the difference in totals and in monthly averages. If winter is higher, say so.
- If a season is incomplete, compare averages only and name the months used.

### Q8. Has every bill been paid?
- Look at the previous months. This month's bill is left out.
- Report how many months show a payment, then name any with a blank or zero payment against a bill,
  or a payment more than PKR 1 short. A zero or credit bill needs no payment.
- A payment dated before its row's bill month cannot be for that bill: say it cannot be matched.
- Say how many months the payment table covers when it is fewer than 12.
- Say "no payment is shown against", not "you did not pay". A payment can appear under another month.
- Unreadable cells are reported as unreadable, not as unpaid.
- No payment column: say the bill does not show payments.

### Q9. Last 3 months
- This month and the two before it, stated in the answer.
- "Up" if each month is higher than the one before, "down" if each is lower.
- Otherwise "mixed", with the change from first to last.
- This month's units unknown: use the three previous months and say so.

### Q10. Next month's units (estimate)
- Estimate: units in the same calendar month one year before next month.
- Show the average of the last 3 months and of the previous months as cross-checks.
- If last year's month is missing, use the 3-month average and say so.
- Net-metered: say the estimate is of net units.

### Q11. Monthly set-aside (estimate)
- Average of `current_bill` and the billed amounts of the 11 months before it. State the count.
- Exclude this bill's arrears. Say that history amounts may include arrears or other items **(assumption)**.
- No history amounts: say an annual average cannot be worked out, and give this bill's amount.
- History amounts that are negative are credit balances, not monthly costs: do the same as for no amounts.

### Q12. Same units as last month (estimate)
- Rate: `current_bill / units_consumed`.
- "Last month" has two readings, so give both:
  1. Lead: the units on this bill, so roughly `current_bill`.
  2. The calendar month before: that month's history units times the rate. Also show what was billed then.
- Say that tariff slabs, fixed charges, fuel adjustment and taxes can change, and arrears are excluded.
- No estimate if the bill is net-metered, units are 0 or missing, or the current bill is not positive. Say why.

## 6. Numbers
- Calculate with `Decimal`, rounding half up, only at the end.
- Printed amounts are shown as printed. Estimates in whole rupees and whole units.
- Averages of units and percentages to 1 decimal place.

## 7. Answering
1. Python builds the facts for each question, including the calculated figures.
2. Code also builds a plain answer for each question. One model call per bill words all 12 answers
   from the facts and those drafts.
3. A wording is used only if every number in it is in the facts, the question or the draft, its headline
   figures are present, estimates are labelled and it does not say the customer did not pay.
   Otherwise the plain answer is used. A failed model call stops with an error.
4. Scan every JSON and answer for personal identifiers before writing.

A question typed in the app gets the same facts plus the bill values and check results. The number,
payment-wording, identifier and staff-note checks apply, with one retry, then a reply without figures.

## 8. Bill check and status
- The four checks and the status rule are as in guide section 7.2. Tolerance is PKR 1 (units: 1 unit, **assumption**).
- A null input or an empty tax list gives "Can't check" with the reason.
- "Can't check" alone does not make a case "Needs review".
- An image that looks like a photo or is tilted gets a warning for staff in the app. It does not change the status.

## 9. CSV generation
- Questions and row order come from the blank templates in `source/templates/`.
- If the bill folder matches the template's bill_ids, keep the template rows and order.
- For any other folder, apply the same 12 questions to each bill, sorted by bill_id.
- A bill that fails to read or answer stops the CSVs being written, with a clear message. No empty cells.
  The other bills are still tried, and their cached replies are reused on the next run.
- Both files are validated in a temporary folder before they replace the files in `output/`.

## 10. Done means
| Stage | Done when |
| --- | --- |
| 3 Schema and answer key | Every question has its data; 5 training JSONs checked against the images |
| 4 Reading | `eval.py` differences are fixed or explained, history rows included |
| 5 Checks and maths | Tests pass on hand-worked numbers |
| 6 Answers | All 12 verified on one bill per provider |
| 7 CSVs | Validator passes with 10 and 120 rows |
| 8 App | All 8 requirements in guide section 7.1 work |
| 9 Submit | A fresh clone runs from the README alone |
