import { describe, expect, it } from 'vitest';
import { Printed, stackNote, testSummary } from './toolchain.service';

describe('testSummary', () => {
  it('reads the counts of the summary line', () => {
    expect(testSummary('ok a\nFAIL b\n1/2 passed.\n')).toEqual({ passed: 1, total: 2 });
    expect(testSummary('nothing')).toBeNull();
  });
});

describe('the output of a running program (MYLA-799)', () => {
  it('joins the pieces of each stream, a character cut between two too', () => {
    const p = new Printed();
    const enc = new TextEncoder();
    const oe = enc.encode('größe\n');
    p.add(1, oe.subarray(0, 3)); // `gr` and the first byte of `ö`
    p.add(2, enc.encode('warn\n'));
    p.add(1, oe.subarray(3));
    expect(p.text()).toEqual({ stdout: 'größe\n', stderr: 'warn\n' });
  });

  it('reports what was printed while the program runs, not after it ended', async () => {
    const seen: string[] = [];
    const p = new Printed((o) => seen.push(o.stdout));
    p.add(1, new TextEncoder().encode('a'));
    p.add(1, new TextEncoder().encode('b'));
    await new Promise((r) => setTimeout(r, 150));
    expect(seen).toEqual(['ab']);
    p.add(1, new TextEncoder().encode('c'));
    p.close();
    await new Promise((r) => setTimeout(r, 150));
    expect(seen).toEqual(['ab']);
  });
});

describe('stackNote (MYLA-799)', () => {
  it('explains a stack overflow in the browser', () => {
    expect(stackNote('runtime error: stack overflow\n')).toMatch(/about 200 calls deep/);
    expect(stackNote('runtime error: index out of bounds\n')).toBeNull();
  });
});
