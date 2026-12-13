#!/usr/bin/env node
/**
 * gen_expected.js
 * ---------------
 * 用仓库里的原始 JS（js/lunar.js + js/xiaoliuren.js）生成「金标准」期望值，
 * 供 agent/test_core.py 断言 Python 移植结果与前端算法一致。
 *
 * 用法（在仓库根目录或本目录均可）：
 *   node agent/gen_expected.js
 *   node agent/gen_expected.js > agent/expected.json   # 可选写出文件
 *
 * 说明：
 * - 强制 TZ=Asia/Shanghai，保证 Date 墙钟与「北京时间」一致。
 * - 每个用例用年/月/日/时/分构造本地 Date，再调用 XiaoLiuRen.castFromDate，
 *   与浏览器里按当地时间起课的路径一致（本脚本固定为北京时区）。
 * - 输出 JSON 数组：input + 农历/时辰/落宫/断语等字段。
 */

process.env.TZ = 'Asia/Shanghai';

const fs = require('fs');
const path = require('path');

const root = path.resolve(__dirname, '..');
eval(fs.readFileSync(path.join(root, 'js/lunar.js'), 'utf8'));
eval(fs.readFileSync(path.join(root, 'js/xiaoliuren.js'), 'utf8'));

/** 固定墙钟用例：覆盖不同时辰、跨日子时、不同落宫 */
const CASES = [
  { id: 'case1', matter: '求财运', y: 2024, m: 1, d: 15, h: 10, mi: 30 },
  { id: 'case2', matter: '问失物', y: 2024, m: 6, d: 1, h: 0, mi: 15 },
  { id: 'case3', matter: '出行吉凶', y: 2024, m: 8, d: 8, h: 14, mi: 0 },
  { id: 'case4', matter: '感情事', y: 2025, m: 2, d: 14, h: 23, mi: 30 },
  { id: 'case5', matter: '今日诸事', y: 2025, m: 12, d: 13, h: 8, mi: 45 },
  // 额外：子时边界 + 闰月附近（2023-03-22 农历闰二月）
  { id: 'case6', matter: '签约可否', y: 2023, m: 3, d: 22, h: 12, mi: 0 },
];

function castCase(c) {
  const date = new Date(c.y, c.m - 1, c.d, c.h, c.mi, 0);
  const result = XiaoLiuRen.castFromDate(date);
  return {
    id: c.id,
    matter: c.matter,
    input: { y: c.y, m: c.m, d: c.d, h: c.h, mi: c.mi },
    solar: result.solar,
    lunar_year: result.lunar.year,
    lunar_month: result.lunar.month,
    lunar_day: result.lunar.day,
    lunar_month_cn: result.lunar.monthCn,
    lunar_day_cn: result.lunar.dayCn,
    is_leap: result.lunar.isLeap,
    shichen: result.shichen.label,
    shichen_zhi: result.shichen.zhi,
    shichen_range: result.shichen.range,
    palace: result.palace.name,
    nature: result.palace.nature,
    short: result.palace.short,
    poem: result.palace.poem,
    tip: result.tip,
    overall: result.aspects.overall,
    path: `${result.path.monthPalace.name} → ${result.path.dayPalace.name} → ${result.palace.name}`,
    score: result.score,
  };
}

const expected = CASES.map(castCase);
const text = JSON.stringify(expected, null, 2);
process.stdout.write(text + '\n');

const outPath = path.join(__dirname, 'expected.json');
fs.writeFileSync(outPath, text + '\n', 'utf8');
console.error(`Wrote ${expected.length} cases to ${outPath}`);
