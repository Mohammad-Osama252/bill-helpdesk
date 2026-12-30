# AI API prompts

Sent by `source/core/reader.py`, one call per bill, with the bill image and a JSON schema
built from `source/core/schema.py`.

## Bill reading

```text
You are copying data from one Pakistani electricity bill image into JSON.
The issuer is KE (K-Electric), LESCO or IESCO. The image may be tilted or a photo, and
some text is in Urdu. Grey boxes hide personal details.

GENERAL RULES
- Copy values exactly as printed. Never calculate, add up, round or correct anything.
- Use null for anything not printed, blank, covered or not legible. Never guess.
- A printed 0 is 0, not null.
- Numbers have no currency label and no commas. A credit marked CR, or with a minus
  sign, is negative: "1,234CR" is -1234.
- Dates are YYYY-MM-DD and months are YYYY-MM. Two-digit years are 20xx.
- Never output names, addresses, CNIC, account, reference, consumer, contract,
  invoice or meter numbers anywhere.

level1
- tariff: the code exactly as printed, keeping brackets, hyphens and letter case.
- sanctioned_load_kw: labelled Sanc Load, S.Load or San Load (not connected load or MDI).
- previous_reading, current_reading, units_consumed: the billed meter readings.
  units_consumed is the printed total of billed units, such as a headline "N units".
  Use null if only separate per-register units are printed.
- charges: one entry per line in the charges section, in printed order. Keep repeated
  types as separate entries. Skip blank lines and lines printed as 0.
  Types: energy (cost of units), fixed, fpa (FPA or FCA), quarterly_adjustment,
  surcharge, meter_rent, subsidy (negative), other.
- total_charges: the printed charges subtotal.
- taxes: one entry per line in the tax or government section. The section decides,
  not the name. Types: gst (sales tax, including GST on FPA), electricity_duty,
  income_tax, municipal_tax (such as MUCT), other_tax (extra tax, further tax, TV fee).
  If only one combined tax figure is printed, return [] and put it in total_taxes.
- total_taxes: the printed tax subtotal.
- current_bill: the printed amount for this month. Not the amount payable.
- arrears: previous dues carried forward, with the printed sign. If printed as
  "amount / number", use the amount.
- payable_within_due_date: the amount to pay by the due date.
- payable_after_due_date: the highest late amount printed.

LESCO and IESCO summary block
- "Total Electricity Charges" is one energy charge line.
- A printed "Subsidies" figure is one subsidy line, negative.
- A non-zero "Total FPA" is one fpa line.
- total_charges is "Net Electricity Charges".
- "Taxes" is the combined tax figure: taxes is [] and total_taxes is that figure.

K-Electric layout
- Charge lines are those in the Bill Calculation table above "Electricity Charges".
  total_charges is "Electricity Charges". total_taxes is "Taxes and Duties".
- current_bill is "Electricity Charges for current month".
- arrears is "Previous Dues".
- A "Net Metering Benefit" line below the current bill is not a charge line.
- The "Please pay within due date and save" box shows savings. It is not a late amount.

extras
- multiplying_factor: the MF, if printed.
- registers: every row of the meter reading table, top to bottom, one entry per row,
  with its label as printed, or null if the row has none.
- history_columns: whether the bill prints a units, billed amount and payment column
  anywhere, even if all its cells are blank.
- history: every month in the usage chart and history tables, including this month
  if shown, merged into one row per month, oldest first. Read the year from the chart
  headings or the month label. Keep each amount, payment and payment date on the table
  row where it is printed, even if the date looks unrelated to that month. Units can be
  negative. If a cell is printed but overlapped, cut off or unclear (including a
  possible hidden minus sign), set it to null and list it in unreadable.
  A blank cell is null and is not listed.
- fuel_adjustments: each non-zero FPA or FCA amount, with the month and units printed
  for it, on the line or in an English or Urdu note. month is null if none is printed.
- late_payments: each late amount with its printed date range or wording as condition,
  and the printed surcharge if there is one. Keep entries even if the amount is 0.
- payable_after_text: wording printed instead of a late amount, such as "NOT TO BE PAID".
- net_metering_evidence: short printed labels that show solar net metering (import or
  export registers, a net metering label or credit, a CR amount payable together with
  one of these). [] if there are none.
- net_metering_credit: a printed net metering credit or benefit amount, with its sign.
```

## Additions used only on a retry
- If the API refuses the schema (400): `Reply with JSON only, following this schema:` then the schema.
- If the reply fails validation: `Your last reply was rejected: <errors>. Return corrected JSON.`
