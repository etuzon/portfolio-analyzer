"""Signal history uses only prices and failures known on the selected date."""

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
        const history = window.ChartMarkerHistory;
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


def test_five_session_result_and_no_lookahead():
    run_history("""
      const expired=marker(0,{status:'expired',status_date:dates[5]});
      const lookup=history(rows,[expired]);
      assert.equal(lookup(marker(0)).total,0);
      assert.deepEqual(lookup(marker(4)).previous,{date:dates[0],outcome:'pending'});
      assert.deepEqual(lookup(marker(5)).previous,{date:dates[0],outcome:'success',
          end:dates[5],invalidated:false,change:3});
      const failed=marker(0,{status:'failed',status_date:dates[2],invalidation:99});
      const invalid=history(rows,[failed]);
      assert.deepEqual(invalid(marker(1)).previous,{date:dates[0],outcome:'pending'});
      assert.deepEqual(invalid(marker(2)).previous,{date:dates[0],outcome:'failed',
          end:dates[2],invalidated:true,change:-2});
      assert.deepEqual(invalid(marker(8)).previous,invalid(marker(2)).previous);
      assert.equal(history(rows,[marker(1)])(marker(6)).previous.outcome,'flat');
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
      const prior=[failed,other,marker(0,{rule:'breakout'}),marker(0,{direction:'down'}),
        marker(1,{confirmed_on:null,status:'expired'}),marker(3,{confirmed_on:null,status:'failed'}),
        marker(4,{confirmed_on:null,status:'developing'}),marker(5),marker(7),marker(8)];
      for (const events of [prior,[...prior].reverse()]) {
        const lookup=history(rows,events);
        const through=lookup(marker(7,{status:'expired',status_date:'2026-12-14'}));
        assert.equal(through.total,2);
        assert.equal(through.counts.failed,1);
        assert.equal(through.counts.pending,1);
        assert.deepEqual(through.previous,{date:dates[5],outcome:'pending'});
        assert.equal(lookup(marker(4)).previous.invalidated,true);
      }
      assert.equal(history(rows,[])(marker(5)).previous,null);
      assert.equal(history(rows,prior)(marker(5,{direction:null})),null);
    """)


def test_interruption_and_neutral_or_observed_markers():
    run_history("""
      const broken=rows.map((bar,i)=>({...bar,segment:i<3?1:2}));
      const lookup=history(broken,[marker(0,{interrupted:true})]);
      assert.deepEqual(lookup(marker(2)).previous,{date:dates[0],outcome:'pending'});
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
