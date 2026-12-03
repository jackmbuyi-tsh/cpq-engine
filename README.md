# cpq-engine

A configure-price-quote engine, the kind of system behind Salesforce CPQ. A sales rep picks a product (a server, a software bundle, an industrial machine); the engine makes sure the configuration is valid, then prices it correctly. CPQ rules often become so tangled that nobody can explain why an option is blocked or why a price came out the way it did. This engine is fast, correct and explains itself:
- **configuration rules**: A requires B, C excludes D, "at most 4 drives per chassis", options that depend on other options, solved by constraint propagation instead of a pile of scripts
- **explanations**: when an option is blocked, the chain of rules that blocks it
- **price waterfall**: list price, volume tiers, discount schedules, partner margin, manual discount, with approval thresholds triggered by margin
- **bundles** where child prices depend on the parent
- **amendments**: adding licences mid-contract with prorated prices and co-terming to the original end date

## The hard problem

Sound and complete rule propagation with explanations: the engine must never accept an invalid configuration and never block a valid one, on catalogues with thousands of interacting rules, and every block must come with the exact chain of rules that causes it.

## Targets

- with 2,000 products and 10,000 rules, any configuration validated in under 50 ms on 4 cores
- never accepts an invalid configuration and never blocks a valid one, checked against a brute-force solver on small catalogues
- every blocked option comes with a correct explanation
- every price traceable step by step through the waterfall to the cent; proration matches hand-worked examples

## Plan

1. Catalogue model (products, options, bundles, attributes), rule language and parser, brute-force reference checker.
2. Constraint propagation engine with explanations, performance on large catalogues.
3. Price waterfall, discount schedules, approval thresholds.
4. Quotes and contract amendments with proration and co-terming, property-based tests.

## Stack

Python 3.12, `decimal` for prices, PostgreSQL for catalogues and quotes, SQLAlchemy 2, FastAPI, pydantic, pytest and hypothesis. The constraint solver is written in the project, with no external solver library. Catalogues are generated with seeds. No internet, GPU or Docker needed.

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
