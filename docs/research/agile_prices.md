# Agile historical price notes

Sources accessed 2026-12-18.

Octopus documents the API base `https://api.octopus.energy/v1/`, product listing and an Agile example: `products/AGILE-18-02-21/electricity-tariffs/E-1R-AGILE-18-02-21-C/standard-unit-rates/` with `period_from` and `period_to`. The example is an historical product and tariff, not a choice for this study. The response includes `valid_from`, `valid_to`, `value_exc_vat`, `value_inc_vat` and `payment_method`; the example is in reverse chronological order and contains negative values. Paginated responses supply a `next` link. [Octopus API basics](https://docs.octopus.energy/rest/guides/api-basics/).

The price endpoint returns electricity unit rates in pence per kWh, and the API provides both VAT-exclusive and VAT-inclusive values; consult the product and tariff detail to identify the relevant tariff and region. [Octopus endpoints](https://docs.octopus.energy/rest/guides/endpoints/). For consumer inclusive prices, select `value_inc_vat` and divide by 100 for GBP/kWh; do not add VAT again. This is a proposed data convention pending study owner selection.

Datetime parameters should include an explicit timezone: absent one, the API assumes Europe/London, so results vary between GMT and BST. [Octopus API basics](https://docs.octopus.energy/rest/guides/api-basics/). The UK advances clocks one hour in March and reverses them in October. [GOV.UK](https://www.gov.uk/when-do-the-clocks-change). A local 16:00-to-next-day-16:00 window crossing that change contains 46 or 50 half-hours, respectively; it starts on the preceding local date. Verify actual timezone-aware boundaries, sort by instant, and reject missing, duplicated or non-contiguous half-hour intervals as well as non-48-slot windows. This is a derived implementation check, not a claim about API filtering semantics.

## Open questions

- Which product version, region and date range should be fixed? Region mapping and historical coverage must be checked against the chosen product detail; the example suffix C is not established here as a specific region.
- Confirm inclusive VAT is the intended study convention and whether payment method needs filtering.
- UNVERIFIED: exact endpoint boundary inclusion semantics; request sufficient coverage and filter locally by interval boundaries.

## Documented fixture example and product discovery

Octopus documents a domestic Agile product `AGILE-FLEX-22-11-25`, available from 2022-11-25 in its example metadata, and a concrete historical request for region code C: [2023-03-26 fixture request](https://api.octopus.energy/v1/products/AGILE-FLEX-22-11-25/electricity-tariffs/E-1R-AGILE-FLEX-22-11-25-C/standard-unit-rates/?period_from=2023-03-26T00:00Z&period_to=2023-03-26T01:29Z). The documentation reproduces its three returned records. Product discovery supports `available_at` and details support `tariffs_active_at`; the details expose single-register tariffs by region and links to price histories. The code C's geographic name remains UNVERIFIED. Price endpoint filtering differs from consumption: Octopus describes only the exact requested period rather than every overlapping record; its 02:30 to 03:00 example yields one price. Sort returned intervals locally; price endpoint does not support `order_by`. [Octopus endpoints](https://docs.octopus.energy/rest/guides/endpoints/) (accessed 2026-12-18).
