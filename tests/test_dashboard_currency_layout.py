"""Browser check for the gap beside the dashboard's market/cost chart."""

import time

import pytest

from test_native_account_history_qa import browser_document, chromium  # noqa: F401


@pytest.mark.parametrize("language", ["en", "he"])
def test_currency_card_uses_the_space_beside_market_cost_chart(tmp_path, chromium, language):
    command, evaluate = chromium
    command("Emulation.setDeviceMetricsOverride", {
        "width": 2048, "height": 960, "deviceScaleFactor": 1, "mobile": False,
    })
    command("Page.navigate", {"url": browser_document(tmp_path, language).as_uri()})
    deadline = time.monotonic() + 10
    while not evaluate("window.qa?.ready || window.qa?.errors?.length") and time.monotonic() < deadline:
        time.sleep(.05)
    assert evaluate("window.qa?.ready"), evaluate("window.qa?.errors")
    evaluate("""
    const dashboardCards = $('analyticsBoard');
    dashboardCards.style.width = '1760px';
    const sampleHoldings = Array.from({length: 7}, (_, index) => ({
      holding: {
        symbol: ['BOND001', 'BOND002', 'EQUITY', 'FUND', 'BOND003', 'BOND004', 'STOCK'][index],
        currency: index < 2 ? 'USD' : 'ILS',
        market_value: 92000 / (index + 1),
        cost_basis: 90000 / (index + 1),
        unrealized_profit: 2000 / (index + 1),
      },
    }));
    const dashboardMarkup = [
      withDashboardToolbar({id: 'profit'}, renderProfitBars(sampleHoldings)),
      withDashboardToolbar({id: 'market_cost'}, renderMarketCostBars(sampleHoldings)),
      withDashboardToolbar({id: 'currency'}, renderCurrencyAllocation([
        {label: 'USD', value: 670460}, {label: 'ILS', value: 514400},
      ], 1184860)),
    ].join('');
    const drawDashboard = () => {
      dashboardCards.innerHTML = dashboardMarkup;
      observeDashboardLayout(dashboardCards);
    };
    const measureDashboard = () => {
      const box = element => {
        const {left, right, top, bottom, width, height} = element.getBoundingClientRect();
        return {left, right, top, bottom, width, height};
      };
      const [profit, market, currency] = dashboardCards.children;
      const chart = market.querySelector('.comparison-scroll');
      const legend = [...currency.querySelectorAll('.currency-exposure-amount')];
      return {
        profit: box(profit), market: box(market), currency: box(currency),
        board: box(dashboardCards), chartScroll: chart.scrollWidth > chart.clientWidth,
        amounts: legend.map(node => node.textContent),
        legendFits: legend.every(node => node.scrollWidth <= node.clientWidth),
        order: [...dashboardCards.children].map(node => node.dataset.widget),
      };
    };
    const nextPaint = () => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
    drawDashboard();
    """)
    wide = evaluate("nextPaint().then(measureDashboard)")
    assert wide["market"]["top"] == pytest.approx(wide["currency"]["top"], abs=1), wide
    left, right = sorted([wide["market"], wide["currency"]], key=lambda card: card["left"])
    assert right["left"] - left["right"] >= 11, wide
    assert wide["market"]["width"] == pytest.approx(470, abs=1), wide
    assert wide["currency"]["bottom"] < wide["profit"]["bottom"], wide
    assert wide["board"]["height"] == pytest.approx(wide["profit"]["height"], abs=13), wide
    assert wide["chartScroll"], wide
    assert wide["legendFits"], wide
    for amount, value in zip(wide["amounts"], ["167,615", "514,400"], strict=True):
        assert value in amount
    assert wide["order"] == ["profit", "market_cost", "currency"]

    def resize_board(width, layout):
        evaluate(f"""
        new Promise(resolve => {{
          const observer = new ResizeObserver(() => {{
            observer.disconnect();
            resolve();
          }});
          observer.observe(dashboardCards);
          dashboardCards.style.width = '{width}px';
        }}).then(nextPaint)
        """)
        assert evaluate("dashboardCards.dataset.layout") == layout
        return evaluate("measureDashboard()")

    narrow = resize_board(390, "single")
    assert narrow["currency"]["top"] > narrow["market"]["bottom"], narrow
    assert narrow["currency"]["width"] == pytest.approx(narrow["board"]["width"], abs=1)
    extra_wide = resize_board(1920, "wide")
    assert extra_wide["market"]["top"] == pytest.approx(extra_wide["currency"]["top"], abs=1)
    assert extra_wide["currency"]["width"] > wide["currency"]["width"]
    resized = resize_board(1760, "wide")
    assert resized["board"]["height"] == pytest.approx(wide["board"]["height"], abs=1)
    assert evaluate("drawDashboard(); nextPaint().then(measureDashboard)") == resized
    assert evaluate("qa.errors") == []
