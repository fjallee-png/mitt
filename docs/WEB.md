# A "design and order your own bucket" page: feasibility (filler 13, round 54)

Filip, round 53 (very low priority): the generator may become a "design and order your own bucket" option on the
company website, with sales to mainland Finland and Sweden. Nothing for the web is built. This note says what exists,
what is missing, and the order to do it in. Decisions marked *round 54* were taken by extrapolation and are Filip's to
overrule (`docs/DECISIONS.md`).

## Recommendation

Start with a **quote request**, not an order (round 54): the customer configures and sees the bucket, the shop prices and
releases it. A person reviews each order until the four gaps below are closed; then a direct order is reasonable for a
standard range the sweep has proven.

## What exists

| Piece | Where | Web use |
|---|---|---|
| Headless engine (Python + OpenCascade): STEP, DXF, PDFs, quote basis, checks | `bucketgen/` | The server side as it is; Fusion is only the shop's CAD route |
| Customer level: type, machine or coupler, width or volume (2:1), edge, wear, slope -> a bucket | `bucketgen/customer.py`, `python -m bucketgen customer` | The page's inputs and their rules |
| Quick build (geometry, mass, volume) in 2-5 s; full build with checks 12-30 s | `pipeline.py` | "Show" in seconds, "Request quote" in under a minute |
| Live preview in the browser, within 2 % on volume and 2.5 % on mass of the engine | `tools/prototype_core.js` | Sliders without a server round trip |
| Customer dimension sheet (måttskiss) | `bucketgen/export/customer.py` | The PDF the customer receives and approves |
| Quote basis: cut length, pierces, area, mass per material and thickness | `underlag_offert.csv`, `quote.json` | The price model's input |
| Input validation with range and option checks, in the dialog's words | `registry.validate` | Every request checked before it is built |

## What is missing

1. **A strength basis.** No design-load check exists (parked 2026-11-28: no design load to check against); weld sizes are
   guide values and some bend factors provisional. Until then a person signs every design off.
2. **A validated public range.** The sweep (80 builds) and the fuzz show where the engine builds cleanly; the page should
   offer only that range, and send anything else (a grown profile beyond x1.35, a class with no preset, over 2000 mm) to
   "contact us".
3. **A price model.** From the quote basis plus the shop's rates: plate per kg and grade, cutting time (OmniWin plan
   reports), bending and rolling time per part, welding hours, bought teeth and adapters, paint, freight. Calibrate it on
   past jobs before any price is shown (round 54: no prices shown until then).
4. **Language.** Swedish first, Finnish next, English last (round 54). The customer-facing text (the måttskiss, the page)
   goes into one translation file; the shop's documents stay Swedish.

## Points that shape the checkout (from round 53)

- Åland is inside the EU customs territory but outside the EU VAT area (high confidence): every delivery to mainland
  Finland or Sweden crosses a tax border with a declaration and import VAT. Routine for business customers, harder for
  consumers.
- The EU Machinery Regulation 2023/1230 applies from 20 January 2027 (high confidence). Whether a plain bucket is
  "interchangeable equipment" needing CE marking or a tool outside it is not settled here (low confidence either way):
  ask a notified body before an order button crosses borders. Lifting eyes on a bucket would bring lifting rules in.
- Never serve DXF or STEP to the public: show a mesh and the måttskiss. Queue the builds and limit the request rate.

## Order of work

1. **Now, in the shop:** a seller answers an inquiry with `python -m bucketgen customer ... --build OUT` and sends the
   måttskiss. This tests the customer level on real customers at no web cost.
2. **A quote-request page:** the prototype page's live preview with the customer level's inputs; "Request quote" sends
   the brief, the job file and the måttskiss to the shop; the engineer opens it with Edit bucket in Fusion.
3. **A direct order** for the proven range, once the strength basis, the price model and the CE answer exist.
