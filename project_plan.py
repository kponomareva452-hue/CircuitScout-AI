"""Portable, script-free project summary for printing or saving as PDF."""
from html import escape
from prices import SYMBOLS, shopping_list, unit_cents


def project_plan(project, parts, budget, currency, rate, warnings):
    basket, total, saved = shopping_list(parts, rate)
    symbol = SYMBOLS[currency]
    remaining = round(budget - total, 2)
    status = "Remaining" if remaining >= 0 else "Over budget by"
    rows = []
    for part in parts.itertuples(index=False):
        need = int(part.quantity)
        owned = int(part.owned)
        buy = max(need - owned, 0)
        price = unit_cents(part.price_gbp, rate)
        rows.append(f"""<tr><th scope="row">{escape(part.name)}</th>
        <td>{need}</td><td>{owned}</td><td>{buy}</td>
        <td>{symbol}{price/100:.2f}</td><td>{symbol}{price*buy/100:.2f}</td></tr>""")
    checks = "".join(f"<li>{escape(str(w))}</li>" for w in warnings)
    checks = checks or "<li>No conflicts detected by current rules.</li>"
    return f"""<!doctype html>
<html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CircuitScout AI | Project plan</title>
<style>
*{{box-sizing:border-box}} body{{margin:4% auto;padding:0 4%;max-width:980px;color:#142336;
font:16px/1.5 system-ui,sans-serif}}header{{border-top:5px solid #ff792b;padding-top:1em}}
strong{{color:#a44000;letter-spacing:.1em}}h1,h2{{line-height:1.2;overflow-wrap:anywhere}}
h1{{font-size:1.6em}}h2{{font-size:1.2em;margin-top:1.7em;break-after:avoid}}
section{{display:flex;flex-wrap:wrap;gap:1em;border-block:1px solid #bcc8d5;padding:1em 0}}
section div{{flex:1;min-width:9em}}b{{display:block;font-size:1.35em}}
main{{overflow:auto}}table{{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}}
th,td{{padding:.6em;text-align:right;border-bottom:1px solid #ccd5de;white-space:nowrap}}
th:first-child{{text-align:left;white-space:normal}}thead{{color:#425771}}
li{{overflow-wrap:anywhere}}footer{{color:#485970;font-size:.86em;margin-top:2em}}
@page{{margin:16mm}}@media print{{body{{font-size:10pt;margin:0;padding:0}}
main{{overflow:visible}}tr,li,section{{break-inside:avoid}}}}
</style>
<header><strong>CIRCUITSCOUT AI / PROJECT PLAN</strong><h1>{escape(project.strip())}</h1></header>
<section><div>Before inventory<b>{symbol}{total+saved:.2f}</b></div>
<div>Saved with stock<b>{symbol}{saved:.2f}</b></div>
<div>Parts to buy<b>{symbol}{total:.2f}</b></div>
<div>{status}<b>{symbol}{abs(remaining):.2f}</b></div></section>
<p>Budget {symbol}{budget:.2f} · {currency} · Delivery excluded</p>
<h2>Parts checklist · {int(basket.quantity.sum())} units to buy</h2>
<main><table><thead><tr><th>Component</th><th>Required</th><th>Owned</th><th>To buy</th>
<th>Unit</th><th>Subtotal</th></tr></thead><tbody>{''.join(rows)}</tbody></table></main>
<h2>Compatibility checks</h2><ul>{checks}</ul>
<footer>Only selected I²C and signal rules are checked. Verify your wiring and specifications separately.
The manual voltage calculator is excluded. Catalogue estimates use 1 GBP = {rate:g} {currency}.
Confirm prices, availability and delivery before ordering.</footer></html>""".encode("utf-8")
