import json
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]


def run_model(script: str) -> dict:
    completed = subprocess.run(
        ["node", "-e", script],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(completed.stdout)


def test_all_fed_decision_probability_partitions_on_121_distinct_inputs():
    rows = run_model("""
        const m = require('./web/scenario-model.js');
        const rows = [];
        for (let h = 0; h <= 10; h++) {
          for (let local = 0; local <= 10; local++) {
            const hold = h / 10, increase = (1 - hold) * .4;
            const settings = {priors: {increase, decrease: 1 - increase - hold, unchanged: hold}, localTrigger: local / 10};
            rows.push(['increase','decrease','unchanged','quiet_hold'].map(id => m.calculateScenario(id,settings).triggerProbability));
          }
        }
        console.log(JSON.stringify(rows));
    """)
    assert len(rows) == 121
    for index, probabilities in enumerate(rows):
        hold, local = (value / 10 for value in divmod(index, 11))
        expected = [.4 * (1 - hold), .6 * (1 - hold), hold * local, hold * (1 - local)]
        assert probabilities == pytest.approx(expected)
        assert sum(probabilities) == pytest.approx(1)


def test_quiet_hold_exclusive_directions_on_both_sides_of_100_percent():
    rows = run_model("""
        const m = require('./web/scenario-model.js');
        const pairs = [[8000,7500],[10000,0],[0,10000],[0,0],[10000,10000]];
        for (let up = 100; up < 10000; up += 100) {
          for (const delta of [-1,0,1]) pairs.push([up,10000-up+delta]);
        }
        console.log(JSON.stringify(pairs.map(([up,down]) => {
          const settings = {priors:{increase:.2,decrease:.2,unchanged:.6},localTrigger:.2,
            overrides:{quiet_guidance_up:up/10000,quiet_guidance_down:down/10000}};
          const r = m.calculateScenario('quiet_hold', settings);
          return {up,down,trigger:r.triggerProbability,conflict:r.conflictingTotal,
            nodes:r.nodes.map(n=>[n.inputProbability,n.probability,n.conditional,n.absolute])};
        })));
    """)
    assert len({(row["up"], row["down"]) for row in rows}) == 302
    for row in rows:
        total = row["up"] + row["down"]
        assert row["trigger"] == pytest.approx(.48)
        for raw, (draft, edge, path, joint) in zip((row["up"], row["down"]), row["nodes"]):
            assert draft == pytest.approx(raw / 10000)
            if total > 10000:
                assert row["conflict"] == pytest.approx(total / 10000)
                assert (edge, path, joint) == (None, None, None)
            else:
                assert row["conflict"] is None
                assert (edge, path, joint) == pytest.approx((draft, draft, draft * .48))


def test_quiet_hold_partial_inputs_roundoff_zero_trigger_and_overlapping_siblings():
    values = run_model("""
        const m = require('./web/scenario-model.js');
        function settings(up,down,hold) {
          return {priors:{increase:1-hold,decrease:0,unchanged:hold},localTrigger:.2,
            overrides:{quiet_guidance_up:up,quiet_guidance_down:down,inc_target_surprise:.8,inc_guidance_up:.75}};
        }
        function probe(up,down,hold=1) {
          const r = m.calculateScenario('quiet_hold',settings(up,down,hold));
          return r.nodes.map(n=>[n.inputProbability,n.probability,n.probabilitySource,n.conditional,n.absolute]);
        }
        const independent = m.calculateScenario('increase', settings(.8,.75,.5));
        console.log(JSON.stringify({partial:probe(.8,null),impliedDown:probe(1,null),impliedUp:probe(null,1),
          manual:probe(0,1),zeroRoot:probe(.8,.75,0),unknownRoot:probe(.8,.75,null),
          accepted:probe(.8,.2+Number.EPSILON),rejected:probe(.8,.2+2*Number.EPSILON),
          certaintyWithTinyAlternative:probe(1e-20,1),
          overlapping:independent.nodes.slice(0,2).map(n=>n.conditional),otherConflict:independent.conflictingTotal}));
    """)
    assert values["partial"][0][:4] == [.8, .8, "manual", .8]
    assert values["partial"][0][4] == pytest.approx(.64)
    assert values["partial"][1] == [None, None, "unestimated", None, None]
    assert values["impliedUp"][0] == values["impliedDown"][1] == [None, 0, "implied", 0, 0]
    assert values["manual"][0] == [0, 0, "manual", 0, 0]
    for draft, zero, unknown in zip((.8, .75), values["zeroRoot"], values["unknownRoot"]):
        assert zero == [draft, None, "conflict", None, 0]
        assert unknown == [draft, None, "conflict", None, None]
    assert all(node[2] == "manual" for node in values["accepted"])
    assert all(node[2] == "conflict" for node in values["rejected"])
    assert all(node[2] == "conflict" for node in values["certaintyWithTinyAlternative"])
    assert values["overlapping"] == [.8, .75]
    assert values["otherConflict"] is None


def test_old_saved_edges_use_their_original_meaning_and_new_inputs_roundtrip():
    result = run_model("""
        const m = require('./web/scenario-model.js');
        const old = {overrides: {uscpi_duration:.9, flat_oil:.85, inc_ai:.6, inc_cpi:.4, gcr_hy:0},
                     impactOverrides: {uscpi_duration:.15, gcr_hy:.2, inc_money_fund:.3}};
        const migrated = m.normalizeSettings(old);
        const after = m.normalizeSettings({...old, modelVersion:m.MODEL_VERSION});
        const flat = m.calculateScenario('unchanged', {...m.defaultSettings(), overrides:{flat_security:0}});
        const branch = flat.nodes.filter(n => n.parent === 'flat_security').map(n => n.conditional);
        console.log(JSON.stringify({migrated,after,branch}));
    """)
    assert result["migrated"]["overrides"] == {"inc_cpi": .4, "gcr_hy": 0}
    assert result["migrated"]["impactOverrides"] == {"gcr_hy": .2}
    assert result["after"]["overrides"]["uscpi_duration"] == .9
    assert result["after"]["impactOverrides"]["uscpi_duration"] == .15
    assert result["branch"] == [0] * 5


def test_macro_scenario_compounds_each_parent_path() -> None:
    result = run_model(
        """
        const model = require('./web/scenario-model.js');
        const settings = model.normalizeSettings({
          priors: { increase: 0.40, decrease: 0.35, unchanged: 0.25 },
          localTrigger: 0.50,
          overrides: {inc_target_surprise:.5, inc_nasdaq_repricing:.6, inc_fx_hedges:.4, inc_ils_depreciates:.5,
                      dec_risk_on:.5, dec_ils_appreciates:.25},
        });
        const increase = model.calculateScenario('increase', settings);
        const decrease = model.calculateScenario('decrease', settings);
        const unchanged = model.calculateScenario('unchanged', settings);
        console.log(JSON.stringify({
          increaseConditional: increase.headline.conditional,
          increaseAbsolute: increase.headline.absolute,
          decreaseConditional: decrease.headline.conditional,
          decreaseAbsolute: decrease.headline.absolute,
          unchangedConditional: unchanged.headline.conditional,
          unchangedAbsolute: unchanged.headline.absolute,
          increasePath: model.pathTo('increase', 'inc_housing', settings).map((node) => node.id),
        }));
        """
    )

    assert result["increaseConditional"] == pytest.approx(.5 * .6 * .4 * .5 * .75 * .85 * .7)
    assert result["increaseAbsolute"] == pytest.approx(.01071)
    assert result["decreaseConditional"] == pytest.approx(.07)
    assert result["decreaseAbsolute"] == pytest.approx(.0245)
    assert result["unchangedConditional"] == pytest.approx(0.455)
    assert result["unchangedAbsolute"] == pytest.approx(0.056875)
    assert result["increasePath"] == [
        "inc_target_surprise",
        "inc_nasdaq_repricing",
        "inc_fx_hedges",
        "inc_ils_depreciates",
        "inc_cpi",
        "inc_boi",
        "inc_housing",
    ]


def test_macro_scenario_keeps_sibling_outcomes_out_of_path_math() -> None:
    result = run_model(
        """
        const model = require('./web/scenario-model.js');
        const settings = model.defaultSettings();
        settings.overrides = {inc_target_surprise:.4, inc_2y_up:.75, inc_guidance_up:.8, inc_10y_up:.25};
        const increase = model.calculateScenario('increase', settings);
        const byId = Object.fromEntries(increase.nodes.map((node) => [node.id, node]));
        console.log(JSON.stringify({
          twoYear: byId.inc_2y_up.conditional,
          tenYear: byId.inc_10y_up.conditional,
          missingPrior: byId.inc_2y_up.absolute,
          housing: increase.headline.conditional,
          priorStatus: model.priorStatus(settings),
        }));
        """
    )

    assert result["twoYear"] == pytest.approx(.3)
    assert result["tenYear"] == pytest.approx(.2)
    assert result["missingPrior"] is None
    assert result["housing"] is None
    assert result["priorStatus"] == {"complete": False, "total": None, "valid": False}


def test_macro_scenario_rejects_invalid_trigger_distribution_for_absolute_math() -> None:
    result = run_model(
        """
        const model = require('./web/scenario-model.js');
        const settings = model.normalizeSettings({
          priors: { increase: 0.60, decrease: 0.60, unchanged: 0.20 },
          localTrigger: 0.50,
        });
        console.log(JSON.stringify({
          status: model.priorStatus(settings),
          absolute: model.calculateScenario('increase', settings).headline.absolute,
        }));
        """
    )

    assert result["status"]["complete"] is True
    assert result["status"]["valid"] is False
    assert result["status"]["total"] == pytest.approx(1.4)
    assert result["absolute"] is None


def test_independent_global_triggers_compound_without_requiring_fed_priors() -> None:
    result = run_model(
        """
        const model = require('./web/scenario-model.js');
        const settings = model.normalizeSettings({
          selected: 'china_trade',
          triggerPriors: { china_trade: 0.30, ai_power: 0.40 },
        });
        const china = model.calculateScenario('china_downturn', settings);
        const trade = model.calculateScenario('china_trade', settings);
        const power = model.calculateScenario('ai_power', settings);
        console.log(JSON.stringify({
          count: model.TRIGGER_MODULES.length,
          selected: settings.selected,
          chinaConditional: china.headline.conditional,
          chinaAbsolute: china.headline.absolute,
          tradeConditional: trade.headline.conditional,
          tradeAbsolute: trade.headline.absolute,
          powerConditional: power.headline.conditional,
          powerAbsolute: power.headline.absolute,
        }));
        """
    )

    assert result["count"] >= 16
    assert result["selected"] == "china_trade"
    assert result["chinaConditional"] == pytest.approx(0.1876875)
    assert result["chinaAbsolute"] is None
    assert result["tradeConditional"] == pytest.approx(0.273)
    assert result["tradeAbsolute"] == pytest.approx(0.0819)
    assert result["powerConditional"] == pytest.approx(0.44625)
    assert result["powerAbsolute"] == pytest.approx(0.1785)


def test_global_workflow_metadata_and_impact_overrides_are_validated() -> None:
    result = run_model(
        """
        const model = require('./web/scenario-model.js');
        const settings = model.normalizeSettings({
          selected: 'ai_power',
          triggerPriors: { ai_power: 2, global_credit: 0.25 },
          impactOverrides: { gcr_hy: 0.22, aip_suppliers: .08, inc_money_fund: .05, unknown: 0.4 },
        });
        const power = model.calculateScenario('ai_power', settings);
        console.log(JSON.stringify({
          invalidPrior: settings.triggerPriors.ai_power,
          validPrior: settings.triggerPriors.global_credit,
          impactOverrides: settings.impactOverrides,
          supplier: power.nodes.find((node) => node.id === 'aip_suppliers').impactMagnitude,
          highYield: model.calculateScenario('global_credit', settings).nodes.find(n=>n.id === 'gcr_hy').impactMagnitude,
          completeMetadata: model.WORKFLOWS.every(w => model.calculateScenario(w.id,settings).nodes.every(n =>
            n.horizon && n.tags && ['income','price','qualitative'].includes(n.impactKind)
            && (n.impactKind === 'price' || n.impactMagnitude === null))),
        }));
        """
    )

    assert result["invalidPrior"] is None
    assert result["validPrior"] == pytest.approx(0.25)
    assert result["impactOverrides"] == {"gcr_hy": 0.22}
    assert result["supplier"] is None
    assert result["highYield"] == pytest.approx(.22)
    assert result["completeMetadata"] is True


def test_macro_scenario_surface_is_localized_and_accessible() -> None:
    html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    script = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
    translations = (ROOT / "web" / "i18n.js").read_text(encoding="utf-8")

    assert 'data-modal="macroScenarioModal"' in html
    assert 'aria-labelledby="macroScenarioTitle"' in html
    assert 'role="tablist" aria-label="Federal Reserve scenarios"' in html
    assert 'id="macroPriorStatus" class="status-line" role="status" aria-live="polite"' in html
    assert 'id="macroTriggerLibrary" class="macro-trigger-library"' in html
    assert 'id="macroPortfolioImpact" class="macro-portfolio-panel"' in html
    assert html.index('/scenario-model.js?') < html.index('/app.js?')
    assert 'macroScenarios: "תרחישי ארה״ב–ישראל"' in script
    assert "macroScenarios: state.macroScenarioSettings" in script
    assert "localStorage.setItem(MACRO_SCENARIO_STORAGE_KEY" in script
    assert "data-macro-trigger-prior" in script
    assert "data-macro-impact" in script
    assert "Gross portfolio value analyzed" in script and "Gross portfolio value analyzed" in translations
    assert "Annual yield change" in script
    assert '"Artificial intelligence": "בינה מלאכותית"' in translations
    assert '"Quantum computing": "מחשוב קוונטי"' in translations
    assert '"War sharply reduces tourism and aviation activity"' in translations
    assert '"China property and demand downturn"' in translations
    assert '"AI, electricity, nuclear, and uranium boom"' in translations


def test_every_scenario_node_and_group_has_a_hebrew_translation() -> None:
    missing = run_model("""
        global.window = global;
        window.PortfolioMacroEvidence = require('./web/macro-evidence.js');
        const model = require('./web/scenario-model.js');
        require('./web/i18n.js');
        const labels = new Set(['positive','negative','mixed']);
        for (const w of model.WORKFLOWS) {
          for (const s of [w.label,w.triggerLabel,w.category]) labels.add(s);
          for (const n of w.nodes) for (const s of [n.label,n.group,n.lag,n.horizon]) if (s) labels.add(s);
        }
        console.log(JSON.stringify([...labels].filter(s => window.PortfolioI18n.translate(s,'he') === s)));
    """)
    assert missing == []


def test_holding_metric_rows_use_compact_unboxed_single_line_layout() -> None:
    styles = (ROOT / "web" / "styles.css").read_text(encoding="utf-8")

    metric_rule = styles.split(".metric-row {", 1)[1].split("}", 1)[0]
    metric_value_rule = styles.split(".metric-row b {", 1)[1].split("}", 1)[0]
    metric_date_rule = styles.split(".metric-row em {", 1)[1].split("}", 1)[0]
    assert "grid-template-columns: minmax(42px, auto) minmax(max-content, 1fr) max-content;" in metric_rule
    assert "min-height: 18px;" in metric_rule
    assert "border: 0;" in metric_rule
    assert "background: transparent;" in metric_rule
    assert "white-space: nowrap;" in metric_value_rule
    assert "grid-column: auto;" in metric_date_rule


def test_dated_priors_keep_provenance_and_do_not_cross_horizons_or_expire_silently() -> None:
    result = run_model(
        """
        const model = require('./web/scenario-model.js');
        const settings = {
          priors: {increase: 0.2, decrease: 0.3, unchanged: 0.5},
          localTrigger: 0.4,
          triggerPriors: {us_inflation_reacceleration: 0.25, israel_rate_cut: 0.4},
        };
        const evidence = (scope, probabilities, horizon) =>
          ({scope, probabilities, calculated_on: "2026-11-27", observed_on: "2026-11-26", horizon});
        settings.research = {
          fed: evidence("fed", settings.priors, "2099-07-01"),
          local: evidence("local", {local: 0.4}, "2099-08-01"),
          israel_rate_cut: evidence("israel_rate_cut", {israel_rate_cut: 0.4}, "2000-08-01")
        };
        const saved = model.normalizeSettings(JSON.parse(JSON.stringify(settings)));
        console.log(JSON.stringify({
          saved: saved.research.fed.calculated_on,
          editRemovesProvenance: !model.normalizeSettings({...saved,
            priors: {...saved.priors, increase: 0.3}}).research.fed,
          differentHorizons: model.calculateScenario('unchanged', settings).triggerProbability,
          expired: model.calculateScenario('israel_rate_cut', settings).triggerProbability,
          cpi: model.calculateScenario('us_inflation_reacceleration', settings).headline.absolute,
          zeroHold: model.calculateScenario('unchanged', {priors: {increase: 0.6, decrease: 0.4, unchanged: 0}}).triggerProbability,
        }));
        """
    )
    assert result == {
        "saved": "2026-11-27",
        "editRemovesProvenance": True,
        "differentHorizons": None,
        "expired": None,
        "cpi": None,
        "zeroHold": 0,
    }
