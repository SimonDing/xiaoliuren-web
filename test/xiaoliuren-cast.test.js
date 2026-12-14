/**
 * 小六壬起课核心：calcPalace / castFromDate 边界单测
 * 依赖：js/lunar.js、js/xiaoliuren.js（只读加载，不改业务代码）
 * 运行：node --test test/xiaoliuren-cast.test.js
 */
'use strict';

const fs = require('fs');
const path = require('path');
const vm = require('vm');
const { describe, it, before } = require('node:test');
const assert = require('node:assert/strict');

const ROOT = path.join(__dirname, '..');

function loadScripts() {
  for (const rel of ['js/lunar.js', 'js/xiaoliuren.js']) {
    const code = fs.readFileSync(path.join(ROOT, rel), 'utf8');
    vm.runInThisContext(code, { filename: rel });
  }
}

/** 本地时区构造，避免 UTC 字符串带来的日期偏移 */
function localDate(y, m, d, h = 12, mi = 0) {
  return new Date(y, m - 1, d, h, mi, 0, 0);
}

function expectedPalace(lunarMonth, lunarDay, zhiIndex) {
  const monthIdx = (lunarMonth - 1) % 6;
  const dayIdx = (monthIdx + lunarDay - 1) % 6;
  const hourNum = zhiIndex + 1;
  const finalIdx = (dayIdx + hourNum - 1) % 6;
  return { monthIdx, dayIdx, finalIdx };
}

describe('XiaoLiuRen 起课核心', () => {
  before(() => {
    loadScripts();
    assert.ok(globalThis.Lunar, 'Lunar 应已挂载');
    assert.ok(globalThis.XiaoLiuRen, 'XiaoLiuRen 应已挂载');
    assert.equal(typeof XiaoLiuRen.calcPalace, 'function');
    assert.equal(typeof XiaoLiuRen.castFromDate, 'function');
  });

  describe('calcPalace（排课公式）', () => {
    it('正月初一 + 子时 → 月/日/时皆落大安', () => {
      const r = XiaoLiuRen.calcPalace(1, 1, 0);
      assert.deepEqual(r.indices, { monthIdx: 0, dayIdx: 0, finalIdx: 0 });
      assert.equal(r.monthPalace.name, '大安');
      assert.equal(r.dayPalace.name, '大安');
      assert.equal(r.finalPalace.name, '大安');
    });

    it('每月初一：日宫与月宫相同（day=1 不推移）', () => {
      for (let month = 1; month <= 12; month++) {
        const r = XiaoLiuRen.calcPalace(month, 1, 0);
        const exp = expectedPalace(month, 1, 0);
        assert.deepEqual(r.indices, exp, `农历${month}月初一`);
        assert.equal(r.dayPalace.name, r.monthPalace.name);
      }
    });

    it('月末大日（三十）相对初一推移 29 宫位取模', () => {
      const month = 2;
      const r1 = XiaoLiuRen.calcPalace(month, 1, 3);
      const r30 = XiaoLiuRen.calcPalace(month, 30, 3);
      assert.deepEqual(r30.indices, expectedPalace(month, 30, 3));
      assert.equal(r30.indices.dayIdx, (r1.indices.dayIdx + 29) % 6);
    });

    it('子时 zhiIndex=0 与亥(11)/丑(1) 邻界时宫不同', () => {
      const base = XiaoLiuRen.calcPalace(5, 15, 0);
      const hai = XiaoLiuRen.calcPalace(5, 15, 11);
      const chou = XiaoLiuRen.calcPalace(5, 15, 1);
      assert.deepEqual(base.indices, expectedPalace(5, 15, 0));
      assert.notEqual(base.finalPalace.name, hai.finalPalace.name);
      assert.notEqual(base.finalPalace.name, chou.finalPalace.name);
      // 子时 hourNum=1 → finalIdx === dayIdx；丑 hourNum=2 → dayIdx+1
      assert.equal(base.indices.finalIdx, base.indices.dayIdx);
      assert.equal(chou.indices.finalIdx, (chou.indices.dayIdx + 1) % 6);
    });

    it('闰月与同月号正月份按相同 month 数排课（isLeap 不进公式）', () => {
      // castFromDate 传入的是 lunar.month；闰二月仍为 month=2
      const normal = XiaoLiuRen.calcPalace(2, 1, 0);
      const sameAsLeapMonthNum = XiaoLiuRen.calcPalace(2, 1, 0);
      assert.deepEqual(normal.indices, sameAsLeapMonthNum.indices);
      assert.deepEqual(normal.indices, expectedPalace(2, 1, 0));
    });
  });

  describe('castFromDate · 每月初一', () => {
    const CASES = [
      { solar: [2023, 1, 22], lunar: { year: 2023, month: 1, day: 1, isLeap: false, dayCn: '初一' } },
      { solar: [2023, 2, 20], lunar: { year: 2023, month: 2, day: 1, isLeap: false, dayCn: '初一' } },
      { solar: [2024, 2, 10], lunar: { year: 2024, month: 1, day: 1, isLeap: false, dayCn: '初一' } }
    ];

    for (const c of CASES) {
      it(`${c.solar.join('-')} 为 ${c.lunar.month}月初一，排课与 calcPalace 一致`, () => {
        const date = localDate(...c.solar, 12, 0);
        const cast = XiaoLiuRen.castFromDate(date);
        assert.equal(cast.lunar.day, 1);
        assert.equal(cast.lunar.dayCn, '初一');
        assert.equal(cast.lunar.month, c.lunar.month);
        assert.equal(cast.lunar.isLeap, c.lunar.isLeap);

        const zhi = Lunar.hourToZhiIndex(12, 0);
        const path = XiaoLiuRen.calcPalace(cast.lunar.month, cast.lunar.day, zhi);
        assert.deepEqual(cast.path.indices, path.indices);
        assert.equal(cast.palace.name, path.finalPalace.name);
        assert.equal(cast.shichen.zhi, Lunar.ZHI[zhi]);
      });
    }
  });

  describe('castFromDate · 每月最后一天', () => {
    const CASES = [
      { solar: [2023, 1, 21], lunar: { month: 12, day: 30, dayCn: '三十', year: 2022 } },
      { solar: [2023, 2, 19], lunar: { month: 1, day: 29, dayCn: '廿九', year: 2023 } },
      { solar: [2023, 3, 21], lunar: { month: 2, day: 30, dayCn: '三十', year: 2023 } }
    ];

    for (const c of CASES) {
      it(`${c.solar.join('-')} 为农历月末 ${c.lunar.dayCn}，次日应为初一`, () => {
        const date = localDate(...c.solar, 10, 0);
        const cast = XiaoLiuRen.castFromDate(date);
        assert.equal(cast.lunar.year, c.lunar.year);
        assert.equal(cast.lunar.month, c.lunar.month);
        assert.equal(cast.lunar.day, c.lunar.day);
        assert.equal(cast.lunar.dayCn, c.lunar.dayCn);

        const nextDay = new Date(date.getTime());
        nextDay.setDate(nextDay.getDate() + 1);
        const nextCast = XiaoLiuRen.castFromDate(nextDay);
        assert.equal(nextCast.lunar.day, 1);
        assert.equal(nextCast.lunar.dayCn, '初一');

        const zhi = Lunar.hourToZhiIndex(10, 0);
        assert.deepEqual(
          cast.path.indices,
          XiaoLiuRen.calcPalace(cast.lunar.month, cast.lunar.day, zhi).indices
        );
      });
    }
  });

  describe('castFromDate · 子时（23:00–00:59）前后', () => {
    it('hourToZhiIndex：22:59=亥，23:00/00:00/00:59=子，01:00=丑', () => {
      assert.equal(Lunar.hourToZhiIndex(22, 59), 11);
      assert.equal(Lunar.hourToZhiIndex(23, 0), 0);
      assert.equal(Lunar.hourToZhiIndex(23, 30), 0);
      assert.equal(Lunar.hourToZhiIndex(0, 0), 0);
      assert.equal(Lunar.hourToZhiIndex(0, 59), 0);
      assert.equal(Lunar.hourToZhiIndex(1, 0), 1);
    });

    it('同一公历日：22:59 亥时与 23:00 子时终宫不同，农历日相同', () => {
      // 2023-02-20 农历二月初一
      const hai = XiaoLiuRen.castFromDate(localDate(2023, 2, 20, 22, 59));
      const zi = XiaoLiuRen.castFromDate(localDate(2023, 2, 20, 23, 0));
      assert.equal(hai.lunar.day, zi.lunar.day);
      assert.equal(hai.lunar.month, zi.lunar.month);
      assert.equal(hai.shichen.zhi, '亥');
      assert.equal(zi.shichen.zhi, '子');
      assert.equal(hai.shichen.index, 11);
      assert.equal(zi.shichen.index, 0);
      assert.notEqual(hai.palace.name, zi.palace.name);
      assert.equal(hai.shichen.range, '21:00-23:00');
      assert.equal(zi.shichen.range, '23:00-01:00');
    });

    it('跨日夜子时：23:00 用当日农历，00:30 用次日农历', () => {
      const beforeMidnight = XiaoLiuRen.castFromDate(localDate(2023, 2, 19, 23, 0));
      const afterMidnight = XiaoLiuRen.castFromDate(localDate(2023, 2, 20, 0, 30));
      assert.equal(beforeMidnight.shichen.zhi, '子');
      assert.equal(afterMidnight.shichen.zhi, '子');
      assert.equal(beforeMidnight.shichen.index, 0);
      assert.equal(afterMidnight.shichen.index, 0);
      // 2/19 是正月廿九，2/20 是二月初一
      assert.equal(beforeMidnight.lunar.dayCn, '廿九');
      assert.equal(afterMidnight.lunar.dayCn, '初一');
      assert.notEqual(beforeMidnight.lunar.day, afterMidnight.lunar.day);
      // 同为子时，因农历日不同，终宫一般不同
      assert.notEqual(beforeMidnight.palace.name, afterMidnight.palace.name);
    });

    it('00:59 仍为子时，01:00 转为丑时（农历日不变）', () => {
      const zi = XiaoLiuRen.castFromDate(localDate(2023, 2, 20, 0, 59));
      const chou = XiaoLiuRen.castFromDate(localDate(2023, 2, 20, 1, 0));
      assert.equal(zi.lunar.day, 1);
      assert.equal(chou.lunar.day, 1);
      assert.equal(zi.shichen.zhi, '子');
      assert.equal(chou.shichen.zhi, '丑');
      assert.notEqual(zi.palace.name, chou.palace.name);
    });
  });

  describe('castFromDate · 闰月', () => {
    it('2023-03-22 闰二月初一：isLeap=true，month=2，排课按二月公式', () => {
      const cast = XiaoLiuRen.castFromDate(localDate(2023, 3, 22, 12, 0));
      assert.equal(cast.lunar.isLeap, true);
      assert.equal(cast.lunar.month, 2);
      assert.equal(cast.lunar.day, 1);
      assert.equal(cast.lunar.monthCn, '闰二月');
      assert.equal(cast.lunar.dayCn, '初一');

      const zhi = Lunar.hourToZhiIndex(12, 0);
      const path = XiaoLiuRen.calcPalace(2, 1, zhi);
      assert.deepEqual(cast.path.indices, path.indices);
      assert.equal(cast.palace.name, path.finalPalace.name);
    });

    it('正二月初一与闰二月初一：同月号同日子同时辰则宫位相同', () => {
      const zheng = XiaoLiuRen.castFromDate(localDate(2023, 2, 20, 12, 0)); // 二月初一
      const run = XiaoLiuRen.castFromDate(localDate(2023, 3, 22, 12, 0)); // 闰二月初一
      assert.equal(zheng.lunar.isLeap, false);
      assert.equal(run.lunar.isLeap, true);
      assert.equal(zheng.lunar.month, run.lunar.month);
      assert.equal(zheng.lunar.day, run.lunar.day);
      assert.deepEqual(zheng.path.indices, run.path.indices);
      assert.equal(zheng.palace.name, run.palace.name);
    });

    it('闰二月月末（2023-04-19 廿九）次日进入三月初一', () => {
      const last = XiaoLiuRen.castFromDate(localDate(2023, 4, 19, 15, 0));
      assert.equal(last.lunar.isLeap, true);
      assert.equal(last.lunar.month, 2);
      assert.equal(last.lunar.day, 29);
      assert.equal(last.lunar.dayCn, '廿九');

      const next = new Date(localDate(2023, 4, 19, 15, 0));
      next.setDate(next.getDate() + 1);
      const nextCast = XiaoLiuRen.castFromDate(next);
      assert.equal(nextCast.lunar.isLeap, false);
      assert.equal(nextCast.lunar.month, 3);
      assert.equal(nextCast.lunar.day, 1);
      assert.equal(nextCast.lunar.monthCn, '三月');
    });

    it('2025-07-25 闰六月初一', () => {
      const cast = XiaoLiuRen.castFromDate(localDate(2025, 7, 25, 8, 0));
      assert.equal(cast.lunar.isLeap, true);
      assert.equal(cast.lunar.month, 6);
      assert.equal(cast.lunar.day, 1);
      assert.equal(cast.lunar.monthCn, '闰六月');
      const zhi = Lunar.hourToZhiIndex(8, 0);
      assert.deepEqual(
        cast.path.indices,
        XiaoLiuRen.calcPalace(6, 1, zhi).indices
      );
    });
  });

  describe('castFromDate · 取结果结构', () => {
    it('返回 palace / path / aspects / oracles / score', () => {
      const cast = XiaoLiuRen.castFromDate(localDate(2024, 2, 10, 12, 0));
      assert.ok(cast.palace.name);
      assert.ok(cast.path.monthPalace);
      assert.ok(cast.path.dayPalace);
      assert.ok(cast.path.finalPalace);
      assert.ok(cast.aspects.overall);
      assert.ok(cast.oracles.lost.verdict);
      assert.ok(cast.oracles.truth.verdict);
      assert.equal(typeof cast.score, 'number');
      assert.equal(cast.palace.name, cast.path.finalPalace.name);
    });
  });
});
