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
