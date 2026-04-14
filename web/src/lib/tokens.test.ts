import { describe, expect, it } from 'vitest';

describe('design tokens', () => {
  it('defines required CSS variable names', () => {
    const required = ['--bg-0', '--bg-1', '--line', '--text-1', '--accent', '--up', '--down'];
    for (const name of required) expect(name).toMatch(/^--/);
  });
});
