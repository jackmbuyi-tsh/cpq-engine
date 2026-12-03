# cpq-engine

A configure-price-quote engine. A sales rep picks a product (a server, a
software bundle, an industrial machine); the engine keeps the configuration
valid, explains why an option is blocked, and prices it through a traceable
waterfall: list price, volume tiers, discounts, partner margin, approvals.

## Targets

- 2,000 products and 10,000 rules: any configuration validated in under 50 ms on 4 cores
- never accepts an invalid configuration, never blocks a valid one (checked against a brute-force solver on small catalogues)
- every blocked option comes with the chain of rules that blocks it
- every price traceable step by step to the cent; proration matches hand-worked examples

## Status

This is the starting scaffold.

| Area | State |
|---|---|
| Catalogue: products, range-priced volume tiers, rules (requires, excludes, max quantity), reference checks | done |
| Configuration check against each rule | done |
| Blocked options from direct exclusions, with the rule that blocks them | done |
| Price waterfall: list, volume tier, discount %, every step recorded | done |
| `POST /quote` API | done |
| Rule propagation (indirect requires/excludes), explanations as rule chains | planned |
| Bundles, option groups, attribute rules, rule language and parser | planned |
| Brute-force reference solver, generated large catalogues, 50 ms target | planned |
| Discount schedules, partner margin, approval thresholds | planned |
| Quotes and amendments: proration and co-terming | planned |
| PostgreSQL storage, property-based tests | planned |

`tests/test_cpq.py` has one test marked `xfail(strict=True)`: choosing the
high-performance CPU requires the 1100 W PSU, which excludes the 750 W PSU, but
the 750 W PSU is not reported as blocked yet.

## Run

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
uvicorn cpq.api:app --reload
```

## License

MIT, see [LICENSE](LICENSE).
