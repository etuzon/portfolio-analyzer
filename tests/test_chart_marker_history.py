"""Every marker shares retrospective results limited to the provider report date."""

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run_history(assertions):
    subprocess.run(
        ["node", "-"],
        cwd=ROOT,
        input="""
        const assert = require('node:assert/strict');
        global.window = {};
        require('./web/chart-marker-history.js');
        const history = (series,events,asOf=series.at(-1)?.date) => window.ChartMarkerHistory(series,events,asOf);
        // Thanksgiving and the weekend are absent. Five sessions span eight days.
        const dates = ['2026-11-24','2026-11-25','2026-11-27','2026-11-30',
                       '2026-12-01','2026-12-02','2026-12-03','2026-12-04','2026-12-07'];
        const rows = dates.map((date,i)=>({date, close:[100,100,98,96,101,103,100,105,106][i],segment:1}));
        const marker = (i,extra={}) => ({date:dates[i],anchor:dates[i],confirmed_on:dates[i],
          status:'confirmed',status_date:dates[i],rule:'macd_up',direction:'up',...extra});
        """
        + assertions,
        text=True,
        check=True,
    )


def test_shared_results_include_earlier_selected_and_later_signals():
    run_history("""
      const first=marker(0,{status:'expired',status_date:dates[5]});
      const flat=marker(1);
      const failed=marker(2,{status:'failed',status_date:dates[3],invalidation:97});
      const latest=marker(8);
      const markers=[first,flat,failed,latest];
      const lookup=history(rows,[...markers].reverse(),dates[8]);
      for(const [i,event] of markers.entries()) {
        const result=lookup({...event});
        assert.equal(result.total,4);
        assert.equal(result.counted,true);
        assert.equal(result.asOf,dates[8]);
        assert.deepEqual(result.counts,{success:1,failed:1,flat:1,pending:1,unavailable:0,up:0,down:0});
        assert.deepEqual(result.previous,i ? lookup(markers[i-1]).current : null);
        assert.deepEqual(result.next,i<3 ? lookup(markers[i+1]).current : null);
      }
      assert.deepEqual(lookup(first).current,{date:dates[0],outcome:'success',
          end:dates[5],invalidated:false,change:3});
      assert.deepEqual(lookup(flat).next,{date:dates[2],outcome:'failed',
          end:dates[3],invalidated:true,change:-200/98});
      assert.deepEqual(lookup(failed).next,{date:dates[8],outcome:'pending'});
    """)


def test_report_cutoff_limits_matches_and_results_even_with_later_rows():
    run_history("""
      const failed=marker(0,{status:'failed',status_date:dates[2],invalidation:99});
      const markers=[failed,marker(1),marker(8)];
      const early=history(rows,markers,dates[1]);
      assert.equal(early(failed).total,2);
      assert.equal(early(failed).counts.pending,2);
      assert.equal(early(marker(1)).next,null);
      assert.equal(early(marker(8)),null);
      assert.equal(window.ChartMarkerHistory(rows,markers)(failed),null);
      assert.equal(history(rows,markers,null)(failed),null);
      assert.equal(history(rows,markers,'invalid')(failed),null);
      const invalid=history(rows,markers,dates[2]);
      assert.deepEqual(invalid(marker(1)).previous,{date:dates[0],outcome:'failed',
          end:dates[2],invalidated:true,change:-2});
      assert.deepEqual(history(rows,markers)(failed).current,invalid(failed).current);
      assert.equal(history(rows,[marker(0)],dates[4])(marker(0)).current.outcome,'pending');
      const down={rule:'macd_down',direction:'down'};
      const bearish=history(rows,[marker(0,down)]);
      assert.equal(bearish(marker(5,down)).previous.outcome,'failed');
      assert.equal(bearish(marker(5,down)).previous.invalidated,false);
      const lastDay=history(rows,[marker(0,{...down,status:'failed',status_date:dates[5]})]);
      assert.equal(lastDay(marker(5,down)).previous.invalidated,true);
    """)


def test_same_rule_and_date_filtering_and_frozen_anchor_choice():
    run_history("""
      const failed=marker(2,{anchor:dates[1],status:'failed',status_date:dates[3]});
      const other=marker(2,{anchor:dates[0]});
      const setup=marker(2,{confirmed_on:null,status:'developing'});
      const prior=[failed,other,setup,marker(0,{rule:'breakout'}),marker(0,{direction:'down'}),
        marker(1,{confirmed_on:null,status:'expired'}),marker(3,{confirmed_on:null,status:'failed'}),
        marker(4,{confirmed_on:null,status:'developing'}),marker(5),marker(7),marker(8)];
      for (const events of [prior,[...prior].reverse()]) {
        const lookup=history(rows,events);
        for (const event of [failed,other,setup,marker(7)]) {
          assert.equal(lookup(event).total,4);
          assert.equal(lookup(event).counts.failed,1);
          assert.equal(lookup(event).counts.pending,3);
        }
        assert.equal(lookup(failed).counted,true);
        assert.equal(lookup(failed).current.invalidated,true);
        assert.equal(lookup(other).counted,false);
        assert.equal(lookup(other).current.outcome,'success');
        assert.equal(lookup(setup).counted,false);
        assert.equal(lookup(setup).current,null);
        assert.equal(lookup(setup).previous,null);
        assert.deepEqual(lookup(setup).next,{date:dates[5],outcome:'pending'});
        assert.equal(lookup(prior[6]).previous.invalidated,true);
        assert.equal(lookup(prior[6]).next.date,dates[5]);
      }
      assert.equal(history(rows,[])(setup).total,0);
      assert.equal(history(rows,prior)(marker(5,{direction:null})),null);
    """)


def test_interruption_and_neutral_or_observed_markers():
    run_history("""
      const broken=rows.map((bar,i)=>({...bar,segment:i<3?1:2}));
      const events=[marker(0,{interrupted:true})];
      const lookup=history(broken,events);
      assert.deepEqual(history(broken,events,dates[2])(marker(2)).previous,{date:dates[0],outcome:'pending'});
      assert.deepEqual(lookup(marker(3)).previous,{date:dates[0],outcome:'unavailable'});
      assert.equal(lookup(marker(8)).counts.unavailable,1);
      for (const bad of [0,NaN,null,Infinity]) {
        for(const idx of [0,3,5]) {
          const missing=rows.map((bar,i)=>i===idx?{...bar,close:bad}:bar);
          assert.equal(history(missing,[marker(0)])(marker(5)).counts.unavailable,1);
        }
      }
      const doji={rule:'doji',status:'observed',confirmed_on:null,direction:'neutral'};
      const neutral=history(rows,[marker(0,doji)])(marker(5,doji));
      assert.equal(neutral.counts.up,1);
      assert.equal(neutral.counts.success+neutral.counts.failed,0);
      const cross={...doji,rule:'golden_cross',direction:'up'};
      assert.equal(history(rows,[marker(0,cross)])(marker(5,cross)).counts.success,1);
    """)
