# FRONTEND ARCHITECTURE

## 1. Stack

Vue 3 Composition API, Vite, Pinia, Vue Router, Axios, local Tailwind
CSS, CSS design tokens, Lucide Vue Next, TradingView Lightweight Charts,
local Inter font.

Core application must not depend on CDN availability.

## 2. Proposed structure

``` text
newbiestocks-fe/src/
├── assets/
│   ├── fonts/
│   ├── images/
│   └── styles/
│       ├── colors.css
│       ├── theme.css
│       ├── typography.css
│       ├── responsive.css
│       └── global.css
├── components/
│   ├── base/
│   ├── layout/
│   ├── charts/
│   ├── stock/
│   ├── portfolio/
│   ├── ai/
│   ├── news/
│   └── notification/
├── layouts/
├── views/
├── composables/
├── stores/
├── services/
├── router/
├── utils/
└── constants/
```

## 3. Component responsibilities

-   `base/`: generic controls such as BaseButton, BaseInput, BaseSelect,
    BaseBadge, BaseCard, BaseModal, BaseTable, BasePagination,
    BaseTooltip, BaseSkeleton.
-   `layout/`: AppHeader, AppSidebar, AppLayout, AppBreadcrumb, mobile
    navigation.
-   `charts/`: reusable candlestick, line, volume, indicator, and
    portfolio charts.
-   `stock/`: StockSearch, StockPriceCard, StockInfo,
    StockFavoriteButton, StockSignalBadge.
-   `portfolio/`: PortfolioSummary, PositionTable, TransactionForm,
    ProfitLoss.
-   `ai/`: AISignalCard, AIRecommendation, AIConfidence, AIExplanation,
    AIPositionSizing.
-   `news/`: NewsCard, NewsFeed, NewsImpactBadge, EconomicCalendar.
-   `notification/`: NotificationBell, NotificationDropdown,
    NotificationToast, NotificationCenter.

Feature-specific components may live within a feature folder if not
genuinely reusable. Do not force every component into global scope.

## 4. Naming and API

-   `Base*`: generic reusable UI.
-   `App*`: application shell/layout.
-   Domain names: feature-specific components.
-   Props pass data/configuration.
-   Emits report user interactions.
-   Slots provide controlled composition.
-   Avoid implicit global mutable state inside components.

## 5. Separation of concerns

-   Views: compose page layout and coordinate page-level interactions.
-   Components: present UI and local interaction.
-   Composables: reusable frontend behavior.
-   Stores: shared client state (auth, theme, market cache, portfolio,
    favorites, notifications).
-   Services: API communication and serialization.
-   Backend: authoritative business logic, data access, ML and risk
    computation.

No direct provider API calls from browser. No secrets in frontend.

## 6. Suggested stores

-   `authStore`
-   `themeStore`
-   `marketStore`
-   `portfolioStore`
-   `favoriteStore`
-   `notificationStore`
-   `settingsStore`

## 7. Suggested composables

-   `useStock`
-   `usePortfolio`
-   `useStockSignals`
-   `useNotifications`
-   `useResponsive`
-   `usePermissions`

## 8. Suggested services

-   `api.js`
-   `authService.js`
-   `stockService.js`
-   `marketService.js`
-   `portfolioService.js`
-   `newsService.js`
-   `signalService.js`
-   `notificationService.js`
-   `settingsService.js`

## 9. Design tokens

Centralize color, spacing, typography, radius, shadow, z-index, and
motion tokens. Components must consume tokens instead of hardcoding
palette values.

Light/dark themes must each define: - app background; - surface/elevated
surface; - primary/secondary text; - muted text; - border; - interactive
states; - semantic status colors; - chart series colors.

Use responsive typography via clamp() and local font files. Respect
reduced motion preferences.

## 10. Layout and responsiveness

-   Header 56--64px.
-   Sidebar 220--240px expanded, 64--72px collapsed.
-   Mobile sidebar as drawer.
-   Breakpoints: 320--767, 768--1023, 1024--1439, 1440+.
-   Tables scroll internally.
-   Charts resize with their containers.
-   Modals fit viewport and have usable touch targets.
-   No page-wide horizontal overflow.

## 11. UX states

Every data-driven page should support: - loading/skeleton; - empty
state; - error and retry; - stale/delayed data indication; - permission
denied; - partial data/provider unavailable; - success/confirmation.

## 12. Performance

Use route-level lazy loading, component lazy loading for heavy charts
where useful, pagination/virtualization for large datasets, debounced
search, cached state, and avoid unnecessary reactive recomputation.


## Control sizing with Tailwind (2026-11-28)

Tailwind v4 is installed locally through `@tailwindcss/vite`. The entry `src/assets/styles/tailwind.css` imports the theme and utilities only; existing layout/design-token styles remain in place. No CDN or runtime framework dependency is introduced. Dependencies are development-only; the tradeoff is a larger build toolchain for a single reusable utility system.

Global control sizing is declared with literal Tailwind descendant variants in `src/App.vue`: `px-3` / `py-2` (12px horizontal / 8px vertical with the existing 16px root). Important modifiers let these utilities take precedence over legacy scoped padding. Text inputs, native selects, textareas, BaseSelect triggers, date triggers and regular buttons use this sizing throughout routed pages. Single-line controls share the minimum-height calculation from line height / 15px icon plus 16px padding and 2px borders; legacy fixed heights are overridden with `h-auto`. Font sizes remain governed by their current components.

Checkboxes, radios, ranges, file/color/image inputs, icon-only buttons, sidebar overlay, favorite icon buttons and calendar day/month navigation controls keep their specialized geometry. Control sizing uses template utilities. The subsequent full stylesheet migration below also moves legacy declarations to Tailwind @apply. Use template utilities for new components and keep palette/typography tied to established design tokens.


## Existing stylesheet migration to Tailwind (2026-11-28)

All presentation declarations in `src/assets/styles/main.css` and the 17 Vue files with local styles now use Tailwind utility application through `@apply`, with `@reference` to the local Tailwind entry. Existing selectors, scope, responsive queries and declaration order are retained to preserve the rendered design. Exact legacy measurements use Tailwind arbitrary-property utilities; standard named utilities are used where their expanded declarations are identical. This is a full migration of stylesheet declarations to Tailwind processing, not a rewrite of all legacy selectors into template class attributes.

Design-token custom properties and keyframes remain native framework inputs. Runtime positions, SVG data and other computed inline values are retained. Applying utilities to keyframes is unsupported by Tailwind; original keyframes are kept intact. Each declaration is applied in its original order so shorthand/longhand overrides do not silently change. No Preflight reset was introduced.

Static compilation comparison covered 18 stylesheet blocks and 949 normalized rules, preserving selector/media structure, property values and importance. Adjacent identical selectors were merged and duplicate identical keyframes ignored for comparison. Framework compatibility polyfills were disabled only during this comparison; the production build keeps the normal Vite/Tailwind pipeline. Production build succeeded; browser appearance has not been verified. The pre-migration stylesheet snapshot is retained locally under backend `backups/tailwind_styles_before_migration_20261128.json`.

## Portfolio trade entry with BEI reference (2026-11-28)

PortfolioTradeForm composes BaseSelect and MarketDatePicker. useTradeMarket loads available BEI dates and the stored stocks for the selected date through services/market, with a bounded four-date session cache and stale-response protection. The user chooses a symbol and a price within that row's low/high range, enters integer lots (100 shares each) and the actual total fee in IDR. tradeAmounts uses BigInt minor units for the preview and preserves decimal strings in the existing transaction payload.

The selected date is a UI price reference, not a persisted trade date. The existing API still records the save time and aggregate fee. Range/lot checks in this form are UX validation; backend authorization, cash and holdings checks remain authoritative. No backend historical execution, market tick-size validation, broker fee tariff or corporate-action adjustment was introduced. Users without market.view retain the existing manual form.


### Portfolio creation with initial purchase

Buat portofolio now uses PortfolioTradeForm in creationMode at the top of the page. The selected BEI symbol becomes the account name, and opening cash equals gross purchase plus the entered fee. The existing create endpoint is called, then the existing idempotent trade endpoint records the initial BUY. These are separate requests, not an atomic backend operation. On trade failure the created account and fixed request_id are retained in page memory and the user can continue the initial purchase without creating another account. Pending continuation does not survive navigation/reload. Existing accounts still expose a separate trade form after being opened.


### Stockbit fee preset

The market-backed PortfolioTradeForm now calculates fees automatically from the user-supplied Stockbit rates: BUY 0.15%, SELL 0.25% including the 0.1% final income tax on sales. The fee field is read-only; final tax is not added twice. BigInt minor-unit arithmetic rounds half-up to two decimal places and sends the aggregate fee as a decimal string. The preset applies to new creation/trade submissions, not historical entries or the legacy manual fallback. No extra fees or current broker tariff verification are inferred.


## Searchable selects (2026-11-28)

BaseSelect includes a search input in every dropdown. Filtering matches option label/value case-insensitively, preserves the selected value, skips disabled options for keyboard navigation and shows a no-match state. Opening focuses search; arrow keys navigate, Enter selects, Escape closes/restores trigger focus, and typing spaces/Home/End remains native in search. The search resets on open; active options scroll into view. Paper trade side and PositionTrailing position now use BaseSelect in place of the remaining native selects, preserving v-model, disabled and required behavior.


## Global loading indicator

GlobalLoading renders a centered, non-blocking indeterminate progress bar from shared/loading pending counters. main.js installs the same-origin /api/ fetch tracker before mount; each request releases its counter in finally on response headers or rejection. Response-body parsing is not tracked. Router navigation uses an independent counter released on completion/error or superseding navigation, including redirects. Requests faster than 150ms do not show the indicator; reduced-motion preferences are respected. It does not synchronize or cache page data and does not replace local loading/error states.


### Loading appearance matched to FDS reference

GlobalLoading now follows the supplied FDS GlobalLoadingBar.vue appearance: centered 22px rotating spinner, Memuat data text, a faint full-screen scrim with 1px backdrop blur, 0.18s fade and 0.7s rotation. Colors use local theme tokens. The overlay now intercepts pointer input while shown, matching the reference; reduced-motion slows rotation to 1.8s. Pending-request/navigation tracking is unchanged.


### Initial page reveal

App keeps the mounted route/layout invisible during initial navigation and each completed route change, while GlobalLoading remains visible independently. The page is revealed after tracked API/header/body reads settle for 150ms, Vue has mounted, and document fonts are ready. Components remain mounted so their startup requests can finish; local errors are shown once settled. Subsequent requests on an already revealed route show the indicator without hiding its content. Same-origin API response body readers (json/text/blob/arrayBuffer/formData) now participate in the loading counter; cloned responses/streams are not tracked. This replaces the earlier header-only limitation.


### Initial skeleton

AppLoadingSkeleton replaces the initial spinner while App waits to reveal the mounted page. It provides a shared responsive shell/header/filter/table placeholder, respects the stored sidebar collapse preference, uses theme tokens and disables pulse animation under reduced motion. The actual route remains mounted but invisible until its initial requests settle. GlobalLoading is suppressed during this initial phase; later API activity uses the centered spinner. The skeleton is generic and does not reproduce every page's individual content layout.


## Portfolio removal from active list

DELETE /api/v1/portfolios/{id} requires same-origin validation and portfolio.manage. It records one archive_portfolio event in the existing portfolio_audit table under the portfolio row lock; repeated owner requests succeed without duplicate audit events. List queries exclude archived portfolios before pagination. The owned guard returns 404 for archived portfolios, including ledger mutations and trailing operations; cross-user requests remain 404. Financial records, cash and positions are retained without schema changes. Frontend Hapus uses a compact confirmation and inline completion notice; it clears selected archived details and handles empty last pages. Edit is not implemented pending its requested scope.


## Unified portfolio panel, history and market summary

Portofolio saya now contains the list, collapsible initial-purchase form, selected-account buy/sell form, inline name editor and separate purchase/sale history tabs. Clicking a keyboard-focusable account row opens/closes its details; action buttons stop propagation. Existing cash, trailing and analytics tools remain under Posisi, kas, dan analisis. PortfolioTradeForm uses an isolated equal-width field grid and remains mounted while dates load so status/detail blocks do not break the field row. List refresh keeps existing content visible rather than unmounting every form.

GET /api/v1/portfolios optionally accepts with_market=true, retaining the old default contract. This mode also requires market.view and adds invested_cost, market_value, unrealized_pnl, estimated_equity, market_complete, market_date, fetched_at, source and data_status. Owner-scoped pagination happens before aggregation. Open positions are valued on the single latest stored BEI date, using Decimal; missing/nonpositive prices cause valuation/P&L to remain null. Unrealized P&L is market value minus open-position cost basis, including buy fees and excluding future sale fees; it is not total lifetime return.

GET transactions optionally accepts validated side BUY/SELL, filtered before pagination; the shared history component keeps separate 10-row pages. PATCH /api/v1/portfolios/{id} accepts name only, validates/normalizes it, requires same-origin and portfolio.manage, locks/checks owner and active status, and appends rename_portfolio audit data. It never edits recorded prices/lots/cash. ui-button variants centralize neutral, edit and delete colors with application control sizing. Global showSuccessDialog/showErrorDialog provide compact reusable result modals; delete uses danger confirmation and success/error results.


### Local portfolio detail loading

Portfolio details, transaction history, cash history and audit requests now opt out of the global spinner via the fetch option globalLoading:false, stripped before native fetch. Their local loading states remain authoritative. Selecting an account keeps existing detail content mounted beneath an inert skeleton cover instead of collapsing it; first load reserves a local skeleton area. A sequence guard prevents stale detail responses from replacing the current selection. Initial page navigation continues to use the global skeleton. The add-position action is labelled Tambah Lot.


### Portfolio name editing removed

Following the user's correction, the inline name editor, rename frontend service and PATCH rename endpoint/schema/repository function were removed. The name of a newly created portfolio continues to come from its selected stock symbol. Existing names and historical rename audit records are not changed automatically. The earlier rename documentation describes a superseded implementation.


### User cash wallet (2026-11-28)

Portfolio uses user-scoped GET /api/v1/portfolios/wallet (cash, capital as decimal strings) and POST /wallet/cash-entries (existing CashInput). Existing portfolio cash APIs remain compatible. Global cash includes all owned ledgers, including archived portfolios; internal paired transfers fund purchases without creating money. Internal transfer entries cannot be independently reversed. New share purchases use opening_cash=0; cash deposits are explicit. CashInput DIVIDEND still requires evidence. Wallet persistence uses existing portfolio/cash-entry/audit tables; no schema migration. Cash and net contributed capital are displayed once per user, above the holdings table. Legacy per-portfolio analytics remain attribution-based; they are not the user's aggregate performance report.


User-facing terminology is Saldo. With zero available balance, Tambah saham opens the deposit form instead of the purchase form. Creating an unfunded portfolio is rejected server-side; purchases still require sufficient global balance including fees. Existing API cash field names remain compatible.




Compact action sizing (minimum height 26px, padding 4px 8px, font .7rem/1.25, radius 6px) is reserved for table actions. Buttons outside tables retain their existing sizing.

Form controls use --control-* tokens in main.css: 38px height, padding 8px 10px, font .82rem with 20px line height, radius 8px. Text inputs (including select search), native/custom selects and market date triggers share sizing. Action/form buttons use the same minimum height; table actions remain compact at 26px. Textareas retain multiline height; checkbox/radio/range/file/color inputs retain native sizing. These global sizing rules supersede component size overrides.


### Reusable controls and Tailwind ownership (2026-11-28)

BaseInput and BaseButton are app primitives registered in main.js. Use BaseInput v-model for text/number/date/search/password controls; type=number and modelModifiers preserve Vue conversion behavior. Native attributes and input/change events reach the actual element. BaseInput supports multiline for textarea and exposes element/focus/blur/select/checkValidity/reportValidity/setCustomValidity. Keep native checkbox/radio/file controls; do not wrap specialized controls blindly.

BaseButton supports size=standard (38px minimum) or compact (26px minimum, table actions), and variant=default/primary/danger/buy/sell/edit. Pass type explicitly for new controls in forms. Existing native default submission behavior is preserved. Do not override component sizing per page; change --control-* in tokens.css. BaseSelect and MarketDatePicker use the same tokens.

Layout/typography utilities belong in Vue templates. main.css is an import entry only. tokens.css owns design tokens; foundation/layout/dashboard/news/pages/controls retain shared complex selectors, responsive interactions and Tailwind @apply that cannot be replaced safely by static utilities. Native resets use layer base. Existing stylesheet import order is preserved. SweetAlert remains an external renderer with its own shared stylesheet.


### Global stylesheet consolidation (supersedes modular CSS split, 2026-11-28)

Use src/assets/styles/style.css as the single global CSS entry and design-token source. It contains Tailwind theme/utilities imports, theme tokens, shared rules and the alert theme; main.js imports it once. Do not create separate global stylesheets for individual menus/components. Existing SFC scoped complex rules reference style.css for Tailwind compilation. BaseInput/BaseButton sizing and appearance use template utilities and shared --control-* tokens from style.css.


Final consolidation: all former SFC style blocks also live in style.css. Namespace attributes data-v-ui-* preserve the original scoped selector boundaries. Keep these attributes in sync with their selectors when editing shared rules; do not add separate component stylesheets or SFC style blocks. src now contains one CSS file, style.css. Component styling primarily uses template Tailwind utilities; remaining shared/state/responsive selectors reside in that file.


Control sizing update: --control-height is now 32px, vertical padding 5px, line-height 20px, horizontal padding 10px. Standard buttons follow the same tokens; compact table actions retain 26px.


Portfolio market-list rows additionally expose total_quantity, position_count, average_buy_price (cost basis per share including purchase fees), closing_price (latest shared-date BEI close) and unrealized_pnl_percent (unrealized P/L / remaining cost basis * 100). Additive API fields preserve existing clients. Per-share prices are null for empty or multiple-symbol portfolios; missing prices/zero cost return null rather than fabricated prices/percentages. The table renders unavailable values explicitly and uses internal horizontal scrolling.


Portfolio-list compatibility: if additive row fields are absent (undefined), the service loads owned position details in batches of four and derives quantity/average cost from existing positions and closing price/P&L percentage from existing market values. Explicit nulls remain unavailable. No provider requests are added. P/L amount and percentage use positive=market-up, negative=market-down, zero=neutral and absent=muted.


Reset semantics: portfolio_audit action reset_portfolio excludes that historical account from current wallet totals, available funding and new-portfolio balance checks. Reset also archives the account from active lists. Historical transactions/positions are retained for audit. An ordinary archive without reset still contributes to global cash; only an explicit reset starts a new balance period.


BaseSelect popups render via Teleport to body and use fixed coordinates anchored to the trigger. Position is clamped to the visual viewport, flips upward if needed, and updates on outer scroll/resize/search. Event containment includes the teleported menu; keyboard events are handled there as well as on the trigger. The authenticated app shell uses app-content as its primary scroll container and prevents document scrolling; login remains scrollable. Dropdown scroll does not propagate to outer containers.


Shell sizing: sidebar items use --sidebar-item-height (36px) and --sidebar-icon-size (18px); icon controls use --control-height. AppLoadingSkeleton mirrors shell dimensions and uses route-aware dashboard/form/login placeholders with reduced-motion-safe pulse. Do not reintroduce broad controlSizing descendant overrides in App.vue; primitives own sizing. Portfolio history tabs use text-xs.


### Input-error transaction deletion (2026-11-28)

DELETE /api/v1/portfolios/{portfolio_id}/transactions/{transaction_id} accepts the existing ReversalInput shape (request_id UUID, reason). The new endpoint corrects balance/position before physically deleting the original and reversal transaction rows, under the same database transaction and user/portfolio locks. Existing reversal endpoints remain supported. Already-reversed pairs are deleted without applying their financial correction again. Active records still require newest-effective-per-symbol order and sufficient balance when undoing a sale. Delete audit snapshots and idempotency records remain in portfolio_audit. No schema changes. The UI labels this Hapus and asks for confirmation/reason; cash-entry reversal semantics remain unchanged.


### Global result notifications (2026-11-28)

GlobalNotification is mounted once in App.vue and renders into body using the shared notifications service. Success/error/warning/info share one layout and use theme tokens, content-sized width capped at 320px, auto-dismiss (3.6s; errors 6s), manual close and hover/focus pause. Existing alert.js helpers forward result notifications to it; SweetAlert is retained for confirmations and reason/loading dialogs only. Notification helpers resolve their Promise when dismissed or replaced.

installApiNotifications wraps same-origin mutating API requests after installApiLoading. It provides delayed fallback feedback, ignores aborts and prevents duplicates when a manual notification has already been emitted. Request options may set globalNotification=false to opt out (stripped before native fetch). Read-only action endpoints should opt out or use an explicit manual result message. Native form invalid events use the same warning presentation. All notification theme styling lives in style.css.


Notification placement update: host GlobalNotification in AppLayout menu-card (and login) rather than teleporting to body. A zero-height sticky host anchors the popup to the top-right of the content section without shifting layout. Shared notification state/API remains global; popup width is capped at 320px and the host width.


Transaction DELETE additionally returns portfolio_archived. If no transaction rows or positive positions remain after correction, the backend archives the portfolio atomically. Its cash remains part of the user's wallet; ordinary archive is not a wallet reset. Frontend closes archived details and refreshes list/balance. Same-request retries consult deletion audit after ownership/lock but before archive rejection, preserving idempotency.


### Wrong-input deletion versus realized sale history (2026-11-28)

User-approved behavior change: DELETE /api/v1/portfolios/{id} cancels all effective stock transactions atomically and removes portfolio_transaction, portfolio_position and portfolio-specific trailing data. Buy gross+fee is refunded; sell gross-fee is removed. Already-reversed pairs are excluded from the correction. Insufficient global cash rejects deletion without partial effects. Shared cash entries (user deposits/withdrawals/dividends/internal transfers) remain intact. The hidden portfolio row and deletion audit retain cash attribution; no schema migration/new tables. Response retains id/archived and adds deleted/replayed. Existing single-transaction DELETE and reversal endpoints remain compatible.

GET portfolios accepts optional view=all|active|history; omitted defaults to all. Active includes positions with positive quantity and pending empty purchases, excluding fully sold positions. History is a ledger-only owner-scoped paginated query for fully sold portfolios, exposing total_purchase_cost (buy gross+fee), total_sale_proceeds (sell gross-fee), sold_quantity, realized_pnl and sold_at. Effective transactions exclude reversal records and reversed originals. Partial sales remain active. Deleted/archived entries never appear in history. No market permission is required for ledger-only history.

Portfolio UI uses active/history tabs, refreshes saldo/list after mutation, and selects history after the last shares are sold. Shared profitColor from tradeAmounts uses theme tokens and important text utilities for positive/negative/zero results; no feature-local colors or new CSS files.


### Lot totals, repeat purchases and loading (2026-11-28)

All list variants add bought_quantity/sold_quantity/remaining_quantity in shares; UI formats them as Total lot/Lot sisa/Lot terjual with 100 shares per lot. Totals exclude reversal records and reversed originals. Owner-scoped position quantities do not require market permission. Older list responses are enriched from complete paginated transaction history only when these fields are absent.

POST /api/v1/portfolios/purchases accepts TradeInput restricted to BUY, checks portfolio.manage and origin, and atomically reuses the owner's active symbol holding. Existing closed positions are not reopened; buying after full sale creates a new cycle. Each fill retains its own quantity/price/fee and request-id. Result includes id (transaction), portfolio_id, name, created, replayed. Request replay checks durable audit plus original effective transaction existence, preventing a deleted purchase from being resurrected. Existing trade/create endpoints remain compatible. No broker field or schema migration is introduced.

GlobalLoading overlay is removed. Loading tracking is for initial route readiness only, including background-option requests and body parsing. App reveals initial content after requests, fonts and Vue render settle; ordinary mutations/selection keep existing content visible and use local loading/busy states. Do not reintroduce a full-screen spinner for every API call.


Portfolio detail selection batches positions, cash ledger, audit and both transaction tabs before committing account state. PortfolioTransactions accepts optional account.tradeHistory prefetch (BUY/SELL page with 11 rows to determine pagination) and renders both tabs ready without redundant initial requests. Pagination still loads per tab; selection sequence prevents stale responses.


### Reuse loaded form data (2026-11-28)

queryCache.js owns a bounded memory-only cache (128 entries), deep clones, in-flight deduplication and versioned invalidation. Portfolio service GETs use 60s TTL and invalidate after successful writes. BEI dates/pages/trade-day aggregates use 5min TTL and invalidate on committed import or explicit refresh. Authentication changes/session clear/forced profile refresh/401/403 clear caches and reject stale in-flight results; never persist personal API data in browser storage.

The create-trade form mounts lazily once and uses v-show on later toggles. useTradeMarket initializes from fresh cached dates/day rows rather than always entering loading. Portfolio detail snapshots follow the portfolio cache version and TTL; reopening a fresh detail or opening a trade form on the selected holding does not refetch. When the initial ledger page is complete, reuse it for both history tabs instead of fetching duplicate side-filtered pages. Requests for different dates, filters or pages still use distinct cache keys.


### Application-wide data reuse (supersedes timed refetch defaults, 2026-11-28)

Install order: installApiLoading -> installApiCache -> installApiNotifications, so cache hits never trigger global request loading. apiCache caches valid same-origin JSON GET responses and an explicit whitelist of read-only Screener/Risk POSTs, keyed by sorted URL/query, Accept and query body. All writes still reach the server; writes invalidate affected domain/dependency groups. Import previews are read-only but binary uploads are never cached. Failed/no-store/non-JSON/large responses are not retained. /auth/me, /auth/profile and readiness are always fresh; apiCache=false explicitly bypasses a cached read. Memory capacity remains bounded at 128 entries; default TTL is Infinity until change/refresh/session clear/eviction. No personal data is persisted.

AppLayout hosts all child menus inside KeepAlive via CachedMenuPage (20 pages, covering the 16 registered menus). pageCache maps route dependencies to query versions. Re-entering an unchanged page restores its state with no onMounted reload and no full skeleton; stale dependencies remount only that page on activation. Header refresh invalidates the current route groups and remounts it explicitly. Existing page refresh actions also invalidate their groups. Auth/session changes invalidate every route signature and layout destruction removes all cached page instances.

Dropdowns/modal details close on deactivation; account password inputs clear, while ordinary form state is retained. WebSocket notifications remain live; fallback polling runs only while disconnected and bypasses stored responses. Opening the notification popover alone reuses loaded items. Profile/theme store versions prevent stale user preferences after invalidation. Backend authorization remains mandatory on every actual private request/mutation.



### Retry and error handling corrections (2026-11-29)

Portfolio transaction tabs retain the requested retry offset separately from the last successful page. Fundamental datetime-local values accept minute/second precision and use explicit WIB (+07:00) when serialized to UTC; display formatting tolerates invalid timestamps. Dashboard reload clears previous profile errors. BEI date loading distinguishes permission denial (403) from transient failures, and MarketDatePicker displays the denied state. Backend authorization and API contracts are unchanged.


### Permission verification without discarding unchanged menu data (2026-11-29)

Forced profile loads still reach the backend but preserve query versions for the same account and permission set. An identity or permission-set change clears cached data; failed authentication responses retain their existing invalidation. This avoids destroying KeepAlive/query reuse on every navigation while retaining backend permission checks. Regression coverage lives in tests/main-menu-logic.test.js; tests/menu-components.test.js exercises production SFC setup with mocked services (not browser end-to-end coverage).


### Risk calculator form (2026-11-29)

Risk.vue groups inputs into capital/prices, position limits, and fees/slippage using existing controls and theme tokens. useRiskCalculator owns request state, validation feedback, duplicate-submit protection and stale-result rejection. shared/riskInput.js converts percent inputs into exact six-decimal API fractions using BigInt; money remains two-decimal strings, quantities are bounded integers. Inputs accept dot/comma decimals without grouping separators. API schemas and deterministic risk calculations are unchanged. Frontend and mocked backend regression coverage: tests/risk.test.js and backend tests/test_risk_calculator_unit.py.


### Trading practice UI (2026-11-29)

/paper is labelled Latihan Trading; /risk is again labelled Kalkulator Risiko. Paper.vue is a view over usePaperTrading.js; shared/paperInput.js converts human percentages and lots to the unchanged API fraction/share contract. List/detail reads use sequence guards. Mutations lock before confirmation and capture account/payload snapshots; uncertain order retries retain their request UUID per account and payload. Creation still has no backend idempotency key. Controls and theme tokens are reused; trailing/BEI tools remain in an additional details section. Regression tests in tests/paper.test.js use deterministic service/confirmation substitutes; database and browser integration remain separate checks.


### Global control ownership (2026-11-29; supersedes per-template sizing)

BaseInput/BaseButton/BaseSelect/MarketDatePicker share ui-control. style.css owns geometry through --control-* in the components layer. Pages own widths/layout, not height/padding/radius/typography. Layer order: theme/base/components/utilities; important component geometry protects against legacy utilities. Standard controls: 32px; multiline minimum: 64px; compact buttons: 26px using --control-compact-* tokens. Table compact applies to BaseButton only, preserving select/date/icon geometry. Semantic button variants remain in BaseButton; shared focus/error/disabled use theme tokens.

Validation: npm.cmd run build; node --test tests/*.test.js; node tests/control-styles.browser.mjs. The browser harness needs installed Edge (or CONTROL_BROWSER override), renders actual components against built CSS and checks light/dark at 375/768/1366/1920px. It does not replace page/backend end-to-end tests.


### Refresh, table and date popup consistency (2026-11-29)

Existing refresh actions use BaseButton primary and the Dashboard labels Perbarui/Memuat..., including the shared toolbar; action-specific invalidation is retained. market-table-wrap supplies the shared 0.78rem table font and internal scrolling; global cells retain 6px/12px padding. BasePagination accepts offset/pageSize/hasMore/disabled and emits change(offset); it shows known previous pages and one next page only when available, without assuming total counts. Market Intelligence uses this pagination and shares the standard page-heading/padding.

MarketDatePicker teleports its fixed popup to body. Bounds use app-content/viewport, flip vertically when necessary, and clamp width; focus/outside checks cover both trigger and popup. Outside scroll, resize, Escape and disabled state close it; internal popup scrolling remains possible. New BEI summary cards reuse coverage/breadth responses; they do not fetch providers.


### Shared BEI database query (2026-11-29)

Frontend API contracts are unchanged. Backend ordinary view bei_price_history and app/modules/market/bei_queries.py supply a common projection/filter path over existing BEI observations. Shared market reads remain authorized at routers; personal portfolio queries retain user scope. No frontend JSON copy/table is introduced. Date/symbol/source/cutoff bounds and parameter binding remain server-side. Migration037 adds only the view; price/current/archive counts are preserved.

### Pagination mengikuti FDS (2026-11-29)

Menggantikan pola satu nomor halaman berikutnya pada catatan sebelumnya.
Acuan dibaca dari `D:/Office/FDS/fds-jateng/fds-fe-new/src/components/ui/BasePagination.vue`:
ringkasan Menampilkan awal–akhir dari total data, pilihan Per halaman,
window maksimal lima nomor, tombol arah berupa ikon pada mobile.
Komponen lokal tetap memakai BaseButton/BaseSelect serta token newbiestocks;
tidak menyalin dependency atau mekanisme auto-fit DOM FDS.

BasePagination menerima total opsional dan mengirim size-change(size) selain
change(offset). Tanpa total, hanya tombol sebelumnya/berikutnya ditampilkan,
tanpa menebak nomor halaman. Market Intelligence meminta include_total=true,
memakai meta.total sesuai filter dan mereset offset saat mengubah 10/25/50/100
baris per halaman. Backend menambah field total hanya jika diminta; caller lama
tetap kompatibel. Query daftar dan count memakai CTE ranking/filter yang sama.

SQL bersama tersebut kemudian dipindahkan ke tabel formula, nama market.signals,
melalui migration038 atas permintaan pengguna. Backend hanya mengikat parameter
dan menerapkan pagination/count; filter/ranking/urutan dibaca dari SQL database.
Perbarui membatalkan cache API/halaman yang ada setelah edit SQL manual.
Panduan dan batas scope: [FORMULA.md](FORMULA.md).


### Kelanjutan formula bersama (2026-11-29)

Migration039 memperluas pemakaian formula ke query tanggal/histori BEI, Screener, universe, coverage dan breadth. Nama/parameter/kolom/batas hasil ditetapkan backend di formula_contracts.py; frontend tidak mengirim SQL atau memilih nama formula. Kontrak respons halaman tetap dipertahankan. Query personal dan authorization tidak dipindahkan ke formula shared_market. Daftar sepuluh formula dan batasnya tersedia di [FORMULA.md](FORMULA.md).


Ringkasan favorit BEI (BeiEodSummary) kini berbagi baseline tabel Data Saham lewat market-table-wrap. Ukuran/font/padding/border berasal dari stylesheet global; angka tetap rata kanan/tabular. Region scroll internal dapat difokuskan, header memakai scope=col dan loading awal terpisah dari empty. Tidak mengubah kontrak data.


BasePagination mengikuti struktur FDS: info kiri, nav kanan berisi previous/kelompok maksimal5nomor/next. Data Saham memakai availablePages dari chunk yang diketahui; tidak mengirim total palsu atau menawarkan size selector tanpa total. Market Intelligence tetap memakai total terfilter. Window known pages dibatasi5 tanpa mengubah chunk fetch100baris atau page size10.


### Banner notifikasi setelah judul halaman

GlobalNotification dirender pada setiap halaman menu setelah header tiga bagian
(eyebrow, h1, deskripsi). AppLayout tidak lagi merender toast mengambang.
Semua halaman memakai state/fungsi notify yang sama; tidak ada implementasi
notifikasi lokal baru. Banner mengambil lebar konten dan mengikuti flow normal,
tersembunyi tanpa reservasi ruang ketika tidak aktif. Warna memakai token tema,
pesan wrap dan dapat ditutup; timer/pause tetap dikelola notifications.js.
Saat menambah halaman menu, tempatkan komponen bersama ini tepat setelah header.

Tab Data Saham memiliki dua kolom sama lebar dengan kontrol standar. Padding
tombol dipertahankan; gap luar layout dirapatkan8px atas permintaan pengguna.


Koreksi jarak DataSaham: ukuran efektif memakai gapglobal14px; panelEOD sekarang margin0 sepertiRiwayat sehingga jarak tab->panel sama14px. Paddingkontrol/panel tetap. Riwayat harga memiliki eyebrow DATA HISTORIS dari tokenhijau bersama.


Panel kedua tab DataSaham kini berbagi padding14px/radius8px/margin0; stocks-panel-heading memisahkan header dan form12px, history-card-heading memakai gap4px tanpa marginteks bawaan. Utility panel duplikat dibersihkan agar kedua tab tidak menyimpang.


Kalender kini memakai market-table-filters untuk margin16pxatas/8pxbawah yang dibagi dengan stocks-search. Judulpanel memakai market-panel-heading(gap4px/marginteks0). PaginationKalender memakai totalopt-in backend dan ukuranhalaman20(default) yang tersedia dalam opsi. calendar-schedule memisahkan kolomtanggal18ch/penanda/jam dengan grid sehingga namabulan tidakmenggeser penanda.


### Motion dan modal bersama

Notifikasi dan panelhasilimpor memakai Transition fade-slide,180ms masuk dan
140ms keluar. Alert global SweetAlert2 memakai ui-modal-enter/leave serta
ui-backdrop-enter/leave melalui themed options di shared/alert.js. Semua gerak
ini dinonaktifkan untuk prefers-reduced-motion:reduce.

Detail saham memakai showContentDialog dengan HTMLElement yang direnderVue via
Teleport. Jangan membangun HTMLstring dari datapasar. Emitclose dari didDestroy
menjaga konten tetapada sampai animasiexit selesai. closeContentDialog memeriksa
kepemilikan konten sebelummenutup popup; HTMLdialog native tidak lagi digunakan.
Validasi interaktif tersedia melalui node tests/motion.browser.mjs.

### Tampilan Sumber Data dan administrasi

Sumber Data dan Pengguna dan Role mengikuti market-panel-heading, padding panel global, tabel market-table-wrap dan token tema. Sumber harga disajikan dalam tabel; preferensi fundamental tetap disimpan melalui session store. Daftar pengguna memakai tabel dengan penugasan role per baris. Editor permission tetap dibuka per role, dan pagination pengguna/review memakai BasePagination dengan page-size 20 tanpa total buatan. Tidak mengubah kontrak API, permission backend atau layanan data.

### Satu role per akun

Penugasan akun di Users.vue memakai BaseSelect tunggal. Akun lama dengan beberapa role tidak dipilihkan role secara otomatis. Request PUT /users/{id}/roles tetap berbentuk {roles:[code]} untuk kompatibilitas bentuk payload, tetapi wajib tepat satu elemen (422 untuk kosong atau lebih dari satu). Permission tetap banyak per role dan akses diperiksa backend berdasarkan permission role yang ditugaskan. Bootstrap Super Admin mengganti role sebelumnya dalam satu transaksi dengan audit before/after. Migration044 menambah unique user_id pada cfg_user_role, menolak data multi-role yang belum ditinjau tanpa menghapus otomatis. Pembuatan akun tetap memberi satu role User secara atomik.

Users.vue menampilkan satu kolom Role: BaseSelect dan Simpan sejajar, readonly memakai nama role. Perbarui menginvalidasi grup admin melalui invalidatePage sebelum load; loadProfile(true) pada session store menyelaraskan permission sidebar. Penugasan role sendiri menyegarkan profil sebelum navigasi. Konfirmasi penugasan memegang busy sampai selesai, dan nilai yang belum berubah tidak dikirim ulang.

Review klasifikasi emiten IDX-IC berada di halaman Fundamental melalui IssuerClassificationReview.vue, bukan di Pengguna dan Role. Komponen hanya dipasang untuk issuer.classification.manage dan memiliki state loading/error/denied/pagination sendiri. Tetap menggunakan services/admin untuk kontrak review yang sama; pageCache Fundamental mencakup issuer-classifications. Pengguna dan Role tidak meminta data klasifikasi lagi.

Daftar pengguna menampilkan nama role aktif pada kolom Role. Dropdown penugasan dan tombol Simpan berada bersama tombol status akun di kolom Aksi yang rata kanan. Kolom Aksi tersedia jika role.manage atau user.update, dengan masing-masing kontrol tetap mengikuti permission sendiri.

### Audit Trail

Menu/route title /audit memakai Audit Trail. Audit.vue memakai market-panel-heading, market-table-wrap dan BasePagination (awal10baris), pencarian maksimal100karakter serta filter category/outcome. admin.auditPage meminta include_total=true dan melewati cacheAPI; caller admin.audit lama tetap tersedia. Kunjungan ulang/Perbarui membaca riwayat terbaru. Pagination mempertahankan filter terapan, waktuWIB dan rincianJSON tersembunyi pada details. Middlewarebackend mencatat request server termasuk GET/CRUD/process/access dengan identitas terverifikasi serta metadata tanpa body/query/secret. Dokumentasi cakupan dan batas: AUDIT_TRAIL.md.

Filter Audit Trail kini hanya metode GET/POST/PUT/UPDATE/DELETE dengan opsiSemua. LabelMetode berlebar180px/maksimal100%, tanpa form-grid flex:1 agar tidak melebar memenuhi panel. UPDATE mencakup requestPATCH, metodeasli tetap di audit. Backend menambah parameter method opsional; filterAPI lama tetap kompatibel.

Registry Model mengganti paragraftrainingdanpesanemptylama dengan ModelDataReadiness pada components/models. GET /models/readiness membutuhkan model.manage dan mengembalikan jumlahdataaktual BEI/IHSG/datasetsahamtrainer/news/calendar/fundamental/model, serta flagkemampuanintegrasi trainer. COUNT cakupansesi bukanbukti sampelpoint-in-timevalid. UI menampilkan status/keteranganperjenisdata, loading/error/retry; fundamental dannews/calendar dijelaskanpelengkap. Paneldaftarmodeltidakdirenderkosong saatbelumadamodel. Tidakmenjalankantrainingataumengaktifkanmodel.

### Ringkasan pembaruan data di Dashboard

Dashboard memakai ulang components/market/DataStatus.vue di bawah heading/banner untuk enam sumber/proses: BEI EOD, IHSG Yahoo, berita, kalender ekonomi, Market Intelligence dan fundamental. Tabel menampilkan frekuensi, status, tanggal data, waktu pembaruan berhasil dan tautan menu sesuai permission. IHSG serta impor fundamental diberi petunjuk proses operator karena belum ada tombol pengambilan/impor pada menu tersebut. Tautan tidak langsung memanggil provider.

services/system.js membaca /system/data-status dengan bypass cache. Komponen membaca ulang saat aktif kembali, saat Periksa status, dan bersama tombol Perbarui Dashboard. Kegagalan status terpisah dari grafik. shared/dataMaintenance.js menentukan status dari waktu server/WIB, metadata provider dan tanggal data; kalender hari bursa 2026–2027 dipindahkan tanpa perubahan dari useImportAlerts ke shared/marketCalendar.js agar tidak diduplikasi. Di luar tahun yang didukung status meminta pemeriksaan kalender. ImportAlerts tetap memeriksa tanggal impor yang hilang.

BEI/IHSG dibandingkan dengan sesi bursa selesai terakhir (cutoff pemeriksaan17.30WIB), bukan wajib tanggal hari ini saat akhir pekan/libur. Berita/kalender memakai keberhasilan pengambilan pada hariWIB yang sama, termasuk nol insert. Market Intelligence mengikuti publikasi harianWIB yang sudah ada. Fundamental mengikuti laporan baru, bukan tugas harian. Keberadaan tanggal tidak membuktikan kelengkapan semua saham. getDataStatus tetap mempertahankan field lama dan menambah checked_at serta maintenance per domain.

DataStatus harus menampilkan loading saat state idle maupun loading. Rincian status hanya dirender jika state ready dan objek status tersedia; sebelum onMounted status masih null. Guard ini mencegah render error yang dapat merusak patch halaman Dashboard. Regression awal render berada di frontend tests/data-status-render.test.js.

AppLayout memiliki ref pada main.app-content, yaitu area scroll internal aplikasi. Saat route.path berubah, posisi scrollTop/scrollLeft dikembalikan ke0 setelah render Vue. Berlaku untuk sidebar dan tautan lintas menu (Impor BEI/Hitung Analisis/Lihat Laporan); perubahan query pada menu yang sama tidak mereset scroll. Data halaman tetap mengikuti KeepAlive/query cache yang ada.

DataStatus mempertahankan tabel saat Periksa status berjalan dengan flag busy terpisah dari state awal. Ini menjaga tinggi panel/posisi scroll Dashboard; error refresh mempertahankan data lama beserta timestamp, sedangkan403 tetap menghapus data.
