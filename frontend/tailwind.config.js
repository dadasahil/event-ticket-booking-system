/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        gold: {
          50: '#fffaeb',
          100: '#fff1c2',
          200: '#fde58a',
          300: '#f6d04d',
          400: '#e8b923',
          500: '#d4a017',
          600: '#b8860b',
          700: '#946a09',
          800: '#77540c',
          900: '#5f450f',
          950: '#35250a',
        },
        night: '#16110a',
      },
      fontFamily: {
        display: ['"Bricolage Grotesque"', 'ui-sans-serif', 'system-ui', 'sans-serif'],
        body: ['"DM Sans"', 'ui-sans-serif', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
