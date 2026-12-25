# CircuitScout AI

**What do I still need to buy to build this?** CircuitScout helps students and makers turn an electronics idea into an editable parts list, subtract the parts they own and compare the cost of getting the rest.

![CircuitScout dashboard with the project builder and catalogue](docs/dashboard.png)

## Try a wireless robotic hand

1. Open **Project Builder** and click **Wireless robotic hand**. Enter Paris, France, a budget of 120 and EUR. Keep the example exchange rate of 1.15 and select Hybrid AI.
2. Analyse with an empty inventory. The example uses two ESP32 boards, five SG90 servos, a PCA9685, five flex sensors and one jumper wire kit.
3. Set **Owned** to 2 for ESP32 DevKit and 5 for SG90. Press Enter after each edit.
4. Open **Find suppliers for this list** and expand the project shopping list. The remaining items are one controller, five sensors and a wire kit.

| Catalogue estimate | Empty inventory | With the boards and servos |
|---|---:|---:|
| Units to buy | 14 | 7 |
| Parts | €102.93 | €67.28 |
| Budget left before delivery | €17.07 | €52.72 |

Those seven owned units account for €35.65 of the estimate. These are sample catalogue values, rounded per unit. The list is a starting point for electronics planning. It omits mechanical parts and may omit power, wiring and other design requirements.

## Run locally

Tested with Python 3.12. From a terminal on macOS or Linux, run

```bash
git clone https://github.com/kponomareva452-hue/CircuitScout-AI.git
cd CircuitScout-AI
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local URL printed by Streamlit. On Windows, activate the environment with `.venv\\Scripts\\Activate.ps1` in PowerShell. No paid model or API key is required.

## Why use a hybrid recommender?

“Build a robotic hand” calls for a set of related parts. “Only five SG90 servos” calls for one specific item. Retrieving the nearest project for both questions can put unwanted parts in a basket.

- **Project retrieval** — scikit-learn fits a TF-IDF vocabulary on 25 reference descriptions. Cosine similarity ranks the matches. The top project supplies candidate IDs when the score reaches 0.25. Similarity describes word overlap.
- **Direct requests** — the hybrid matcher recognises part names and explicit exclusions, combines named items with project suggestions where appropriate and falls back to keyword rules when retrieval finds no usable match.
- **Intent and requirements** — rules screen out some ambiguous and unsupported requests. Feature matching links requested functions to catalogue parts. Conflict resolution filters competing suggestions when the request specifies a preference.
- **Planning** — editable quantities, selected compatibility rules, stock subtraction and basket arithmetic run separately. Compatibility warnings cover only the specific cases in the data files. Verify your exact modules and electrical requirements independently.

## Evaluation on 50 synthetic requests

Run `python benchmark_final.py` to score the current checkout using the Hybrid AI path from Project Builder. It writes per-request predictions, missing parts and extras to `benchmark_current_results.csv`. The [original comparison](https://github.com/kponomareva452-hue/CircuitScout-AI/tree/0c82333754bcbc443dd46f1d025e39386f6952cd) preserves the experimental scripts and results.

| Engine | Mean per-request F1 | Exact component sets | Quantities | Exclusions |
|---|---:|---:|---:|---:|
| Previous main (561381c) | 77.7% | 21/50 | 4/6 | 3/3 |
| Integrated hybrid | 83.9% | 29/50 | 6/6 | 3/3 |

F1 balances precision and recall over component names. An empty recommendation for an expected empty set scores 1. Exact sets ignore quantities, which are checked separately. These are synthetic cases. The 15 realistic prompts remained difficult, with F1 falling from 66.7% to 65.4% and only 2 exact sets in either version. Review the editable list before ordering.

Run `python -m unittest test_intent test_requirements test_builder_navigation test_inventory_suppliers` for the engine and customer workflow tests.

## Development checks

Exact matches compare the entire set of returned catalogue IDs with hand-written expectations. These small development sets helped refine the matcher. They do not measure performance on arbitrary new projects, quantity accuracy or electrical safety.

| Run | Rules | TF-IDF | Hybrid |
|---|---:|---:|---:|
| `python evaluate.py` | 5/12 | 6/12 | 12/12 |
| `python challenge.py` | 0/16 | 4/16 | 16/16 |

Run `python check_demo.py` to reproduce the hand inventory example and map handoff. Run `python check_optimizer.py` to reproduce the delivery comparison with fixed sample offers. To run every offline check on macOS or Linux, use

```bash
for test in check_*.py; do python "$test" || exit 1; done
```

## Choosing a basket

![Sample order comparison with five servos and a PWM controller](docs/basket.png)

In a separate test, five servos cost €17.50 plus €3 delivery. One controller costs €6.99 plus €6 delivery, another €7.50 plus €2. The second basket costs **€30.00 delivered** against **€33.49** for the first. These are test quotes.

The planner compares fully quoted combinations, with one source per component and a limit of 4,096 combinations. Choose lowest delivered cost, fewest orders or a balance between them. Blank delivery fees remain unknown. Selected French retailer pages support price checks. Other offers and most delivery quotes require manual entry. Confirm the exact model, taxes, price and stock at checkout. CircuitScout places no orders.

## Finding a supplier

![Saved Paris directory and shop cards](docs/suppliers.png)

The Supplier Map combines a saved Paris directory with optional OpenStreetMap searches. A project can rank shops by product links, category evidence and weaker name clues. A listing cannot confirm stock. The distance view gives straight-line estimates and compass directions when street tiles are unavailable.

## Data and privacy

- Inventory quantities can persist in browser storage for the same site, port and browser profile. Export a CSV before clearing site data or changing devices. The app processes quantities in the Streamlit session.
- City centres use an adapted [GeoNames](https://www.geonames.org/) index under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright).
- The map loads external resources. Nearby searches send the rounded starting point and radius to Overpass. Directions links include the starting point. Use a public location for demos.
- Price checks request selected product pages. Stock, prices and online services can change or become unavailable.

## Project history

Built for ForgeHacks December 2026. A prior robotic hand project inspired the example. The hackathon software includes the catalogue, recommendation pipeline, compatibility checks, inventory, supplier search and basket planner. ChatGPT and Codex assisted with development, debugging, testing and documentation.

Project code uses the [MIT license](LICENSE). Third-party data retains its own terms.
