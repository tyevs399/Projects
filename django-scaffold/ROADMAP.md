# Blue Trestle Product Roadmap

## Direction

Launch Blue Trestle first as a curated, single-operator shop for defensive security, authorized testing, and ESP32/electronics bench work. Prove that customers want the catalog and project guides before investing in multi-vendor marketplace features.

The current app is a local prototype: it has a product catalog, category/search/sort browsing, a session bag, project guides, Django admin, local product images, and a Stripe test-mode path. It is not ready to accept live orders. Shipping, tax, fulfillment, refunds, production operations, and supplier-verified product data are not complete.

## Roadmap at a glance

| Phase | Focus | Outcome |
|---|---|---|
| 0. Validate the offer | Customers, suppliers, and product scope | A credible, purchasable catalog rather than sample data |
| 1. Launch readiness | Operations, policies, and production foundations | Safe private beta with test payments |
| 2. Private beta | Fulfillment and customer support | First real orders handled reliably |
| 3. Improve discovery | Category browsing, projects, and lifecycle | Repeatable acquisition and learning loops |
| 4. Marketplace decision | Seller and platform model | Expand beyond a curated shop only if the evidence supports it |

Timing below is indicative for one small product/engineering team; validation and supplier lead times may change it.

## Phase 0 — Validate the offer (1–2 weeks)

**Build and decide**
- Interview 8–12 ESP32 builders, IT/security practitioners, and educators about what they buy repeatedly, where they buy it, and what they need to verify before purchase.
- Select one initial customer segment and define the first jobs the shop serves (for example: protecting accounts, diagnosing owned cabling, and building a local ESP32 project).
- Confirm 10–20 launch SKUs with real suppliers: exact model/revision, connector or pinout compatibility, included contents, warranty, lead time, wholesale cost, minimum order, and return eligibility.
- Replace every placeholder name, price, stock quantity, and representative photo with supplier-verified data. Keep products unavailable until those details are confirmed.
- Decide whether Blue Trestle will stock inventory, dropship, or buy after order; calculate gross margin after payment fees, shipping, packaging, returns, and support.

**Exit gate**
- One clear target segment and value proposition.
- At least 10 supplier-confirmed SKUs with image rights and landed-cost estimates.
- A positive contribution margin on the planned order types, or an explicit decision to revise pricing/assortment.
- No unsupported or misleading claims about product compatibility, certification, or performance.

## Phase 1 — Launch readiness (2–4 weeks)

### Commerce and operations
- Choose the legal seller/merchant of record, initial service region, shipping origin, carriers, shipping rates, delivery promises, tax approach, cancellation window, return/refund policy, and warranty/support ownership.
- Implement shipping address validation, shipping charges, tax calculation as applicable, and an order total that is calculated server-side and shown before payment.
- Add order lifecycle states for paid, processing, shipped, delivered, cancelled, refunded, and failed; capture tracking and customer-facing status.
- Add transactional email for order receipt, shipping updates, cancellation, refund, and support contact. Ensure messages only describe verified payment/order states.
- Define inventory reconciliation and low-stock handling; test concurrent checkout and webhook/reconciliation paths against the production database choice.

### Product and trust
- Add verified specifications, compatibility notes, what's included, warranty/returns, and clear disclosures for security keys, network tools, ESP32 boards, and electrical bench products.
- Add accessible support, privacy, terms, shipping, and returns pages.
- Add an image/brand licensing checklist and a supplier/product data review before publication.
- Keep all cybersecurity positioning defensive: products and project examples must be framed for equipment/accounts the customer owns or is authorized to assess.

### Production engineering
- Configure secrets from a deployment secret store; disable debug; set allowed hosts, HTTPS, secure cookies, CSRF trusted origins, and security headers.
- Choose and configure production hosting, managed database, static asset delivery, backups, error monitoring, log retention, uptime monitoring, and a tested restore procedure.
- Add rate limits and abuse monitoring to checkout, forms, and webhook endpoints; verify access controls and admin MFA/strong authentication.
- Run end-to-end payment tests for successful, failed, cancelled, expired, duplicated, delayed, and refunded payments. Confirm stock remains correct after retries and worker restarts.
- Perform a pre-launch privacy/security review and document incident, refund, and fulfillment runbooks.

**Exit gate**
- All prices, inventory, shipping, tax, and order totals are correct in end-to-end staging orders.
- No live payment is enabled until legal, tax, supplier, refund, and fulfillment owners are assigned and tested.
- Staging payment-to-fulfillment runbook passes with test cards and webhook retries.
- Backups restore successfully; monitoring and support contact are active.

## Phase 2 — Private beta (2–4 weeks)

- Invite 20–50 customers from the chosen segment; initially cap order volume to what the team can fulfill manually.
- Use Stripe test mode until the Phase 1 exit gate is met. Then enable live payments only for the confirmed region and explicitly approved SKUs.
- Review every order manually at first; record inventory discrepancies, shipping exceptions, support questions, cancellations, and returns.
- Run short post-purchase interviews and ask whether specifications and compatibility notes were sufficient to choose confidently.
- Fix checkout friction and fulfillment defects before adding assortment or paid acquisition.

**Beta scorecard**
- Successful checkout completion and payment-confirmation rates.
- Order accuracy and on-time shipment rate.
- Refund, cancellation, and support-contact rate.
- Contribution margin per order after actual fulfillment costs.
- Customer feedback on trust, compatibility, and product usefulness.

**Exit gate**
- Four consecutive weeks with accurate inventory and order records, no unresolved payment/stock mismatch, and a fulfillment process the team can repeat.
- A measured contribution margin and evidence customers return or recommend the shop.
- Address all high-severity customer-impacting issues before wider launch.

## Phase 3 — Improve discovery and repeat use (ongoing after beta)

- Improve category filters using customer language and verified facets (connector, board family, cable standard, skill level, and use case).
- Add comparison tables and compatibility checklists only where the underlying product data is verified.
- Expand the tutorial library around supported products: ESP32 sensor builds, cable termination/testing, FIDO2 account setup, and safe bench practices.
- Link tutorials to complete bills of materials, label optional versus required parts, and identify non-catalog prerequisites.
- Add product reviews or customer build notes with moderation and clear disclosure of incentives; avoid fabricated testimonials.
- Add opt-in release/restock emails and educational updates. Do not send marketing email without consent.
- Use privacy-conscious analytics and explicit event names to diagnose catalog-to-cart, checkout, search, and tutorial-to-product drop-off.
- Add assortment or paid marketing only when unit economics and fulfillment capacity remain healthy.

**Success indicators**
- More qualified product views reaching add-to-cart and completed purchase.
- Lower compatibility-related returns and support contacts.
- Repeat purchases or tutorial-assisted conversions without reducing contribution margin.

## Phase 4 — Marketplace decision (after at least 3 months of operating evidence)

Start with a curated single-operator store. Consider multi-vendor only if customer demand, supplier interest, and operational capacity justify it.

Before multi-vendor development, decide:
- Seller onboarding, identity/business verification, product approval, prohibited-items policy, and ongoing compliance.
- Who is merchant of record, who collects tax, how commissions and payouts work, and who handles refunds, chargebacks, warranties, and customer disputes.
- Inventory and shipping responsibility, service-level expectations, product liability, and seller suspension/removal.
- Whether a marketplace payments product and jurisdiction-specific legal review are required.

**Go/no-go gate**
- At least 3 committed suppliers willing to meet documented service levels.
- Demonstrated customer demand for broader seller choice, not just a larger first-party catalog.
- A reviewed legal/tax/payment operating model and positive marketplace unit economics.
- A named owner and budget for seller support, moderation, disputes, and compliance.

If these criteria are not met, keep Blue Trestle curated and invest in better sourcing, product data, and tutorials instead.

## Not in the first launch

- Multi-vendor accounts, seller dashboards, split payments, and seller payouts.
- International shipping, multi-currency pricing, or unverified tax automation.
- Autonomous or weaponizable drone/ESP32 projects; the drone tutorial remains a manually piloted, prop-guarded build with read-only telemetry.
- Live checkout using demo prices or inventory.
- Growth features that require collecting personal data before their value and privacy requirements are clear.
