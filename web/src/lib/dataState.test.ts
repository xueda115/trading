import { describe, expect, it } from 'vitest';
import { classifyStatus } from './dataState';

describe('classifyStatus', () => {
  it('returns loading when no data and no error', () => {
    expect(classifyStatus({ data: undefined, error: undefined })).toBe('loading');
  });

  it('returns error when error exists', () => {
    expect(classifyStatus({ data: undefined, error: new Error('x') })).toBe('error');
  });

  it('returns ready when requiredFields present', () => {
    expect(classifyStatus({ data: { a: 1 }, error: undefined, requiredFields: ['a'] })).toBe('ready');
  });

  it('returns partial when some requiredFields missing', () => {
    expect(classifyStatus({ data: { a: 1 }, error: undefined, requiredFields: ['a', 'b'] })).toBe('partial');
  });
});
