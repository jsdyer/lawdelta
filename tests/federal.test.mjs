import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {matchedSections, compare} from '../web/federal.mjs';
const archive = JSON.parse(readFileSync(new URL('../data/federal/privacy-act.json',import.meta.url)));
test('finds exact section numbers and wording across both earlier and later federal editions', () => {
  assert.deepEqual(matchedSections(archive,'section 12'),['12']);
  assert.ok(matchedSections(archive,'litigation privilege').includes('27'));
  assert.deepEqual(matchedSections(archive,'99999'),[]);
});
test('matching and changed editions retain exact source links and cannot invert their chronology', () => {
  const before = '2019-06-17', after='2019-06-21';
  const change = compare(archive,'27',before,after);
  assert.ok(change.changes.some(r => r.kind==='insert' && r.text.includes('litigation privilege')));
  assert.match(change.earlier.section_source,/20190617\/P1TT3xt3.html#s-27$/);
  assert.deepEqual(compare(archive,'4',before,after).changes,[]);
  assert.throws(() => compare(archive,'27',after,before));
  assert.throws(() => compare(archive,'27','unknown',after));
});
