# Fleet Command

The repo is still named fleet-lookup. Fleet Command is the name of the app, for internal City use only.

City of Fort Lauderdale Public Works fleet management app, built by Drew Newstrom (Fleet Division Manager) to replace Collective Data. Anthony Casale collaborates through GitHub. Do not rebuild anything from scratch. Everything lives in this repo.

## Files

- index.html is the whole app, one IIFE of vanilla ES5 JavaScript plus the CSS. Use only ES5 (no arrow functions, let, const or template strings).
- vehicles.json, workorders.json, tags.json, parts.json, replacement_plan.json and equipment_plan.json are the data the app loads.
- replacement_plan.json holds vehicles only. Fleet Equipment (assets that are not V numbers) and Non Targeted assets (Z then a letter) are not in it, and Non Targeted units are in no replacement plan. It is built from the Collective Data Fleet Plan CSV export with `node tools/build_plan.js path/to/FleetPlan.csv`. The CSV itself is not stored in the repo. Fiscal years run Oct 1 to Sep 30 and are named for the year they end (FY2027 is Oct 1, 2026 to Sep 30, 2027).
- equipment_plan.json is the published FY 2027 to FY 2036 Fleet Services Critical Equipment Replacement Plan (LTC No. 26-186, Attachment 9), grouped by item type with no unit numbers. It was parsed from the PDF and the totals match the published totals. Replace it when a new version is published. Rows carry a `u` array of unit numbers, shown in a Unit Numbers column. Drew asked for units to be assigned to plan years even where the dates may move, so the assignment is by item type in year order (two-post lifts in pairs, compressors, wheel lifts, tire changers, A/C machines, alignment rack). Unit numbers are for Drew's own use and come out before the plan is shared. Plan lines with no matching unit (Gates/Motors, EV Fast Charger, Floor Scrubber, Wheel Balancer, Vacuum, Metal Forming Machine, Disc Brake Dolly, Pressure Washer, Welder and Torch) are blank.
- The work order page (#wo/N) has Main fields, one WO Notes box (tech notes, complaint and comments together) and a Work Details table. workorders.json has one work code per work order (`x`), so each work order shows one job today. If a work order record carries a `j` array of `{x, s, k}` jobs (work code, status, cost), the page lists every job and puts each parts request under the job named in the request's optional `job` field, or under the first job. Parts under a job come from Parts Requests. The page also has a Part Requests section with the same cards as Parts Review but read only (no ETA box or action buttons, parts can still be opened) and an Activity table that merges everything on the work order, newest first. That covers opened and closed, every status change, tech notes, tech clock in and out, and every part event (requested, approved, ordered, ETA changes, each receipt, picked up). Work Details rows for parts show the part status and, for partial ones, how many arrived.
- Parts Review (#parts, also #parts/review) is the only parts page. The old Parts View was removed because parts staff work from the review queue. It lists work orders with status Awaiting Parts, Parts On Order or Parts Available, longest in status first, with columns for time in status, ETA and days open. Time in status comes from the work order status log (wolog), then from the part request timestamps, and falls back to the opened date (shown muted) for work orders with no tracked change. Requests over $1,000 waiting on approval show in a red Needs Approval box above the list (hidden when there are none). The detail panel for the selected work order is slim on purpose. The header carries the status tags and the repair location (Fire Shop, Small Engine and so on) with an Open Work Order button, with no opened date, days open or time in status. Below it is one card per part request, then Parts Used (only when there are any), Status History and Tech Notes. A card shows a chip, the total, one row per part, stacked lines (Requested X ago, then On order for Y, Available for Y and so on), the ETA with a Past ETA flag and an ETA history toggle (each change with who, when and days moved), an ETA date box with Set ETA, and a separate action row (approve, deny, Mark ordered, Parts arrived) under a divider. Parts staff sign in at the top, and a click while signed out opens the sign in. Each part row shows how many arrived (4 of 5 received) with its own chip (Not ordered, On order, Partial, Received, Picked up). Clicking a row opens that part with unit price, line total, a timeline of request, order and every receipt (who, when, running count) and, while the request is on order, a Receive box that records a partial receipt. Parts arrived receives everything still outstanding. A request stays On Order (chip Partly Received) until every piece is in, then becomes Available. Receipts live in `items[].rlog` as `{q, by, at}`. Requests with no rlog that are Available or Picked Up count as fully received at readyAt. ETA is still per request, not per part. Show more info expands the step by step timeline. It reuses the work order data and wo_parts.json, so there is one work order page for everyone and no separate parts version of it. Part status and ETA from Collective Data are not in any export, so only requests made in Fleet Command carry them.
- wo_parts.json is parts used per work order, keyed by WO number. Each line is [item number, description, price, qty, total, category]. Free-text entries typed by techs (Wiper blades, brake cleaner) have a blank item number. The work order page loads it on demand and lists the lines under the first job as Used. It is built with `python3 tools/build_parts_usage.py WorkOrderPartUsage.xlsx InventoryReport.xlsx` from the Collective Data Work Order Part Usage and Inventory exports. The spreadsheets are not stored in the repo. The export ends with Grand Total rows, which the script skips. Loaded Dec 14, 2026 (WOs from Jan 2 to Dec 3, 2026, $2,006,024.02).
- demo_seed.json is sample part requests (49), status changes (213) and tech notes on real work orders, with a few partial receipts (5 asked and 4 received, a part received in two shipments), made with `python3 tools/build_demo_seed.py`. The 33 work orders now in a parts status get a request history and the rest are closed work orders from the last 75 days with full request cycles. Times are best guesses and every record has demo:1. When there are no part requests, Parts Review loads it once per browser (right away in local storage mode, after 3 seconds in the shared modes). Reset sample data puts every sample record and its work order status back to the original, and Clear sample data removes only demo records. Delete the file, the script and the buttons once real data is in.
- inventory.json is the Collective Data inventory item master (item number, category, type, description, unit, manufacturer, qty on hand). Nothing in the app loads it yet. It has 14,203 rows and only 10 show a quantity on hand. A few Type values were damaged by Excel (read as times) and are blank.
- parts_catalog.csv is the same parts data as a flat file for Excel.
- server.js is the later self-hosted version (SQLite). Not in use yet.
- tests/smoke.js is a fake-DOM test. Run it with `node tests/smoke.js`. Every line should print ok. It stops at the first failure and prints EXC FAIL with the check name.

## Routes

#dash (start page when no route is given), #wo, #wo/N, #shop (Tech View), #mgr (Manager View), #parts (Parts Review, also #parts/review), #reports (report list), #reports/parts (Parts Catalog report), #reports/replacement (Replacement Plan, vehicles), #reports/equipment (Equipment Replacement Plan), #V10060~Tab (vehicle).

## Rules decided with Drew

- One clock at a time per tech, several techs per vehicle.
- Anthony approves parts over $1000.
- Techs share computers or tablets.
- Vector sees exactly what the City sees.

## Publishing the live page

A chat can only change an artifact it created itself. Do not look for the old artifact. Create a new one from the files in this repo.

1. Before the first publish, declare capabilities with db, user and downloads (declare_capabilities with {db:{},user:{},downloads:true}). Reports download needs downloads.
2. Call publish_files with no slug, a title, and these nine files from the clone: index.html, vehicles.json, workorders.json, tags.json, parts.json, replacement_plan.json, equipment_plan.json, wo_parts.json, demo_seed.json.
3. For later updates in the same chat, call get_artifact for the current version, then publish_files in patch mode with that base_version and only the files that changed.
4. Never share the artifact. It stays private to Drew.
5. A new artifact starts with empty saved data (clocks, assignments, parts requests, statuses). That is expected.

## Working style

- Run `node tests/smoke.js` before every commit and publish. Say plainly what is untested, since nothing has been checked in a real browser.
- Commit to main and push. End every commit message with the attribution lines the session gives you.
- Replies to Drew are short and direct. No filler, no stock AI phrases, no em dashes, no mid-sentence colons, no all-caps words except acronyms, title-case headers. Do not narrate tool use.

## Open items

- wo_parts.json has 89 work orders (6101388 and up, Nov 25 to Dec 3) that are not in workorders.json yet. They need a newer work order export before they show on the work order page.

- 236 parts have no brand. Prefixes still unidentified: FIL, BK, LIT, TR, NCP, OWINP, PBCAR, PBC, ECHAR, NOL, QTBBC. Guessed and awaiting confirmation: ACD, IB, CAR, ANC, MPR, MBZ, TYT, KIA, HND, INT, MCB, GAT, FEL, MOG, LUC.
- Drew will supply better parts data (PO number, vendor, ordered and received dates), a parts staff list, the 10-year replacement plan and Chelsy's DMV reports.
- Parts flow ideas not decided: vendor and PO field, stock-parts list that skips requests, required price estimates on typed parts, per-part ETA and ordering, tech pickup of partial receipts, parts totals in work order cost, editable tech notes.
- Work order lines (several work codes per work order, such as Engine and PM) are not in the current export. Drew needs an export with them to show every job on a work order.
- The dashboard has a Parts and Status Time section. Request to order, order to available, available to pickup and request to available come from part request timestamps in the selected period. Past ETA counts ordered requests whose ETA date has passed. The Average Time in Each Status card uses the wolog status changes made in Fleet Command (the first status of an older work order is not counted, since its start was never tracked). Both stay empty until requests and status changes are made in the app. Ideas not built yet include approval wait as its own metric and a late ETA list.
- Later: corrected downtime calculation, supervisor views, EJ Ward meter feed, Parts Requests, Downtime report, server.js login for outside access.
- The city attorney extended the public GitHub repo until January 31, 2027. It must come down by then. Plan where the app lives next (private artifact or self-hosted server.js) before that date.
