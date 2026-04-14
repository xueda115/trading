import type { Config } from 'tailwindcss';

export default {
  content: ['./src/**/*.{js,ts,jsx,tsx,mdx}'],
  theme: {
    extend: {
      colors: {
        bg0: 'var(--bg-0)',
        bg1: 'var(--bg-1)',
        bg2: 'var(--bg-2)',
        line: 'var(--line)',
        text1: 'var(--text-1)',
        text2: 'var(--text-2)',
        text3: 'var(--text-3)',
        accent: 'var(--accent)',
        up: 'var(--up)',
        down: 'var(--down)',
      },
      borderRadius: {
        md: 'var(--radius)',
      },
    },
  },
  plugins: [],
} satisfies Config;
